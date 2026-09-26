# Pi 5 Gün 1 Kontrol Listesi (DAY ONE)

Tek sayfalık referans. Her adımda Claude'a yapıştırılacak çıktı belirtilmiştir. Uydurma rakam yok; ölçülmemişse "ölçülmedi".

---

## 1. Donanım Kontrol Listesi

| Parça | Gerekli | Not |
|-------|---------|-----|
| Raspberry Pi 5 (16 GB) | ✅ | — |
| Resmi 27 W USB-C PSU | ✅ | Resmi olmayan adaptör under-voltage risklidir |
| Active Cooler (resmi fan+soğutucu) | ✅ | Pasif soğutma YASAK |
| microSD veya NVMe SSD | ✅ | Kendi kartı, takım kartına dokunma |
| Ethernet veya Wi-Fi bağlantısı | ✅ | — |
| Açık, havadar ortam | ✅ | Kapalı kutu yok |

## 2. SD Kart / SSD Hazırlığı

1. [Raspberry Pi Imager](https://www.raspberrypi.com/software/) ile yaz
2. OS seç: **Raspberry Pi OS Lite (64-bit)** (masaüstüsüz, daha az RAM)
3. Ayarlar (⚙️):
   - SSH etkinleştir (parola veya anahtar)
   - Hostname: `pi5llm` (veya uygun bir ad)
   - Kullanıcı adı/parola ayarla
   - Wi-Fi gerekiyorsa SSID/parola gir
4. Yaz ve kart/SSD'yi tak

## 3. İlk Açılış ve Sağlık Kontrolleri

SSH ile bağlan: `ssh kullanici@pi5llm.local`

Aşağıdaki komutları çalıştır ve **çıktılarını Claude'a yapıştır:**

```bash
# --- Claude'a yapıştır: sağlık kontrolü ---
cat /etc/os-release | head -3
uname -m
free -h
vcgencmd measure_temp
vcgencmd get_throttled
```

**Beklenen:**
- `uname -m` → `aarch64`
- `free -h` → Mem ~15.x Gi
- `measure_temp` → 35-55°C arası
- `get_throttled` → `throttled=0x0`

## 4. 10 Dakika Boşta Bekleme

Hiçbir işlem yapmadan 10 dakika bekle. Sonra tekrar kontrol et:

```bash
# --- Claude'a yapıştır: 10 dk sonra ---
vcgencmd measure_temp
vcgencmd get_throttled
```

**DURDURMA KOŞULLARI** (herhangi birinde DUR, Claude'a bildir):
- 🛑 Sıcaklık > 80 °C
- 🛑 `get_throttled` ≠ `0x0` (under-voltage, throttle, soft temp limit)
- 🛑 Sistem donması veya beklenmedik yeniden başlama

## 5. Çalıştırma Sırası (Yalnızca Claude "başla" derse)

### 5.1 Bağımlılıklar ve Repo

```bash
sudo apt update && sudo apt full-upgrade -y && sudo reboot
# Reboot sonrası:
sudo apt install -y git cmake build-essential python3 python3-yaml libssl-dev wget
git clone https://github.com/EmirhanCalik/pi5-llm-runtime.git
cd pi5-llm-runtime
```

**Claude'a yapıştır:** `apt install` çıktısının son 5 satırı.

### 5.2 Derleme

```bash
./runtime/build.sh --yes
```

**Claude'a yapıştır:** Son 10 satır çıktı + `vcgencmd measure_temp` + `vcgencmd get_throttled`

### 5.3 Model İndirme (Yalnızca TinyLlama)

```bash
python3 scripts/download_model.py bench/models.yaml models
# SHA256 doğrulaması otomatik yapılır
```

**Claude'a yapıştır:** script çıktısı

### 5.4 İlk Benchmark (TinyLlama, Tek Model)

```bash
python3 bench/run.py --yes
```

**Claude'a yapıştır:** tüm çıktı + `cat results/SUMMARY.md`

### 5.5 Tam Matris

```bash
python3 bench/run.py --yes --all --threads 1,2,3,4 --ctx 512,4096
```

**Claude'a yapıştır:** son 30 satır çıktı + `cat results/SUMMARY.md`

### 5.6 Kalite Testleri

```bash
python3 bench/quality.py --yes
```

**Claude'a yapıştır:** script çıktısı

### 5.7 LAN Servisi (En Son)

```bash
# Önce yerelden test:
./serve/setup_service.sh install models/TinyLlama-1.1B.gguf --dry-run
# Gerçek kurulum (Claude onaylarsa):
./serve/setup_service.sh install models/TinyLlama-1.1B.gguf --start
# LAN modu (Claude onaylarsa):
./serve/setup_service.sh install models/TinyLlama-1.1B.gguf --lan --start
```

**Claude'a yapıştır:** API anahtarı hariç tüm çıktı (anahtarı kaydet, yapıştırma)

## 6. DURDURMA Kuralları (Her Adımda Geçerli)

| Koşul | Eylem |
|-------|-------|
| Sıcaklık > 80 °C | **DUR.** 10 dk soğumayı bekle, tekrar 80 °C'yi aşarsa soğutmayı kontrol et. |
| `get_throttled` ≠ `0x0` | **DUR.** Hangi bit'in set olduğunu Claude'a yapıştır. |
| Under-voltage uyarısı (kernel log / dmesg) | **DUR.** Güç kaynağını kontrol et. Resmi 27 W PSU olmalı. |
| Sistem donması / beklenmedik reboot | **DUR.** `dmesg | tail -50` çıktısını Claude'a yapıştır. |
| Herhangi bir script abort edildi | Çıktıyı Claude'a yapıştır, büyük modele geçme. |

---

> Bu liste gerçek ölçüm değildir. Tüm tok/s değerleri Pi'de sıfırdan ölçülecektir.
