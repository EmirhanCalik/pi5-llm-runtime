# Pi 5 ilk gerçek kurulum (2026-12-16)

Bu belge Pi 5'te ilk kez yapılan kurulumun gözlemlerini içerir. **Benchmark değildir:** hiçbir tok/s ölçümü yoktur ve CPU geçici olarak sınırlandırılmıştır.

## Ortam

| | |
|---|---|
| Kart | Raspberry Pi 5 Model B Rev 1.1, 16 GB (revision `e04171`) |
| Depolama | 64 GB microSD (kullanıcının kendi kartı) |
| OS | Raspberry Pi OS 64-bit, Debian 12 bookworm, aarch64 |
| Soğutma | Active Cooler (`pwm-fan` görünüyor) |
| Bağlantı | Laptop Ethernet + Windows İnternet Bağlantısı Paylaşımı (`192.168.137.0/24`) |
| llama.cpp | `7fe450e19305b828c199d602c23a8337aaa1f03b` (v0.5.0, 2026-09-23) |
| Araçlar | gcc 12.2.0, cmake 3.25.1, Python 3.11.2 |

## Güç

Resmi 27 W güç kaynağı yoktu. Değerler `vcgencmd pmic_read_adc EXT5V_V`, `vcgencmd get_throttled` ve `/proc/device-tree/chosen/power/max_current` ile okundu.

| Kaynak | Pi'nin gördüğü akım | Boşta | 4 çekirdek tam yük, 20 sn | Sonuç |
|---|---|---|---|---|
| Laptop USB portu (ilk deneme) | ölçülmedi | 4,82-4,83 V | ölçülmedi | Çalıştı, 4 düşük voltaj kaydı |
| Telefon şarj aleti, aynı kablo | 900 mA | 4,82 V | 4,81-4,82 V | Aynı |
| Laptop USB-C portu | — | — | — | Pi açıldı, sonra kapandı (sürekli kırmızı LED) |
| Telefon şarj aleti, yeniden takıldı | 3000 mA | 4,92 V | 4,93-4,98 V | Çalıştı |

- Her açılışta `get_throttled=0x50000`: düşük voltaj ve throttle **yaşanmış**, okunduğu anda aktif değil.
- 3000 mA ile bile Pi, `git clone` (llama.cpp) ve 637 MB model indirmesi aynı anda çalışırken kapandı. Açılışta `systemd-fsck` boot bölümünü onardı; kök dosya sisteminde EXT4 hatası yoktu, repo `git fsck` ile temizdi.
- Geçici önlem: `/boot/firmware/config.txt` sonuna `arm_freq=1500` (yedek: `config.txt.before-armfreq`) ve `systemctl set-default multi-user.target` (masaüstü kapalı). Sonrasında boşta 5,05 V okundu ve aşağıdaki işler kapanma olmadan bitti.
- `llama-server` ile çıkarım sırasında 1 yeni düşük voltaj kaydı düştü.

**Sonuç:** Pi 5 bu projede resmi 27 W güç kaynağı olmadan benchmark için uygun değildir. Bilgisayar USB portları kullanılmamalı.

## Derleme (`runtime/build.sh --yes`)

