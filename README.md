# pi5-llm-runtime

Raspberry Pi 5 (16 GB) üzerinde yerel LLM çalıştırmak için **çalıştırma katmanı**: llama.cpp derlemesi, model indirme, benchmark, sohbet sunucusu ve sistem ayarları. Model eğitimi yoktur; hazır açık ağırlıklı modeller çalıştırılır.

> Yalnızca Linux (Raspberry Pi OS, 64-bit) hedeflenir. Windows desteklenmez.

## Durum (2026-12-16)

Pi 5 üzerinde ilk gerçek kurulum yapıldı. Ayrıntılar ve ham gözlemler: [docs/findings/2026-12-pi5-first-run.md](docs/findings/2026-12-pi5-first-run.md).

| Adım | Pi 5'te durum |
|---|---|
| llama.cpp derlemesi (`runtime/build.sh`) | Çalıştı: `baseline` ve `native`, 4 program, eksik kütüphane yok |
| Model indirme + SHA256 doğrulama | Çalıştı |
| Sohbet sunucusu ve web arayüzü | Çalıştı (elle başlatılan `llama-server`, LFM2.5-8B-A1B) |
| Smoke testi (`serve/smoke.sh`) | Geçti |
| systemd servisi (`serve/setup_service.sh`) | Çalıştı: TinyLlama, `--lan --low-power`, API anahtarı; ağdan erişim laptoptan doğrulandı (anahtarsız 401, anahtarla 200) |
| Sistem bilgisi (`scripts/sysinfo.sh`) | Çalıştı (geçerli JSON) |
| Tek komut kurulum (`install.sh`) | Pi'de uçtan uca denenmedi |
| Benchmark (`bench/run.py`, `bench/quality.py`) | **Yapılmadı:** resmi 27 W güç kaynağı bekleniyor (aşağıya bakın) |

**Henüz hiçbir hız (tok/s) ölçümü yok.** Bu repodaki her hız rakamı Pi 5'te ölçülmüş olmak zorundadır; ölçülmemişse "ölçülmedi" yazar.

| Model | Quant | Thread | Context | pp tok/s | tg tok/s | RAM | Sıcaklık |
|-------|-------|--------|---------|----------|----------|-----|----------|
| — | — | — | — | ölçülmedi | ölçülmedi | ölçülmedi | ölçülmedi |

## Tarayıcıda dene

llama.cpp'nin kendi web arayüzü kullanılır: Markdown, kod blokları, sohbet geçmişi ve düşünme (reasoning) çıktısı tarayıcıda görünür, ek kurulum gerekmez.

