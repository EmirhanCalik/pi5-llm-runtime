import json
import os
import shutil
import subprocess
import sys
import threading
import time

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config.json")

def load_config():
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, "r") as f:
            return json.load(f)
    return {
        "watchdog": {
            "poll_interval_sec": 2,
            "max_temp_c": 80.0,
            "max_temp_duration_sec": 10,
            "hard_max_temp_c": 85.0,
            "cooldown_target_temp_c": 55.0,
            "cooldown_poll_interval_sec": 5,
            "cooldown_max_wait_sec": 600
        }
    }

class VcgencmdReader:
    def __init__(self, dry_run=False):
        self.dry_run = dry_run
        
    def _run_cmd(self, cmd):
        if self.dry_run:
            if cmd == "measure_temp":
                return "temp=45.0'C"
            elif cmd == "get_throttled":
                return "throttled=0x0"
            return ""
            
        if not shutil.which("vcgencmd"):
            raise RuntimeError("vcgencmd bulunamadı (Pi'de değilseniz --dry-run kullanın).")
            
        try:
            result = subprocess.run(["vcgencmd", cmd], capture_output=True, text=True, check=True)
            return result.stdout.strip()
        except subprocess.CalledProcessError as e:
            raise RuntimeError(f"vcgencmd {cmd} hatası: {e}")

    def read_temp(self):
        try:
            out = self._run_cmd("measure_temp")
            if out.startswith("temp="):
                return float(out.split("=")[1].replace("'C", ""))
        except Exception:  # noqa: BLE001, S110
            pass
        return None  # Unreadable

    def read_throttled(self):
        try:
            out = self._run_cmd("get_throttled")
            if out.startswith("throttled="):
                return out.split("=")[1]
        except Exception:  # noqa: BLE001, S110
            pass
        return None

def parse_throttled(val_str):
    if val_str is None or val_str == "unknown":
        return {"current_issue": True, "past_issue": False, "raw": val_str}
    
    try:
        val = int(val_str, 16)
        # Alt bitler: şu anki durumlar
        # 0x1: düşük voltaj, 0x2: freq cap, 0x4: throttle, 0x8: soft temp limit
        current_mask = 0x1 | 0x2 | 0x4 | 0x8
        # Üst bitler: geçmişte olmuş
        # 0x10000, 0x20000, 0x40000, 0x80000
        past_mask = 0x10000 | 0x20000 | 0x40000 | 0x80000
        
        return {
            "current_issue": (val & current_mask) != 0,
            "past_issue": (val & past_mask) != 0,
            "raw": val_str
        }
    except ValueError:
        return {"current_issue": True, "past_issue": False, "raw": val_str}

def check_initial_health(reader):
    temp = reader.read_temp()
    throttled = reader.read_throttled()
    
    if temp is None or throttled is None:
        raise RuntimeError("Başlangıç sağlık kontrolü başarısız: sıcaklık veya throttle okunamadı. Yük başlatılamaz.")
        
    th_info = parse_throttled(throttled)
    if th_info["current_issue"]:
        raise RuntimeError(f"Başlangıç sağlık kontrolü başarısız: Aktif throttle durumu mevcut ({throttled}). Yük başlatılamaz.")
        
    if th_info["past_issue"]:
        print(f"UYARI: Geçmişte throttle veya düşük voltaj yaşanmış ({throttled}). Bu test sonucuna eklenecektir.")
        return True # Has past issue
        
    return False # Clean health

def thermal_guard_decision(temp, th_info, temp_high_sec, config):
    wd = config["watchdog"]
    
    if temp is None or th_info["raw"] is None:
        return "abort_unreadable", temp_high_sec
        
    if th_info["current_issue"]:
        return "abort_throttled", temp_high_sec
        
    if temp >= wd["hard_max_temp_c"]:
        return "abort_hard_temp", temp_high_sec
        
    if temp > wd["max_temp_c"]:
        temp_high_sec += wd["poll_interval_sec"]
        if temp_high_sec >= wd["max_temp_duration_sec"]:
            return "abort_temp", temp_high_sec
    else:
        temp_high_sec = 0
        
    return "ok", temp_high_sec

