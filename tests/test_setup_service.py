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
    
    # 1. thermal-watch kopya ve enable var mı?
    assert "sudo cp -a" in out and "pi5-llm-thermal-watch.service" in out
    assert "sudo systemctl enable pi5-llm-thermal-watch.service" in out
    assert "sudo systemctl start pi5-llm-thermal-watch.service" in out
    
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
