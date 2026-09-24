#!/usr/bin/env python3
import argparse
import os
import sys

import watchdog

RESULTS_DIR = os.path.join(os.path.dirname(__file__), "..", "results")

def parse_llama_bench_output(stdout_lines):
    pp_tok = "ölçülmedi"
    tg_tok = "ölçülmedi"
    for line in stdout_lines:
        if "test_pp" in line:
            pp_tok = line.split("=")[-1].strip()
        elif "test_tg" in line:
            tg_tok = line.split("=")[-1].strip()
    return pp_tok, tg_tok

def write_markdown_table(data, filepath):
    with open(filepath, "w") as f:
        f.write("| Model | Quant | Thread | Context | pp tok/s | tg tok/s | RAM | Sıcaklık | Durum |\n")
        f.write("|-------|-------|--------|---------|----------|----------|-----|----------|-------|\n")
        f.writelines(f"| {row['model']} | {row['quant']} | {row['thread']} | {row['context']} | {row['pp_tok_s']} | {row['tg_tok_s']} | {row.get('ram', 'ölçülmedi')} | {row['temp']} | {row['status']} |\n" for row in data)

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
    
    matrix = [
        {"model": "dummy-1B", "quant": "Q4_0", "thread": 4, "context": 512}
    ]

    results = []
    
    for item in matrix:
        watchdog.wait_cooldown(config, reader)
        
        for i in range(5):
            print(f"\n--- {item['model']} ({item['quant']}, th:{item['thread']}, ctx:{item['context']}) - Tekrar {i} ---")
            
            cmd = ["echo", f"test_pp=10.{i}\ntest_tg=15.{i}"]
            
            status, out_lines, max_temp, past_issue = watchdog.run_with_watchdog(cmd, config, reader)
            
            if past_issue:
                status += " (past_throttle)"
                
            if "aborted" in status:
                print("Test abort edildi, diğer tekrarlar atlanıyor.")
                results.append({
                    "model": item['model'],
                    "quant": item['quant'],
                    "thread": item['thread'],
                    "context": item['context'],
                    "pp_tok_s": "aborted",
                    "tg_tok_s": "aborted",
                    "temp": str(max_temp),
                    "status": status
                })
                watchdog.wait_cooldown(config, reader)
                break
            
            pp, tg = parse_llama_bench_output(out_lines)
            if i > 0: # İlk koşu ısınma, atla
                results.append({
                    "model": item['model'],
                    "quant": item['quant'],
                    "thread": item['thread'],
                    "context": item['context'],
                    "pp_tok_s": pp,
                    "tg_tok_s": tg,
                    "temp": str(max_temp),
                    "status": status
                })
            
            watchdog.wait_cooldown(config, reader)

    os.makedirs(RESULTS_DIR, exist_ok=True)
    summary_path = os.path.join(RESULTS_DIR, "SUMMARY.md")
    write_markdown_table(results, summary_path)
    print(f"\nSonuçlar {summary_path} dosyasına yazıldı.")

if __name__ == "__main__":
    main()
