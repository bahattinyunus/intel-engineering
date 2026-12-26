# Finansal Dolandırıcılık Analizinden Tüm Kaynaklı İstihbarata

> **Özet:** Modern istihbarat yazılım mimarileri klasik bir kurumsal raporlama ürünü olarak doğmadı; ödeme sistemlerindeki **adaptif rakiplere** karşı geliştirilen graf tabanlı örüntü tanıma tekniklerinin heterojen saha ve istihbarat verilerine uyarlanmasıyla ortaya çıktı.

---

## 1. Statik Kural Motorlarının Çöküşü

Geleneksel iş yazılımları ve erken dönem güvenlik sistemleri, **bilinen tehditleri** yakalayan sabit `IF-THEN` kurallarına dayanır:

- *"Tek seferde 10.000 birim üzeri işlem"*
- *"Kara listedeki tekil IP adresinden giriş"*
- *"Aynı gün içinde farklı ülkelerden iki erişim"*

Bu yaklaşım **statik hatalar** için etkilidir; ancak **adaptif rakipler** (organize dolandırıcılık ağları, siber aktörler, paravan tedarik zincirleri) kural eşiğini hızla öğrenir ve davranışlarını eşik altında kalacak biçimde parçalara böler (*structuring / smurfing*).

| Kısıt | Statik Kural Motoru | Graf Tabanlı Anomali Yaklaşımı |
| :--- | :--- | :--- |
| **Gözlem Birimi** | Tekil satır / tekil olay | Varlıklar ve çok-atlamalı (*multi-hop*) ilişkiler |
| **Adaptif Direnç** | Eşik altı parçalamaya karşı kör | Davranışsal topoloji ve ortak kümeleme ile yakalama |
| **Yanlış Pozitif Oranı** | Yüksek (bağlam eksikliği) | Düşük (tarihsel normal ve komşuluk bağlamı) |
| **Zaman Boyutu** | Sabit pencere toplamı | Sıra, gecikme, ritim ve eşzamanlılık (*burst*) analizi |
| **İnsan Geri Bildirimi** | Kural listesini manuel yama | Etiketlenmiş alt graflar ve iteratif model güncelleme |

---

## 2. Graf Topolojisi ve Çekirdek Algoritmalar

Ödeme ağlarında dolandırıcı kümelerini yakalamak için geliştirilen başlıca graf yöntemleri, doğrudan istihbarat problemlerine taşınır:

1. **Çok-Atlamalı Gezinme (*Multi-Hop Traversal*):** İki görünürde ilişkisiz varlık arasındaki 2–5 adımlık gizli köprüleri (ortak telefon, ortak depo, ortak aracı hesap, ortak röle düğümü) ortaya çıkarır.
2. **Merkezilik Ölçümleri (*Centrality*):**
   - *Degree Centrality*: Yoğun iletişim/işlem hacmine sahip düğümleri işaretler.
   - *Betweenness Centrality*: Farklı hücreler arasında köprü görevi gören kritik aracıları tespit eder.
   - *PageRank / Personalized PageRank*: Bilinen şüpheli tohumlardan (*seed entities*) risk skorunu ağ boyunca yayar.
3. **Topluluk Tespiti (*Community Detection*):** Louvain / Leiden gibi modülarite tabanlı algoritmalar, normal ağ akışından yoğun iç bağlantılarla ayrışan kapalı kümeleri izole eder.
4. **Zamansal Anomali (*Temporal Motif Mining*):** Olağan etkileşim ritminin ani bozulması, eşzamanlı sessizlik (*communication blackout*) veya belirli bir olaydan hemen önce oluşan üçgen kapanışları tespit edilir.
5. **Özdeşlik Kesişimi (*Co-occurrence & Co-travel*):** Farklı kaynaklardan gelen zaman-mekân izlerinin (sinyal, görüntü, lojistik kayıt) tekrarlı çakışmalarını olasılıksal olarak puanlar.

---

## 3. Paralellik: Finansal Anomali Grafından Çok Kaynaklı İstihbarat Grafına

