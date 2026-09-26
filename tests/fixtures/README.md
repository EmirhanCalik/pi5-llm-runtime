# Test Fixtures

Bu klasör `bench/run.py` ayrıştırıcısı için kullanılan test fixture'larını içerir.

## Dosyalar

### llama_bench_synthetic.json
- **Tür:** Sentetik (elle yazılmış)
- **Amaç:** Minimal alan kümesiyle ayrıştırıcı birim testleri
- **Alanlar:** `n_prompt`, `n_gen`, `avg_ts`, `stddev_ts`
- Gerçek bir ölçüm değildir, yalnızca ayrıştırıcı mantığını sınamak için kullanılır.

### llama_bench_real_x86.json
- **Tür:** Gerçek llama-bench çıktısı (x86 CI, GitHub Actions)
- **Kaynak:** CI run `36191462877`, `integration.yml` workflow, AMD EPYC 7763 (Ubuntu 24.04)
- **Model:** TinyLlama-1.1B Q4_K_M
- **⚠️ Bu Pi 5 sonucu DEĞİLDİR. Hız rakamları benchmark sonucu olarak kullanılmaz.**
- **Alanlar (öne çıkan):** `build_commit`, `build_number`, `cpu_info`, `gpu_info`, `backends`, `model_filename`, `model_type`, `model_size`, `model_n_params`, `n_batch`, `n_ubatch`, `n_threads`, `n_prompt`, `n_gen`, `n_depth`, `test_time`, `avg_ns`, `stddev_ns`, `avg_ts`, `stddev_ts`, `samples_ns`, `samples_ts`
- Gerçek llama-bench çıktısının tam alanlarını içerir; ayrıştırıcının bu yapıyla çalıştığını doğrulamak için kullanılır.
