#!/usr/bin/env python3
import argparse
import glob
import json
import os
import sys
from datetime import datetime, timezone

import thermal_guard
import yaml


def run_perplexity(model, quant, config, reader):
    print(f"\n--- Perplexity Testi: {model} ({quant}) ---")
    model_path = os.path.join(os.path.dirname(__file__), "..", "models", f"{model}.gguf")
    data_path = os.path.join(os.path.dirname(__file__), "data", "ppl_text.txt")
    
    if reader.dry_run:
        cmd = ["echo", f"llama-perplexity mock {model} {data_path}"]
    else:
        llama_ppl = os.path.join(os.path.dirname(__file__), "..", "runtime", "build-native", "bin", "llama-perplexity")
        cmd = [llama_ppl, "-m", model_path, "-f", data_path]
        
    status, out_lines, _err_lines, max_temp, past_issue = thermal_guard.run_with_watchdog(cmd, config, reader, timeout_sec=600)
    if past_issue:
        status += " (past_throttle)"
        
    return status, out_lines, max_temp

def run_fixed_tasks(model, quant, config, reader):
    tasks_dir = os.path.join(os.path.dirname(__file__), "tasks")
    task_files = sorted(glob.glob(os.path.join(tasks_dir, "*.txt")))
    if not task_files:
        print(f"Hata: {tasks_dir} altında hiç .txt görev dosyası bulunamadı.")
        sys.exit(1)

    results = []
    
    for task_file in task_files:
        task_name = os.path.basename(task_file)
        print(f"\n--- Kalite Görevi: {model} ({quant}) - {task_name} ---")
        
        model_path = os.path.join(os.path.dirname(__file__), "..", "models", f"{model}.gguf")
        
        if reader.dry_run:
            cmd = ["echo", f"llama-completion mock {model} {task_name}"]
        else:
            llama_completion = os.path.join(os.path.dirname(__file__), "..", "runtime", "build-native", "bin", "llama-completion")
            cmd = [llama_completion, "-m", model_path, "-f", task_file, "-n", "128", "-no-cnv"]
            
        status, out_lines, _err_lines, max_temp, past_issue = thermal_guard.run_with_watchdog(cmd, config, reader, timeout_sec=120)
        if past_issue:
            status += " (past_throttle)"
            
        results.append({
            "task": task_name,
            "status": status,
            "out_lines": out_lines,
            "max_temp": max_temp
        })
            
        if "aborted" in status:
            break
            
        thermal_guard.wait_cooldown(config, reader)
        
    return results

def main():
    parser = argparse.ArgumentParser(description="LLM Quality Script with Watchdog")
    parser.add_argument("--dry-run", action="store_true", help="Print commands without running")
    parser.add_argument("--yes", action="store_true", help="Actually run the benchmarks")
    parser.add_argument("--results-dir", type=str, default=os.path.join(os.path.dirname(__file__), "..", "results"), help="Sonuç dizini")
    args = parser.parse_args()

    if not args.yes and not args.dry_run:
        print("Hata: Gerçek çalışma için --yes veya test için --dry-run belirtilmelidir.")
        sys.exit(1)

    config = thermal_guard.load_config()
    reader = thermal_guard.VcgencmdReader(args.dry_run)
    
    models_yaml = os.path.join(os.path.dirname(__file__), "models.yaml")
    if not os.path.exists(models_yaml):
        print(f"Hata: {models_yaml} bulunamadı.")
        sys.exit(1)
        
    with open(models_yaml, "r", encoding="utf-8") as f:
        models_data = yaml.safe_load(f)
        
    models_to_test = []
    for m in models_data.get("models", []):
        if not m.get("skip"):
            models_to_test.append({"model": m["name"], "quant": m["quant"]})

    results_dir = args.results_dir
    raw_dir = os.path.join(results_dir, "raw")
    os.makedirs(raw_dir, exist_ok=True)
    
    timestamp = datetime.now(tz=timezone.utc).strftime("%Y%m%d_%H%M%S")
    raw_data = []

    for item in models_to_test:
        thermal_guard.wait_cooldown(config, reader)
        
        # Perplexity
        ppl_status, ppl_out, ppl_temp = run_perplexity(item['model'], item['quant'], config, reader)
        raw_data.append({
            "model": item['model'],
            "type": "perplexity",
            "status": ppl_status,
            "max_temp": ppl_temp,
            "raw_out": ppl_out
        })
        
        if "aborted" in ppl_status:
            print(f"{item['model']} perplexity abort edildi: {ppl_status}")
            continue
            
        thermal_guard.wait_cooldown(config, reader)
        
        # Tasks
        task_results = run_fixed_tasks(item['model'], item['quant'], config, reader)
        for tr in task_results:
            raw_data.append({
                "model": item['model'],
                "type": "task",
                "task": tr["task"],
                "status": tr["status"],
                "max_temp": tr["max_temp"],
                "raw_out": tr["out_lines"]
            })
            if "aborted" in tr["status"]:
                print(f"{item['model']} tasks abort edildi: {tr['status']}")
                break # diğer tasklar atlandı (run_fixed_tasks içinde yapıldı ama dışa da dönüyoruz)
                
    raw_path = os.path.join(raw_dir, f"quality_{timestamp}.json")
    with open(raw_path, "w", encoding="utf-8") as f:
        json.dump({"quality_results": raw_data}, f, indent=2, ensure_ascii=False)
        
    print(f"\nKalite ölçüm komutları (varsa) tamamlandı. Ham veriler kaydedildi: {raw_path}")
    print("Ayrıştırma (parsing) Pi'den gerçek çıktı gelince eklenecektir.")

if __name__ == "__main__":
    main()