- `EXIT=0`, süre 27 dk 54 sn (20:46:15 - 21:14:09). Bu süreye llama.cpp kaynağının indirilmesi (`--filter=blob:none`, tek iş parçacığı) dahildir ve CPU 1500 MHz'e sınırlıydı; **normal bir Pi 5 derleme süresi değildir.**
- Native varyant CPU bayrakları: `-mcpu=cortex-a76+crypto+dotprod+noi8mm+nosve` (Pi 5'te beklenen: i8mm ve SVE yok).
- `baseline` ve `native` için `llama-bench`, `llama-completion`, `llama-perplexity`, `llama-server` üretildi; `ldd` ile eksik kütüphane yok.
- `bench/thermal_guard.py` geçmiş throttle bitleri için uyarı verdi (`0x50000`), derlemeyi durdurmadı; derleme sırasında ve sonunda okunan sıcaklıklar 48,3 °C ve 48,8 °C.

## Model ve sunucu

- TinyLlama-1.1B indirildi, SHA256 doğrulandı.
- Geçici `llama-server` (127.0.0.1:8080, `-c 2048 -t 4`) 4 saniyede hazır oldu; `serve/smoke.sh --yes` geçti (`/health`, `/v1/models`), bir sohbet isteğine cevap alındı.
- LFM2.5-8B-A1B (Q4_K_M, 4,8 GB) indirildi, SHA256 doğrulandı.
- `-t 4` ile iki başlatma denemesinin ikisinde de Pi model yüklenirken kapandı (sürekli kırmızı LED). Sunucu günlüğü boştu (elektrik kesilince diske yazılmamış).
- `-t 2 -tb 2 --no-warmup -c 4096` ile model 84 sn'de yüklendi ve kapanma olmadı. Bu denemede ayrıca `scaling_max_freq=1200000` (kernel 1200 MHz gösterdi, `vcgencmd measure_clock arm` 1500 MHz gösterdi; sınırın etkisi doğrulanamadı) uygulandı; `arm_freq=1200` firmware tarafından uygulanmadı, `config.txt`'de 1500 bırakıldı.
- Sunucu günlüğündeki üretim hızları 6,9-7,1 tok/s, prompt işleme 11,9-12,0 tok/s. **Benchmark değildir:** 2 thread, CPU sınırı, düşük voltaj, tek istek.
- Uzun üretim sırasında (tarayıcıdan, ~2.100 token) voltaj 4,77 V'a indi ve bu açılışta düşük voltaj kaydı 1'den 6'ya çıktı; Pi kapanmadı. Sıcaklık en çok 55,4 °C okundu.
- Web arayüzü (llama.cpp'nin kendi arayüzü) her isteğe tarayıcı araçlarını (`get_datetime`, `get_info`) ekliyor. LFM2.5-8B-A1B bu araçları kullanıp kullanmamayı tartışarak 5 dk'da 1.952 token düşündü ve cevap vermedi. Araçlar kapatılıp `--reasoning-budget 512` verilince aynı soru 39 sn'de (275 token) cevaplandı.
- LFM2.5-8B-A1B'nin Türkçe cevabı anlamlı ama bozuk kelimeler içeriyordu ("komşarüstürlü linik cihazdır"). Türkçe kalite için diğer adaylar `bench/quality.py` ile ölçülmeli.

## systemd servisi (`serve/setup_service.sh`)

İlk Pi denemesi dört hata gösterdi; hepsi düzeltildi ve testlendi:

- Derlenen ikililerin RUNPATH'i `/home/ahi6/.../build-native/bin`. Servis `ProtectHome=true` ile `pi5llm` kullanıcısıyla çalıştığından kütüphaneleri bulamazdı; kurulumdaki `ldd` kontrolü `/home`'a erişebilen kullanıcıyla yapıldığı için bunu yakalamıyordu. Birim dosyasına `Environment=LD_LIBRARY_PATH=/opt/...` eklendi, `ldd` kontrolü aynı yolla ve `/home` yolunu reddederek yapılıyor.
- Bağlam `-c 512` sabitti; artık `--ctx=N` (varsayılan 4096).
- Thread sayısı ayarlanamıyordu; artık `--threads=N`, ve `--low-power` (2 thread, `--no-warmup`).
- `--start` servisi açılışta otomatik başlayacak şekilde de etkinleştiriyordu; artık yalnızca başlatır, otomatik başlatma `--enable` ile.

Pi'de sonuç (TinyLlama, `--lan --low-power --start`): iki birim `active`, `disabled` (açılışta başlamıyor); süreç `pi5llm` kullanıcısıyla, kütüphaneler `/opt` altından yüklendi; `0.0.0.0:8080` dinliyor. Laptoptan kablolu (Windows İnternet Bağlantısı Paylaşımı, `192.168.137.x`) ve ev Wi-Fi adresinden: arayüz 200, `/v1/models` anahtarsız ve yanlış anahtarla 401, doğru anahtarla 200; anahtarlı sohbet isteği cevaplandı; `serve/smoke.sh --yes` geçti.

Testler: `tests/test_setup_service.py` genişletildi. Tüm test paketi Pi'de (Linux, bash testleri dahil) 85/85 geçti; `shellcheck` 10 betikte temiz. Testlerden biri boş `--threads=` değerinin kabul edildiğini yakaladı, düzeltildi.

## Servis kurulumunda kapanma ve boş dosya

- LFM2.5-8B-A1B ile servis kurulumu başlar başlamaz Pi kapandı (kalıcı journal: son kayıt 22:37:45, kurulum komutu başladıktan sonra; ilk ağır adım 5 GB modelin `/opt`'a kopyası). Kapanmadan önceki dakikada `EXT5V_V` 4,85-5,10 V arasında okundu (2 sn aralıkla).
- Kapanmadan birkaç saniye önce Pi'ye gönderilen `serve/setup_service.sh` diskte **0 bayt** kaldı (veri diske yazılmadan elektrik kesildi). Yeniden gönderilip `sync` çalıştırıldı ve md5 ile doğrulandı.
- Ortak nokta: kapanmaların hepsi SD karta yoğun okuma/yazma sırasında oldu (clone + indirme, 5 GB model yükleme, 5 GB kopya); yalnızca işlemci yoğun 28 dk'lık derleme kapanmadı. Bu bir gözlemdir, neden kesin ölçülmedi.

## Düşük güç profiliyle benchmark denemesi (2026-12-16 gece)

- Koşullar: 3 A telefon şarj aleti, `arm_freq=1500`, servis kapalı, `bench/run.py --only <model> --threads 2 --ctx 0,1024 --reps 3 --no-warmup`. Sıra: TinyLlama-1.1B, Ling-3.0-tiny, Gemma-4-E4B, LFM2.5-8B-A1B.
- 23:26:24'te TinyLlama ile başladı. Kalıcı journal: 23:27:33 ve 23:29:48'de `hwmon hwmon3: Undervoltage detected!`, ardından Pi kapandı. Hiçbir sonuç dosyası yazılmadı.
- Yorum: `llama-bench`'in prompt işleme testi (512 token'lık toplu matris çarpımı) bu donanımdaki en ağır işlemci yükü; 2 thread ve 1500 MHz'de, 0,6 GB'lık modelde bile 3 A kaynağı aştı. Sohbet (kısa prompt, token üretimi) aynı ayarlarla çalışmıştı.
- Karar (Emirhan): benchmark güç kaynağı gelene kadar ertelendi; repo ölçümsüz public yapılacak.

## Kurulum ve router (2026-12-17)

- `./install.sh --yes --low-power`: çıkış 0, 141 sn (mevcut kurulum üzerinde: paketler güncel, derleme önbellekten, TinyLlama SHA256 doğrulandı, servis yerel modda kuruldu, otomatik başlatma kapalı).
- Servis çalışırken `systemctl show`: `MemoryMax=15032385536` (14 GiB), `TasksMax=128`, `LimitNOFILE=4096`; `serve/smoke.sh` geçti.
- Router: `ROUTER_ENABLED=0` ile yerel sunucudan cevap; `ROUTER_ENABLED=1` ve `anthropic` paketi kurulu değilken "falling back to local" ile yerel cevap. Bulut yolu Pi'de çağrılmadı (anahtar yok, veri dışarı gönderilmedi).
- Testler Pi'de 99/99 geçti (bash testleri dahil). İlk çalıştırmada `tests/test_install.py`'deki iki test yanlış varsayım yüzünden düştü (dry-run servis kurulumunu yürütmüyor, yalnızca komutu yazdırıyor); test düzeltildi.
- Servisi ağ moduna geri kurarken veya hemen ardından router'ın TinyLlama ile üretimi sırasında Pi bir kez daha kapandı.

## Açık işler

- Resmi PSU geldiğinde: `arm_freq` satırını kaldır, `graphical.target`'a dön (istenirse), `get_throttled=0x0` doğrula, sonra `bench/run.py` ve `bench/quality.py`.
- `install.sh` temiz Pi OS'te denenmedi.
- Benchmark ve kalite ölçümleri resmi PSU ile yapılacak (README "Güç kaynağı gelince").
- Servis LFM2.5-8B-A1B gibi 5 GB'lık modellerle resmi PSU olmadan kurulmamalı (kopya sırasında kapanma).
