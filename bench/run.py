#!/usr/bin/env python3
import argparse
import json
import os
import sys
from datetime import datetime

import thermal_guard
import yaml

RESULTS_DIR = os.environ.get("PI5_RESULTS_DIR") or os.path.join(os.path.dirname(__file__), "..", "results")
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
        f.write("| Model | Quant | Threads | Depth | pp tok/s | tg tok/s | Model boyutu (dosya) | Sıcaklık | Durum |\n")
        f.write("|-------|-------|---------|-------|----------|----------|----------------------|----------|-------|\n")
        
        # En iyi ayarı bulmak için: gerçek koşuysa (dry run degilse) ve stddev_ts < 2.0 (makul eşik) ise,
        # en yüksek tg_tok_s değerine sahip olanı seçelim.
        best_run = None
        max_tg = -1.0
        
        for row in data:
            ram = row.get("ram", "ölçülmedi")
            f.write(f"| {row['model']} | {row['quant']} | {row['n_threads']} | {row['n_depth']} | {row['pp_tok_s']} | {row['tg_tok_s']} | {ram} | {row['temp']} | {row['status']} |\n")
            
            # tg_tok_s ölçülmüş ise ve float parse edilebiliyorsa
            if row['tg_tok_s'] != "ölçülmedi" and "test" not in row['status'] and "dry" not in row['status'].lower() and "DRY-RUN" not in row['status']:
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

