# bench/

Benchmark aracı. llama-bench ve llama-perplexity üstüne ince sarmalayıcı.

Ölçülen metrikler:
- Prompt işleme (pp) tok/s
- Üretim (tg) tok/s
- Tepe RAM, CPU sıcaklığı, throttle durumu, süre

Matris: model × quantization × thread × context. Her hücre 5 tekrar.

Çıktı: `results/raw/*.json` (git dışı), `results/summary.csv` ve `results/SUMMARY.md` (git'te).

Detay: spec Bölüm 3.
