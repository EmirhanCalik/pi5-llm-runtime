# Bulgular: x86 Entegrasyon Testi (2026-09-25)

CI run: `36191462877` (GitHub Actions, `integration.yml` workflow)
Platform: Ubuntu 24.04, AMD EPYC 7763, x86_64
Model: TinyLlama-1.1B Q4_K_M (667 MB)
llama.cpp commit: 7fe450e19305b828c199d602c23a8337aaa1f03b

> **Bu Pi 5 sonucu DEĞİLDİR.** Aşağıdaki hız rakamları yalnızca x86 CI'da çalıştırıldığına dair referanstır ve benchmark sonucu olarak kullanılmaz.

## Düzeltilen Hatalar

### 1. bench/run.py: JSON çıktısında tuple anahtar hatası
- **Sorun:** `raw_results` sözlüğüne `(n_threads, n_depth)` tuple'ı anahtar olarak yazılıyordu. `json.dump()` tuple anahtarı kabul etmediği için `TypeError: keys must be str, int, float, bool or None, not tuple` hatası atıyordu.
- **Neden gizli kaldı:** `--dry-run` modu ayrıştırıcıyı hiç çalıştırmadığı için bu yola hiç girilmiyordu.
- **Düzeltme:** Anahtar string formata çevrildi: `f"t{nth}_d{ndep}"`.
- **Durum:** Düzeltildi ve CI'da doğrulandı.

### 2. bench/run.py: Boş llama-bench çıktısı sessizce geçiliyordu
- **Sorun:** llama-bench hiç JSON üretmezse (hata, timeout vb.) `parse_llama_bench_output` boş sözlük döndürüyordu. Sonuç tablosuna hiçbir kayıt eklenmiyordu.
- **Düzeltme:** Boş çıktı artık `parse_error` durumu ile kaydediliyor, stderr son 15 satırı yazdırılıyor.
- **Durum:** Düzeltildi ve CI'da doğrulandı.

### 3. bench/quality.py: llama-cli yerine llama-completion
- **Sorun:** `quality.py` özgün olarak `llama-cli` kullanıyordu. Ancak llama.cpp'nin sabitlenen sürümünde (7fe450e) `-no-cnv` (sohbet modunu kapatma) bayrağı yalnızca `llama-completion` ikilisinde geçerli.
- **Düzeltme:** `llama-cli` yerine `llama-completion` kullanılıyor.
- **Durum:** Düzeltildi. Çıktı ayrıştırma henüz yapılmadı (Pi'den gerçek çıktı gelince eklenecek).

### 4. bench/quality.py: varsayılan olarak yalnızca en küçük model
- **Sorun:** Tüm modelleri koşmak güvensiz, çünkü büyük modeller belleğe sığmayabilir.
- **Düzeltme:** Bayrak yoksa varsayılan olarak yalnızca en küçük model çalıştırılıyor (`--all` ile tümü).
- **Durum:** Düzeltildi.

## llama-bench JSON Çıktı Yapısı (Gözlem)

CI'dan gelen gerçek çıktıda şu alanlar bulundu:

| Alan | Tür | Açıklama |
|------|------|----------|
| `build_commit` | string | llama.cpp commit kısa hash |
| `build_number` | int | Derleme numarası |
| `cpu_info` | string | CPU adı |
| `model_type` | string | Model tipi ve quant bilgisi |
| `model_size` | int | Model boyutu (byte) |
| `n_threads` | int | Thread sayısı |
| `n_prompt` | int | Prompt token sayısı (pp testi: >0, tg testi: 0) |
| `n_gen` | int | Üretim token sayısı (tg testi: >0, pp testi: 0) |
| `n_depth` | int | Bağlam derinliği |
| `avg_ts` | float | Ortalama tok/s |
| `stddev_ts` | float | Standart sapma tok/s |
| `samples_ns` | int[] | Her tekrar nanosaniye süresi |
| `samples_ts` | float[] | Her tekrar tok/s |
| `load_mode` | string | Yükleme modu (auto, mmap, mlock vb.) |
| `flash_attn` | int | Flash attention durumu (-1: varsayılan) |

`bench/run.py` ayrıştırıcısı bu yapıyı başarıyla okuyabiliyor (`test_parse_real_x86_fixture` testi ile doğrulandı).

## Hız

x86 hız rakamları bilerek yazılmadı (AGENTS.md kural 1). Pi 5'te hız ölçülmedi.

## Pi'de Doğrulanması Gerekenler

- `ldd` ile ARM .so dosyalarının bağımlılık kontrolü
- Gerçek `vcgencmd measure_temp` ile termal davranış
- Gerçek hız değerleri (tok/s) — sıfırdan ölçülecek
- systemd servisi (ExecStart, BindsTo, EnvironmentFile) gerçek ortamda
- quality.py çıktı ayrıştırma (gerçek llama-perplexity ve llama-completion çıktısı ile)

### 5. Web UI ve Speculative Decoding (Ek Testler)
- **Web UI:** İlk testte düz `curl` 415 (`gzip is not supported by this browser`) aldı. Bu, arayüzün çalışmadığı anlamına gelmiyordu: sunucu yalnızca gzip'li sunuyor. `curl --compressed` ile `/` HTML döndürdü (200), anahtarsız da açık. Pi'de ve gerçek telefon tarayıcısında doğrulanmadı.
- **Speculative Decoding (-md bayrağı):** İlk testte yardım çıktısı `head -300` ile kesildiği için bayrak bulunamadı sanıldı (yanlış negatif). Tam çıktıda `llama-server` için `--spec-draft-model, -md, --model-draft FNAME` var, `llama-completion`'da yok. Pi'de gerçek çalışma ve fayda ölçülmedi.
