import os
import subprocess
import sys

import pytest


def test_setup_service_lan_dry_run():
    if sys.platform == "win32":
        pytest.skip("Bash script cannot be executed directly on Windows")
        
    script_path = os.path.join("serve", "setup_service.sh")
    model_path = "/tmp/dummy_model.gguf"
    
    # a) LAN mode on
    result = subprocess.run(
        ["bash", script_path, "install", model_path, "--lan", "--start", "--dry-run"],
        capture_output=True, text=True, check=False
    )
    
    assert result.returncode == 0, f"Script failed with output: {result.stderr}"
    
    out = result.stdout
    
    # 1. thermal-watch kopyalanıyor ve başlatılıyor; --start açılışta otomatik başlatmayı açmaz
    assert "sudo cp -a" in out and "pi5-llm-thermal-watch.service" in out
    assert "sudo systemctl start pi5-llm-thermal-watch.service" in out
    assert "sudo systemctl enable" not in out
    
    # 2. API anahtarı ekranda düz metin olarak komutta var mı?
    # Dry-run'da LLAMA_API_KEY=*** yazması gerekiyor (gerçek şifre değil)
    assert "echo 'LLAMA_API_KEY=***'" in out
    # Komut çıktısında rasgele hex üretilse de, LAN MODU AKTIF mesajı dry run'da ekrana basılmaz.
    assert "LAN MODU AKTIF! API ANAHTARINIZ:" not in out

def test_setup_service_local_dry_run():
    if sys.platform == "win32":
        pytest.skip("Bash script cannot be executed directly on Windows")
        
    script_path = os.path.join("serve", "setup_service.sh")
    model_path = "/tmp/dummy_model.gguf"
    
    # b) LAN mode OFF (yerel mod)
    result = subprocess.run(
        ["bash", script_path, "install", model_path, "--dry-run"],
        capture_output=True, text=True, check=False
    )
    
    assert result.returncode == 0
    out = result.stdout
    
    # 1. 127.0.0.1 geçmeli
    assert "--host 127.0.0.1" in out
    # 2. server.env silinmeli
    assert "sudo rm -f /etc/pi5-llm/server.env" in out

def test_setup_service_missing_llama_server():
    if sys.platform == "win32":
        pytest.skip("Bash script cannot be executed directly on Windows")
        
    script_path = os.path.join("serve", "setup_service.sh")
    model_path = "/tmp/dummy_model.gguf"
    
    # runtime/build-native/bin/llama-server var ise test için gecici sakla
    bin_path = os.path.join("runtime", "build-native", "bin", "llama-server")
    temp_path = os.path.join("runtime", "build-native", "bin", "llama-server.bak")
    
    has_bin = False
    if os.path.exists(bin_path):
        # Klasörü oluştur testten önce, eğer yoksa. Test fail vermesin
        os.makedirs(os.path.dirname(temp_path), exist_ok=True)
        os.rename(bin_path, temp_path)
        has_bin = True
        
    try:
        result = subprocess.run(
            ["bash", script_path, "install", model_path, "--dry-run"],
            capture_output=True, text=True, check=False
        )
        
        assert result.returncode == 0
        assert "Uyari: runtime/build-native/bin/llama-server bulunamadi." in result.stdout
    finally:
        if has_bin:
            os.rename(temp_path, bin_path)


def _run_install(*extra):
    if sys.platform == "win32":
        pytest.skip("Bash script cannot be executed directly on Windows")
    script_path = os.path.join("serve", "setup_service.sh")
    return subprocess.run(
        ["bash", script_path, "install", "/tmp/My-Model-1B.gguf", "--dry-run", *extra],
        capture_output=True, text=True, check=False,
    )


def test_enable_flag_enables_both_units():
    result = _run_install("--enable")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "sudo systemctl enable pi5-llm-thermal-watch.service" in result.stdout
    assert "sudo systemctl enable llama-server.service" in result.stdout
    assert "sudo systemctl start" not in result.stdout


def test_default_server_args():
    result = _run_install()
    assert result.returncode == 0, result.stdout + result.stderr
    out = result.stdout
    assert "-c 4096 -t 4 -tb 4 --alias My-Model-1B --reasoning-budget 512" in out
    assert "--no-warmup" not in out
    assert "s|SED_SERVER_ARGS|" in out


def test_low_power_uses_two_threads_and_no_warmup():
    result = _run_install("--low-power")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "-t 2 -tb 2" in result.stdout
    assert "--no-warmup" in result.stdout


def test_explicit_threads_and_ctx_win_over_low_power():
    result = _run_install("--low-power", "--threads=3", "--ctx=8192")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "-c 8192 -t 3 -tb 3" in result.stdout


@pytest.mark.parametrize("bad", ["--ctx=0", "--ctx=abc", "--threads=-1", "--threads="])
def test_invalid_numbers_are_rejected(bad):
    result = _run_install(bad)
    assert result.returncode != 0
    assert "pozitif tam sayı" in result.stdout


def test_dry_run_ldd_check_uses_opt_library_path():
    result = _run_install()
    assert "LD_LIBRARY_PATH=/opt/pi5-llm-runtime/runtime/build-native/bin ldd" in result.stdout


def test_unit_file_sets_library_path_and_has_no_fixed_context():
    with open(os.path.join("serve", "llama-server.service"), encoding="utf-8") as f:
        unit = f.read()
    assert "Environment=LD_LIBRARY_PATH=/opt/pi5-llm-runtime/runtime/build-native/bin" in unit
    assert "SED_SERVER_ARGS" in unit
    assert "-c 512" not in unit
    assert "ProtectHome=true" in unit
