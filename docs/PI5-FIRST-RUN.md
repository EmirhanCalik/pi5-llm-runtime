# Pi 5 İlk Çalıştırma (First Run) Rehberi

Bu belge, fiziksel Raspberry Pi 5 elimize ulaştığında, sıfırdan ilk benchmark sonucunu alana kadar çalıştırılacak komutların sırasını tanımlar.

## Adım 0: Donanım ve İşletim Sistemi Kontrolü

Pi 5, Raspberry Pi OS Lite (64-bit) ve resmi 27W adaptör, Active Cooler ile açılmış olmalıdır.

```bash
# Sistem güncellemeleri
sudo apt update && sudo apt full-upgrade -y
sudo reboot
```

**Sağlık kontrolü:**
```bash
vcgencmd measure_temp          # Beklenen: 40-55'C
vcgencmd get_throttled         # Beklenen: throttled=0x0
free -h                        # Beklenen: ~15-16Gi
uname -m                       # Beklenen: aarch64
```
> **Dur Koşulu:** `get_throttled` sonucu `0x0` değilse veya `aarch64` değilse DUR. Sorunu çöz.

## Adım 1: Repoyu İndirme

```bash
git clone https://github.com/EmirhanCalik/pi5-llm-runtime.git
cd pi5-llm-runtime
```

## Adım 2: Kurulum ve Derleme (Faz 1.1 - 1.2)

Build scriptini çalıştır:
```bash
./runtime/build.sh --yes
```
**Beklenen:** llama.cpp klonlanır, `build-baseline` ve `build-native` klasörleri hatasız oluşur.

Sistem bilgisini doğrula:
```bash
./scripts/sysinfo.sh
```
**Beklenen:** JSON formatında gerçek Pi 5 değerleri görünmeli. Hata olmamalı.

## Adım 3: İlk Model İndirme

Küçük bir test modeli (1B) indirelim:
```bash
mkdir -p models
wget -O models/tinyllama.gguf "https://huggingface.co/TheBloke/TinyLlama-1.1B-Chat-v1.0-GGUF/resolve/main/tinyllama-1.1b-chat-v1.0.Q4_K_M.gguf"
```

## Adım 4: Yük Testi ve Watchdog Doğrulaması (Faz 1.3 - 1.6)

Watchdog'u test edelim:
```bash
python3 bench/run.py --dry-run
```
**Beklenen:** Komutlar ekrana basılır, çalıştırılmaz.

Gerçek kısa yük (Quality / Perplexity Testi):
```bash
python3 bench/quality.py --yes
```
**İzleme:** Test sırasında başka bir terminalde izle:
```bash
watch -n 2 'vcgencmd measure_temp; vcgencmd get_throttled'
```
**Dur Koşulu:** Sıcaklık 80°C'yi 10 saniyeden uzun süre aşarsa veya `get_throttled` `0x0` dışına çıkarsa scriptin OTOMATİK olarak yükü durdurması ve "aborted" vermesi beklenir. Test donarsa CTRL+C ile durdur.

## Adım 5: İlk Benchmark Matrisi

Eğer Adım 4 sorunsuz geçerse, tam benchmark başlatılır:
```bash
python3 bench/run.py --yes
```
**Beklenen:** Script her tekrar arasında sıcaklığın 55°C'ye düşmesini bekler, ardından yeni teste geçer. Sonuçlar `results/SUMMARY.md` dosyasına yazılır.

## Adım 6: Bulguları Kaydet (Faz 1.6 - findings)

Ölçümler tamamlanınca, `results/SUMMARY.md` sonuçlarını incele ve repodaki README.md tablosuna kopyala. Daha sonra `docs/findings/01-baseline.md` dosyasına sıcaklık gözlemlerini ve limitleri yaz.
