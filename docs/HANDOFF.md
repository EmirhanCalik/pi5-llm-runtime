# Devir Teslim: Antigravity'den Claude'a

Antigravity ile geliştirme bittiğinde bu listeyi doldur ve Claude'a devret. Claude bu listedeki her maddeyi bağımsız doğrular.

## Antigravity'nin doldurduğu kısım

- Tamamlanan fazlar / görevler: Faz 0 tamamen tamamlandı (0.1–0.6). Detay:
  - 0.1: git init ile bağımsız repo. Remote yalnızca GitHub (https://github.com/EmirhanCalik/pi5-llm-runtime).
  - 0.2: İskelet yapı (runtime/, bench/, serve/, tune/, engine/, scripts/, results/, docs/findings/). Her birinde README.md. .gitignore mevcut.
  - 0.3: MIT LICENSE (taslak). THIRD_PARTY.md: llama.cpp (MIT), BitNet (MIT), llama2.c (MIT), picolm/RightNow-AI (MIT) — tümü upstream'den 2026-09-24 tarihinde doğrulandı.
  - 0.4: README.md — dürüst sınırlar, "ölçümler bekleniyor" durumu, gizlilik notu. Uydurma rakam yok.
  - 0.5: GitHub Actions CI — shellcheck, ruff, markdown-link-check.
  - 0.6: 4 milestone, 7 label, 24 issue GitHub'da oluşturuldu. Faz 0 issue'ları kapatıldı.
- Tamamlanmayan veya bilinçli atlanan görevler ve nedeni: Faz 1–3 henüz başlanmadı. Faz 1 tamamı needs-pi etiketli (1.5 hariç). Pi 5 erişimi olmadan ilerlenemez.
- Pi 5 ölçümleri yapıldı mı? Hangi tarihte, hangi soğutma ile: Hayır, hiçbir Pi 5 ölçümü yapılmadı. Tüm sayısal değerler "ölçülmedi" olarak işaretli.
- Bilinen hatalar ve sınırlar:
  - CI henüz çalıştırılıp doğrulanmadı (push sonrası GitHub Actions ilk çalışmayı bekliyor).
  - picolm referansı: spec'te hangi picolm repo'su kastedildiği kesin değil. RightNow-AI/picolm (MIT) kullanılabilir; Labeeb2339/picolm lisanssız, yalnızca fikir kaynağı.
  - Windows'ta CRLF uyarıları mevcut; fonksiyonelliği etkilemiyor.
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
