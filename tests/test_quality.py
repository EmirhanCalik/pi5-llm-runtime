import os
import sys

# Testlerin çalışması için bench klasörünü sys.path'e ekle
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "bench")))

import quality


def test_quality_dry_run(tmp_path):
    # Dummy argumanlar
    sys.argv = ["quality.py", "--dry-run"]
    
    # Mevcut cwd'yi koru, gercek data yollarini degistirmiyoruz cunku
    # sadece calisip kirilmadigini kontrol edecegiz.
    
    # Exception vermeden main'in bitmesini bekliyoruz
    # dry-run oldugu icin mock cikti kullanacak
    try:
        quality.main()
    except SystemExit as e:
        assert e.code == 0, f"quality.py exited with code {e.code}"
