"""install.sh: dry-run akışı ve --low-power'ın servis kurulumuna geçmesi."""

import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _run(*args):
    if sys.platform == "win32":
        pytest.skip("Bash script cannot be executed directly on Windows")
    return subprocess.run(
        ["bash", os.path.join(ROOT, "install.sh"), *args],
        capture_output=True, text=True, check=False, cwd=ROOT,
    )


def _service_line(out):
    lines = [line for line in out.splitlines() if "setup_service.sh install" in line]
    assert len(lines) == 1, out
    return lines[0]


def test_dry_run_installs_smallest_model_with_default_service():
    result = _run("--dry-run")
    assert result.returncode == 0, result.stdout + result.stderr
    out = result.stdout
    assert "TinyLlama-1.1B" in out
    line = _service_line(out)
    assert line.rstrip().endswith("--dry-run")
    assert "--low-power" not in line
    assert "Kurulum tamamlandı!" in out


def test_low_power_is_passed_to_service_setup():
    result = _run("--dry-run", "--low-power")
    assert result.returncode == 0, result.stdout + result.stderr
    assert _service_line(result.stdout).rstrip().endswith("--dry-run --low-power")


def test_unknown_flag_is_rejected():
    result = _run("--dry-run", "--bogus")
    assert result.returncode != 0
    assert "Kullanım" in result.stdout


def test_service_unit_has_resource_limits():
    with open(os.path.join(ROOT, "serve", "llama-server.service"), encoding="utf-8") as f:
        unit = f.read()
    for line in ("MemoryMax=14G", "TasksMax=128", "LimitNOFILE=4096"):
        assert line in unit
