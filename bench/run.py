#!/usr/bin/env python3
import argparse
import json
import os
import sys
from datetime import datetime

import watchdog
import yaml

RESULTS_DIR = os.path.join(os.path.dirname(__file__), "..", "results")
MODELS_YAML = os.path.join(os.path.dirname(__file__), "models.yaml")

def parse_llama_bench_output(stdout_lines):
    pp_tok = "ölçülmedi"
    tg_tok = "ölçülmedi"
    for line in stdout_lines:
        if "|" in line and "build" not in line and "---" not in line:
            parts = [p.strip() for p in line.split("|") if p.strip()]
            if len(parts) >= 6:
                test_type = parts[4]
                ts = parts[5].split("±")[0].strip()
                if "pp" in test_type:
                    pp_tok = ts
                elif "tg" in test_type:
                    tg_tok = ts
    return pp_tok, tg_tok

def write_markdown_table(data, filepath):
    with open(filepath, "w", encoding="utf-8") as f:
        f.write("| Model | Quant | Thread | Context | pp tok/s | tg tok/s | RAM | Sıcaklık | Durum |\n")
        f.write("|-------|-------|--------|---------|----------|----------|-----|----------|-------|\n")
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
    args = parser.parse_args()

    if not args.yes and not args.dry_run:
        print("Hata: Gerçek çalışma için --yes veya test için --dry-run belirtilmelidir.")
        sys.exit(1)

    config = watchdog.load_config()
    reader = watchdog.VcgencmdReader(args.dry_run)
    
    if not os.path.exists(MODELS_YAML):
        print(f"Hata: {MODELS_YAML} bulunamadı.")
        sys.exit(1)
        
    with open(MODELS_YAML, "r", encoding="utf-8") as f:
        models_data = yaml.safe_load(f)
        
    matrix = []
    for m in models_data.get("models", []):
        if m.get("skip"):
            print(f"Atlanıyor: {m['name']} ({m.get('skip')})")
            continue
        matrix.append({
            "model": m["name"],
            "quant": m["quant"],
            "thread": 4,
            "context": 512,
            "size_mb": m.get("size_mb", 0)
        })

    results = []
    raw_results = []
    sysinfo = get_sysinfo(args.dry_run)
    
    os.makedirs(RESULTS_DIR, exist_ok=True)
    raw_dir = os.path.join(RESULTS_DIR, "raw")
    os.makedirs(raw_dir, exist_ok=True)
    
    from datetime import timezone
    timestamp = datetime.now(tz=timezone.utc).strftime("%Y%m%d_%H%M%S")
    
    for item in matrix:
        watchdog.wait_cooldown(config, reader)
        
        for i in range(5):
            print(f"\n--- {item['model']} ({item['quant']}, th:{item['thread']}, ctx:{item['context']}) - Tekrar {i} ---")
            
            model_path = os.path.join(os.path.dirname(__file__), "..", "models", f"{item['model']}.gguf")
            if args.dry_run:
                # Mock llama-bench output directly from shell
                cmd = ["echo", f"| HEAD | b3561 | {item['model']} | 1.10 GiB | pp512 | 10.{i} ± 0.00 |\n| HEAD | b3561 | {item['model']} | 1.10 GiB | tg128 | 15.{i} ± 0.00 |"]
            else:
                llama_bench = os.path.join(os.path.dirname(__file__), "..", "runtime", "build-native", "bin", "llama-bench")
                cmd = [llama_bench, "-m", model_path, "-t", str(item['thread']), "-c", str(item['context']), "-p", "512", "-n", "128"]
            
            status, out_lines, max_temp, past_issue = watchdog.run_with_watchdog(cmd, config, reader)
            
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
                print("Test abort edildi, diğer tekrarlar atlanıyor.")
                results.append(run_data)
                raw_results.append({"iteration": i, "data": run_data, "raw_out": out_lines})
                watchdog.wait_cooldown(config, reader)
                break
            
            if i > 0: # İlk koşu ısınma, atla
                results.append(run_data)
                raw_results.append({"iteration": i, "data": run_data, "raw_out": out_lines})
            
            watchdog.wait_cooldown(config, reader)

    summary_path = os.path.join(RESULTS_DIR, "SUMMARY.md")
    write_markdown_table(results, summary_path)
    
    raw_path = os.path.join(raw_dir, f"run_{timestamp}.json")
    with open(raw_path, "w", encoding="utf-8") as f:
        json.dump({"sysinfo": sysinfo, "results": raw_results}, f, indent=2, ensure_ascii=False)
        
    print(f"\nSonuçlar {summary_path} dosyasına yazıldı.")
    print(f"Ham veriler {raw_path} dosyasına kaydedildi.")

if __name__ == "__main__":
    main()
