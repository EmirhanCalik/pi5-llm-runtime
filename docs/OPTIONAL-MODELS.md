# Alternatif Modeller ve Güvenlik Hizalaması (Heretic)

Pi 5 üzerinde test edilecek modeller genellikle Hugging Face üzerinde GGUF formatında bulunan modellerdir. Ancak bazı modellerde bulunan katı red (refusal) davranışları (sistemin basit soruları dahi cevaplamayı reddetmesi) kalite sorunlarına yol açabilir.

## p-e-w/heretic Hakkında

[p-e-w/heretic](https://github.com/p-e-w/heretic), açık kaynak ağırlıklarına (weights) sahip modellerin güvenlik hizalamasını (alignment) doğrudan ağırlıklara müdahale ederek (orthogonal projection) kaldıran bir araçtır. 

- **Lisans:** AGPL-3.0
- **Çalışma Ortamı:** PyTorch ve güçlü GPU'lar gerektirir. Pi üzerinde **çalışmaz**.
- **Kullanım Yöntemi:** Bu araç, güçlü bir makinede çalıştırılıp ağırlıklardan hizalama vektörü çıkarıldıktan sonra model tekrar kaydedilir. Elde edilen modelsiz GGUF'a çevrilip Pi'de çalıştırılabilir.

> [!WARNING]
> **Önemli Uyarılar:**
> - **Red Davranışı Kalkar:** Model artık zararlı olabilecek içerikleri reddetmeyecektir. Ağdaki başkaları (özellikle ortak ağda) bu modele erişirse istenmeyen kullanımlar olabilir. Sorumluluk kullanıcıya aittir.
> - **Kalite Kaybı İhtimali:** Ağırlıklara müdahale, modelin temel dil yeteneklerinde bozulmalara yol açabilir. Perplexity ölçümü yapılmadan (Faz 1.6/2.2) varsayılan model olarak değerlendirilmeyecektir.
> - **Lisans Riski:** Heretic'in kendi kodu (AGPL-3.0) bu repoya kopyalanmamalıdır, sadece bir referans olarak belirtilmiştir.

## Hugging Face Durumu: p-e-w/gpt-oss-20b-heretic

Hugging Face API üzerinden yapılan kontrole göre şu an için `p-e-w/gpt-oss-20b-heretic` modelinin hazır bir **GGUF sürümü bulunmamaktadır** (sadece `safetensors` formatında parçalı dosyalar bulunmaktadır). 

GGUF formatında hazır bir sürüm bulunmadığı için model şu anda `bench/models.yaml` dosyasına eklenmemiştir. Pi 5 ölçümleri (Faz 1.6) tamamlandıktan sonra eğer GGUF formatına çevrilirse, bu model performansı ve perplexity'si açısından tekrar değerlendirilecektir.
