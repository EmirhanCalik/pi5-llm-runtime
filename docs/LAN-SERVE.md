# LAN (Yerel Ağ) Üzerinden Servis Erişimi

Bu belge, Pi 5 üzerinde çalışan `llama-server` servisine aynı ağdaki (telefon, PC vb.) cihazlardan nasıl erişileceğini açıklar. 

## Önemli Güvenlik Uyarıları

> [!WARNING]
> **Pi Cihazı Hakkında:** Bu Raspberry Pi 5 takımdaki diğer üyeler tarafından ihale işleri için de ortak kullanılmaktadır. 
> - Cihazı ortak bir ağda herkese açık hale getirmeden önce takım üyelerine sorun.
> - Gerekirse `ufw` kullanarak yalnızca kendi cihazlarınızın IP adreslerine izin verin (örneğin: `sudo ufw allow from 192.168.1.50 to any port 8080`).

> [!CAUTION]
> **Port Açma Yasaktır:** Modemden port açarak servisi dış internete açmak **kesinlikle yasaktır**. Eğer internet üzerinden veya farklı bir konumdan erişim gerekiyorsa **Tailscale** gibi bir VPN çözümü kullanılması önerilir.

> [!NOTE]
> **Otomatik Başlatma:** Servisin sistemle birlikte otomatik başlatılması (`systemctl enable`), ancak Faz 1.6 ölçümleri tamamlanıp ısı testleri tamamen geçildikten sonra aktif edilecektir. Şu an için sadece el ile başlatılmalıdır.

## 1. Kurulum ve Başlatma

Servisi LAN modunda kurmak için aşağıdaki komutu kullanın. Bu mod seçildiğinde, sistem otomatik olarak güvenli bir API anahtarı oluşturur.

```bash
./serve/setup_service.sh install /path/to/model.gguf --lan --yes
# Resmi 27 W güç kaynağı yoksa --low-power ekleyin (2 thread, açılışta ısınma yok).
# Kurulumdan hemen sonra başlatmak için --start ekleyin. --start açılışta otomatik başlatmayı açmaz;
# bunun için ayrıca --enable gerekir.
```

**Kurulum Yolları:** Kurulum scripti `llama-server`, `thermal_watch.sh` ve modeli `/opt/pi5-llm-runtime` dizinine kopyalar. `pi5llm` kullanıcısı modele sadece okunur erişime sahiptir. Sistem servis dosyaları `/etc/systemd/system/` dizinine yerleştirilir.

Ekranda size bir kerelik gösterilecek olan **API Anahtarını** mutlaka kaydedin. Kaybederseniz Pi'de `sudo cat /etc/pi5-llm/server.env` ile görebilirsiniz.

Ardından servisi başlatın:
```bash
sudo systemctl start pi5-llm-thermal-watch.service llama-server.service
```

## 2. Pi'nin IP Adresini Bulma

Pi'nin yerel ağdaki IP adresini öğrenmek için şu komutu çalıştırın:
```bash
hostname -I
```
Genellikle `192.168.x.x` gibi bir IP adresi dönecektir (örneğin `192.168.1.100`).

## 3. Telefondan veya PC'den Bağlanma

Servis çalıştıktan sonra, yerel ağınıza bağlı herhangi bir tarayıcıdan bağlanabilirsiniz.

1. Tarayıcı adres çubuğuna şunu yazın:
   `http://<pi-ip>:8080` (Örnek: `http://192.168.1.100:8080`)
2. Not: 2026-12-16'da Pi 5'te doğrulandı (TinyLlama, `--lan --low-power`): laptoptan hem kablolu hem Wi-Fi adresinden arayüz sayfası 200 döndü; `/v1/models` anahtarsız ve yanlış anahtarla 401, doğru anahtarla 200 verdi; anahtarlı bir sohbet isteği cevaplandı. Arayüz sayfası anahtarsız da açılır (yalnızca statik dosyalar), sohbet çağrıları anahtar ister. Gerçek bir telefon tarayıcısında henüz denenmedi.
3. API ile korunmuş olduğu için işlem yapmadan önce anahtarı girmelisiniz:
   - Arayüzdeki **"API Key"** veya **"Authorization"** alanını bulun.
   - Kurulum sırasında ekranda gösterilen anahtarı (örneğin `Bearer <API_KEY>` veya sadece `<API_KEY>`) ilgili alana girin.
4. Artık yerel ağdan modelle güvenle iletişim kurabilirsiniz.
