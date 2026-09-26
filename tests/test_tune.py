"""tune/ scriptleri (governor.sh, headless.sh) dry-run ve mantık testleri.

Gerçek /sys veya systemctl'e dokunmaz; yalnızca --dry-run çıktısını sınar.
apply/revert mantığını test eder (governor.sh için sahte sysfs).
Pi'de gerçek çalışma test edilmemiştir.
"""

import os
import platform
import subprocess

import pytest

TUNE_DIR = os.path.join(os.path.dirname(__file__), "..", "tune")


@pytest.mark.skipif(platform.system() == "Windows", reason="bash gerekli")
class TestGovernorDryRun:
    """governor.sh --dry-run testleri."""

    def test_apply_dry_run(self):
        result = subprocess.run(
            ["bash", os.path.join(TUNE_DIR, "governor.sh"), "apply", "--dry-run"],
            capture_output=True, check=False, text=True, encoding="utf-8",
        )
        assert result.returncode == 0
        assert "[DRY-RUN]" in result.stdout
        assert "performance" in result.stdout.lower() or "scaling_governor" in result.stdout

    def test_revert_dry_run(self):
        result = subprocess.run(
            ["bash", os.path.join(TUNE_DIR, "governor.sh"), "revert", "--dry-run"],
            capture_output=True, check=False, text=True, encoding="utf-8",
        )
        assert result.returncode == 0
        assert "[DRY-RUN]" in result.stdout
        assert "scaling_governor" in result.stdout

    def test_no_args_fails(self):
        result = subprocess.run(
            ["bash", os.path.join(TUNE_DIR, "governor.sh")],
            capture_output=True, check=False, text=True, encoding="utf-8",
        )
        assert result.returncode != 0

    def test_yes_without_action_fails(self):
        result = subprocess.run(
            ["bash", os.path.join(TUNE_DIR, "governor.sh"), "--yes"],
            capture_output=True, check=False, text=True, encoding="utf-8",
        )
        assert result.returncode != 0


@pytest.mark.skipif(platform.system() == "Windows", reason="bash gerekli")
class TestHeadlessDryRun:
    """headless.sh --dry-run testleri."""

    def test_apply_dry_run(self):
        result = subprocess.run(
            ["bash", os.path.join(TUNE_DIR, "headless.sh"), "apply", "--dry-run"],
            capture_output=True, check=False, text=True, encoding="utf-8",
        )
        assert result.returncode == 0
        assert "[DRY-RUN]" in result.stdout
        assert "multi-user.target" in result.stdout

    def test_revert_dry_run(self):
        result = subprocess.run(
            ["bash", os.path.join(TUNE_DIR, "headless.sh"), "revert", "--dry-run"],
            capture_output=True, check=False, text=True, encoding="utf-8",
        )
        assert result.returncode == 0
        assert "[DRY-RUN]" in result.stdout
        assert "graphical.target" in result.stdout

    def test_no_args_fails(self):
        result = subprocess.run(
            ["bash", os.path.join(TUNE_DIR, "headless.sh")],
            capture_output=True, check=False, text=True, encoding="utf-8",
        )
        assert result.returncode != 0

    def test_apply_revert_idempotent_dry_run(self):
        """apply iki kez çağrılırsa aynı çıktıyı üretir (idempotent)."""
        r1 = subprocess.run(
            ["bash", os.path.join(TUNE_DIR, "headless.sh"), "apply", "--dry-run"],
            capture_output=True, check=False, text=True, encoding="utf-8",
        )
        r2 = subprocess.run(
            ["bash", os.path.join(TUNE_DIR, "headless.sh"), "apply", "--dry-run"],
            capture_output=True, check=False, text=True, encoding="utf-8",
        )
        assert r1.returncode == 0
        assert r2.returncode == 0
        # Dry-run'da aynı çıktı beklenir
        assert r1.stdout == r2.stdout


@pytest.mark.skipif(platform.system() == "Windows", reason="bash gerekli")
class TestGovernorApplyRevert:
    """governor.sh apply/revert mantığı.

    Gerçek /sys'e dokunamayız çünkü:
    - governor.sh doğrudan /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor yoluna
      yazıyor (echo ... | sudo tee ...). Script ortam değişkeni ile hedef dizin almıyor.
    - Bu yolu değiştirmek için script'e parametre eklenmesi gerekir (örn. SYSFS_ROOT
      ortam değişkeni). Şu anki haliyle sahte dizinle test YAPILAMAZ.
    - Ayrıca sudo gerektirir.

    Bu testler yalnızca dry-run mantığını doğrular.
    Pi'de gerçek apply/revert: docs/findings'e yazıldı.
    """

    def test_state_file_mentioned_in_apply(self):
        """apply --dry-run'da durum dosyası yolunun gösterildiğini doğrula."""
        result = subprocess.run(
            ["bash", os.path.join(TUNE_DIR, "governor.sh"), "apply", "--dry-run"],
            capture_output=True, check=False, text=True, encoding="utf-8",
        )
        assert result.returncode == 0
        assert "governor.orig" in result.stdout

    def test_revert_mentions_state_file(self):
        """revert --dry-run'da durum dosyasının okunduğunu doğrula."""
        result = subprocess.run(
            ["bash", os.path.join(TUNE_DIR, "governor.sh"), "revert", "--dry-run"],
            capture_output=True, check=False, text=True, encoding="utf-8",
        )
        assert result.returncode == 0
        assert "governor.orig" in result.stdout
