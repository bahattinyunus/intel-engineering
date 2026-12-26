# Ontoloji Motoru: Semantik ve Kinetik Dijital İkiz

> **Özet:** Geleneksel veri ambarları veriyi yalnızca okur; **Ontoloji Katmanı** ise dağınık tabloları kurumun ve sahanın **canlı dijital ikizine** çevirerek hem anlamsal anlamayı (*semantic*) hem de kurallı durum değişimini (*kinetic*) tek modelde birleştirir.

![3 katmanlı semantik ve kinetik istihbarat mimarisi](../assets/images/three-layer-architecture.svg)

---

## 1. Dört Çekirdek Primitif

Modern bir operasyonel ontoloji dört yapı taşına dayanır:

| Primitif | Dilbilimsel Karşılık | Operasyonel Örnek | Sorumluluğu |
| :--- | :--- | :--- | :--- |
| **Nesne (*Object*)** | İsim (*Noun*) | `Asset`, `SensorNode`, `Observation`, `Mission`, `SupplyOrder` | Benzersiz birincil anahtar, tipli öznitelikler, hücre bazlı etiket |
| **Bağlantı (*Link*)** | İlişki (*Relation*) | `tracked_by`, `requires_part`, `assigned_to`, `corroborated_by` | Kardinalite (`1:N`, `M:N`), yön, güven skoru, kenar etiketi |
| **Aksiyon (*Action*)** | Fiil (*Verb*) | `reroute_asset`, `task_sensor`, `update_order_priority` | Ön koşul doğrulama, yetki kontrolü, simülasyon, atomik yazma |
| **Mantık (*Logic / Function*)** | Kural / Model | ETA hesaplama, yakıt kısıt kontrolü, risk puanlama | Deterministik kurallar, optimizasyon çözücüleri, ML/LLM çağrıları |

Somut ve şema-doğrulamalı bir örnek için [examples/ontology-schema.yaml](../examples/ontology-schema.yaml) dosyasına bakın.

---

## 2. Sıcak / Soğuk Katman Senkronizasyonu

Tek bir veritabanı hem petabayt ölçekli geçmiş analitiğini hem de milisaniye seviyesinde operasyonel graf/aksiyon sorgularını aynı anda optimum çözemez. Bu nedenle **çift katmanlı** bir mimari uygulanır:

```mermaid
flowchart LR
    subgraph COLD["Soğuk Analitik Katman (Source of Truth)"]
        LAKE["Apache Iceberg / Delta Lake\n(MinIO S3 üzerinde)"]
        PIPE["Spark / Flink / dbt\nBoru Hatları"]
    end

    subgraph SYNC["İndeksleme ve Değişiklik Yakalama"]
        CDC["Artımlı Yayın (CDC / Snapshot Diff)"]
    end

    subgraph HOT["Sıcak Operasyonel Katman (Low-Latency)"]
        GRAPH["Graf Motoru\n(Neo4j / TypeDB / AGE)"]
        SEARCH["Hibrit Arama & Vektör\n(OpenSearch / Qdrant)"]
        KV["Aksiyon Durum Deposu\n(PostgreSQL / Temporal)"]
    end

    subgraph ACT["Kinetik Geri Yazma"]
        WB["Atomic Writeback Service\n(OPA + HITL + Audit Ledger)"]
    end

    PIPE --> LAKE
    LAKE --> CDC
    CDC --> GRAPH
    CDC --> SEARCH
    KV -->|"Güncel Overlay / Mutation"| GRAPH
    WB --> KV
    WB -->|"Olay Logu (Kafka / Redpanda)"| LAKE
```

### Çakışma Yönetimi: *Action Overlay* Deseni
Analitik boru hattı her 15 dakikada bir güncellenirken bir operatör sahada bir varlığın rotasını değiştirirse, bir sonraki toplu yükleme bu kararı ezmemelidir. Bunun çözümü **Overlay (Bindirme) Deseni**dir:

- Sıcak katman, `analitik_temel_değer` ile `onaylı_aksiyon_değişikliği` katmanlarını birleştirerek okur.
- Aksiyon katmanı yüksek öncelikli ve `mutation_version` / zaman damgalıdır.
- Tüm yazma işlemleri aynı zamanda bir olay akışı (*append-only event log*) üzerinden soğuk Lakehouse katmanına geri aktarılır; böylece veri tabanı ve analitik geçmiş zamanla yeniden hizalanır.

---

## 3. Atomik *Writeback* ve Etki Simülasyonu (*What-If Dry-Run*)

Bir aksiyonun gerçek dünyaya veya kurumsal ERP'ye yazılması dört aşamadan geçer:

1. **Şema ve Ön Koşul Doğrulaması:** Parametre tipleri, hedef varlığın mevcut durumu, kaynak/zaman kısıtları kontrol edilir.
2. **Yetki ve Politika Kontrolü (OPA):** Kullanıcı (veya onun adına çağrı yapan ajan) ilgili rol, sınıflandırma ve kompartman şartlarını sağlıyor mu?
3. **Etki Simülasyonu (*Dry-Run / Scenario Fork*):** Değişiklik canlı veritabanına dokunmadan geçici bir bellek içi dal (*sandbox fork*) üzerinde çalıştırılır ve yan etkiler raporlanır (ör. *"Bu aracı yönlendirmek Görev-104'te 3,5 saat gecikme yaratır ve 2 bağlantılı tedarik emrini etkiler."*).
4. **İnsan Onayı (*HITL*) ve Atomik Yürütme:**
   - Riskli aksiyonlar `PENDING_APPROVAL` durumuna alınır.
   - **Görev Ayrılığı (*Separation of Duties*):** Öneriyi tetikleyen aktör ile onaylayan yetkili (gerekiyorsa) farklı kişilerdir.
   - Onay sonrası durum değişimi ve SHA-256 hash-zincirli denetim kaydı tek mantıksal işlemde tamamlanır.

---

## 4. Ajan Çağında Ontolojinin Önemi

Düz vektör tabanlı RAG sistemleri metin parçalarını benzerliğe göre bulur; ancak *"bu parça hangi aktif görevle bağlantılı?"*, *"bu kullanıcı bu alt alanı görebilir mi?"* veya *"bu rotayı değiştirmenin yan etkisi ne?"* sorularını güvenli yanıtlayamaz.

Ontoloji, büyük dil modelleri için **üçlü bir çapa** sağlar:
- **Halüsinasyon Sınırı:** Ajan yalnızca tanımlı nesne tipleri ve geçerli bağlantılar üzerinde sorgu kurar.
- **Yetki Sınırı:** Her okuma/yazma aracı doğrudan kullanıcının `UserContext` etiketleriyle filtrelenir.
- **Kontrollü Eylem:** Ajan hiçbir zaman ham SQL `UPDATE` çalıştırmaz; yalnızca tipli ve HITL korumalı ontoloji aksiyonlarını önerir.

Bu modelin sıfır dış bağımlılıklı çalışan örneği için [examples/mini-ontology-engine/engine.py](../examples/mini-ontology-engine/engine.py) dosyasını inceleyin.
