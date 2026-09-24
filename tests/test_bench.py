import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'bench')))
import run
import watchdog


def test_parse_throttled():
    # 0x0
    info = watchdog.parse_throttled("0x0")
    assert not info["current_issue"]
    assert not info["past_issue"]

    # 0x50000 -> 0x10000 | 0x40000 (past issues)
    info = watchdog.parse_throttled("0x50000")
    assert not info["current_issue"]
    assert info["past_issue"]

    # 0x50004 -> past + current throttle (0x4)
    info = watchdog.parse_throttled("0x50004")
    assert info["current_issue"]
    assert info["past_issue"]
    
    info = watchdog.parse_throttled(None)
    assert info["current_issue"] # abort if unreadable

def test_watchdog_decision():
    config = {"watchdog": {"max_temp_c": 80.0, "poll_interval_sec": 2, "max_temp_duration_sec": 10, "hard_max_temp_c": 85.0}}
    
    # OK
    dec, sec = watchdog.watchdog_decision(75.0, {"current_issue": False, "raw": "0x0"}, 0, config)
    assert dec == "ok"
    assert sec == 0
    
    # Hard temp
    dec, sec = watchdog.watchdog_decision(86.0, {"current_issue": False, "raw": "0x0"}, 0, config)
    assert dec == "abort_hard_temp"
    
    # Soft temp duration
    dec, sec = watchdog.watchdog_decision(82.0, {"current_issue": False, "raw": "0x0"}, 8, config)
    assert dec == "abort_temp"
    assert sec == 10
    
    # Throttle
    dec, sec = watchdog.watchdog_decision(75.0, {"current_issue": True, "raw": "0x4"}, 0, config)
    assert dec == "abort_throttled"

def test_parse_llama_bench_output():
    out = ["test_pp=15.5", "test_tg=8.2"]
    pp, tg = run.parse_llama_bench_output(out)
    assert pp == "15.5"
    assert tg == "8.2"

def test_write_markdown_table(tmp_path):
    data = [{
        "model": "M1", "quant": "Q4", "thread": 4, "context": 512,
        "pp_tok_s": "10", "tg_tok_s": "15", "ram": "4GB", "temp": "50", "status": "ok"
    }]
    p = tmp_path / "SUMMARY.md"
    run.write_markdown_table(data, str(p))
    content = p.read_text()
    assert "| M1 | Q4 | 4 | 512 | 10 | 15 | 4GB | 50 | ok |" in content