```mermaid
flowchart LR
    subgraph FIN["Finansal Dolandırıcılık Domaini (FININT)"]
        F1["Kart / Hesap"] -->|"Transfer (Tutar, Zaman)"| F2["Aracı Hesap"]
        F2 -->|"Parçalama (Structuring)"| F3["Ortak Cihaz / IP"]
        F3 -->|"Hızlı Çıkış"| F4["Çekim Noktası"]
    end

    subgraph INTEL["Tüm Kaynaklı İstihbarat Domaini"]
        I1["SIGINT / RF İzi"] -->|"Kimlik Çakışması"| I2["Birleşik Varlık (Entity)"]
        I3["IMINT / EO-SAR"] -->|"Zaman-Mekân Eşleşme"| I2
        I4["OSINT / Açık Kayıt"] -->|"İlişki / Mülkiyet"| I2
        I5["HUMINT Raporu"] -->|"Güven Skorlu Beyan"| I2
    end

    FIN ==>|"Algoritmik Transfer (Graf + Zaman + Olasılık)"| INTEL
```

Her iki alanda da temel matematiksel problem aynıdır: **Yüksek gürültülü, kasıtlı olarak gizlenmiş (*adversarial*), heterojen ve eksik gözlemlerden anlamlı varlıkları ve niyet ilişkilerini çıkarmak.**

---

## 4. Çok Kaynaklı (All-Source) Füzyonun Ek Zorlukları

Finansal veriler görece temiz ve yapılandırılmıştır (ISO 8583, SWIFT, çift taraflı muhasebe kayıtları). İstihbarat ortamı ise beş ek zorluk getirir:

| İstihbarat Disiplini | Tipik Veri Biçimi | Başlıca Gürültü / Belirsizlik Kaynağı |
| :--- | :--- | :--- |
| **SIGINT** | RF frekansları, çağrı metadata, zaman damgaları | Çoklu yansıma, kimlik taklidi (*spoofing*), eksik kapsama |
| **IMINT** | EO/IR, SAR, tam hareketli video (FMV) | Bulut örtüsü, gölge, düşük çözünürlük, açısal bozulma |
| **OSINT** | Haber, sosyal medya, şirket/gemi/hava aracı sicilleri | Dezenformasyon, bot ağları, gecikmeli güncelleme |
| **HUMINT** | Serbest metin saha raporları, mülakat özetleri | Kaynak güvenilirliği, bilişsel önyargı, çeviri kaybı |
| **FININT** | İşlem kayıtları, fatura, tedarik zinciri beyanları | Paravan şirketler, kripto karıştırıcılar, kayıt boşlukları |

Bu nedenle finans dünyasından alınan graf motoruna üç yeni mimari katman eklenmesi zorunlu hale gelmiştir:

1. **Kaynak Güvenilirliği ve Veri Soyu (*Source Reliability & Lineage*):** Her iddia/kenar, hangi ham gözlemden türetildiği ve kaynağın güven derecesiyle birlikte saklanır.
2. **Çift-Zamanlılık (*Bi-Temporal Modeling*):** Olayın gerçek dünyada gerçekleştiği an (`valid_time`) ile sisteme kaydedildiği an (`transaction_time`) ayrıştırılır.
3. **Sınıflandırma ve Kompartman Etiketleri (*Security Markings*):** Farklı kaynakların birleştirilmesi sırasında en yüksek gizlilik seviyesinin korunması garanti altına alınır (bkz. [02-architecture-and-stack/05-security-and-governance.md](../02-architecture-and-stack/05-security-and-governance.md)).

---

## 5. Temel Mühendislik Çıkarımları

- **Şemadan önce veri akışı değil, belirsizliğe dayanıklı ontoloji:** Tek bir "mutlak doğru" satırı yerine birbiriyle çelişebilen çoklu gözlemleri (*assertions*) ve güven aralıklarını taşıyabilen bir veri modeli kurulmalıdır.
- **Erken redüksiyondan kaçınmak:** Ham veriyi kaba özetlere indirgemek, sonradan ortaya çıkacak bir bağlantının keşfedilmesini engeller; ham olaylar değiştirilemez biçimde saklanmalıdır.
- **İnsan muhakemesi hâlâ merkezde:** Algoritmalar gürültüyü 1000× daraltır; ancak bağlam dışı istisnaların ve stratejik aldatmanın (*deception*) yorumlanması insan analistle tamamlanır (devamı: [02-intelligence-augmentation.md](02-intelligence-augmentation.md)).
