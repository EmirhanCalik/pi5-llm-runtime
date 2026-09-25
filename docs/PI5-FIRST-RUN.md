# Pi 5 İlk Çalıştırma (First Run) Rehberi

Bu belge, fiziksel Raspberry Pi 5 elimize ulaştığında, sıfırdan ilk benchmark sonucunu alana kadar çalıştırılacak komutların sırasını tanımlar.

## Adım 0: Donanım Sağlık Kontrolü ve Boşta Bekleme
Pi 5, Raspberry Pi OS Lite (64-bit), resmi 27W adaptör ve Active Cooler ile açılmış olmalıdır.
1. Sistem güncellenir ve reboot edilir (`sudo apt update && sudo apt full-upgrade -y && sudo reboot`).
2. **Sağlık kontrolü:** `vcgencmd measure_temp` (40-55'C) ve `vcgencmd get_throttled` (0x0).
3. **10 dk boşta bekleme:** Kartın termal dengesini bulması için 10 dakika hiçbir işlem yapmadan beklenir.

> **Dur Koşulu (Her Adım İçin Geçerli):** `get_throttled` sonucu `0x0` değilse, sıcaklık 80 °C üstünde kalıyorsa, sistem donarsa (freeze) veya beklenmedik reboot olursa İŞLEMİ DURDUR.

## Adım 1: Repoyu İndirme ve Derleme (Build)
```bash
sudo apt install -y git cmake build-essential python3 python3-yaml libssl-dev wget
git clone https://github.com/EmirhanCalik/pi5-llm-runtime.git
cd pi5-llm-runtime
./runtime/build.sh --yes
./scripts/sysinfo.sh
# En küçük modeli indir (varsayılan; büyükler yalnızca --name/--all ile)
python3 scripts/download_model.py bench/models.yaml models
```

## Adım 2: TinyLlama Tek Ölçüm (Güvenlik Testi)
Sistemin termal sınırlarını test etmek için yalnızca en küçük model (TinyLlama) tek başına çalıştırılır.
```bash
# Sadece en küçük model (varsayılan davranış)
python3 bench/run.py --yes
```

## Adım 3: Tam Matris Ölçümü
TinyLlama testinde donanım güvenliği (Watchdog) sorunsuz çalıştıysa, tam matris (modeller x thread x ctx) çalıştırılır.
```bash
python3 bench/run.py --yes --all --threads 1,2,3,4 --ctx 512,4096
```
*Script her tekrar (iteration) arasında sıcaklığın 55°C'ye düşmesini otomatik bekler. Termal eşik aşılırsa o model iptal edilir (aborted).*

## Adım 4: CANDIDATES.md Aday Ayarları
Matris tamamlandıktan sonra, `tune/CANDIDATES.md` listesindeki optimizasyon adayları tek tek ölçülür:
1. İlgili ayar uygulanır (ör. script veya bayrak).
2. `bench/run.py` ile ölçüm alınır.
3. Ayar eski haline (geri alma kuralına göre) döndürülür.
4. Sonuçlar `docs/findings/` klasörüne not edilir.

## Adım 5: Bulguları Kaydet (Faz 1.6 - findings)
Tüm ölçümler tamamlanınca, `results/SUMMARY.md` sonuçlarını incele ve repodaki `README.md` tablosuna aktar. En iyi ayar otomatik olarak SUMMARY.md sonunda belirecektir.
