# AGENTS.md: pi5-llm-runtime için ajan kuralları

Bu dosya Antigravity dahil herhangi bir kodlama ajanı içindir. Önce bunu, sonra `docs/PLAN.md` ve spec'i oku.

## Proje

Raspberry Pi 5 (16 GB) için LLM **çalıştırma katmanı**: runtime, benchmark, servis, sistem ayarı. Model eğitimi yok. Sahip: Emirhan Çalık. Repo: `EmirhanCalik/pi5-llm-runtime` (başta private).

## Kesin kurallar

1. **Uydurma rakam yok.** README, docs veya commit mesajında yer alan her tok/s, sıcaklık, hız artışı Pi 5'te ölçülmüş olmalı. Ölçülmemişse "ölçülmedi" yaz. Web'den okunan rakamlar sonuç değil, yalnızca beklentidir.
2. **Sahte aktivite yok.** Boş commit, geriye tarihli commit, katkı grafiğini şişirme yasak. Yalnızca gerçek iş, anlamlı ve küçük commit'ler.
3. **Lisans.** Bir upstream koda dokunmadan önce LICENSE dosyasını oku ve `THIRD_PARTY.md`'ye yaz. Lisansı okunamayan kod kullanılmaz. Düşük yıldızlı ve lisansız repolardan kod alınmaz, yalnızca fikir.
4. **Sır yok.** API anahtarı, token, `.env` commit edilmez. Router anahtarı yalnızca ortam değişkeninden okunur.
5. **Ayrı git repo.** Bu klasör başka bir git reposunun çalışma alanı içinde durur. Önce Plan Görev 0.1'i yap. Hiçbir şeyi o reponun remote'una push etme.
6. **Onaysız dışarıya açma yok.** Repoyu public yapma, release yayınlama, dış servise veri gönderme: Emirhan onaylamadan yapılmaz.
7. **Kanıtsız ayar yok.** `tune/` altına eklenen her ayar önce/sonra ölçümü ve etkisi ile gelir. Etkisi yoksa eklenmez.
8. **Pi'ye dokunmadan önce sor.** Pi 5 başka işler için de paylaşımlı kullanılıyor. Kendi microSD/NVMe'sinden boot edilir. Diğer kullanıcıların kurulumunu değiştirme.

## Çalışma şekli

- Görevleri `docs/PLAN.md` sırasıyla yap. Bitiş ölçütü sağlanmadan kutuyu işaretleme.
- `needs-pi` etiketli işler için Pi erişimi yoksa dur ve Emirhan'a yaz. Tahminle sonuç üretme.
- Commit mesajı: `tip: kısa açıklama` (feat, fix, docs, bench, tune, ci, chore). Tek konu, tek commit.
- Kod: C/C++ çekirdek, Bash ve Python script. Bash için `shellcheck`, Python için `ruff` temiz olmalı.
- Script'ler idempotent olmalı ve hata durumunda anlamlı mesaj vermeli. `tune/` için `revert` zorunlu.
- Her fazın sonunda `docs/findings/` altına gerçek bulguları yaz.
- Sorun çıkarsa (ör. model sığmıyor, throttle) gizleme, bulguya yaz.

## Bitirince

`docs/HANDOFF.md` içindeki kontrol listesini doldur, sonra Emirhan Claude'a devreder.

## Dil

Belge ve commit açıklamaları Türkçe veya İngilizce olabilir, tek dosyada tutarlı ol. Kod, değişken ve komut adları İngilizce.
