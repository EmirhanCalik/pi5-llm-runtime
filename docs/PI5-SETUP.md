# Pi 5 Hazırlık ve Güvenlik Rehberi

Amaç: Pi 5'i LLM testine, karta zarar vermeden hazırlamak. Bu rehber Pi 5 gelmeden yazıldı. Hiçbir madde Pi'de denenmedi, ilk denemede doğrulanacak ve gerekirse düzeltilecek.

## Önce şunu bil

- Bir LLM çalıştırmak Pi 5 için "tam yük" demektir (4 çekirdek %100). Pi 5 bunun için tasarlandı. Yeterli güç kaynağı ve soğutma varsa normal bir stres testinden farkı yoktur.
- Kart kendini korur: sıcaklık yükselirse firmware hızı otomatik düşürür (throttle), aşırı durumda kapanır. Yani "yanma" riski asıl olarak yanlış müdahaleden gelir: aşırı hız (overclock), aşırı voltaj, yanlış firmware, yanlış güç kaynağı, kısa devre.
- Sıfır risk vaat edemem. Riski, aşağıdaki kuralları uygulayarak çok düşük tutarız.

## Donanım kontrol listesi (testten önce)

- [ ] **Güç kaynağı:** resmi Raspberry Pi 27 W (5 V / 5 A) USB-C adaptör. Telefon şarjı veya zayıf adaptör kullanma. Yetersiz güç, çökme ve SD kart bozulmasına yol açar.
  - **Bilgisayarın USB portundan güç verme.** Portlar Pi 5'e yetecek akımı vermez (USB-A tipik 0.5-0.9 A), voltaj düşer, kart çöker ve SD kart bozulabilir.
  - **3 A'lik PD adaptör (ör. Samsung 33 W) geçici olarak kullanılabilir.** Pi 5'e 5 V / 3 A (15 W) verir. Açılışta "5A vermiyor" uyarısı ve USB cihazlarına akım sınırı gelir. Boşta ve hafif testte sorun çıkmaz. Ağır yükte voltaj düşerse `get_throttled` değeri `0x0` dışına çıkar, bu olursa testi durdur. Adaptör zarar vermez ama çökme ve SD kart bozulması riski vardır. Asıl testler için resmi 27 W adaptör alınmalı. Kablo da 3 A destekleyen kaliteli USB-C olmalı.
- [ ] **Soğutma:** resmi Active Cooler (veya kaliteli fanlı soğutucu kasa). Soğutmasız LLM testi yapılmaz.
- [ ] **Depolama:** Pi paylaşımlıysa başkasının kartına dokunma. Kendi microSD'ni kullan (A2 sınıfı, en az 64 GB). Model dosyaları 2-15 GB olduğu için ideal olan USB SSD'dir, ama SD ile de başlanabilir.
- [ ] **Ortam:** kapalı çekmece, kumaş üstü, kapalı kutu yok. Hava akışı olan düz yüzey.
- [ ] **Ekran/klavye:** ilk kurulum için HDMI ekran ve klavye ya da SSH.

## Kurulacak yazılım

**Raspberry Pi OS Lite (64-bit)**, Raspberry Pi Imager ile, en güncel kararlı sürüm.

Neden:
- 64-bit şart (llama.cpp ve büyük bellek için).
- Lite: masaüstü yok, RAM ve CPU modele kalır.
- Resmi OS: Pi 5 firmware ve sürücüleriyle test edilmiş, en güvenli seçenek.

**Elimizdeki kart:** Raspberry Pi OS Legacy (64-bit) Full. Pi 5'te çalışır, ilk testler için yeterli. Farkları:
- Full masaüstü ve uygulamalar içerir, RAM ve CPU'yu biraz yer. Benchmark öncesi konsol moduna al: `sudo systemctl set-default multi-user.target` ve `sudo reboot` (geri almak için `graphical.target`).
- Legacy bir önceki Debian sürümüne dayanır. Derleyici ve kütüphane sürümü farklı olabilir. Hangi sürümün kurulu olduğu `scripts/sysinfo.sh` ile her sonuca yazılır.
- Sonuçları temiz karşılaştırmak için ileride Lite (en güncel sürüm) ile tekrar ölçeriz. Şimdilik yeniden kurmaya gerek yok.

