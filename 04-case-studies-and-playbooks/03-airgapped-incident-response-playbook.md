# Vaka Oyun Kitabı 03: *Air-Gapped* Olay Müdahalesi ve Adli İnceleme

> **Senaryo:** İnternet bağlantısı olmayan (DDIL / *air-gapped*) bir saha kümesinde başarısız bir sürüm dağıtımı, imzasız imaj girişimi veya denetim izi bütünlük uyarısı tespit edildiğinde izlenecek standart müdahale prosedürü.

---

## 1. Triyaj Matrisi

| Belirti | İlk Şüphe | Otomatik Güvenlik Tepkisi |
| :--- | :--- | :--- |
| Admission webhook reddi | İmzasız / digest'i uyuşmayan OCI imajı | Konteyner başlatılmaz; güvenlik alarmı |
| Canary hata oranı artışı | Yeni sürüm / şema uyumsuzluğu | Önceki imzalı sürüme otomatik *rollback* |
| `verify_integrity() == False` | Denetim defterinde kurcalama / disk bozulması | WORM yedeği ile karşılaştırma, oturum kilidi |
| Anormal bellek/ağ davranışı | Kalıcı sızma şüphesi | Şüpheli düğümü izole et + *node cycling* |

---

## 2. Müdahale Kontrol Listesi (7 Adım)

1. **İzolasyon ve Dış Bağlantı Doğrulama:** Veri diyotunun ve ağ arayüzlerinin beklendiği gibi kapalı olduğunu doğrula.
2. **Son Kararlı İmzalı Duruma Dönüş:** `ArgoCD / Flux` üzerinden önceki SLSA/Cosign doğrulamalı imzalı sürüme sabitle (*pin*).
3. **Kriptografik Denetim Zinciri Kontrolü:** SHA-256 hash zincirini son mühürlü WORM başlığıyla karşılaştır; kırılma indeksini (`index`) ve `prev_hash` sapmasını kaydet.
4. **Çift-Zamanlı Rekonstrüksiyon:** Etkilenen nesneleri `get_object_as_of()` ile olay öncesi ve sonrası karşılaştır; hangi kullanıcı veya ajanın hangi araç çağrısını yaptığını belirle.
5. **Kimlik Rotasyonu:** SPIFFE/SPIRE kısa ömürlü sertifikalarını ve etkilenen servis hesaplarını anında yenile.
6. **Temiz Düğüm Yenileme (*Node Cycling*):** Durumsuz düğümleri canlıda yamamak yerine sıfırdan değişmez (*immutable*) temiz imajla yeniden oluştur.
7. **Sınıflandırmadan Arındırılmış Raporlama:** Dış mühendislik ekibine iletilecek hata özetinden tüm hassas payload alanlarını temizle ve insan incelemesinden geçir.