def build_bench_cmd(llama_bench, model_path, threads, depth, reps, no_warmup=False):
    """llama-bench komutu. no_warmup: zayıf güç kaynağında ısınma koşusunu atlar."""
    cmd = [llama_bench, "-m", model_path, "-t", str(threads), "-d", str(depth),
           "-p", "512", "-n", "128", "-r", str(reps), "-o", "json"]
    if no_warmup:
        cmd.append("--no-warmup")
    return cmd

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
    parser.add_argument("--reps", type=int, default=5, help="Number of repetitions for llama-bench (default 5)")
    parser.add_argument("--no-warmup", action="store_true", help="Skip llama-bench warmup run (weak power supply)")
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
        
    threads_list = [t.strip() for t in args.threads.split(',')]
    ctx_list = [c.strip() for c in args.ctx.split(',')]
        
    matrix = []
    for m in models_data.get("models", []):
        if m.get("skip"):
            continue
        if args.only and m["name"] != args.only:
            continue
        if args.max_size_mb and m.get("size_mb", 0) > args.max_size_mb:
            continue
            
        for t in threads_list:
            for c in ctx_list:
                matrix.append({
                    "model": m["name"],
                    "quant": m["quant"],
                    "size_mb": m.get("size_mb", 0),
                    "thread": t,
                    "ctx": c
                })

    # Boyuta göre artan sırala
    matrix.sort(key=lambda x: x["size_mb"])
    
    if not matrix:
        print("Çalıştırılacak model bulunamadı.")
        sys.exit(1)
        
    if not args.all and not args.only:
        print("Sadece en küçük model seçildi (Tümünü çalıştırmak için --all kullanın).")
        # Yalnızca en küçük modelin thread/ctx kombinasyonlarını tut
        smallest_name = matrix[0]["model"]
        matrix = [m for m in matrix if m["model"] == smallest_name]

    results = []
    raw_results = []
    sysinfo = get_sysinfo(args.dry_run)
    
    os.makedirs(RESULTS_DIR, exist_ok=True)
    raw_dir = os.path.join(RESULTS_DIR, "raw")
    os.makedirs(raw_dir, exist_ok=True)
    
    from datetime import timezone
    timestamp = datetime.now(tz=timezone.utc).strftime("%Y%m%d_%H%M%S")
    
    aborted_model = None
    for item in matrix:
        if aborted_model and item['size_mb'] >= aborted_model['size_mb']:
            print(f"Uyarı: {aborted_model['model']} veya daha küçüğü abort edildiği için bu modele ({item['model']}) geçilmeyecek.")
            continue
            
        thermal_guard.wait_cooldown(config, reader)
        
        print(f"\n--- {item['model']} ({item['quant']}, th:{item['thread']}, ctx:{item['ctx']}) ---")
        
        model_path = os.path.join(os.path.dirname(__file__), "..", "models", f"{item['model']}.gguf")
        if args.dry_run:
            # Mock llama-bench JSON output with single thread/depth
            mock_json = f'[{{"n_threads": {item["thread"]}, "n_depth": {item["ctx"]}, "n_prompt": 512, "n_gen": 0, "avg_ts": 10.0, "stddev_ts": 0.5}}, {{"n_threads": {item["thread"]}, "n_depth": {item["ctx"]}, "n_prompt": 0, "n_gen": 128, "avg_ts": 15.0, "stddev_ts": 0.5}}]'
            cmd = ["echo", mock_json]
        else:
            llama_bench = os.path.join(os.path.dirname(__file__), "..", "runtime", "build-native", "bin", "llama-bench")
            # llama-bench -r (reps) bayrağını destekler ve varsayılan olarak bir ısınma (warmup) koşusu yapar. 
            # İlk koşu ısınma olup dahil edilmez, diğer reps kadar çalışır.
            cmd = build_bench_cmd(llama_bench, model_path, item['thread'], item['ctx'], args.reps, args.no_warmup)
        
        status, out_lines, err_lines, max_temp, past_issue = thermal_guard.run_with_watchdog(cmd, config, reader, merge_stderr=False)
        
        if args.dry_run and "aborted" not in status:
            status = "DRY-RUN"
            out_lines = [mock_json]  # run_with_watchdog dry-run'da komutu çalıştırmaz; ayrıştırıcı+JSON yazımı yine sınansın
            
        if past_issue:
            status += " (past_throttle)"
            
        groups = parse_llama_bench_output(out_lines)
        
        # Eğer groups boşsa bile kaydı tutalım (sessiz geçme: hata olarak işaretle)
        if not groups:
            if "aborted" not in status and not args.dry_run:
                status = "parse_error (llama-bench çıktısı okunamadı)"
                print("HATA: llama-bench çıktısı ayrıştırılamadı. stderr son satırlar:")
                for line in err_lines[-15:]:
                    print("  " + line.rstrip())
            results.append({
                "model": item['model'],
                "quant": item['quant'],
                "n_threads": item['thread'],
                "n_depth": item['ctx'],
                "pp_tok_s": "ölçülmedi",
                "tg_tok_s": "ölçülmedi",
                "stddev_ts": 0.0,
                "temp": str(max_temp),
                "status": status,
                "ram": f"{item['size_mb']}MB"
            })
            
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
                "ram": f"{item['size_mb']}MB"
            }
            results.append(run_data)
            
        raw_results.append({
            "data": {f"t{nth}_d{ndep}": vals for (nth, ndep), vals in groups.items()},
            "raw_out": out_lines,
            "raw_err": err_lines,
            "status": status,
        })
        
        if "aborted" in status:
            print("Test abort edildi, bu model ve sonraki daha büyük modeller atlanıyor.")
            aborted_model = item
            thermal_guard.wait_cooldown(config, reader)
            continue
            
    import tempfile
    
    if args.dry_run:
        summary_path = os.path.join(tempfile.gettempdir(), f"dry_run_SUMMARY_{timestamp}.md")
        raw_path = os.path.join(tempfile.gettempdir(), f"dry_run_{timestamp}.json")
    else:
        summary_path = os.path.join(RESULTS_DIR, "SUMMARY.md")
        raw_path = os.path.join(raw_dir, f"run_{timestamp}.json")
        
    write_markdown_table(results, summary_path)
    
    with open(raw_path, "w", encoding="utf-8") as f:
        json.dump({"sysinfo": sysinfo, "results": raw_results}, f, indent=2, ensure_ascii=False)
        
    print(f"\nSonuçlar {summary_path} dosyasına yazıldı.")
    print(f"Ham veriler {raw_path} dosyasına kaydedildi.")

if __name__ == "__main__":
    main()
