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
                
            parsed_results = []
            
            for item in data:
                n_prompt = item.get("n_prompt", 0)
                n_gen = item.get("n_gen", 0)
                avg_ts = float(item.get("avg_ts", 0.0))
                stddev_ts = float(item.get("stddev_ts", 0.0))
                
                n_threads = item.get("n_threads", 0)
                n_depth = item.get("n_depth", 0)
                
                tps = f"{avg_ts:.2f}"
                
                # Sadece pp ve tg okuyacağımız için, bir dictionary'de toplayalım
                # Bu sefer her bir thread/depth kombinasyonu için pp ve tg değerlerini birleştireceğiz
                key = (n_threads, n_depth)
                parsed_results.append({
                    "n_threads": n_threads,
                    "n_depth": n_depth,
                    "n_prompt": n_prompt,
                    "n_gen": n_gen,
                    "avg_ts": avg_ts,
                    "stddev_ts": stddev_ts
                })
                
            # Gruplandırma: Aynı thread ve depth için pp ve tg değerlerini bul
            groups = {}
            for res in parsed_results:
                key = (res["n_threads"], res["n_depth"])
                if key not in groups:
                    groups[key] = {"pp_tok_s": "ölçülmedi", "tg_tok_s": "ölçülmedi", "stddev_ts": 0.0}
                
                if res["n_prompt"] > 0 and res["n_gen"] == 0:
                    groups[key]["pp_tok_s"] = f"{res['avg_ts']:.2f}"
                elif res["n_gen"] > 0 and res["n_prompt"] == 0:
                    groups[key]["tg_tok_s"] = f"{res['avg_ts']:.2f}"
                    groups[key]["stddev_ts"] = res["stddev_ts"]
                    
            return groups
    except json.JSONDecodeError as e:
        print(f"JSON Parse Error: {e}")
    return {}

def write_markdown_table(data, filepath):
    with open(filepath, "w", encoding="utf-8") as f:
        f.write("| Model | Quant | Threads | Depth | pp tok/s | tg tok/s | Model boyutu (dosya) | Sıcaklık | Durum | Tekrar |\n")
        f.write("|-------|-------|---------|-------|----------|----------|----------------------|----------|-------|--------|\n")
        
        # En iyi ayarı bulmak için: gerçek koşuysa (dry run degilse) ve stddev_ts < 2.0 (makul eşik) ise,
        # en yüksek tg_tok_s değerine sahip olanı seçelim.
        best_run = None
        max_tg = -1.0
        
        for row in data:
            ram = row.get("ram", "ölçülmedi")
            f.write(f"| {row['model']} | {row['quant']} | {row['n_threads']} | {row['n_depth']} | {row['pp_tok_s']} | {row['tg_tok_s']} | {ram} | {row['temp']} | {row['status']} | {row['iteration']} |\n")
            
            # tg_tok_s ölçülmüş ise ve float parse edilebiliyorsa
            if row['tg_tok_s'] != "ölçülmedi" and "test" not in row['status'] and "dry" not in row['status'].lower():
                try:
                    tg_val = float(row['tg_tok_s'])
                    # stddev_ts makul ise (örneğin ortalamanın %20'sinden az sapma)
                    stddev = row.get("stddev_ts", 100.0)
                    if stddev < (tg_val * 0.20) and tg_val > max_tg:
                        max_tg = tg_val
                        best_run = row
                except ValueError:
                    pass
        
        f.write("\n### En İyi Ayar (Otomatik)\n")
        if best_run:
            f.write(f"En yüksek tg tok/s değeri: **{best_run['tg_tok_s']}** ({best_run['model']} {best_run['quant']}, Threads: {best_run['n_threads']}, Depth: {best_run['n_depth']})\n")
        else:
            f.write("ölçülmedi\n")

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
    parser.add_argument("--threads", type=str, default="4", help="Comma separated thread counts")
    parser.add_argument("--ctx", type=str, default="512", help="Comma separated depth/context sizes")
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
            print(f"\n--- {item['model']} ({item['quant']}, th:{args.threads}, ctx:{args.ctx}) - Tekrar {i} ---")
            
            model_path = os.path.join(os.path.dirname(__file__), "..", "models", f"{item['model']}.gguf")
            if args.dry_run:
                # Mock llama-bench JSON output with multiple threads/depths
                mock_json = '[{"n_threads": 4, "n_depth": 512, "n_prompt": 512, "n_gen": 0, "avg_ts": 10.0, "stddev_ts": 0.5}, {"n_threads": 4, "n_depth": 512, "n_prompt": 0, "n_gen": 128, "avg_ts": 15.0, "stddev_ts": 0.5}]'
                cmd = ["echo", mock_json]
            else:
                llama_bench = os.path.join(os.path.dirname(__file__), "..", "runtime", "build-native", "bin", "llama-bench")
                cmd = [llama_bench, "-m", model_path, "-t", args.threads, "-d", args.ctx, "-p", "512", "-n", "128", "-o", "json"]
            
            status, out_lines, err_lines, max_temp, past_issue = thermal_guard.run_with_watchdog(cmd, config, reader, merge_stderr=False)
            
            if past_issue:
                status += " (past_throttle)"
                
            groups = parse_llama_bench_output(out_lines)
            
            for (nth, ndep), vals in groups.items():
                run_data = {
                    "model": item['model'],
                    "quant": item['quant'],
                    "n_threads": nth,
                    "n_depth": ndep,
                    "pp_tok_s": vals["pp_tok_s"],
                    "tg_tok_s": vals["tg_tok_s"],
                    "stddev_ts": vals.get("stddev_ts", 0.0),
                    "temp": str(max_temp),
                    "status": status,
                    "iteration": i,
                    "ram": f"{item['size_mb']}MB"
                }
                
                if "aborted" in status:
                    results.append(run_data)
                elif i > 0: # İlk koşu ısınma, atla
                    results.append(run_data)
                
            raw_results.append({"iteration": i, "data": groups, "raw_out": out_lines, "raw_err": err_lines})
            
            if "aborted" in status:
                print("Test abort edildi, bu modelin diğer tekrarları atlanıyor.")
                thermal_guard.wait_cooldown(config, reader)
                aborted = True
                break
                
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
