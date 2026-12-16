# Uygulama Planı: pi5-llm-runtime

Spec: `docs/superpowers/specs/2026-09-24-pi5-llm-runtime-design.md`
Bu plan spec'i uygulanabilir görevlere böler. Her görevin bitiş ölçütü vardır. Ölçütü sağlanmayan görev bitmiş sayılmaz.

Genel kurallar `AGENTS.md` içinde. Önce onu oku.

## Faz 0: Repo hazırlığı (Pi gerekmez)

- [x] **0.1 Ayrı git repo.** Bu klasör başka bir git reposunun çalışma alanı içinde. `git init` ile bu klasörü bağımsız repo yap. `git rev-parse --show-toplevel` çıktısı bu klasörü göstermeli. Remote: `git@github.com:EmirhanCalik/pi5-llm-runtime.git` (veya https). O reponun remote'u bu repoya eklenmemeli.
  - Bitiş: `git remote -v` yalnızca GitHub'ı gösterir.
- [x] **0.2 İskelet.** `runtime/ bench/ serve/ tune/ engine/ docs/ scripts/` klasörleri, her birinde kısa `README.md`. `.gitignore` (modeller `*.gguf`, `build/`, `results/raw/`, `.env`).
- [x] **0.3 LICENSE ve THIRD_PARTY.md.** Kendi lisansımız MIT (kullanıcı onayı ile). llama.cpp, BitNet, llama2.c, picolm için `LICENSE` dosyalarını upstream'den okuyup `THIRD_PARTY.md`'ye yaz. Lisansı okunmayan hiçbir koda dokunulmaz.
- [x] **0.4 README iskeleti.** Amaç, dürüst sınırlar (spec Bölüm 1), yapı, "Durum: ölçümler bekleniyor". Ölçülmemiş hiçbir rakam yazma.
- [x] **0.5 CI.** GitHub Actions: `shellcheck` (Bash), `ruff` (Python), Markdown link kontrolü. CI Pi'de çalışmaz, yalnızca statik kontrol.
- [x] **0.6 Issue şablonları ve milestone'lar.** Faz 1-4 milestone olarak; bu plandaki her görev issue olarak açılır. Etiketler: `needs-pi`, `no-pi`, `bench`, `serve`, `tune`, `engine`, `docs`.
  - Bitiş: GitHub'da 4 milestone ve görev başına issue görünür.

## Faz 1: Runtime ve benchmark (Pi gerekir)

- [x] **1.1 `runtime/build.sh`.** *(2026-12-16 Pi 5'te: iki varyant derlendi, ikinci çalıştırma 20 sn'de hatasız.)* llama.cpp'yi sabit bir commit'e pinler (`runtime/LLAMA_CPP_COMMIT`). İki build üretir: `baseline` (varsayılan cmake) ve `native` (`-DGGML_NATIVE=ON`). Idempotent, hata durumunda anlamlı mesaj.
  - Bitiş: temiz Pi OS'te `./runtime/build.sh` iki binary üretir, `llama-bench --help` çalışır.