def wait_cooldown(config, reader):
    wd = config["watchdog"]
    if reader.dry_run:
        print(f"[DRY-RUN] Soğuma bekleniyor (Hedef: {wd['cooldown_target_temp_c']}°C)...")
        return "ok"
        
    print(f"Soğuma bekleniyor (Hedef: {wd['cooldown_target_temp_c']}°C)...")
    start_time = time.time()
    
    while True:
        elapsed = time.time() - start_time
        if elapsed > wd["cooldown_max_wait_sec"]:
            print(f"HATA: Soğuma zaman aşımı ({wd['cooldown_max_wait_sec']} sn aşıldı).")
            return "cooldown_timeout"
            
        t = reader.read_temp()
        if t is not None and t <= wd['cooldown_target_temp_c']:
            break
            
        time.sleep(wd['cooldown_poll_interval_sec'])
        
    return "ok"

class NonBlockingReader(threading.Thread):
    def __init__(self, stream):
        super().__init__()
        self.stream = stream
        self.output = []
        self.daemon = True
        
    def run(self):
        for line in self.stream:
            self.output.append(line)

def _kill_process_group(process, timeout=5):
    """SIGTERM ile process grubunu öldür, timeout sonra SIGKILL."""
    import signal
    pgid = os.getpgid(process.pid)
    os.killpg(pgid, signal.SIGTERM)
    try:
        process.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        print("İşlem SIGTERM ile kapanmadı, SIGKILL gönderiliyor...")
        os.killpg(pgid, signal.SIGKILL)
        process.wait()

def run_with_watchdog(cmd, config, reader, merge_stderr=True, timeout_sec=None):
    wd = config["watchdog"]
    
    if reader.dry_run:
        print(f"[DRY-RUN] Komut: {' '.join(cmd)}")
        return "ok", ["test_pp=10.0\n", "test_tg=15.0\n"], [], 45.0, False
        
    print(f"[RUN] Komut: {' '.join(cmd)}")
    
    past_issue = check_initial_health(reader)
    
    stderr_target = subprocess.STDOUT if merge_stderr else subprocess.PIPE
    process = subprocess.Popen(
        cmd, stdout=subprocess.PIPE, stderr=stderr_target,
        text=True, start_new_session=True
    )
    out_thread = NonBlockingReader(process.stdout)
    out_thread.start()
    
    err_thread = None
    if not merge_stderr:
        err_thread = NonBlockingReader(process.stderr)
        err_thread.start()
    
    temp_high_sec = 0
    max_temp_seen = 0.0
    status = "ok"
    
    start_time = time.time()
    
    try:
        while process.poll() is None:
            if timeout_sec and (time.time() - start_time) > timeout_sec:
                print(f"!!! WATCHDOG TETİKLENDİ: ZAMAN AŞIMI ({timeout_sec}s) !!!")
                _kill_process_group(process)
                status = "aborted_timeout"
                break
                
            t = reader.read_temp()
            if t is not None:
                max_temp_seen = max(max_temp_seen, t)
                
            th_str = reader.read_throttled()
            th_info = parse_throttled(th_str)
            
            decision, temp_high_sec = thermal_guard_decision(t, th_info, temp_high_sec, config)
            if decision != "ok":
                print(f"!!! WATCHDOG TETİKLENDİ: {decision} (Sıcaklık: {t}°C, Throttled: {th_str}) !!!")
                _kill_process_group(process)
                status = f"aborted_{decision}"
                break
                
            time.sleep(wd["poll_interval_sec"])
    finally:
        # Herhangi bir istisnada süreç grubunu öldür
        if process.poll() is None:
            print("İstisna yakalandı, süreç grubu öldürülüyor...")
            _kill_process_group(process)
            status = "aborted_exception"
    
    out_thread.join(timeout=5)
    err_lines = []
    if err_thread:
        err_thread.join(timeout=5)
        err_lines = err_thread.output
        
    return status, out_thread.output, err_lines, max_temp_seen, past_issue

if __name__ == "__main__":
    # Command line wrapper feature: python -m bench.thermal_guard --cmd "make -j 4"
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--cmd", nargs=argparse.REMAINDER, required=True)
    args = parser.parse_args()
    
    # Remove initial '--' if present from nargs=REMAINDER
    cmd_to_run = args.cmd
    if cmd_to_run and cmd_to_run[0] == "--":
        cmd_to_run = cmd_to_run[1:]
        
    c = load_config()
    r = VcgencmdReader(args.dry_run)
    
    try:
        stat, out, err, mtemp, pissue = run_with_watchdog(cmd_to_run, c, r)
        if stat != "ok":
            sys.exit(1)
        sys.exit(0)
    except Exception as e:  # noqa: BLE001
        print(f"Hata: {e}")
        sys.exit(1)
