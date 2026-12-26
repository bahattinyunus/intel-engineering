# İleri Konuşlandırılmış Mühendislik (*Forward Deployed Engineering*) Doktrini

> **Özet:** Yüksek güvenlikli, parçalı ve sürekli değişen operasyonel ortamlarda klasik *"yazılımı uzaktan geliştir, lisansı sat, müşteri entegre etsin"* modeli başarısız olur. Bunun yerine sahaya inen küçük, yüksek otonomili mühendislik hücreleri **operasyonel değeri günler içinde üretir** ve çözümleri çekirdek platforma geri kazandırır.

---

## 1. Klasik SaaS ve Danışmanlık Modelleri Neden Tıkanır?

Kurumsal ve istihbarat odaklı ortamlarda şu dört engel standart ürün teslimatını kilitler:

1. **Kirli ve Belgelenmemiş Veri:** Şemalar güncel değildir, aynı varlık beş farklı sistemde farklı kimliklerle geçer, kritik iş kuralları dokümanda değil kıdemli personelin zihnindedir.
2. **Güvenlik ve Erişim Duvarları:** Gerçek veri kapalı ağdadır (*air-gapped* / yüksek sınıflandırmalı). Müşterinin gerçek veri yapısını görmeden uzaktan tasarlanan çözümler sahada çalışmaz.
3. **Değişen Operasyonel Öncelikler:** 18 aylık şelale (*waterfall*) gereksinim belgesi imzalandığı gün sahadaki tehdit veya tedarik krizinin biçimi çoktan değişmiştir.
4. **Kurumsal Direnç:** Sahadaki personel, günlük işini yavaşlatan veya kendi dilini konuşmayan arayüzleri reddeder (*shelfware*).

---

## 2. İki Rollü Saha Hücresi: Delta (FDE) ve Echo (Stratejist)

Bu engelleri aşan klasik yapı, birbirini tamamlayan iki rolden oluşan küçük çekirdek hücredir:

| Boyut | Saha Mühendisi — **Delta (FDE)** | Dağıtım Stratejisti — **Echo** |
| :--- | :--- | :--- |
| **Temel Soru** | *"Bu sistemi sahadaki gerçek veriyle nasıl çalıştırırız?"* | *"Hangi operasyonel problem çözülmeli ve başarı nasıl ölçülür?"* |
| **Arka Plan** | Sistem mühendisliği, veri boru hattı, dağıtık mimari, güvenlik | Alan uzmanlığı (operasyon, lojistik, finans, savunma, tıp) |
| **Günlük Çıktı** | Üretim kalitesinde *pipeline*, ontoloji şeması, entegrasyon, ajan/UI | Problem çerçevesi, karar akışı haritası, kullanıcı benimsemesi |
| **İletişim Odağı** | Çekirdek platform ekipleri ve yerel BT/güvenlik yöneticileri | Komutanlar, operasyon liderleri ve son kullanıcı analistler |
| **Kritik Risk** | Yanlış problemi mükemmel kodlamak | Teknik kısıtları görmezden gelip uygulanamaz sözler vermek |

> **Temel prensip:** Delta ve Echo tek bir ekip olarak yan yana çalışır. Karar alıcının yanında geçirilen bir gün, aylarca süren gereksinim toplantılarının yerine geçer.

---

## 3. Saha Odaklı Ürünleşme (*Field-Driven Productization*) Döngüsü

İleri konuşlandırılmış modelin en büyük tuzağı, **her müşteriye sıfırdan özel yazılım yazan bir danışmanlık şirketine (*bespoke consulting trap*)** dönüşmektir. Bunun tek ilacı disiplinli bir ürünleşme döngüsüdür:

```mermaid
flowchart TD
    S["1. Saha Krizi / Darboğaz\nGerçek Veri ve Zaman Baskısı"] --> P["2. Hızlı Prototip (Günler)\nDelta + Echo Çekirdek Hücresi"]
    P --> O["3. Operasyonel Doğrulama\nÖlçülebilir Karar Hızı / Doğruluk Kazancı"]
    O --> A{"4. Soyutlama Kapısı\nBirden Fazla Kuruma Uygun mu?"}
    A -->|"Evet (Genelleştirilebilir)"| C["5. Çekirdek Platform Modülü\nYeniden Kullanılabilir Bileşen + Test + Güvenlik"]
    A -->|"Hayır (Kuruma Özel)"| K["İzole Konfigürasyon / Şema Katmanı\nÇekirdek Kodu Kirletmez"]
    C -->|"Bir Sonraki Saha Görevi"| S
```

### Özel Danışmanlık Tuzağından Kaçınma Kuralları

1. **Çekirdek vs Konfigürasyon Ayrımı:** Kuruma özel iş kuralları çekirdek kaynak koduna değil, deklaratif **ontoloji şeması**, **politika (Rego/ABAC)** ve **akış tanımlarına** yazılır.
2. **Genelleme Eşiği ("Kural 3"):** Bir saha bileşeni ikinci kez talep edildiğinde dikkatle izlenir; üçüncü farklı sahada ihtiyaç doğduğunda zorunlu olarak çekirdek platforma soyutlanır.
3. **Çift Yönlü Mühendislik Akışı:** Saha mühendisleri çekirdek ürün yol haritasını doğrudan etkiler; çekirdek ekip ise düzenli aralıklarla saha ziyaretleri yaparak gerçek kullanım sürtünmesini yerinde görür.
4. **Hızlı *Decommission*:** Kullanılmayan veya operasyonel metrik üretmeyen bir prototip açıkça kapatılır; bakım borcu biriktirilmez.

---

## 4. Çekirdek KPI'lar: Teslimat Değil, Sonuç

Klasik entegrasyon projeleri *"teslim edilen ekran sayısı"* veya *"harcanan adam-gün"* üzerinden ölçülür. FDE modeli ise **operasyonel çıktı** ölçer:

- **İlk Değer Süresi (*Time-to-First-Value*):** Canlı veriden ilk anlamlı operasyonel ekrana ulaşma süresi (hedef: haftalar yerine günler).
- **Karar Çevrim Süresi:** Olayın algılanması ile onaylı aksiyon arasındaki toplam gecikmenin azalma oranı.
- **Manuel Birleştirme Tasarrufu:** Analistlerin elektronik tablo ve PDF birleştirmeden kurtardığı saat/hafta.
- **Yeniden Kullanım Oranı:** Yeni bir saha kurulumunda mevcut çekirdek modüllerin yüzdesi.

---

## 5. Geleceğe Köprü: İnsandan `AI-FDE`'ye

FDE doktrininin bir sonraki evrimi, şema eşleme, veri dönüşümü, hata teşhisi ve ontoloji güncelleme gibi tekrarlı saha mühendisliği işlerinin **izole sandbox ortamında çalışan yapay zekâ mühendis ajanları (`AI-FDE`)** ile desteklenmesidir. Bu geçiş, insan Delta/Echo hücrelerinin çok daha yüksek karmaşıklıktaki karar ve yönetişim problemlerine odaklanmasını sağlar (bkz. [03-future-horizon/02-ai-fde-and-evals.md](../03-future-horizon/02-ai-fde-and-evals.md)).
