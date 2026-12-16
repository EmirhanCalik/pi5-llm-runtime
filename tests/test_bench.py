import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'bench')))
import run
import thermal_guard


def test_parse_throttled():
    # 0x0
    info = thermal_guard.parse_throttled("0x0")
    assert not info["current_issue"]
    assert not info["past_issue"]

    # 0x50000 -> 0x10000 | 0x40000 (past issues)
    info = thermal_guard.parse_throttled("0x50000")
    assert not info["current_issue"]
    assert info["past_issue"]

    # 0x50004 -> past + current throttle (0x4)
    info = thermal_guard.parse_throttled("0x50004")
    assert info["current_issue"]
    assert info["past_issue"]
    
    info = thermal_guard.parse_throttled(None)
    assert info["current_issue"] # abort if unreadable

def test_thermal_guard_decision():
    config = {"watchdog": {"max_temp_c": 80.0, "poll_interval_sec": 2, "max_temp_duration_sec": 10, "hard_max_temp_c": 85.0}}
    
    # OK
    dec, sec = thermal_guard.thermal_guard_decision(75.0, {"current_issue": False, "raw": "0x0"}, 0, config)
    assert dec == "ok"
    assert sec == 0
    
    # Hard temp
    dec, sec = thermal_guard.thermal_guard_decision(86.0, {"current_issue": False, "raw": "0x0"}, 0, config)
    assert dec == "abort_hard_temp"
    
    # Soft temp duration
    dec, sec = thermal_guard.thermal_guard_decision(82.0, {"current_issue": False, "raw": "0x0"}, 8, config)
    assert dec == "abort_temp"
    assert sec == 10
    
    # Throttle
    dec, sec = thermal_guard.thermal_guard_decision(75.0, {"current_issue": True, "raw": "0x4"}, 0, config)
    assert dec == "abort_throttled"

def test_parse_llama_bench_output(tmp_path):
    out = [
        '[',
        '{',
        '"n_threads": 4, "n_depth": 512, "n_prompt": 512, "n_gen": 0, "avg_ts": 10.0, "stddev_ts": 0.5',
        '},',
        '{',
        '"n_threads": 4, "n_depth": 512, "n_prompt": 0, "n_gen": 128, "avg_ts": 15.0, "stddev_ts": 1.2',
        '}',
        ']'
    ]
    groups = run.parse_llama_bench_output(out)
    key = (4, 512)
    assert key in groups
    assert groups[key]["pp_tok_s"] == "10.00"
    assert groups[key]["tg_tok_s"] == "15.00"
    assert groups[key]["stddev_ts"] == 1.2

def test_write_markdown_table(tmp_path):
    data = [{
        "model": "M1", "quant": "Q4", "n_threads": 4, "n_depth": 512,
        "pp_tok_s": "10", "tg_tok_s": "15", "ram": "4MB", "temp": "50", "status": "ok",
        "stddev_ts": 1.0
    },
    {
        "model": "M2", "quant": "Q4", "n_threads": 4, "n_depth": 512,
        "pp_tok_s": "10", "tg_tok_s": "99", "ram": "4MB", "temp": "50", "status": "DRY-RUN",
        "stddev_ts": 1.0
    }]
    p = tmp_path / "SUMMARY.md"
    run.write_markdown_table(data, str(p))
    content = p.read_text(encoding="utf-8")
    assert "| M1 | Q4 | 4 | 512 | 10 | 15 | 4MB | 50 | ok |" in content
    assert "| M2 | Q4 | 4 | 512 | 10 | 99 | 4MB | 50 | DRY-RUN |" in content
    assert "Model boyutu (dosya)" in content
    assert "En yüksek tg tok/s değeri: **15**" in content
    assert "**99**" not in content # DRY-RUN should be excluded from best param

def test_dry_run_does_not_overwrite_summary(tmp_path):
    import subprocess
    
    # We will invoke run.py directly with --dry-run
    results_dir = str(tmp_path / "results")
    os.makedirs(results_dir, exist_ok=True)
    summary_path = os.path.join(results_dir, "SUMMARY.md")
    
    # Write a fake summary
    with open(summary_path, "w", encoding="utf-8") as f:
        f.write("OLD SUMMARY")
        
    cmd = [sys.executable, os.path.join(os.path.dirname(__file__), "..", "bench", "run.py"), "--dry-run", "--all"]
    subprocess.run(cmd, check=True, env={**os.environ, "PI5_RESULTS_DIR": results_dir})
    
    # Ensure it hasn't changed
    with open(summary_path, "r", encoding="utf-8") as f:
        assert f.read() == "OLD SUMMARY"

import platform

import pytest


