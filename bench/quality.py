#!/usr/bin/env python3
import argparse
import sys

import watchdog


def run_perplexity(model, quant, config, reader):
    cmd = ["echo", f"perplexity_mock_{model}_{quant}"]
    print(f"\n--- Perplexity Testi: {model} ({quant}) ---")
    status, _out, _max_temp, past_issue = watchdog.run_with_watchdog(cmd, config, reader)
    if past_issue:
        status += " (past_throttle)"
    return status

def run_fixed_tasks(model, quant, config, reader):
    tasks = ["qa_task", "code_task", "summary_task"]
    for task in tasks:
        print(f"\n--- Kalite Görevi: {model} ({quant}) - {task} ---")
        cmd = ["echo", f"task_mock_{task}"]
        status, _out, _max_temp, past_issue = watchdog.run_with_watchdog(cmd, config, reader)
        if past_issue:
            status += " (past_throttle)"
        if "aborted" in status:
            return status
        watchdog.wait_cooldown(config, reader)
    return "ok"

def main():
    parser = argparse.ArgumentParser(description="LLM Quality Script with Watchdog")
    parser.add_argument("--dry-run", action="store_true", help="Print commands without running")
    parser.add_argument("--yes", action="store_true", help="Actually run the benchmarks")
    args = parser.parse_args()

    if not args.yes and not args.dry_run:
        print("Hata: Gerçek çalışma için --yes veya test için --dry-run belirtilmelidir.")
        sys.exit(1)

    config = watchdog.load_config()
    reader = watchdog.VcgencmdReader(args.dry_run)
    
    models_to_test = [
        {"model": "dummy-1B", "quant": "Q4_0"}
    ]

    for item in models_to_test:
        watchdog.wait_cooldown(config, reader)
        status = run_perplexity(item['model'], item['quant'], config, reader)
        if "aborted" in status:
            print(f"{item['model']} perplexity abort edildi: {status}")
            continue
            
        watchdog.wait_cooldown(config, reader)
        status = run_fixed_tasks(item['model'], item['quant'], config, reader)
        if "aborted" in status:
            print(f"{item['model']} tasks abort edildi: {status}")

if __name__ == "__main__":
    main()
