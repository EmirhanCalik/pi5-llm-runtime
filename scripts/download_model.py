#!/usr/bin/env python3
import hashlib
import os
import sys
import urllib.request

import yaml


import argparse
import hashlib
import os
import sys
import urllib.request

import yaml


def main():
    parser = argparse.ArgumentParser(description="Download and verify models")
    parser.add_argument("yaml_path", type=str, help="Path to models.yaml")
    parser.add_argument("out_dir", type=str, help="Output directory")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--name", type=str, help="Download specific model by name")
    parser.add_argument("--all", action="store_true", help="Download all non-skipped models")
    args = parser.parse_args()
    
    with open(args.yaml_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
        
    models_to_download = []
    for m in data.get("models", []):
        if m.get("skip"):
            continue
        if args.name and m["name"] != args.name:
            continue
        models_to_download.append(m)
            
    if not models_to_download:
        if not args.all and not args.name:
            # Default behavior if neither --name nor --all is specified: download smallest
            valid = [m for m in data.get("models", []) if not m.get("skip")]
            valid.sort(key=lambda x: x.get("size_mb", 0))
            if valid:
                models_to_download = [valid[0]]
            
    if not models_to_download:
        print("İndirilecek uygun model bulunamadı.")
        sys.exit(1)
        
    last_model_path = ""
    
    for model in models_to_download:
        url = model.get("url")
        expected_hash = model.get("sha256")
        filename = f"{model['name']}.gguf"
        out_path = os.path.join(args.out_dir, filename)
        
        if not expected_hash:
            print(f"Hata: {model['name']} için SHA256 doğrulaması eksik. Kurulum durduruldu.")
            sys.exit(1)
            
        print(f"Model seçildi: {model['name']} (URL: {url})")
        
        if args.dry_run:
            print(f"[DRY-RUN] İndiriliyor: {url} -> {out_path}")
            print(f"[DRY-RUN] Hash doğrulaması: {expected_hash}")
            last_model_path = out_path
            continue
            
        os.makedirs(args.out_dir, exist_ok=True)
        
        print(f"İndiriliyor: {url}...")
        try:
            urllib.request.urlretrieve(url, out_path)
        except Exception as e:  # noqa: BLE001
            print(f"İndirme hatası: {e}")
            sys.exit(1)
            
        print(f"İndirme tamamlandı. Doğrulanıyor ({model['name']})...")
        hasher = hashlib.sha256()
        with open(out_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hasher.update(chunk)
                
        actual_hash = hasher.hexdigest()
        if actual_hash != expected_hash:
            print(f"Hata: Hash uyuşmazlığı!\nBeklenen: {expected_hash}\nAlınan: {actual_hash}")
            os.remove(out_path)
            sys.exit(1)
            
        print(f"{model['name']} doğrulandı.")
        last_model_path = os.path.abspath(out_path)
        
    print(f"MODEL_PATH={last_model_path}")

if __name__ == "__main__":
    main()
