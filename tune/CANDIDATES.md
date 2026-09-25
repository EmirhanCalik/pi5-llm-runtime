# Aday Ayarlar ve Deneyler (CANDIDATES)

Bu belge, Raspberry Pi 5 (16 GB) üzerinde LLaMA tabanlı modellerin performansını artırmak için test edilecek potansiyel yapılandırma ve parametreleri listeler. Tüm değerler ve etkiler "ölçülmedi" durumundadır ve fiziksel cihaz geldiğinde güncellenecektir.

## ⚠️ Yasak / Kapsam Dışı Ayarlar
Aşağıdaki donanımsal müdahaleler, kartın sağlığını tehlikeye atma riskinden dolayı **Kapsam Dışı ve Yasak** olarak belirlenmiştir:
- **Overclock (Aşırı Hız Aşırtma)**: `arm_freq` ve GPU frekans artırımları YASAKTIR.
- **Overvoltage (Yüksek Voltaj)**: `over_voltage` müdahaleleri YASAKTIR.
- **Boot/Firmware/EEPROM Değişiklikleri**: Kritik bir ihtiyaç olmadığı sürece dokunulmayacaktır.

---

## Ölçülecek Aday Ayarlar (Ölçülmedi)

### 1. Thread Sayısı (3 vs 4)
* **Hipotez**: Pi 5'in 4 çekirdeği tam yükte aşırı ısınıp throttle yiyebilir veya arka plan işlemleri (OS, servisler, termal watchdog) ile çakışabilir. 3 thread bırakmak, daha kararlı ve yüksek bir ortalama performans sunabilir.
* **Nasıl Ölçülür**: `llama-bench -m model.gguf -t 3 -p 512 -n 128` vs `llama-bench -m model.gguf -t 4 ...`
* **Geri Alma**: Parametreyi orijinal değerine (`-t 4`) çevirmek yeterlidir.
* **Risk**: Sadece hız düşüşü, donanımsal risk yok.

### 2. Flash Attention (`-fa`)
* **Hipotez**: Flash Attention, bellek bant genişliği darboğazını azaltarak özellikle uzun bağlamlarda (context) tok/s üretim hızını artırır.
* **Nasıl Ölçülür**: `llama-bench -m model.gguf -fa -p 512 -n 128`
* **Geri Alma**: Komuttan `-fa` bayrağı kaldırılır.
* **Risk**: Uyumsuz modelde patlama, sistem çökmez.

### 3. KV Cache Nicemleme (`--cache-type-k`, `--cache-type-v`)
* **Hipotez**: KV Cache'i q8_0 veya q4_0 gibi daha düşük hassasiyetlere sıkıştırmak bellek okuma/yazma hızını artırır ve bellek tüketimini (özellikle uzun contextlerde) düşürür.
* **Nasıl Ölçülür**: `llama-bench -m model.gguf -ctk q8_0 -ctv q8_0 -p 512 -n 128`
* **Geri Alma**: Komuttan bayrakları kaldırarak varsayılan (f16) döndürülür.
* **Risk**: Çıktı kalitesinde düşüş (Perplexity artışı), performans riski yok.

### 4. `--no-mmap` ve `--mlock`
* **Hipotez**: `mmap` devre dışı bırakılıp tüm modelin RAM'e pinlenmesi (mlock) IO beklemelerini önleyebilir ve Linux'un sayfa yönetim yükünü alarak token üretimini pürüzsüzleştirebilir.
* **Nasıl Ölçülür**: `llama-bench -m model.gguf --no-mmap --mlock -p 512 -n 128`
* **Geri Alma**: Bayrakları kaldırıp mmap/varsayılan sayfalama davranışına dönmek.
* **Risk**: OOM (Out of Memory) sebebiyle işletim sisteminin süreci öldürmesi (OOM Killer).

### 5. Batch ve Ubatch Ayarları (`-b`, `-ub`)
* **Hipotez**: Komut istemi (prompt) işleme (prefill) aşamasında mikro-batch boyutunu donanımın L2/L3 cache boyutuna en uygun hale getirmek (ör. 512 yerine 256) ön işleme hızını optimize edebilir.
* **Nasıl Ölçülür**: `llama-bench -m model.gguf -b 256 -ub 256 -p 512 -n 0`
* **Geri Alma**: Varsayılan değer olan 512'ye bırakmak.
* **Risk**: Düşük risk.

### 6. Nicemleme (Quantization) Formatları (Q4_0 vs Q4_K_M vs MXFP4)
* **Hipotez**: Q4_0 en hızlı matematiksel işlemlerden birini sunarken, K-quants (Q4_K_M) kalite odaklıdır. ARM üzerinde MXFP4 desteği eğer sağlanabiliyorsa çok daha hızlı ve bellekte verimli olabilir.
* **Nasıl Ölçülür**: Aynı modelin farklı GGUF varyasyonlarıyla `bench/run.py --only <model>` çalıştırılarak.
* **Geri Alma**: Eski modeli/quantizasyonu kullanmak.
* **Risk**: Düşük risk, model indirilecek alan (disk kullanımı).

### 7. MoE vs Yoğun (Dense) Model
* **Hipotez**: Küçük MoE (Mixture of Experts) modelleri (örneğin Qwen-MoE veya benzerleri), her token için yalnızca küçük bir parametre setini (expert) çalıştırdığından, benzer boyuttaki yoğun modellere göre daha az RAM bant genişliği kullanır ve daha hızlıdır.
* **Nasıl Ölçülür**: `bench/run.py` matrisinde MoE modeli ekleyip karşılaştırmak.
* **Geri Alma**: Yok.
* **Risk**: Disk alanı, MoE uyumluluğu.

### 8. Speculative Decoding (Taslak Model)
* **Hipotez**: Çok küçük bir "taslak (draft)" modeli (ör. 0.5B) tokenleri önden tahmin edip büyük hedeflenen modelin bunları topluca onaylamasıyla üretim hızında (n_gen) büyük artış sağlanabilir.
* **Nasıl Ölçülür**: `llama-cli -m hedeflenen.gguf -md taslak.gguf -n 128 ...` (bench için `llama-bench` yerine `quality.py` veya özel skript gerektirebilir).
* **Geri Alma**: `-md` (model draft) parametresi kaldırılır.
* **Risk**: VRAM/RAM darboğazı (2 model aynı anda bellekte).

### 9. CPU Governor = Performance
* **Hipotez**: CPU frekans ölçeklendirmesini "ondemand" yerine "performance" yapmak, ani token üretim isteklerinde işlemcinin uyanma/frekans artırma gecikmesini ortadan kaldırarak T/s'yi artırır.
* **Nasıl Ölçülür**: `tune/governor.sh performance` çalıştırılıp `bench/run.py` ile ölçülür.
* **Geri Alma**: `tune/governor.sh ondemand` ile eski haline döndürülür.
* **Risk**: Boşta (idle) sıcaklık artışı, artan güç tüketimi. Kart 80 °C eşiğine daha hızlı ulaşabilir. Watchdog tarafından korunacaktır.