**1. Derle ve bir model indir** (Pi'de, bir kez):

```bash
sudo apt install -y git cmake build-essential python3 python3-yaml libssl-dev wget
./runtime/build.sh --yes
python3 scripts/download_model.py bench/models.yaml models --name LFM2.5-8B-A1B
```

**2. Sunucuyu başlat** (Pi'de):

```bash
B=runtime/build-native/bin
LD_LIBRARY_PATH=$B $B/llama-server -m models/LFM2.5-8B-A1B.gguf \
  --host 127.0.0.1 --port 8080 -c 4096 -t 4 --alias LFM2.5-8B-A1B \
  --reasoning-budget 512 \
  --reasoning-budget-message " Enough thinking, now I will answer the user directly."
```

- `--reasoning-budget 512`: düşünen modellerin cevaba geçmeden önce harcayabileceği token sayısını sınırlar. Pi'de üretim yavaş olduğu için sınırsız düşünme dakikalarca sürebilir.
- Resmi güç kaynağı yoksa `-t 4` yerine `-t 2 -tb 2 --no-warmup` kullan (aşağıdaki "Donanım ve güç" bölümüne bakın).

**3. Bilgisayarından bağlan.** Sunucu yalnızca Pi'nin kendisine açıktır; bilgisayardan SSH tüneliyle ulaşılır:

```bash
ssh -N -L 8080:127.0.0.1:8080 kullanici@pi-adresi
```

Sonra tarayıcıda http://127.0.0.1:8080 adresini aç. Bilgisayarda 8080 doluysa sol taraftaki portu değiştir (ör. `-L 18100:127.0.0.1:8080` ve http://127.0.0.1:18100). Kapatmak için sunucuyu Ctrl+C ile durdur.

**4. Arayüzde tarayıcı araçlarını kapat.** Arayüz her isteğe kendi araçlarını (`get_datetime`, `get_info`) ekler. Küçük modeller bu araçları kullanıp kullanmamayı tartışarak uzun bir düşünme döngüsüne girebilir. Mesaj kutusundaki **+ > Tools > Browser** kutusunun işaretini kaldır; ayar tarayıcıda saklanır.

## Ağdan kullan (telefon, diğer bilgisayarlar)

Servis modunda sunucu tüm ağa açılır ve her istek bir API anahtarı ister. Anahtarsız bir sunucuyu ev ağına açma: ağdaki herkes modeli kullanabilir.

```bash
./serve/setup_service.sh install models/TinyLlama-1.1B.gguf --lan --start --yes
# Resmi 27 W güç kaynağı yoksa: --low-power ekle (2 thread, açılışta ısınma yok)
```

- Kurulum anahtarı bir kez ekrana yazar. Sonradan görmek için: `sudo cat /etc/pi5-llm/server.env`
- Pi'nin adresi: `hostname -I`. Tarayıcıda `http://<pi-adresi>:8080` aç. Anahtar girilmeden arayüz "Access denied" gösterir; sol menüdeki ayarlar (dişli) simgesinden **API Key** alanına anahtarı gir. Anahtar o tarayıcıda saklanır.
- Servis açılışta kendiliğinden başlamaz; `--enable` bunu açar (ısı ve güç testi sonrası önerilir).
- Ayrıntılar, güvenlik notları ve kaldırma: [LAN Erişim Rehberi](docs/LAN-SERVE.md).

## Modeller

Liste: [`bench/models.yaml`](bench/models.yaml). Seçim ölçütü: dosya 16 GB RAM'e işletim sistemiyle birlikte sığmalı ve mimarisi pinli llama.cpp sürümünde (`runtime/LLAMA_CPP_COMMIT`) desteklenmeli. İndirme adresleri sabit bir model sürümüne bağlıdır ve her dosya SHA256 ile doğrulanır.

| Model | Toplam / etkin parametre | Quant | Dosya | Lisans |
|---|---|---|---|---|
| TinyLlama-1.1B | 1,1B | Q4_K_M | 0,6 GB | Apache-2.0 |
| Ling-3.0-tiny | 7,9B / 1,3B (MoE) | Q4_K_M | 4,5 GB | MIT |
| Gemma-4-E4B | 7,5B / ~4B | Q4_0 (QAT) | 4,8 GB | Apache-2.0 |
| LFM2.5-8B-A1B | 8,5B / 1B (MoE) | Q4_K_M | 4,8 GB | LFM Open License v1.0 |
| Gemma-4-26B-A4B | 25B / 4B (MoE) | UD-IQ3_XXS | 10,6 GB | Apache-2.0 |
| Qwen3.6-35B-A3B | 35B / 3B (MoE) | UD-IQ2_M | 10,7 GB | Apache-2.0 |
| gpt-oss-20b | 21B / 3,6B (MoE) | MXFP4 | 11,3 GB | Apache-2.0 |
| LFM2.5-24B-A2B | 24B / 2B (MoE) | Q4_0 | 12,6 GB | LFM Open License v1.0 |

- Pi'de denenenler: TinyLlama-1.1B (smoke testi) ve LFM2.5-8B-A1B (web arayüzünde sohbet). LFM2.5-8B-A1B çalıştı ama **Türkçe cevapları bozuk** (uydurma kelimeler); Türkçe için diğer adaylar ölçülmeli. Diğer modeller Pi'de henüz denenmedi.
- TinyLlama yalnızca smoke testi içindir; varsayılan indirme (`--name`/`--all` olmadan) yalnızca onu indirir.
- LFM Open License açık kaynak lisansı değildir: yıllık geliri 10 milyon ABD dolarını aşan kuruluşların ticari kullanımı lisans dışıdır. Ayrıntı: [THIRD_PARTY.md](THIRD_PARTY.md).
- Dışarıda kalanlar: Qwen4-35B-A3B (n-gram tablosuyla en küçük dosya ~25 GB), Inkling-2-Mini (mimarisi pinli llama.cpp'de yok).

## Donanım ve güç

| Parça | Not |
|---|---|
| Raspberry Pi 5, 16 GB | — |
| **Resmi 27 W (5 V / 5 A) USB-C güç kaynağı** | Benchmark için zorunlu |
| Active Cooler | Pasif soğutma kullanma |
| microSD veya NVMe | En az 32 GB; büyük modeller için 64 GB önerilir |

İlk kurulumdaki gözlemler ([findings](docs/findings/2026-12-pi5-first-run.md)):

- **Bilgisayarın USB-C portu Pi 5'i besleyemedi:** kart açıldı, sonra kapandı.
- **3 A telefon şarj aleti** ile Pi çalıştı, ama `git clone` ile model indirme aynı anda koşarken kapandı. Açılışlarda `get_throttled=0x50000` (düşük voltaj yaşandı) görüldü.
- Aynı şarj aletiyle LFM2.5-8B-A1B (5 GB) 4 thread ile yüklenirken iki kez, servis kurulumunda `/opt`'a kopyalanırken bir kez Pi kapandı. Kapanmaların ortak noktası SD karta yoğun okuma/yazma; derleme gibi yalnızca işlemci yoğun işler kapanmadı.
- Elektrik kesilince o anda yazılan dosyalar boş (0 bayt) kalabilir. Pi'ye dosya gönderdikten sonra `sync` çalıştır.
- Geçici çözüm olarak CPU sınırlandı (`arm_freq=1500`), masaüstü kapatıldı ve sunucu 2 thread ile ısınma çalıştırmadan (`--no-warmup`) başlatıldı; derleme, indirme ve web arayüzünde sohbet bu şekilde tamamlandı. Uzun üretimlerde yine düşük voltaj kayıtları düştü. Bu ayarlarla alınan hız sonuçları gerçek Pi 5 sonucu sayılmaz.

Resmi güç kaynağı olmadan benchmark yapılmaz. Güç ve sıcaklık durdurma kuralları: [docs/PI5-DAY-ONE.md](docs/PI5-DAY-ONE.md), [docs/PI5-SETUP.md](docs/PI5-SETUP.md).

## Dürüst sınırlar

- **Bulut modeli seviyesinde zeka beklemeyin.** Pi'ye sığan modeller etkin parametresi 1-4B olan MoE'ler ve küçük modellerdir; zor akıl yürütmede zayıf kalırlar.
- **Bellek bant genişliği tavanı yazılımla aşılamaz.** Pi 5'in teorik tavanı yaklaşık 17 GB/s'tir (tahmin, ölçülmedi). Her üretilen token için modelin etkin ağırlıkları bellekten okunduğundan dense 8B modeller yavaştır; bu yüzden liste etkin parametresi küçük MoE modellerden oluşur.
- "Hızlı ve yeterince akıllı" hissine en yakın yollar: MoE modeller ve opsiyonel hibrit router.

## Kurulum

Pi'de doğrulanmış adımlar: [docs/PI5-DAY-ONE.md](docs/PI5-DAY-ONE.md) (bağımlılıklar, `runtime/build.sh`, `scripts/download_model.py`, `serve/smoke.sh`).

Tek komut kurulum da mevcuttur, ancak temiz Pi OS üzerinde uçtan uca henüz denenmedi:

```bash
./install.sh --yes
```

Kalıcı servis (systemd, varsayılan yalnızca 127.0.0.1) ve API anahtarlı LAN modu:

```bash
./serve/setup_service.sh install /path/to/model.gguf --yes          # yerel
./serve/setup_service.sh install /path/to/model.gguf --lan --yes    # LAN, API anahtarı üretir
sudo systemctl start pi5-llm-thermal-watch.service llama-server.service
./serve/setup_service.sh uninstall --yes                            # kaldır
```

| Seçenek | Anlamı |
|---|---|
| `--start` | Kurulumdan sonra servisi başlatır (açılışta otomatik başlatmaz) |
| `--enable` | Açılışta otomatik başlatır; ısı ve güç testi sonrasına kadar önerilmez |
| `--ctx=N` | Bağlam uzunluğu, varsayılan 4096 |
| `--threads=N` | CPU thread sayısı, varsayılan 4 |
| `--low-power` | Resmi güç kaynağı yoksa: 2 thread, açılışta ısınma yok |

Kurulum ikilileri ve modeli `/opt/pi5-llm-runtime` altına kopyalar; servis `pi5llm` kullanıcısıyla, `/home`'a erişmeden çalışır. Isı/güç izleyicisi (`thermal_watch.sh`) o anda süren düşük voltaj veya throttle, 10 sn'den uzun 80 °C üstü ya da 85 °C sıcaklıkta servisi durdurur. Telefondan bağlanma: [docs/LAN-SERVE.md](docs/LAN-SERVE.md).

## Repo yapısı

```
pi5-llm-runtime/
├── runtime/     # llama.cpp derlemesi (pinli commit, ısı korumalı, -j 2)
├── bench/       # Benchmark ve kalite testleri, model listesi
├── serve/       # llama-server, systemd servisi, smoke testi, opsiyonel router
├── tune/        # Sistem ayarları (her biri apply/revert, ölçümle)
├── engine/      # Faz 3: kendi NEON/dotprod çekirdeği
├── scripts/     # Model indirme, sistem bilgisi
├── results/     # Benchmark özetleri (ham veri git dışı)
├── tests/       # pytest (x86'da çalışır)
└── docs/        # Plan, rehberler, bulgular
```

## Geliştirme

Hızlı kontroller (ruff, pytest, kuruluysa shellcheck):

```bash
bash .claude/verify.sh
```

CI aynı kontrolleri ve ARM derleme matrisini GitHub Actions'ta çalıştırır.

## Gizlilik notu (Router)

Opsiyonel hibrit router **varsayılan olarak kapalıdır**. Açıldığında, belirli istekler bulut API'ye (Anthropic Claude) yönlendirilebilir. Bu durumda:
- İstekler Anthropic sunucularına gönderilir.
- Kullanıcı bunu açıkça etkinleştirmelidir (opt-in).
- API anahtarı yalnızca ortam değişkeninden okunur, repoda saklanmaz.
- Ağ yoksa veya anahtar yoksa, sistem yerel modele düşer.

## Lisans

MIT, [LICENSE](LICENSE) dosyasına bakınız. Upstream bağımlılıklar ve model lisansları: [THIRD_PARTY.md](THIRD_PARTY.md).

## Katkı

Bu repo şu an **private**'tır. Sahip: Emirhan Çalık. Public'e çevirme ölçütleri: [docs/PLAN.md](docs/PLAN.md) sonu.
