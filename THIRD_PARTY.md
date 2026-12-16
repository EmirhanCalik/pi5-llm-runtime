# Third-Party Licenses

Bu proje aşağıdaki açık kaynak projelerden yararlanmaktadır.
Her projenin lisansı upstream repo'dan okunarak doğrulanmıştır.

---

## llama.cpp

- **Repo:** https://github.com/ggerganov/llama.cpp
- **Lisans:** MIT
- **Copyright:** Copyright (c) 2023-2026 The ggml authors
- **Kullanım:** runtime/ altında sabit commit'e pinli olarak derlenir. Fork yapılmaz, kaynak kodu repoya dahil edilmez.
- **Lisans kaynağı:** https://github.com/ggerganov/llama.cpp/blob/master/LICENSE
- **Doğrulama tarihi:** 2026-09-24

---

## BitNet

- **Repo:** https://github.com/microsoft/BitNet
- **Lisans:** MIT
- **Copyright:** Copyright (c) Microsoft Corporation
- **Kullanım:** Faz 3'te BitNet ternary model desteği için referans olarak kullanılır. Kod doğrudan alınmaz, yalnızca API ve mimari referans.
- **Lisans kaynağı:** https://github.com/microsoft/BitNet/blob/main/LICENSE
- **Doğrulama tarihi:** 2026-09-24

---

## llama2.c

- **Repo:** https://github.com/karpathy/llama2.c
- **Lisans:** MIT
- **Copyright:** Copyright (c) 2023 Andrej Karpathy
- **Kullanım:** engine/ altındaki kendi çekirdeğimiz için referans mimari olarak kullanılır. Kod doğrudan kopyalanmaz.
- **Lisans kaynağı:** https://github.com/karpathy/llama2.c/blob/master/LICENSE
- **Doğrulama tarihi:** 2026-09-24

---

## picolm (RightNow-AI)

- **Repo:** https://github.com/RightNow-AI/picolm
- **Lisans:** MIT
- **Copyright:** Copyright (c) 2025 PicoLLM Contributors
- **Kullanım:** engine/ altındaki kendi çekirdeğimiz için referans olarak incelenir. Kod doğrudan kopyalanmaz.
- **Lisans kaynağı:** https://github.com/RightNow-AI/picolm (MIT olarak belirtilmiş)
- **Doğrulama tarihi:** 2026-09-24
- **Not:** "picolm" adlı birden fazla repo mevcut. Spec'teki referans bu repo veya benzeri MIT lisanslı bir implementasyon ise kullanılabilir. Lisanssız repolardan (ör. Labeeb2339/picolm) kod alınmaz, AGENTS.md kuralı gereği yalnızca fikir kaynağı olabilir.

---

## Alice's Adventures in Wonderland (by Lewis Carroll)

- **Kaynak:** Project Gutenberg (https://www.gutenberg.org/ebooks/11)
- **Lisans:** Public Domain (Türkiye ve ABD telif yasalarına göre kamu malı)
- **Kullanım:** `bench/data/ppl_text.txt` olarak `llama-perplexity` testi için sabit bir sentetik metin yerine gerçek doğal dil verisi sağlamak amacıyla kullanılır.
- **Doğrulama tarihi:** 2026-09-25

---

## p-e-w/heretic

- **Repo:** https://github.com/p-e-w/heretic
- **Lisans:** AGPL-3.0
- **Kullanım:** Sadece `docs/OPTIONAL-MODELS.md` içinde belgelendirme amaçlı referans. 
- **Not:** KOD KULLANILMIYOR. Sadece güvenlik hizalamasını (alignment) tartışmak için bir referans olarak eklenmiştir. Repoya herhangi bir kod kopyalanmamıştır (AGPL bulaşmasını önlemek için).

---

## Benchmark modelleri (`bench/models.yaml`)

Model ağırlıkları repoya dahil edilmez (`*.gguf` gitignore'da); `scripts/download_model.py` ile Hugging Face'ten indirilip SHA256 ile doğrulanır. Lisanslar 2026-12-16'da model kartlarından ve LICENSE dosyalarından okundu.

| Model | Kaynak | Lisans | Lisans kaynağı |
|---|---|---|---|
| TinyLlama-1.1B-Chat-v1.0 | TheBloke/TinyLlama-1.1B-Chat-v1.0-GGUF | Apache-2.0 | model kartı |
| Ling-3.0-tiny | inclusionAI/Ling-3.0-tiny-GGUF | MIT | model kartı (`license: mit`) |
| Gemma 4 E4B (QAT Q4_0) | google/gemma-4-E4B-it-qat-q4_0-gguf | Apache-2.0 | https://ai.google.dev/gemma/docs/gemma_4_license |
| Gemma 4 26B-A4B | unsloth/gemma-4-26B-A4B-it-GGUF (google/gemma-4-26B-A4B-it) | Apache-2.0 | https://ai.google.dev/gemma/docs/gemma_4_license |
| Qwen3.6-35B-A3B | unsloth/Qwen3.6-35B-A3B-GGUF (Qwen/Qwen3.6-35B-A3B) | Apache-2.0 | Qwen/Qwen3.6-35B-A3B LICENSE |
| gpt-oss-20b | ggml-org/gpt-oss-20b-GGUF (openai/gpt-oss-20b) | Apache-2.0 | openai/gpt-oss-20b LICENSE |
| LFM2.5-8B-A1B | LiquidAI/LFM2.5-8B-A1B-GGUF | LFM Open License v1.0 | LiquidAI/LFM2.5-8B-A1B LICENSE |
| LFM2.5-24B-A2B | LiquidAI/LFM2.5-24B-A2B-GGUF | LFM Open License v1.0 | LiquidAI/LFM2.5-24B-A2B LICENSE |

- **LFM Open License v1.0 açık kaynak lisansı değildir.** Kişisel kullanım ve araştırma serbest. Ticari kullanım hakkı, yıllık geliri 10 milyon ABD dolarını aşan kuruluşlar için verilmez (Bölüm 4-5). Bu repo yalnızca ölçüm için indirir, ağırlıkları dağıtmaz.

---

## Genel kurallar

- Yukarıdaki projelerden hiçbirinin kaynak kodu bu repoya dahil edilmez (fork yok).
- llama.cpp sabit commit'e pinli olarak derlenir, binary kullanılır.
- Lisansı okunamamış veya belirsiz olan hiçbir koda dokunulmaz.
- Düşük yıldızlı ve lisansız repolardan kod alınmaz, yalnızca fikir kaynağı olarak kullanılır.
