# Bulgular: tune/ Script Testleri (2026-09-26)

## Test Kapsamı

### governor.sh
- **--dry-run apply:** Çalıştırıldı, çıktıda `performance` ve `scaling_governor` geçiyor. ✅
- **--dry-run revert:** Çalıştırıldı, çıktıda `governor.orig` durum dosyası referansı var. ✅
- **Argüman doğrulama:** Argüman verilmezse veya `--yes` action olmadan kullanılırsa hata veriyor. ✅
- **İdempotent apply:** Dry-run'da iki kez apply çağrıldığında aynı çıktı üretiliyor. ✅

### headless.sh
- **--dry-run apply:** `multi-user.target` hedefi gösteriliyor. ✅
- **--dry-run revert:** `graphical.target` hedefi gösteriliyor. ✅
- **Argüman doğrulama:** Argüman verilmezse hata veriyor. ✅
- **İdempotent apply:** Dry-run'da iki kez apply çağrıldığında aynı çıktı üretiliyor. ✅

## Test Edilemeyen Davranışlar (Pi'de doğrulanacak)

### governor.sh gerçek apply/revert
- **Neden test edilemedi:** Script doğrudan `/sys/devices/system/cpu/cpu*/cpufreq/scaling_governor`'a yazıyor (`echo ... | sudo tee ...`). Hedef dizini ortam değişkeni ile almıyor, dolayısıyla sahte bir sysfs dizinine yönlendirmek mümkün değil. Ayrıca `sudo` gerektirir.
- **Nasıl test edilebilir:** Script'e `SYSFS_ROOT` ortam değişkeni eklenebilir (varsayılan `/sys`). Bu sayede `SYSFS_ROOT=$tmpdir` ile sahte dizin test edilir. Ancak bu değişiklik performans scriptinin karmaşıklığını artırır ve gereksiz olabilir — Pi'de gerçek doğrulama tercih edilir.
- **Pi'de yapılacak doğrulama:**
  1. `bash tune/governor.sh apply --yes` → `/sys/.../scaling_governor` dosyalarında `performance` yazıyor mu?
  2. `/var/lib/pi5-llm/governor.orig` dosyası oluşturuldu mu, eski değer (muhtemelen `ondemand`) doğru kaydedildi mi?
  3. `bash tune/governor.sh revert --yes` → governor eski değerine döndü mü?
  4. Durum dosyası yokken `revert` çağrılınca `ondemand` varsayılanı mı uygulanıyor (uyarı mesajı veriyor)?

### headless.sh gerçek apply/revert
- **Neden test edilemedi:** `systemctl set-default` komutu gerçek systemd gerektirir. CI runner'da headless mod test edilemez.
- **Pi'de yapılacak doğrulama:**
  1. `bash tune/headless.sh apply --yes` → `systemctl get-default` çıktısı `multi-user.target` mi?
  2. Reboot sonrası masaüstü kapalı mı?
  3. `bash tune/headless.sh revert --yes` → `graphical.target` geri geldi mi?
