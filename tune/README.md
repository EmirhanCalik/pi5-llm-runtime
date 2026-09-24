# tune/

Sistem ayarları. Her ayar ayrı script, `apply` ve `revert` komutları var.

Adaylar:
- CPU governor `performance`
- Aktif soğutma (throttle önleme)
- Overclock (`arm_freq`) — yalnızca soğutma varsa, opt-in
- Bellek: zram/swap etkisi, sayfa boyutu, THP
- Headless servis kapatma

Kural: kanıtsız ayar eklenmez. Her ayar önce/sonra ölçümü ile gelir.

Detay: spec Bölüm 5.
