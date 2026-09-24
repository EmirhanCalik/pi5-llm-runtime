# runtime/

llama.cpp'yi Raspberry Pi 5 (Cortex-A76) için native flag'lerle derleyen build scripti.

- Fork yok; sabit commit'e pinli.
- İki build üretir: `baseline` (varsayılan cmake) ve `native` (`-DGGML_NATIVE=ON`).
- Script idempotent ve hata durumunda anlamlı mesaj verir.

Detay: `../docs/superpowers/specs/2026-09-24-pi5-llm-runtime-design.md` Bölüm 2.
