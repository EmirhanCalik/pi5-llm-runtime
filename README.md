# pi5-llm-runtime

Raspberry Pi 5 (16 GB) üzerinde yerel LLM çalıştırmak için **çalıştırma katmanı**: runtime, benchmark, servis, sistem ayarı.

> **Not:** Yalnızca Linux (Raspberry Pi OS) hedeflenir, Windows desteklenmez.

## Amaç

- Temiz Pi OS'te tek komutla kurulum.
- Ayarsız llama.cpp'ye göre ölçülebilir hız artışı.
- Pi 5'te 1–3B modellerle akıcı, MoE ve 7–8B modellerle kullanılabilir sohbet.
- Tekrarlanabilir benchmark tablosu.

## Dürüst sınırlar

Bu proje Pi 5'in fiziksel sınırları içinde çalışır:

- **Claude seviyesinde zeka beklemeyin.** Pi'ye sığan modeller 1–20B arasıdır. Zor akıl yürütme görevlerinde zayıf kalırlar.
- **Bellek bant genişliği tavanı (~17 GB/s, teorik tavan tahmini — Faz 1'de ölçülecek) yazılımla aşılamaz.** 8B Q4 (~4.5 GB) için teorik tavan yaklaşık 3–4 tok/s civarıdır.
- "Zeki ve hızlı" hissine en yakın yollar: MoE modeller (aktif parametre az) ve opsiyonel hibrit router.

## Durum

> **Ölçümler bekleniyor.** Pi 5'te gerçek ölçüm henüz yapılmadı. Aşağıdaki tablo Faz 1 tamamlandığında gerçek verilerle doldurulacaktır.

| Model | Quant | Thread | Context | pp tok/s | tg tok/s | RAM | Sıcaklık |
|-------|-------|--------|---------|----------|----------|-----|----------|
| — | — | — | — | ölçülmedi | ölçülmedi | ölçülmedi | ölçülmedi |

## Repo yapısı

```
pi5-llm-runtime/
├── runtime/     # llama.cpp native build scripti (Sıcaklık kontrollü, watchdog sarmallı ve -j 2 ile derler)
├── bench/       # Benchmark aracı (matris, tekrar, soğuma)
├── serve/       # systemd servisi, Web UI, OpenAI API, opsiyonel router
├── tune/        # Sistem ayarları (her biri ölçülür)
├── engine/      # Faz 3: Kendi NEON/dotprod çekirdeği
├── scripts/     # Yardımcı scriptler (sysinfo, smoke test)
├── results/     # Benchmark sonuçları (ham veri git dışı)
└── docs/        # Bulgular, tasarım, plan
```

## Kurulum

```bash
./install.sh --yes
```

Kurulum tamamlandıktan sonra servis otomatik başlamaz (yalnızca yerel erişim - 127.0.0.1 - varsayılan olarak ayarlıdır). LAN üzerinden bağlantı kurmak ve güvenli ağ modunu aktifleştirmek için:

```bash
./serve/setup_service.sh install /path/to/model.gguf --lan
```

Pi 5'inize telefondan veya ağınızdaki diğer cihazlardan nasıl bağlanacağınızı öğrenmek için [LAN Erişim Rehberi](docs/LAN-SERVE.md)'ni okuyunuz.
Otomatik başlatma (`systemctl enable`) ısı testi sonrasına kadar desteklenmez. Sağlık testinden sonra manuel olarak başlatın:

```bash
sudo systemctl start llama-server.service
```

Durumunu kontrol etmek için:
```bash
sudo systemctl status llama-server.service
```

Pi 5'i testlere hazırlamak ve kart güvenliği kuralları için: [Pi 5 Hazırlık ve Güvenlik Rehberi](docs/PI5-SETUP.md).
## Gizlilik notu (Router)

Opsiyonel hibrit router **varsayılan olarak kapalıdır**. Açıldığında, belirli istekler bulut API'ye (Anthropic Claude) yönlendirilebilir. Bu durumda:
- İstekler Anthropic sunucularına gönderilir.
- Kullanıcı bunu açıkça etkinleştirmelidir (opt-in).
- API anahtarı yalnızca ortam değişkeninden okunur, repoda saklanmaz.
- Ağ yoksa veya anahtar yoksa, sistem yerel modele düşer.

## Lisans

MIT — [LICENSE](LICENSE) dosyasına bakınız.

Upstream bağımlılıklar için: [THIRD_PARTY.md](THIRD_PARTY.md).

## Katkı

Bu repo şu an **private**'tır. Sahip: Emirhan Çalık.
Public'e çevirme ölçütleri için `docs/PLAN.md` sonuna bakınız.
