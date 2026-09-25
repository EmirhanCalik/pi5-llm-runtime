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
        '{',
        '"test": {"type": "prompt"},',
        '"results": [{"tokens_per_second": 10.0}]',
        '},',
        '{',
        '"test": {"type": "gen"},',
        '"results": [{"tokens_per_second": 15.0}]',
        '}'
    ]
    # Make it a valid JSON array
    out.insert(0, "[")
    out.append("]")
    pp, tg = run.parse_llama_bench_output(out)
    assert pp == "10.00"
    assert tg == "15.00"

def test_write_markdown_table(tmp_path):
    data = [{
        "model": "M1", "quant": "Q4", "thread": 4, "context": 512,
        "pp_tok_s": "10", "tg_tok_s": "15", "ram": "4MB", "temp": "50", "status": "ok"
    }]
    p = tmp_path / "SUMMARY.md"
    run.write_markdown_table(data, str(p))
    content = p.read_text(encoding="utf-8")
    assert "| M1 | Q4 | 4 | 512 | 10 | 15 | 4MB | 50 | ok |" in content
    assert "Model boyutu (dosya)" in content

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