@pytest.mark.skipif(platform.system() == "Windows", reason="os.killpg yok")
def test_process_group_kill():
    """Abort sonrası çocuk sürecin de öldüğünü doğrula."""
    import signal
    import subprocess
    import time

    # Uzun süre uyuyan + çocuk süreç başlatan komut
    script = (
        "import subprocess, time, sys; "
        "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(300)']); "
        "time.sleep(300)"
    )
    process = subprocess.Popen(
        [sys.executable, "-c", script],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, start_new_session=True
    )
    time.sleep(1)  # Çocuk sürecin başlamasını bekle

    pgid = os.getpgid(process.pid)
    assert process.poll() is None  # Hala çalışıyor

    # Tüm grubu SIGKILL ile öldür (SIGTERM sonrası çocuk kapanmayabilir)
    os.killpg(pgid, signal.SIGKILL)
    process.wait(timeout=5)

    assert process.poll() is not None

    # Çekirdek süreçleri temizlemesi için kısa bekle
    time.sleep(0.5)

    # Süreç grubu öldürüldü mü kontrol et
    try:
        os.killpg(pgid, 0)  # Sinyal 0 = varlık testi
        pytest.fail("Süreç grubu hala yaşıyor")
    except (ProcessLookupError, PermissionError, OSError):
        pass  # Beklenen: grup öldü

def test_process_group_timeout(tmp_path):
    import os
    if not hasattr(os, "killpg"):
        pytest.skip("os.killpg yok")
        
    class MockReader:
        def __init__(self, temp, throttled):
            self.temp = temp
            self.throttled = throttled
            self.dry_run = False
        def read_temp(self): return self.temp
        def read_throttled(self): return "0x0" if self.throttled == 0 else "0x4"
        def measure_temp_raw(self): return f"temp={self.temp}'C"
        def get_throttled_raw(self): return "throttled=0x0"
        
    reader = MockReader(temp=45.0, throttled=0)
    config = run.thermal_guard.load_config()
    config["watchdog"]["poll_interval_sec"] = 0.5
    
    script_path = tmp_path / "long_sleep.sh"
    script_path.write_text("#!/bin/bash\nsleep 10\n", encoding="utf-8")
    script_path.chmod(0o755)
    
    status, _out, _err, _mtemp, _past = run.thermal_guard.run_with_watchdog(["bash", str(script_path)], config, reader, merge_stderr=False, timeout_sec=1)
    
    assert status == "aborted_timeout"




def test_parse_real_x86_fixture():
    """Gerçek x86 CI llama-bench çıktısını ayrıştırıcıdan geçir.

    Yalnızca yapıyı doğrula: pp ve tg kaydı bulunuyor ve sayıya çevrilebiliyor.
    Hız değeri assert ETMİYORUZ (x86 CI çıktısı, Pi sonucu değil).
    """
    import json

    fixture_path = os.path.join(os.path.dirname(__file__), "fixtures", "llama_bench_real_x86.json")
    with open(fixture_path, "r", encoding="utf-8") as f:
        raw_data = json.load(f)

    # Fixture bir JSON array; her satırı string'e çevirip ayrıştırıcıya ver
    lines = json.dumps(raw_data, indent=2).splitlines()
    groups = run.parse_llama_bench_output(lines)

    # En az bir thread/depth grubu bulunmalı
    assert len(groups) >= 1, f"Ayrıştırıcı hiçbir grup döndürmedi: {groups}"

    for key, vals in groups.items():
        # key = (n_threads, n_depth) tuple
        assert isinstance(key, tuple) and len(key) == 2, f"Anahtar tuple olmalı: {key}"

        # pp_tok_s ve tg_tok_s alanları var mı
        assert "pp_tok_s" in vals, f"pp_tok_s eksik: {vals}"
        assert "tg_tok_s" in vals, f"tg_tok_s eksik: {vals}"

        # Sayıya çevrilebilir mi (ölçülmedi değilse)
        if vals["pp_tok_s"] != "ölçülmedi":
            float(vals["pp_tok_s"])  # ValueError fırlatırsa test fail eder
        if vals["tg_tok_s"] != "ölçülmedi":
            float(vals["tg_tok_s"])  # ValueError fırlatırsa test fail eder


def test_download_model_default_is_smallest_only():
    import subprocess

    root = os.path.join(os.path.dirname(__file__), "..")
    out = subprocess.run(
        [sys.executable, os.path.join(root, "scripts", "download_model.py"),
         os.path.join(root, "bench", "models.yaml"), "models", "--dry-run"],
        capture_output=True, text=True, check=True, encoding="utf-8",
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    ).stdout
    assert out.count("Model seçildi") == 1
    assert "TinyLlama" in out


def test_build_bench_cmd_default_keeps_warmup():
    cmd = run.build_bench_cmd("/b/llama-bench", "/m/x.gguf", 2, 4096, 5)
    assert cmd[:3] == ["/b/llama-bench", "-m", "/m/x.gguf"]
    assert cmd[cmd.index("-t") + 1] == "2"
    assert cmd[cmd.index("-d") + 1] == "4096"
    assert cmd[cmd.index("-r") + 1] == "5"
    assert "--no-warmup" not in cmd


def test_build_bench_cmd_no_warmup():
    cmd = run.build_bench_cmd("/b/llama-bench", "/m/x.gguf", "2", "512", 3, no_warmup=True)
    assert cmd[-1] == "--no-warmup"
    assert all(isinstance(part, str) for part in cmd)
