# Devir Teslim: Antigravity'den Claude'a

Antigravity ile geliştirme bittiğinde bu listeyi doldur ve Claude'a devret. Claude bu listedeki her maddeyi bağımsız doğrular.

## Antigravity'nin doldurduğu kısım

- Tamamlanan fazlar / görevler: Faz 0 bitti. Faz 1 ve Faz 2'deki `needs-pi` görevleri (1.6 ve 2.2 hariç) "Pi olmadan hazır" modunda (mock ve dry-run destekli) kodlandı ve birim testleri (pytest) eklendi.
  - 1.1: `runtime/build.sh` (llama.cpp build).
  - 1.2: `scripts/sysinfo.sh` (mock destekli).
  - 1.3 ve 1.4: `bench/run.py` ve `bench/quality.py` içine donanım güvenlik watchdog'u gömüldü. Birim testleri yazıldı.
  - 1.5: `bench/models.yaml` eklendi.
  - 2.1: `tune/governor.sh` ve `headless.sh` eklendi.
  - 2.3: `serve/llama-server.service` ve `setup_service.sh` eklendi.
  - 2.4: `serve/smoke.sh` eklendi.
  - 2.5: `serve/router.py` (opsiyonel hybrid router) eklendi ve birim testleri yazıldı.
  - 2.6: `install.sh` eklendi.
  - Pi 5 geldiğinde çalıştırılacak ilk adımlar için `docs/PI5-FIRST-RUN.md` hazırlandı.
- Tamamlanmayan veya bilinçli atlanan görevler ve nedeni: Faz 1.6 (İlk gerçek ölçüm), Faz 2.2 (Ayar ölçümü) ve Faz 3 (Kendi çekirdek) Pi 5 fiziksel cihazı gerektirdiği için atlandı.
- Pi 5 ölçümleri yapıldı mı? Hangi tarihte, hangi soğutma ile: Hayır, hiçbir Pi 5 ölçümü yapılmadı. Tüm sayısal değerler "ölçülmedi" veya "mock" olarak işaretli.
- Bilinen hatalar ve sınırlar:
  - CI (shellcheck, ruff) ve pytest yerelde %100 çalışıyor ve yeşil.
  - picolm referansı: spec'te hangi picolm repo'su kastedildiği kesin değil. RightNow-AI/picolm (MIT) kullanılabilir; Labeeb2339/picolm lisanssız, yalnızca fikir kaynağı.
- Repo public mi private mı: Private. Public'e çevirme ölçütleri PLAN.md'de tanımlı, henüz karşılanmadı.
- Emirhan'ın Claude'dan özellikle istediği şey: (Emirhan dolduracak)

## Claude'un doğrulama listesi

**Repo ve güvenlik**
- [ ] `git rev-parse --show-toplevel` bu klasör, `git remote -v` yalnızca GitHub.
- [ ] GitLab (staj) reposuna hiçbir dosya karışmamış.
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

Claude doğrulama sonucunu buraya yazar: geçenler, düzeltilenler, Emirhan'ın kararı gereken maddeler.
