#!/usr/bin/env python3
import argparse
import json
import os
import shutil
import subprocess
import time

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config.json")
RESULTS_DIR = os.path.join(os.path.dirname(__file__), "..", "results")

def load_config():
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, "r") as f:
            return json.load(f)
    return {
        "watchdog": {
            "poll_interval_sec": 2,
            "max_temp_c": 80.0,
            "max_temp_duration_sec": 10,
            "cooldown_target_temp_c": 55.0,
            "cooldown_poll_interval_sec": 5
        }
    }

def get_vcgencmd_output(cmd):
    if not shutil.which("vcgencmd"):
        if cmd == "measure_temp":
            return "temp=45.0'C"
        elif cmd == "get_throttled":
            return "throttled=0x0"
        return ""
    try:
        result = subprocess.run(["vcgencmd", cmd], capture_output=True, text=True, check=True)
        return result.stdout.strip()
    except subprocess.CalledProcessError:
        return ""

def read_temp():
    out = get_vcgencmd_output("measure_temp")
    if out.startswith("temp="):
        try:
            return float(out.split("=")[1].replace("'C", ""))
        except ValueError:
            pass
    return 0.0

def read_throttled():
    out = get_vcgencmd_output("get_throttled")
    if out.startswith("throttled="):
        return out.split("=")[1]
    return "unknown"

def watchdog_decision(temp, throttled, temp_high_sec, config):
    wd = config["watchdog"]
    if throttled != "0x0" and throttled != "unknown":
        return "abort_throttled", temp_high_sec
    if temp > wd["max_temp_c"]:
        temp_high_sec += wd["poll_interval_sec"]
        if temp_high_sec >= wd["max_temp_duration_sec"]:
            return "abort_temp", temp_high_sec
    else:
        temp_high_sec = 0
    return "ok", temp_high_sec

def parse_llama_bench_output(stdout_lines):
    pp_tok = "ölçülmedi"
    tg_tok = "ölçülmedi"
    # Basic parsing for testing
    for line in stdout_lines:
        if "test_pp" in line:
            pp_tok = line.split("=")[-1].strip()
        elif "test_tg" in line:
            tg_tok = line.split("=")[-1].strip()
    return pp_tok, tg_tok

def wait_cooldown(config, dry_run=False):
    wd = config["watchdog"]
    if dry_run:
        print(f"[DRY-RUN] Soğuma bekleniyor (Hedef: {wd['cooldown_target_temp_c']}°C)...")
        return
    print(f"Soğuma bekleniyor (Hedef: {wd['cooldown_target_temp_c']}°C)...")
    while True:
        t = read_temp()
        if t <= wd['cooldown_target_temp_c']:
            break
        time.sleep(wd['cooldown_poll_interval_sec'])

def run_benchmark(cmd, config, dry_run=False):
    wd = config["watchdog"]
    if dry_run:
        print(f"[DRY-RUN] Komut: {' '.join(cmd)}")
        return "ok", "ölçülmedi", "ölçülmedi", "45.0"
    
    print(f"[RUN] Komut: {' '.join(cmd)}")
    process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    
    temp_high_sec = 0
    max_temp_seen = 0.0
    status = "ok"
    
    while process.poll() is None:
        t = read_temp()
        max_temp_seen = max(max_temp_seen, t)
        th = read_throttled()
        
        decision, temp_high_sec = watchdog_decision(t, th, temp_high_sec, config)
        if decision != "ok":
            print(f"!!! WATCHDOG TETİKLENDİ: {decision} (Sıcaklık: {t}°C, Throttled: {th}) !!!")
            process.terminate()
            process.wait()
            status = f"aborted_{decision}"
            break
            
        time.sleep(wd["poll_interval_sec"])
    
    if status == "ok":
        stdout, _ = process.communicate()
        pp, tg = parse_llama_bench_output(stdout.splitlines())
        return "ok", pp, tg, str(max_temp_seen)
    else:
        return status, "aborted", "aborted", str(max_temp_seen)

def write_markdown_table(data, filepath):
    with open(filepath, "w") as f:
        f.write("| Model | Quant | Thread | Context | pp tok/s | tg tok/s | RAM | Sıcaklık | Durum |\n")
        f.write("|-------|-------|--------|---------|----------|----------|-----|----------|-------|\n")
        f.writelines(f"| {row['model']} | {row['quant']} | {row['thread']} | {row['context']} | {row['pp_tok_s']} | {row['tg_tok_s']} | {row.get('ram', 'ölçülmedi')} | {row['temp']} | {row['status']} |\n" for row in data)

def main():
    parser = argparse.ArgumentParser(description="LLM Benchmark Run Script with Watchdog")
    parser.add_argument("--dry-run", action="store_true", help="Print commands without running")
    parser.add_argument("--yes", action="store_true", help="Actually run the benchmarks")
    args = parser.parse_args()

    if not args.yes and not args.dry_run:
        print("Hata: Gerçek çalışma için --yes veya test için --dry-run belirtilmelidir.")
        import sys
        sys.exit(1)

    config = load_config()
    
    # Mock matrix since models.yaml is not yet parsed
    matrix = [
        {"model": "dummy-1B", "quant": "Q4_0", "thread": 4, "context": 512}
    ]

    results = []
    
    for item in matrix:
        # Initial cooldown
        wait_cooldown(config, args.dry_run)
        
        # We do 5 iterations, discard first (warmup)
        for i in range(5):
            print(f"\n--- {item['model']} ({item['quant']}, th:{item['thread']}, ctx:{item['context']}) - Tekrar {i} ---")
            
            cmd = ["echo", f"test_pp=10.{i}", "test_tg=15.{i}"] # Mock command
            
            status, pp, tg, max_temp = run_benchmark(cmd, config, args.dry_run)
            
            if status != "ok":
                print("Test abort edildi, diğer tekrarlar atlanıyor.")
                results.append({
                    "model": item['model'],
                    "quant": item['quant'],
                    "thread": item['thread'],
                    "context": item['context'],
                    "pp_tok_s": pp,
                    "tg_tok_s": tg,
                    "temp": max_temp,
                    "status": status
                })
                # Bekle ve abort
                wait_cooldown(config, args.dry_run)
                break
            
            if i > 0: # İlk koşu ısınma, atla
                results.append({
                    "model": item['model'],
                    "quant": item['quant'],
                    "thread": item['thread'],
                    "context": item['context'],
                    "pp_tok_s": pp,
                    "tg_tok_s": tg,
                    "temp": max_temp,
                    "status": status
                })
            
            wait_cooldown(config, args.dry_run)

    os.makedirs(RESULTS_DIR, exist_ok=True)
    summary_path = os.path.join(RESULTS_DIR, "SUMMARY.md")
    write_markdown_table(results, summary_path)
    print(f"\nSonuçlar {summary_path} dosyasına yazıldı.")

if __name__ == "__main__":
    main()
