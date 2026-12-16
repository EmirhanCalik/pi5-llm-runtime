# pi5-llm-runtime: Tasarım (Spec)

Tarih: 2026-09-24
Durum: Taslak. Bölüm 1 sözlü onaylandı, Bölüm 2-5 yazılı incelemeye açık.
Repo: https://github.com/EmirhanCalik/pi5-llm-runtime (private, boş)

## 1. Amaç ve kapsam

Raspberry Pi 5 (16 GB) üzerinde yerel LLM çalıştırmak için **çalıştırma katmanı**: runtime, benchmark, servis, sistem ayarı. Model eğitimi kapsam dışı.

Hedefler:
- Temiz Pi OS'te tek komutla kurulum.
- Ayarsız llama.cpp'ye göre ölçülebilir hız artışı.
- Pi 5'te 1-3B modellerle akıcı, MoE ve 7-8B modellerle kullanılabilir sohbet.
- Tekrarlanabilir benchmark tablosu.

Hedef **olmayanlar** (dürüst sınırlar):
- Claude seviyesinde zeka. Pi'ye sığan modeller 1-20B arasıdır. Zor akıl yürütmede zayıf kalırlar.
- Bellek bant genişliği tavanının (~17 GB/s) yazılımla aşılması. 8B Q4 (~4.5 GB) için teorik tavan yaklaşık 3-4 tok/s.

"Zeki ve hızlı" hissine en yakın yollar: MoE modeller (aktif parametre az) ve opsiyonel hibrit router.

Başarı ölçütleri (Faz 1 ölçümünden sonra güncellenir):
- Kurulum scripti temiz Pi OS'te tek komutla çalışır.
- Aynı model ve quantization için ayarlı yapı, ayarsız `cmake` varsayılanlarına göre daha hızlıdır. Fark tabloda görünür.
- Benchmark komutla yeniden üretilebilir.

## 2. Repo yapısı

- `runtime/`: llama.cpp'yi native flag'lerle derleyen script. Fork yok, sabit commit'e pinli. Lisans dosyaları doğrulanır.
- `bench/`: benchmark aracı. Çıktı CSV ve Markdown tablo.
- `serve/`: systemd servisi, web UI, OpenAI uyumlu API, opsiyonel router.
- `tune/`: sistem ayarları. Her ayar ölçülür, etkisi yazılır.
- `engine/`: Faz 3. Kendi NEON çekirdeği.
- `docs/`: bulgular, hız tablosu, kurulum rehberi.

Diller: çekirdek C/C++, script Bash/Python.

## 3. Benchmark tasarımı

Araç: `llama-bench` ve `llama-perplexity` üstüne ince sarmalayıcı.

Ölçülen: prompt işleme (pp) tok/s, üretim (tg) tok/s, tepe RAM, CPU sıcaklığı ve throttle durumu, süre.

Matris:
- Model: 1B, 3B, 7-8B dense; en az bir MoE aday (örn. gpt-oss-20b, Qwen3-30B-A3B). Dosya boyutu 16 GB'a sığmıyorsa elenir, sığdığı GGUF boyutundan doğrulanır.
- Quantization: Q4_0, Q4_K_M, Q8_0 ve varsa MXFP4.
- Thread: 1, 2, 3, 4.
- Context: 512 ve 4096.
- Her hücre 5 tekrar, aralarında soğuma bekleme, ilk koşu ısınma sayılıp atılır.

Tekrarlanabilirlik: her sonuç dosyasına Pi OS sürümü, kernel, firmware, llama.cpp commit, CPU governor, soğutma tipi, ortam sıcaklığı yazılır.

Kalite kontrolü: hız tek başına yetmez. Perplexity (sabit bir metin seti) ve küçük sabit bir görev seti (soru-cevap, kısa kod, Türkçe özet) çalıştırılır. Quantization kaybı hızla birlikte raporlanır.

Karşılaştırma tabanı: ayarsız varsayılan build (`-DGGML_NATIVE=OFF`) ile ayarlı build. Diğer optimizasyonlar bu tabana göre raporlanır.

## 4. Servis ve hibrit router (opsiyonel)

- systemd servisi `llama-server` çalıştırır. Web UI ve OpenAI uyumlu API açık.
- Router **varsayılan kapalı**. Açılırsa basit kurallı başlar: prompt uzunluğu, açık işaretler ("kod yaz", "adım adım çöz") ve kullanıcının zorla "bulut" seçmesi. Model tahmini ve kalite eşiği ileri sürüm.
- Bulut yolu Claude API'yi kullanır. Anahtar ortam değişkeninden okunur, repoya yazılmaz.
- Gizlilik: bulut yolu istekleri Anthropic'e gönderir. README'de açıkça yazılır, kullanıcı opt-in yapar.
- Router başarısız olursa (ağ yok, anahtar yok) yerel modele düşer.

## 5. Sistem ayarı (`tune/`)

Adaylar, her biri ölçülüp tabloya girer, kanıtsız ayar eklenmez:
- CPU governor `performance`.
- Aktif soğutma (throttle önleme).
- Overclock (`arm_freq`) yalnızca soğutma varsa, opt-in, uyarıyla.
- Bellek: zram/swap etkisi, sayfa boyutu (Pi OS varsayılanı doğrulanacak), THP.
- Kullanılmayan servisleri kapatma (headless).
- Pi paylaşımlı: kendi microSD veya NVMe'den boot edilerek diğer kullanıcıların kurulumuna dokunulmaz.

## 6. Fazlar

1. `runtime/` + `bench/`: taban çizgisi, ilk hız tablosu.
2. `tune/` + `serve/`: ayar, servis, web UI, router.
3. `engine/`: kendi NEON çekirdeği (llama2.c ve picolm referans). BitNet ternary yolu tabloya sütun olarak eklenir.
4. (İsteğe bağlı) ESP32 ve T3 Gemstone portu.

## 7. Riskler

- Sıcaklık ve throttle ölçümleri bozabilir. Soğutma zorunlu, sıcaklık her sonuçla kaydedilir.
- Web kaynaklı hız rakamları (örn. TinyLlama 1.1B Q4_0 ~14 tok/s) bizim ölçümümüz değil. Yalnızca beklenti için kullanılır, sonuç olarak yazılmaz.
- Bazı GitHub repolarının lisansı `gh` çıktısında görünmüyor (llama.cpp, BitNet). Kod kullanmadan önce LICENSE dosyaları doğrulanır.
- Düşük yıldızlı repolar (`pi5-cortex-llm`, `assix/...kernel`) yalnızca fikir kaynağı. Kod alınmaz.
- Pi 5 paylaşımlı kullanılıyor, ölçüm sırasında başka yük olmamalı.

## 8. Açık sorular

- Hangi MoE model 16 GB'a sığıp kaç tok/s veriyor: Faz 1'de ölçülecek.
- Router kuralları ilk sürümde yeterli mi: kullanımla belirlenecek.
- Repo public'e ne zaman çevrilecek: ilk tablo ve README hazır olunca.