- [x] **1.2 `scripts/sysinfo.sh`.** *(2026-12-16 Pi 5'te geçerli JSON.)* Pi OS sürümü, kernel, firmware, governor, soğutma, sıcaklık, throttle bayrağı (`vcgencmd get_throttled`), llama.cpp commit'i JSON olarak yazar.
- [ ] **1.3 `bench/run.py`.** Spec Bölüm 3'teki matris. `llama-bench` çıktısını toplar, 5 tekrar, soğuma bekleme, ilk koşu atılır, sıcaklık ve throttle kaydı, sonuç dosyasına `sysinfo` ekler.
  - Çıktı: `results/raw/*.json` (git'e girmez), `results/summary.csv` ve `results/SUMMARY.md` (git'e girer).
- [ ] **1.4 `bench/quality.py`.** `llama-perplexity` ve `bench/tasks/` altındaki sabit görev seti (soru-cevap, kısa kod, Türkçe özet). Görev seti repoda sürümlü.
- [x] **1.5 `bench/models.yaml`.** *(2026-12-16: 8 model, commit'e pinli URL, SHA256; indirme Pi'de doğrulandı.)* Model listesi: ad, kaynak URL, dosya boyutu, quantization. Boyut 16 GB'a sığmıyorsa `skip: too_large`. İndirme sırasında SHA256 doğrulanır.
- [ ] **1.6 İlk ölçüm turu.** Pi 5'te matris çalıştırılır. `docs/findings/01-baseline.md` yazılır: gerçek sayılar, sıcaklık, throttle oldu mu.
  - Bitiş: `SUMMARY.md` gerçek ölçümlerle dolu. README'deki "ölçümler bekleniyor" satırı tabloyla değişir.

## Faz 2: Ayar ve servis (Pi gerekir)

- [ ] **2.1 `tune/` betikleri.** Her ayar ayrı script, `apply` ve `revert` komutları var. Governor, aktif soğutma kontrolü, opsiyonel `arm_freq` (uyarıyla), zram etkisi, headless servis kapatma.
- [ ] **2.2 Ayar ölçümü.** Her ayar için önce/sonra benchmark. `docs/findings/02-tuning.md`: etkisi olmayan ayar repoya "önerilen" diye girmez.
- [x] **2.3 `serve/` systemd birimi.** *(2026-12-17 Pi 5'te: kurulum/kaldırma scripti, `Restart=on-failure`, `MemoryMax=14G`, `TasksMax=128`, `LimitNOFILE=4096` servis çalışırken etkin.)* `llama-server` servisi, kurulum ve kaldırma scripti, restart politikası, kaynak limitleri.
- [x] **2.4 Web UI ve API testi.** *(2026-12-16 Pi 5'te: `serve/smoke.sh` geçti, arayüz ve anahtarlı API ağdan doğrulandı.)* OpenAI uyumlu endpoint için `curl` ile duman testi (`scripts/smoke.sh`).
- [ ] **2.5 Router (opsiyonel, varsayılan kapalı).** *(2026-12-17: modül ve birim testleri var, yerel yol ve SDK'sız geri düşüş Pi'de çalıştı; bulut modeli `claude-haiku-5-5`. Ayrı servis olarak paketlenmedi, bulut yolu Pi'de denenmedi.)* Spec Bölüm 4. Ayrı küçük Python servisi, birim testleri (`no-pi`). Anahtar yalnızca ortam değişkeninden okunur. Bulut yolu README'de gizlilik uyarısı ile.
  - Bitiş: router kapalıyken sistem yalnızca yerel çalışır. Açıkken ağ yoksa yerel modele düşer (test var).
- [ ] **2.6 Tek komut kurulum.** *(2026-12-17: `./install.sh --yes --low-power` Pi'de mevcut kurulum üzerinde uçtan uca çalıştı, 141 sn. Temiz Pi OS'te denenmedi.)* `install.sh`: build, servis, model indirme (seçilebilir). Temiz Pi OS'te uçtan uca denenir.

## Faz 3: Kendi çekirdek (Pi gerekir, kısmen `no-pi`)

- [ ] **3.1 Çekirdek tasarım notu.** `docs/engine-design.md`: hedef (Q4_0 matvec, A76 `sdot`), referanslar (llama2.c, picolm), doğruluk testi stratejisi.
- [ ] **3.2 Referans matvec ve birim testleri (`no-pi`).** Taşınabilir C, x86'da da derlenir ve test edilir.
- [ ] **3.3 NEON/dotprod çekirdeği.** `#ifdef __ARM_FEATURE_DOTPROD`. Sonuç referansla eşleşmeli (belirlenen toleransla).
- [ ] **3.4 Mikro-benchmark.** Çekirdek tek başına, sonra llama.cpp'nin ilgili çekirdeği ile kıyas. Kaybediyorsak bunu yazarız.
- [ ] **3.5 BitNet sütunu.** BitNet'in ARM yolu aynı benchmark matrisine eklenir (lisans doğrulandıktan sonra).
- [ ] **3.6 `docs/findings/03-engine.md`.** Dürüst sonuç.

## Faz 4: Opsiyonel

- [ ] **4.1** T3 Gemstone (A53, 4 GB) üzerinde 1B model ölçümü.
- [ ] **4.2** ESP32 portu değerlendirmesi. Repo `esp32-llm` ile farkı yazıya dökülmeden başlanmaz.

## Public'e çevirme ölçütü

Aşağıdakilerin hepsi doğruysa repo public yapılır (karar Emirhan'ın):
- Faz 1 tamam, `SUMMARY.md` gerçek ölçümle dolu.
  - **Güncelleme (2026-12-17, Emirhan'ın kararı):** Resmi 27 W güç kaynağı uzun süre gelmeyecek. "Düşük güç profili" ile ölçüm denendi (3 A şarj aleti, 2 thread, `arm_freq=1500`, ısınmasız `llama-bench`), ancak Pi en küçük modelde (TinyLlama) bile kapandı; hiçbir benchmark sonucu yok. Bu yüzden repo **ölçümsüz** public yapılır: README'de benchmark "yapılamadı" olarak, gerekçesi `docs/findings/2026-12-pi5-first-run.md`'de kanıtıyla yazılıdır. Güç kaynağı gelince README'deki "Güç kaynağı gelince" adımlarıyla ölçüm eklenir.
- README tamam, kurulum Pi'de doğrulanmış.
- LICENSE ve THIRD_PARTY.md doğru.
- Repoda sır yok (`git log -p` ve `gh secret-scanning` benzeri tarama temiz).

## Devir teslim (Claude'a)

Emirhan işi Antigravity ile ilerletir. Bittiğinde Claude'a `docs/HANDOFF.md` içindeki kontrol listesi ile devredilir.
