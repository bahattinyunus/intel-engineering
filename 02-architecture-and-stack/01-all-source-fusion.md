# Tüm Kaynaklı Veri Füzyonu (*All-Source Fusion*) ve Varlık Çözümleme

> **Özet:** Tüm kaynaklı füzyon; yapılandırılmış (SQL/ERP), yarı-yapılandırılmış (JSON/AIS/ADS-B) ve yapılandırılmamış (EO/SAR, RF, PDF, serbest metin) akışları **çift-zamanlı**, **izlenebilir** ve **geri alınabilir** tek bir operasyonel bilgi grafına dönüştürme sürecidir.

---

## 1. Heterojen Veri Kaynakları ve Alım (*Ingestion*) Desenleri

| Kaynak Türü | Örnek Biçimler | Gecikme Hedefi | Tipik Açık Kaynak Alım Yolu |
| :--- | :--- | :--- | :--- |
| **Kurumsal Kayıt (ERP/SQL)** | PostgreSQL, CDC log, CSV, Parquet | Dakika – Saat | Debezium, Airflow, Spark / DuckDB |
| **Deniz/Hava Telemetrisi** | AIS, ADS-B, radar iz mesajları | Milisaniye – Saniye | Redpanda / Kafka + Apache Flink |
| **Coğrafi Katman (GIS)** | GeoJSON, GeoParquet, raster COG, vektör tile | Saniye – Gün | PostGIS, GDAL, TiTiler |
| **Sinyal ve Sensör Akışı** | RF metadata, IoT telemetri, MQTT | Milisaniye – Saniye | EMQX / Redpanda + Flink |
| **Görüntü / Video (IMINT)** | EO/SAR çerçeveleri, FMV (KLV metadata) | Saniye – Dakika | MinIO (S3) + uç çıkarım olay akışı |
| **Doküman ve Açık Kaynak** | PDF, HTML, e-posta, saha raporu | Saniye – Saat | OCR/Parser + Qdrant / OpenSearch |

---

## 2. JDL Veri Füzyonu Referans Modeli (Seviye 0–4)

Akademik ve savunma mühendisliğinde yaygın kabul gören **JDL (Joint Directors of Laboratories)** veri füzyonu modeli, boru hattının olgunluk seviyelerini net biçimde ayırır:

| Seviye | Adı | Çekirdek Soru | Tipik Çıktı |
| :--- | :--- | :--- | :--- |
| **Seviye 0** | *Signal / Sub-Object Assessment* | Ham sinyalde anlamlı bir iz var mı? | Gürültüsü azaltılmış tespit (*detection*) |
| **Seviye 1** | *Object Refinement* | Bu iz hangi tekil varlığa ait, konumu/hızı ne? | Birleşik varlık izi (*fused track*) |
| **Seviye 2** | *Situation Assessment* | Varlıklar arasındaki ilişkiler ve düzen ne? | Bağlantı grafı, formasyon, anomali |
| **Seviye 3** | *Impact / Threat Assessment* | Mevcut durumun olası sonucu veya riski ne? | Senaryo tahmini, risk/etki skoru |
| **Seviye 4** | *Process Refinement* | Eksik bilgiyi kapatmak için hangi sensör/kaynak yönlendirilmeli? | Sensör görevlendirme (*tipping & cueing*) |

> Modern bir istihbarat mühendisliği platformu, Seviye 0–1 işlemlerini boru hattında otomatikleştirir; Seviye 2–3'ü **Ontoloji + Centaur** katmanında işler; Seviye 4'ü ise **HITL/HOTL** kapılı görevlendirme döngüsüne bağlar (bkz. [03-future-horizon/03-autonomous-sensor-grid.md](../03-future-horizon/03-autonomous-sensor-grid.md)).

---

## 3. Uçtan Uca Füzyon Boru Hattı

```mermaid
flowchart TD
    SRC["Ham Kaynaklar\nERP / AIS / ADS-B / RF / EO-SAR / PDF"] --> RAW["Bronze Katmanı (Immutable Raw)\nMinIO + Apache Iceberg"]
    RAW --> NORM["Normalizasyon & Şema Doğrulama\nZaman (UTC) / Koordinat (WGS84) / Birim"]
    NORM --> ER["Varlık Çözümleme (Entity Resolution)\nBloklama + Fellegi-Sunter + Graf Kümeleme"]
    ER --> GOLD["Silver/Gold Çift-Zamanlı Tablolar\nLineage + Security Marking (LUB)"]
    GOLD --> ONT["Ontoloji Sıcak İndeks\nGraf + Arama + Vektör"]
    ER -.->|"Belirsiz Eşleşme (Review Queue)"| HITL["İnsan Doğrulama / Ayırma (Unmerge)"]
    HITL -.->|"Geri Bildirim"| ER
```

---

## 4. Varlık Çözümleme (*Entity Resolution*)

Aynı gerçek dünya nesnesi farklı kaynaklarda farklı biçimlerde görünür (`"MV-KARADENIZ"`, `"M/V Kara Deniz"`, `IMO:9876543`, `MMSI:271000123`, bir saha raporunda `"kuzey limandaki mavi şilep"`).

