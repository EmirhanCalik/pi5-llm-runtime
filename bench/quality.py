#!/usr/bin/env python3
import argparse
import os
import sys

# Import watchdog and cooldown logic from run.py
import run

RESULTS_DIR = os.path.join(os.path.dirname(__file__), "..", "results")

def run_perplexity(model, quant, config, dry_run=False):
    cmd = ["echo", f"perplexity_mock_{model}_{quant}"]
    print(f"\n--- Perplexity Testi: {model} ({quant}) ---")
    status, _pp, _tg, _max_temp = run.run_benchmark(cmd, config, dry_run)
    return status

def run_fixed_tasks(model, quant, config, dry_run=False):
    # Sabit görevler (soru-cevap, özet vb.) için komutlar
    tasks = ["qa_task", "code_task", "summary_task"]
    for task in tasks:
        print(f"\n--- Kalite Görevi: {model} ({quant}) - {task} ---")
        cmd = ["echo", f"task_mock_{task}"]
        status, _pp, _tg, _max_temp = run.run_benchmark(cmd, config, dry_run)
        if status != "ok":
            return status
        run.wait_cooldown(config, dry_run)
    return "ok"

def main():
    parser = argparse.ArgumentParser(description="LLM Quality (Perplexity & Tasks) Script with Watchdog")
    parser.add_argument("--dry-run", action="store_true", help="Print commands without running")
    parser.add_argument("--yes", action="store_true", help="Actually run the benchmarks")
    args = parser.parse_args()

    if not args.yes and not args.dry_run:
        print("Hata: Gerçek çalışma için --yes veya test için --dry-run belirtilmelidir.")
        sys.exit(1)

    config = run.load_config()
    
    models_to_test = [
        {"model": "dummy-1B", "quant": "Q4_0"}
    ]

    for item in models_to_test:
        run.wait_cooldown(config, args.dry_run)
        status = run_perplexity(item['model'], item['quant'], config, args.dry_run)
        if status != "ok":
            print(f"{item['model']} perplexity abort edildi: {status}")
            continue
            
        run.wait_cooldown(config, args.dry_run)
        status = run_fixed_tasks(item['model'], item['quant'], config, args.dry_run)
        if status != "ok":
            print(f"{item['model']} tasks abort edildi: {status}")

if __name__ == "__main__":
    main()
