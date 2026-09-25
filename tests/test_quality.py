import os
import sys

# Testlerin çalışması için bench klasörünü sys.path'e ekle
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "bench")))

import quality


def test_quality_dry_run(tmp_path):
    res_dir = tmp_path / "results"
    
    sys.argv = ["quality.py", "--dry-run", "--results-dir", str(res_dir)]
    
    try:
        quality.main()
    except SystemExit as e:
        assert e.code == 0, f"quality.py exited with code {e.code}"
        
    # Dosyanin olustugunu dogrula
    raw_dir = res_dir / "raw"
    assert raw_dir.exists()
    json_files = list(raw_dir.glob("quality_*.json"))
    assert len(json_files) > 0


def test_quality_uses_llama_completion_not_cli():
    # Sabit sürümde -no-cnv yalnızca llama-completion'da geçerli (llama-cli'de yok)
    path = os.path.join(os.path.dirname(__file__), "..", "bench", "quality.py")
    with open(path, encoding="utf-8") as f:
        src = f.read()
    assert "llama-completion" in src
    assert '"llama-cli"' not in src