### Aşama 1: Bloklama (*Blocking*)
Her kaydı her kayıtla karşılaştırmak $O(N^2)$ karmaşıklık üretir. Bloklama anahtarları (ör. ülke kodu + fonetik önek, H3 coğrafi hücresi, zaman penceresi, *locality-sensitive hashing*) aday çift sayısını %99+ oranında daraltır.

### Aşama 2: Deterministik vs Olasılıksal Eşleştirme
- **Deterministik:** Benzersiz ve güvenilir anahtar eşitliği (IMO, ICAO24, seri no, kriptografik kimlik).
- **Olasılıksal (Fellegi-Sunter):** Her öznitelik çifti için eşleşme olasılığı $m_i$ ve tesadüfi eşleşme olasılığı $u_i$ üzerinden log-olabilirlik ağırlığı hesaplanır:
  $$w_i = \log_2 \frac{m_i}{u_i} \quad (\text{eşleşme}), \qquad w_i = \log_2 \frac{1 - m_i}{1 - u_i} \quad (\text{uyumsuzluk})$$
  Toplam skor iki eşikle ($\tau_{\text{low}}, \tau_{\text{high}}$) üç bölgeye ayrılır:
  1. `skor >= tau_high` → **Otomatik Birleştirme (*Auto-Merge*)**
  2. `tau_low < skor < tau_high` → **İnsan İnceleme Kuyruğu (*Clerical Review*)**
  3. `skor <= tau_low` → **Ayrı Tut (*Non-Match*)**

### Aşama 3: Fonetik ve Bulanık Metin Karşılaştırması
- Latin dışı alfabe/transliterasyon farkları için Jaro-Winkler, Levenshtein, n-gram kosinüs ve fonetik kodlama (Soundex / Double Metaphone).
- Coğrafi-zamansal izler için hız/menzil tutarlılık kontrolü (*kinematic feasibility*).

### Aşama 4: Graf Kümeleme ve **Geri Alınabilir Birleştirme (*Reversible Merge / Unmerge*)**
İki yanlış birleşmiş varlık tüm analizi zehirler (*over-merging*). Bu nedenle **ham gözlemler asla silinmez veya üzerine yazılmaz**; bunun yerine *çözümleme katmanında* (`resolution_graph`) bir **bağlı bileşen (*connected component*)** veya **kanonik kimlik eşleme tablosu** tutulur:
- Bir analist hatalı birleşimi tespit ettiğinde, ilgili kenar `rejected` olarak işaretlenir;
- Graf kümelemesi yeniden çalışır ve iki varlık **kayıpsız olarak ayrılır (*unmerge*)**;
- Bu birleştirmeye dayalı türetilmiş etiketler ve uyarılar veri soyu üzerinden otomatik işaretlenir.

> **Güvenlik kuralı:** İki gözlem birleştirildiğinde oluşan birleşik varlığın güvenlik etiketi, kaynak etiketlerin **En Küçük Üst Sınırı (*Least Upper Bound*)** olur. Çalışan uygulama için bkz. [examples/mini-ontology-engine/engine.py](../examples/mini-ontology-engine/engine.py).

---

## 5. Çift-Zamanlılık (*Bi-Temporal Modeling*)

İstihbaratta "dün ne oldu?" ile "dün saat 14:00'te sistemin bildiği şey neydi?" tamamen farklı sorulardır.

| Zaman Ekseni | Alanlar | Anlamı |
| :--- | :--- | :--- |
| **Geçerlilik Zamanı (*Valid Time*)** | `valid_from`, `valid_to` | Bilginin gerçek dünyada geçerli olduğu aralık |
| **İşlem Zamanı (*Transaction Time*)** | `recorded_at`, `superseded_at` | Bilginin sisteme yazıldığı ve geçersiz kılındığı aralık |

Bu model iki kritik yetenek sağlar:
1. **Gerçek dünya zaman yolculuğu:** Bir tesisin veya geminin geçen ayki doğrulanmış durumunu sorgulama.
2. **Adli / denetim yeniden yapılandırması (*as-of query*):** Bir karar verildiği anda karar alıcının ekranında tam olarak hangi bilginin mevcut olduğunu kanıtlama.

---

## 6. Değiştirilemez Veri Soyu (*Immutable Data Lineage*)

Her türetilmiş nesne, özellik veya aksiyon önerisi aşağıdaki asgari *lineage* zarfını taşır:

- `source_ids`: Kullanılan ham kayıt veya gözlem kimlikleri,
- `pipeline_version` / `transform_hash`: Üreten dönüşüm kodunun veya SQL/Spark işinin özeti,
- `model_version` (varsa): Çıkarım yapan ML/LLM sürümü ve parametreleri,
- `derived_marking`: Kaynak etiketlerden türetilen güncel güvenlik etiketi,
- `recorded_at`: UTC zaman damgası.

Bu yapı **OpenLineage** standardı ve **Apache Iceberg** anlık görüntü (*snapshot*) kimlikleriyle doğal olarak entegre olur.
