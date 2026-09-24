#!/usr/bin/env python3
import hashlib
import os
import sys
import urllib.request

import yaml


def main():
    if len(sys.argv) < 2:
        print("Usage: download_model.py <models.yaml_path> <output_dir> [--dry-run]")
        sys.exit(1)
        
    yaml_path = sys.argv[1]
    out_dir = sys.argv[2]
    dry_run = "--dry-run" in sys.argv
    
    with open(yaml_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
        
    # Find first unskipped model
    model = None
    for m in data.get("models", []):
        if not m.get("skip"):
            model = m
            break
            
    if not model:
        print("İndirilecek uygun model bulunamadı.")
        sys.exit(1)
        
    url = model.get("url")
    expected_hash = model.get("sha256")
    filename = f"{model['name']}.gguf"
    out_path = os.path.join(out_dir, filename)
    
    if not expected_hash:
        print(f"Hata: {model['name']} için SHA256 doğrulaması eksik. Kurulum durduruldu.")
        sys.exit(1)
        
    print(f"Model seçildi: {model['name']} (URL: {url})")
    
    if dry_run:
        print(f"[DRY-RUN] İndiriliyor: {url} -> {out_path}")
        print(f"[DRY-RUN] Hash doğrulaması: {expected_hash}")
        # Print path for service setup
        print(f"MODEL_PATH={out_path}")
        sys.exit(0)
        
    os.makedirs(out_dir, exist_ok=True)
    
    print(f"İndiriliyor: {url}...")
    try:
        urllib.request.urlretrieve(url, out_path)
    except Exception as e:  # noqa: BLE001
        print(f"İndirme hatası: {e}")
        sys.exit(1)
        
    print("İndirme tamamlandı. Doğrulanıyor...")
    hasher = hashlib.sha256()
    with open(out_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hasher.update(chunk)
            
    actual_hash = hasher.hexdigest()
    if actual_hash != expected_hash:
        print(f"Hata: Hash uyuşmazlığı!\nBeklenen: {expected_hash}\nAlınan: {actual_hash}")
        os.remove(out_path)
        sys.exit(1)
        
    print("Model doğrulandı.")
    print(f"MODEL_PATH={os.path.abspath(out_path)}")

if __name__ == "__main__":
    main()
