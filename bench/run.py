#!/usr/bin/env python3
import argparse
import json
import os
import sys
from datetime import datetime

import thermal_guard
import yaml

RESULTS_DIR = os.path.join(os.path.dirname(__file__), "..", "results")
MODELS_YAML = os.path.join(os.path.dirname(__file__), "models.yaml")

def parse_llama_bench_output(stdout_lines):
    # JSON stdout may have other logs before the array. Try to find the '[' or '{'
    out_str = "\n".join(stdout_lines)
    try:
        # Find first '[' or '{'
        start = out_str.find("[")
        if start == -1:
            start = out_str.find("{")
        if start != -1:
            data = json.loads(out_str[start:])
            if not isinstance(data, list):
                data = [data]
                
            pp_tok = "ölçülmedi"
            tg_tok = "ölçülmedi"
            
            for item in data:
                n_prompt = item.get("n_prompt", 0)
                n_gen = item.get("n_gen", 0)
                avg_ts = float(item.get("avg_ts", 0.0))
                
                tps = f"{avg_ts:.2f}"
                
                if n_prompt > 0 and n_gen == 0:
                    pp_tok = tps
                elif n_gen > 0 and n_prompt == 0:
                    tg_tok = tps
                    
            return pp_tok, tg_tok
    except json.JSONDecodeError as e:
        print(f"JSON Parse Error: {e}")
    return "parse_error", "parse_error"

def write_markdown_table(data, filepath):
    with open(filepath, "w", encoding="utf-8") as f:
        f.write("| Model | Quant | Thread | Context | pp tok/s | tg tok/s | Model boyutu (dosya) | Sıcaklık | Durum |\n")
        f.write("|-------|-------|--------|---------|----------|----------|----------------------|----------|-------|\n")
        for row in data:
            ram = row.get("ram", "ölçülmedi")
            f.write(f"| {row['model']} | {row['quant']} | {row['thread']} | {row['context']} | {row['pp_tok_s']} | {row['tg_tok_s']} | {ram} | {row['temp']} | {row['status']} |\n")

def get_sysinfo(dry_run):
    import subprocess
    cmd = ["bash", os.path.join(os.path.dirname(__file__), "..", "scripts", "sysinfo.sh")]
    if dry_run:
        cmd.append("--dry-run")
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return json.loads(res.stdout)
    except Exception:  # noqa: BLE001
        return {}

def main():
    parser = argparse.ArgumentParser(description="LLM Benchmark Run Script with Watchdog")
    parser.add_argument("--dry-run", action="store_true", help="Print commands without running")
    parser.add_argument("--yes", action="store_true", help="Actually run the benchmarks")
    parser.add_argument("--only", type=str, help="Only run a specific model")
    parser.add_argument("--max-size-mb", type=int, help="Skip models larger than this size")
    parser.add_argument("--all", action="store_true", help="Run all models in the matrix (default is only the smallest)")
    args = parser.parse_args()

    if not args.yes and not args.dry_run:
        print("Hata: Gerçek çalışma için --yes veya test için --dry-run belirtilmelidir.")
        sys.exit(1)

    config = thermal_guard.load_config()
    reader = thermal_guard.VcgencmdReader(args.dry_run)
    
    if not os.path.exists(MODELS_YAML):
        print(f"Hata: {MODELS_YAML} bulunamadı.")
        sys.exit(1)
        
    with open(MODELS_YAML, "r", encoding="utf-8") as f:
        models_data = yaml.safe_load(f)
        
    matrix = []
    for m in models_data.get("models", []):
        if m.get("skip"):
            continue
        if args.only and m["name"] != args.only:
            continue
        if args.max_size_mb and m.get("size_mb", 0) > args.max_size_mb:
            continue
            
        matrix.append({
            "model": m["name"],
            "quant": m["quant"],
            "thread": 4,
            "context": 512,
            "size_mb": m.get("size_mb", 0)
        })

    # Boyuta göre artan sırala
    matrix.sort(key=lambda x: x["size_mb"])
    
    if not matrix:
        print("Çalıştırılacak model bulunamadı.")
        sys.exit(1)
        
    if not args.all and not args.only:
        print("Sadece en küçük model seçildi (Tümünü çalıştırmak için --all kullanın).")
        matrix = [matrix[0]]

    results = []
    raw_results = []
    sysinfo = get_sysinfo(args.dry_run)
    
    os.makedirs(RESULTS_DIR, exist_ok=True)
    raw_dir = os.path.join(RESULTS_DIR, "raw")
    os.makedirs(raw_dir, exist_ok=True)
    
    from datetime import timezone
    timestamp = datetime.now(tz=timezone.utc).strftime("%Y%m%d_%H%M%S")
    
    for item in matrix:
        thermal_guard.wait_cooldown(config, reader)
        
        aborted = False
        for i in range(5):
            print(f"\n--- {item['model']} ({item['quant']}, th:{item['thread']}, ctx:{item['context']}) - Tekrar {i} ---")
            
            model_path = os.path.join(os.path.dirname(__file__), "..", "models", f"{item['model']}.gguf")
            if args.dry_run:
                # Mock llama-bench JSON output directly from shell
                mock_json = '[{"n_prompt": 512, "n_gen": 0, "avg_ts": 10.0, "stddev_ts": 0.5}, {"n_prompt": 0, "n_gen": 128, "avg_ts": 15.0, "stddev_ts": 0.5}]'
                cmd = ["echo", mock_json]
            else:
                llama_bench = os.path.join(os.path.dirname(__file__), "..", "runtime", "build-native", "bin", "llama-bench")
                cmd = [llama_bench, "-m", model_path, "-t", str(item['thread']), "-d", str(item['context']), "-p", "512", "-n", "128", "-o", "json"]
            
            status, out_lines, err_lines, max_temp, past_issue = thermal_guard.run_with_watchdog(cmd, config, reader, merge_stderr=False)
            
            if past_issue:
                status += " (past_throttle)"
                
            pp, tg = parse_llama_bench_output(out_lines)
            
            run_data = {
                "model": item['model'],
                "quant": item['quant'],
                "thread": item['thread'],
                "context": item['context'],
                "pp_tok_s": pp,
                "tg_tok_s": tg,
                "temp": str(max_temp),
                "status": status,
                "ram": f"{item['size_mb']}MB"
            }
            
            if "aborted" in status:
                print("Test abort edildi, bu modelin diğer tekrarları atlanıyor.")
                results.append(run_data)
                raw_results.append({"iteration": i, "data": run_data, "raw_out": out_lines, "raw_err": err_lines})
                thermal_guard.wait_cooldown(config, reader)
                aborted = True
                break
            
            if i > 0: # İlk koşu ısınma, atla
                results.append(run_data)
                raw_results.append({"iteration": i, "data": run_data, "raw_out": out_lines, "raw_err": err_lines})
            
            thermal_guard.wait_cooldown(config, reader)
            
        if aborted:
            print(f"Uyarı: {item['model']} abort edildiği için sonraki daha büyük modellere geçilmeyecek.")
            break

    summary_path = os.path.join(RESULTS_DIR, "SUMMARY.md")
    write_markdown_table(results, summary_path)
    
    raw_path = os.path.join(raw_dir, f"run_{timestamp}.json")
    with open(raw_path, "w", encoding="utf-8") as f:
        json.dump({"sysinfo": sysinfo, "results": raw_results}, f, indent=2, ensure_ascii=False)
        
    print(f"\nSonuçlar {summary_path} dosyasına yazıldı.")
    print(f"Ham veriler {raw_path} dosyasına kaydedildi.")

if __name__ == "__main__":
    main()