Kullanma:
- Özel/hazır optimize kernel'ler (ör. GitHub'daki deneysel Pi 5 kernel projeleri). Kanıtsız, düşük güvenilirlik. Önce standart kernel ile ölçeriz.
- Başka dağıtımlar (Ubuntu vb.) ilk aşamada. Karşılaştırma gerekirse sonra.

## Imager ayarları

1. Cihaz: Raspberry Pi 5. OS: Raspberry Pi OS Lite (64-bit).
2. Ayarlar (dişli): hostname, kullanıcı/parola, Wi-Fi veya Ethernet, SSH aç.
3. **Doğru kartı seçtiğinden emin ol.** Yanlış diski yazarsan o disk silinir. Emin olamazsan diskleri tek tek çıkarıp kontrol et.

## Kurulum sonrası ilk adımlar

```bash
sudo apt update && sudo apt full-upgrade -y
sudo reboot
```

Yükleme sonrası sağlık kontrolü:

```bash
vcgencmd measure_temp          # sıcaklık
vcgencmd get_throttled         # 0x0 olmalı
free -h                        # ~16 GB görünmeli
uname -m                       # aarch64 olmalı
```

`get_throttled` değeri `0x0` dışındaysa dur, sebebini (güç, sıcaklık) çöz, sonra devam et.

## Yapmayacaklarımız (kart güvenliği)

- **Overclock yok** (`arm_freq`, `over_voltage` ve benzeri). İlk testler tamamen varsayılan ayarlarla.
- **`config.txt` ve firmware (EEPROM) değişikliği yok.** Bootloader güncellemesi yalnızca `apt` ile gelen resmi yolla.
- **Deneysel kernel yok.**
- **Kart çalışırken güç kesme yok.** Kapatmak için `sudo shutdown -h now`, ışık sönünce fişi çek.
- **Hot-plug yok:** çalışırken microSD veya SSD çıkarma.
- **GPIO'ya bir şey bağlama.** Bu proje GPIO kullanmaz.
- **Yüksek swap yok.** SD kartı swap ile yıpratma. Model RAM'e sığmıyorsa o modeli çalıştırma.
- **Gözetimsiz uzun test yok.** İlk turlar başında durarak yapılır.

## Test merdiveni (kademeli yükleme)

Her basamak bir öncekinin temiz geçmesine bağlı:

1. **Boşta yanma testi (10 dk):** kart açık, hiçbir şey çalışmıyor. Sıcaklık kararlı olmalı (tipik olarak 40-55 °C aktif soğutmada).
2. **Kısa yük:** küçük model (1B), tek kısa komut. Sıcaklık ve `get_throttled` izlenir.
3. **Orta yük:** 1-3B model, birkaç dakika sürekli üretim.
4. **Tam benchmark:** matris turu, her hücre arasında soğuma beklemesi.
5. **Büyük modeller (7-8B, MoE):** en son. RAM ve sıcaklık izlenir.

**Dur kuralları** (herhangi biri olursa testi kes, bekle, sebebi bul):
- Sıcaklık sürekli 80 °C üstünde.
- `get_throttled` düşük voltaj veya throttle gösteriyorsa (`0x0` değil).
- Kart kapanıyor, donuyor veya yeniden başlıyor.
- Ekranda veya logda "Under-voltage detected" mesajı.
- Fan çalışmıyor veya soğutucu çok sıcak.

İzleme (ayrı bir terminalde):

```bash
watch -n 2 'vcgencmd measure_temp; vcgencmd get_throttled'
```

## Bu rehberin kapsamı ve durumu

- Pi 5 elimizde yokken yazıldı, denenmemiş komutlar ve eşikler (ör. 80 °C, tipik sıcaklık aralığı) ilk kurulumda Pi'de doğrulanacak.
- Kesin komutlar (`runtime/build.sh` vb.) Faz 1'de eklenecek. Pi hazır olduğunda Claude, bu listeye göre adım adım ne yapılacağını söyleyecek.
