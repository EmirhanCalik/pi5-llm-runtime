# Devir Teslim: Antigravity'den Claude'a

Antigravity ile geliştirme bittiğinde bu listeyi doldur ve Claude'a devret. Claude bu listedeki her maddeyi bağımsız doğrular.

## Antigravity'nin doldurduğu kısım

- Tamamlanan fazlar / görevler: 
  - Faz 0: Tamamlandı. Repo altyapısı, lisans, README hazır.
  - CI ve Testler: GitHub Actions (shellcheck, ruff, pytest) kuruldu ve %100 yeşil. (Madde 1-4,9,11 çözüldü)
  - Watchdog (bench/thermal_guard.py): **GERÇEK**. Fail-closed mantığıyla kodlandı, Pi'de donanım sensörü okunamazsa veya sıcaklık 85°C'yi geçerse anında abort eder. `os.killpg` kullanır. `vcgencmd`'nin mock hali sadece `--dry-run` ve pytest'lerde çalışır. Ancak gerçek Pi'de henüz test BİLİNMİYOR.
  - Faz 1.1: `runtime/build.sh` **GERÇEK**. llama.cpp (v0.5.0, 40-char hash doğrulamasıyla) derler. Derleme watchdog ve ısı denetimi altındadır (-j 2). Pi'de denenmedi.
  - Faz 1.3/1.4/1.5: `bench/run.py` **GERÇEK**. `--threads` ve `--ctx` bayraklarıyla matris (çoklu) ölçüm yapıp ayrıştırır. `--dry-run` ASLA `SUMMARY.md` dosyasını ezmez (temp'e yazar) ve sahte DRY-RUN satırları otomatik seçime katılmaz. `llama-bench` her kombinasyon için ayrı olarak ısınma destekli `-r 5` (tekrarlı) çalışır. Kısmi abort durumunda veriler korunur. Pi'de çalıştırılmadı.
  - Faz 2.1: `tune/governor.sh` ve `headless.sh` **GERÇEK**. Orjinal durumu kaydedip geri yükler. `tune/CANDIDATES.md` listesi hazırlandı (aday ayarlar ve ölçüm planları belirlendi). Pi'de denenmedi.
  - Faz 2.3/2.4/2.6: `scripts/download_model.py` **GERÇEK**, python ile argparse kullanarak model indirir ve SHA256 doğrular. Servis (llama-server ve thermal-watch), `pi5llm` adlı güvenli kullanıcı ile oluşturulup `/opt/pi5-llm-runtime` yoluna kopyalanır. `thermal-watch` servisi `llama-server` ile birbirine bağımlıdır (BindsTo/Requires) ve beraber kalkıp kapanırlar. Kurulum `setup_service.sh` ile yapılır (varsayılan 127.0.0.1; `--lan` ile API anahtarı üretir). Pi'de denenmedi.
  - Faz 2.5: `serve/router.py` **GERÇEK**. Yerel llama-server ve Anthropic API'ye istek atan kod eklendi. Testleri mock ile çalışıyor. Pi'de denenmedi.
- Tamamlanmayan veya bilinçli atlanan görevler ve nedeni: 
  - Faz 1.6 (İlk gerçek ölçüm), Faz 2.2 (Ayar ölçümü) ve Faz 3 (Kendi çekirdek) Pi 5 fiziksel cihazı gerektirdiği için bilinçli atlandı.
- Pi 5 ölçümleri yapıldı mı? Hangi tarihte, hangi soğutma ile: Hayır, hiçbir Pi 5 ölçümü yapılmadı. Tüm sayısal değerler (varsa) sadece script'lerin dummy çıktıları veya `ölçülmedi` etiketlidir. Gerçek rakamlar sıfırdan ölçülecek.
- Bilinen hatalar ve sınırlar:
  - Yazılan scriptlerin hiçbiri fiziksel bir Pi 5 üzerinde henüz çalıştırılmadı. Mantık ve kod yapısı olarak (x86 üzerinde) pytest ve dry-run'lardan geçti.
  - picolm referansı: spec'te kastedilen repo RightNow-AI/picolm (MIT) olarak varsayıldı.
- Repo public mi private mı: Private. Public'e çevirme ölçütleri PLAN.md'de tanımlı, henüz karşılanmadı.
- Emirhan'ın Claude'dan özellikle istediği şey: (Emirhan dolduracak)

## Claude'un doğrulama listesi

**Repo ve güvenlik**
- [ ] `git rev-parse --show-toplevel` bu klasör, `git remote -v` yalnızca GitHub.
- [ ] Üst klasördeki diğer git reposuna hiçbir dosya karışmamış.
- [ ] `git log -p` içinde sır yok (anahtar, token, `.env`).
- [ ] Commit geçmişi gerçek: boş veya geriye tarihli commit yok.
- [ ] `.gitignore` modelleri ve ham sonuçları dışarıda tutuyor.

**Lisans**
- [ ] `LICENSE` var. `THIRD_PARTY.md` her upstream için lisansı doğru yazıyor.
- [ ] Lisansı belirsiz kod repoya girmemiş.

**Doğruluk**
- [ ] README ve docs'taki her rakamın `results/` altında ham dayanağı var.
- [ ] Web'den kopyalanmış rakam sonuç diye yazılmamış.
- [ ] "Zeki ve hızlı" iddiaları spec Bölüm 1'deki sınırlarla çelişmiyor.
- [ ] Router gizlilik uyarısı README'de var, varsayılan kapalı.

**Çalışırlık**
- [ ] CI yeşil (`shellcheck`, `ruff`, link kontrolü).
- [ ] `runtime/build.sh` ve `install.sh` temiz Pi OS'te (veya kanıtlı log ile) çalışıyor.
- [ ] `scripts/smoke.sh` geçiyor.
- [ ] `tune/` her ayar için `revert` çalışıyor.
- [ ] `engine/` testleri referansla eşleşiyor, kaybettiği kıyaslar dürüstçe yazılmış.

**Görünüm**
- [ ] README: amaç, sınırlar, tablo, kurulum, diyagram.
- [ ] Milestone ve issue'lar plana uyuyor, kapananlar gerçekten bitmiş.
- [ ] Public'e çevirme ölçütü (PLAN.md sonu) sağlanıyor.

## Sonuç

Claude bağımsız incelemesi (2026-09-25, Pi'siz kod aşaması):

- **Geçenler:** repo yalnızca GitHub remote'una bağlı, geçmişte sır yok (regex taraması), commit geçmişi gerçek, CI yeşil, thermal_guard fail-closed + süreç grubu kill + timeout, build.sh pin (40 hex), servis izleyiciye BindsTo ile bağlı, API anahtarı env dosyasında, llama-bench komutları sabit sürümde doğrulandı.
- **İnceleme sırasında düzeltilenler:** quality.py kırık import ve mock, llama-bench `-c`, JSON şeması, CANDIDATES.md geçersiz bayraklar, dry-run sahte rakamı SUMMARY'ye yazması, tüm matrisin tek çağrıda koşması, test'in gerçek results/ klasörünü ezmesi, servis izleyicisinin kurulmaması.
- **Henüz doğrulanmadı (Pi gerekir):** build.sh, run.py gerçek ölçüm, quality.py çıktı ayrıştırma, setup_service.sh (ldd, izinler, BindsTo), thermal_watch.sh gerçek vcgencmd ile, tune/ scriptleri. Hiçbir tok/s değeri yok.
- **Emirhan'ın kararı gereken:** repoyu public yapma (öneri: Pi ölçümü sonrası), heretic'li modelin eklenmesi, resmi 27 W adaptör alımı, LAN servisinin otomatik başlatılması (ısı testi sonrası).
- **x86 entegrasyon testi (run 36191462877):** Doğruladı: llama.cpp bayrakları, llama-bench JSON şeması, run.py ve quality.py akışı, API anahtarı (401/200), smoke.sh, watchdog abort+process-group kill. Doğrulamadı: hız, sıcaklık, gerçek vcgencmd, ARM davranışı, Pi'de systemd, ldd, UI asset indirmesi, `-md` bayrağı.

- **ARM derleme (QEMU, `integration-arm.yml`):** yalnızca derleme/bağlama kanıtı, hız/ısı değil. QEMU CPU'su Pi 5'ten farklı (SVE2, i8mm, bf16 açıyor), bu yüzden `GGML_NATIVE=ON` çıktısı Pi 5 ikilisi sayılmaz. Matris: `baseline` ve `a76` (armv8.2-a+dotprod+fp16), dört hedef (bench, perplexity, completion, server), `ldd` ile eksik kütüphane kontrolü. Pi'de native derlemenin gerçek CPU bayrakları ilk `build.sh` çıktısında (`Adding CPU backend variant`) ve `lscpu` ile elle doğrulanır.
  - Sonuç: run 36251918063, iki varyant da başarılı; dört hedef aarch64 ELF, ldd'de eksik kütüphane yok. a76 derlemesi `-march=armv8.2-a+dotprod+fp16` ile (SVE/i8mm/bf16 yok). Pi'de çalıştırma ve hız ölçülmedi.
