# Zekâ Artırımı (*Intelligence Augmentation*) ve Centaur Modeli

> **Özet:** *"Algoritmalar tek başına adaptif bir rakibi yenemez."* Yüksek belirsizlik ve yüksek riskli istihbarat ortamlarında hedef, insanı döngüden çıkarmak değil; insan muhakemesini makine ölçeğiyle birleştiren **Centaur (İnsan + Makine)** modelini kurmaktır.

---

## 1. İki Farklı Otomasyon Felsefesi

Tarihsel olarak karar destek sistemleri iki zıt kutupta tasarlanmıştır:

- **Tam Otomasyon (*Artificial Intelligence / Black-Box*):** Ham veriyi içeri alır, tek bir skor veya karar üretir. Sabit kurallı ve düşük riskli problemlerde (spam filtresi, görsel etiketleme) mükemmeldir; ancak nadir görülen olaylarda (*black swan*), kasıtlı aldatmada ve hukuki/etik hesap verebilirlik gerektiren kararlarda kırılganlaşır.
- **Zekâ Artırımı (*Intelligence Augmentation / Centaur*):** Makineyi devasa hacimli veriyi indeksleme, ilişkilendirme, anomali tarama ve simülasyon üretmede kullanır; anlamlandırma, hipotez sınama ve nihai karar sorumluluğunu insan analistte tutar.

| Özellik | Geleneksel BI / Raporlama | Tam Otonom Kara Kutu | IA Centaur Platformu |
| :--- | :--- | :--- | :--- |
| **İnsan Rolü** | Pasif okuyucu | Sistem izleyici / acil durdurucu | Aktif hipotez kurucu ve onaylayıcı |
| **Makine Rolü** | SQL toplulaştırma ve grafik çizimi | Kararı doğrudan yürütme | Füzyon, korelasyon, öneri ve simülasyon |
| **Açıklanabilirlik** | Yüksek (deterministik sorgu) | Düşük (gizli ağırlıklar) | Yüksek (kanıt zinciri + veri soyu) |
| **Hata Modu** | Eksik/geç bilgi | Sessiz ve sistematik yanlış karar | Bilişsel aşırı güven (*automation bias*) |
| **Adaptif Rakip Direnci** | Zayıf | Orta (eğitim dağılımı dışı kırılır) | Güçlü (bağlam + sezgi + ölçek) |
| **Hesap Verebilirlik** | İş birimi | Belirsiz | Açık ve denetlenebilir (imzalı onay) |

---

## 2. Analitik Bilişsel Önyargılar ve Yazılım Tasarımı

İyi bir istihbarat arayüzü yalnızca hızlı değil, **analisti kendi bilişsel önyargılarına karşı koruyan** bir araçtır:

1. **Doğrulama Önyargısı (*Confirmation Bias*):** Analist, ilk fikrini destekleyen kanıtları aramaya meyillidir.
   - *Mimari karşı önlem:* **Alternatif Hipotez Analizi (ACH)** matrisi — her kanıtın tüm rakip hipotezlerle tutarlılığı (`+`, `0`, `-`) aynı anda puanlanır ve en az *çürütülen* hipotez öne çıkarılır.
2. **Çıpalama (*Anchoring*):** İlk görülen rapor veya skor sonraki tüm değerlendirmeyi büker.
   - *Mimari karşı önlem:* Ham kaynağın güvenilirliği, güncelliği ve çelişen gözlemler arayüzde ana skorla eşit görsel ağırlıkta gösterilir.
3. **Bulunabilirlik Heuristiği (*Availability Bias*):** Yakın zamanda yaşanan çarpıcı bir olayın olasılığı abartılır.
   - *Mimari karşı önlem:* Temel oran (*base rate*) istatistikleri ve uzun dönem zaman serisi karşılaştırması doğrudan inceleme paneline gömülür.
4. **Otomasyon Önyargısı (*Automation Bias*):** Kullanıcının model çıktısını sorgulamadan onaylaması.
   - *Mimari karşı önlem:* Onay ekranları sadece *"Evet/Hayır"* düğmesi içermez; modelin **hangi kanıtlara dayandığını**, **hangi verileri görmediğini** (yetki kısıtı veya eksiklik) ve **eylemin tersine çevrilebilirlik derecesini** zorunlu olarak sunar.

---

## 3. OODA Döngüsü ve Çoklu Görünüm Senkronizasyonu

Centaur modelinin operasyonel ritmi, **OODA (Observe–Orient–Decide–Act)** döngüsünü kısaltmak ve *Orient* (yönelim) aşamasında derinliği korumaktır:

```mermaid
flowchart LR
    O["Observe (Gözlemle)\nTüm Kaynaklı Veri Akışı"] --> R["Orient (Yönelim - Centaur Çekirdeği)\nGraf + Harita + Zaman Çizelgesi + ACH"]
    R --> D["Decide (Karar Ver)\nWhat-If Simülasyonu ve HITL Onay"]
    D --> A["Act (Uygula)\nKurallı Ontoloji Aksiyonu"]
    A -->|"Yeni Etki / Geri Bildirim"| O
```

Modern analist çalışma ortamında üç temel görünüm birbirine **canlı ve çift yönlü** bağlıdır (*linked views*):

- **Bağlantı Grafı (*Link Graph*):** "Kim kiminle, hangi ilişki ve hangi güven skoruyla bağlı?"
- **Coğrafi Katman (*Geospatial / GIS*):** "Nerede, hangi kapsama alanında ve hangi rota boyunca hareket ediyor?"
- **Zaman Çizelgesi (*Timeline*):** "Hangi sırayla, hangi eşzamanlılık veya gecikme ile gerçekleşti?"

Bir görünümde seçilen bir küme veya zaman penceresi, diğer iki görünümü milisaniyeler içinde filtreler. Böylece analist **varlık → mekân → zaman** üçgenindeki örüntüleri bilişsel yük olmadan görür.

---

## 4. İnsan-Makine Görev Paylaşımı Matrisi

| İşlev | Makine Üstünlüğü | İnsan Üstünlüğü |
| :--- | :--- | :--- |
| **Milyonlarca olayda varlık eşleştirme** | Yüksek (milisaniye / bloklama) | Düşük |
| **Sınır durum (*edge case*) çözümleme** | Orta (belirsizlik uyarısı üretir) | Yüksek (bağlamsal yargı) |
| **Sürekli nöbet ve anomali uyarısı** | Yüksek (yorulma yok) | Düşük (dikkat düşüşü) |
| **Kasıtlı aldatma (*deception*) tespiti** | Düşük-Orta | Yüksek (niyet okuma) |
| **Etki simülasyonu (*what-if* tarama)** | Yüksek (çoklu senaryo) | Düşük |
| **Orantılılık, etik ve stratejik onay** | Yok (sorumluluk devredilemez) | Tek yetkili |

---

## 5. Çıkarım: Ajan Çağında IA İlkesini Korumak

Üretken yapay zekâ ve araç kullanan ajanların devreye girmesiyle birlikte Centaur felsefesi ortadan kalkmamış, aksine **daha kritik** hale gelmiştir. LLM tabanlı bir ajan, analistin yerine karar veren bir otorite değil; hipotez taslağı hazırlayan, veri sorgulayan, çelişkileri işaretleyen ve simülasyonu insan onayına sunan **yüksek hızlı bir kurmay yardımcısı** olarak konumlandırılmalıdır (bkz. [03-future-horizon/02-ai-fde-and-evals.md](../03-future-horizon/02-ai-fde-and-evals.md)).
