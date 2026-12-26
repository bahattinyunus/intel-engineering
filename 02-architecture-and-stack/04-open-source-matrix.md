# Açık Kaynak Teknoloji Karşılık Matrisi ve Dağıtım Profilleri

> **Özet:** 300'den fazla mikroservisten oluşan büyük ölçekli istihbarat ve karar destek platformları, kapalı kaynak bir "kara kutu" olmak zorunda değildir. Aşağıdaki matris her mimari katmanın **olgun, açık kaynak ve endüstri standardı** karşılıklarını, kritik ödünleşimleri ve üç farklı dağıtım profilini belgeler.

---

## 1. Katman Bazlı Açık Kaynak Haritası

| Mimari Katman | Çekirdek İşlev | Birincil Açık Kaynak Seçenekler | Tamamlayıcı / Standart Protokoller |
| :--- | :--- | :--- | :--- |
| **Veri Akışı (*Streaming*)** | Gerçek zamanlı olay, sensör ve telemetri alımı | Redpanda, Apache Kafka, Apache Flink | Protobuf, Avro, Schema Registry |
| **Toplu İşleme (*Batch*)** | Dağıtık ETL/ELT ve dönüşüm | Apache Spark, Polars, DuckDB, dbt | Apache Arrow, SQL |
| **Lakehouse Depolama** | ACID, zaman yolculuğu ve versiyonlu tablolar | Apache Iceberg, Delta Lake, MinIO (S3) | Parquet, GeoParquet |
| **Ontoloji & Graf** | Nesne-ilişki modeli, çok-atlamalı sorgu | Neo4j (CE), TypeDB, TerminusDB, Apache AGE | Cypher, TypeQL, SQL/PGQ |
| **Coğrafi Bilgi (GIS)** | Mekânsal indeksleme ve yüksek yoğunluklu harita | PostGIS, Deck.gl, GeoServer, TiTiler | H3, COG, OGC API |
| **Arama & Vektör (RAG)** | Tam metin + anlamsal hibrit arama | OpenSearch, Qdrant, pgvector | BM25, HNSW |
| **İş Akışı Orkestrasyonu** | Dayanıklı iş akışı ve zamanlama | Temporal, Dagster, Apache Airflow | OpenLineage |
| **LLM & Ajan Katmanı** | Yerel/egemen çıkarım ve araç çağrısı | vLLM, Ollama, llama.cpp, LangGraph | MCP (*Model Context Protocol*), OpenAI-compatible API |
| **Sürekli Dağıtım (CD)** | Air-gapped, on-prem ve edge orkestrasyon | k3s, RKE2, ArgoCD, Nix, OpenTofu/Terraform | OCI, Zarf, Helm |
| **Güvenlik & Kimlik** | Zero-Trust, SSO, ABAC/ReBAC, sır yönetimi | OPA (Rego), OpenFGA, Keycloak, Vault, SPIFFE/SPIRE | OIDC, OAuth2, mTLS, X.509 |
| **Gözlem & Denetim** | Dağıtık izleme, metrik ve log toplama | OpenTelemetry, Prometheus, Grafana, Loki | SLSA, Sigstore/Cosign, SPDX/CycloneDX |

---

## 2. Kritik Mimari Ödünleşim (*Trade-Off*) Analizleri

### A. Graf / Ontoloji Motoru: Neo4j vs TypeDB vs Apache AGE
| Kriter | Neo4j (Property Graph) | TypeDB (Polymorphic / Semantic) | Apache AGE (PostgreSQL Uzantısı) |
| :--- | :--- | :--- | :--- |
| **Güçlü Yön** | Olgun ekosistem, hızlı traversal, Cypher | Güçlü tip hiyerarşisi, n-ary ilişki ve yerleşik çıkarım | Tek veritabanında SQL + PostGIS + Graf + ACID |
| **Zayıf Yön** | Enterprise özellikler (clustering/RBAC) ticari lisanslı | Daha küçük topluluk ve öğrenme eğrisi | Çok derin graf sorgularında bellek maliyeti |
| **İdeal Senaryo** | Yoğun bağlantı analizi ve analist graf görselleştirme | Karmaşık bilimsel/istihbarat taksonomisi ve kurallar | Az operasyonel yükle birleşik MVP / taktik edge |

### B. Lakehouse Tablo Formatı: Apache Iceberg vs Delta Lake
| Kriter | Apache Iceberg | Delta Lake |
| :--- | :--- | :--- |
| **Çoklu Motor Desteği** | Çok geniş (Spark, Flink, Trino, DuckDB, Polars) | Güçlü (Spark, Trino, DuckDB, Rust `delta-rs`) |
| **Şema / Bölüm Evrimi** | Gizli bölümleme (*hidden partitioning*) ve güvenli şema evrimi | Çok iyi olgunluk, *liquid clustering* desteği |
| **Satıcı Bağımsızlığı** | Apache Vakfı, nötr yönetişim | Linux Foundation, güçlü açık ekosistem |
| **İdeal Senaryo** | Çoklu sorgu motorlu, uzun ömürlü istihbarat arşivi | Spark merkezli yüksek hızlı akış/batch birleşimi |

### C. Olay Akışı: Apache Kafka vs Redpanda
| Kriter | Apache Kafka (KRaft) | Redpanda |
| :--- | :--- | :--- |
| **Mimari** | JVM tabanlı, devasa ekosistem ve bağlayıcılar | C++ tabanlı, thread-per-core, JVM'siz tek ikili |
| **Edge / Kaynak Verimliliği** | Daha yüksek bellek/işletim maliyeti | Düşük gecikme ve küçük ayak izi |
| **Uyumluluk** | Referans standart | Kafka protokolüyle %100 uyumlu |
| **İdeal Senaryo** | Büyük veri merkezi ve eski Kafka Connect bağımlılıkları | Taktik edge, tek makine lab ve düşük gecikmeli füzyon |

### D. Yerel LLM Çıkarımı: vLLM vs Ollama
| Kriter | vLLM | Ollama |
| :--- | :--- | :--- |
| **Performans** | PagedAttention, continuous batching, yüksek eşzamanlılık | Tek kullanıcı/küçük ekip için kolay kurulum |
| **Kuantizasyon** | FP8, AWQ, GPTQ, tensor parallelism | GGUF ağırlıkları, CPU + GPU hibrit |
| **İdeal Senaryo** | Üretim ortamı, çoklu analist/ajan sunucusu | Geliştirme, lokal lab ve sınırlı donanımlı saha dizüstüleri |

### E. Politika Motoru: OPA (Rego) vs OpenFGA / SpiceDB (ReBAC)
| Kriter | OPA (Rego) | OpenFGA / SpiceDB |
| :--- | :--- | :--- |
| **Model** | Genel amaçlı **ABAC** (özellik, zaman, sınıflandırma, kompartman) | İlişki grafı tabanlı **ReBAC** (klasör/proje/paylaşım ağacı) |
| **Etiket Yayılımı (MAC)** | Rego kurallarıyla doğal ifade edilir | İlişki kenarlarıyla ek modelleme gerektirir |
| **İdeal Senaryo** | Gizlilik seviyesi, hücre bazlı etiket ve aksiyon kuralları | İşbirliği alanları, belge ve ekip paylaşım hiyerarşisi |

---

## 3. Üç Referans Dağıtım Profili

Her kurum 300 mikroservisle başlamaz. Aynı mantıksal mimari üç farklı fiziksel ölçekte kurulabilir:

| Bileşen | Profil A: Lokal Lab (Tek Makine) | Profil B: Kurumsal On-Premises | Profil C: Air-Gapped Taktik Edge |
| :--- | :--- | :--- | :--- |
| **Hedef Donanım** | 16–32 GB RAM iş istasyonu | Çok düğümlü RKE2 / k3s kümesi | Sağlamlaştırılmış mini sunucu / araç üstü |
| **Akış** | Redpanda (tek düğüm) | 3+ düğümlü Redpanda / Kafka + Flink | Redpanda (disk kotalı, store-and-forward) |
| **Depolama** | MinIO + DuckDB | MinIO dağıtık + Apache Iceberg + Spark | Yerel SQLite/DuckDB + NVMe şifreli disk |
| **Ontoloji & Graf** | Neo4j (CE) / `mini-ontology-engine` | Neo4j / TypeDB / Apache AGE HA | Gömülü SQLite/DuckDB + hafif graf indeksi |
| **Vektör / Arama** | Qdrant (tek düğüm) | OpenSearch + Qdrant kümesi | Qdrant / pgvector (sıkıştırılmış indeks) |
| **Yetkilendirme** | OPA (yerel politika) | Keycloak + OPA + Vault + SPIRE | Yerel OPA + önbellekli kısa ömürlü belirteç |
| **Yerel YZ** | Ollama (7B–14B Q4) | vLLM (çoklu GPU, 32B–70B FP8/AWQ) | Ollama / llama.cpp (3B–8B kuantize) |
| **Çalışan Şablon** | [examples/docker-compose.yml](../examples/docker-compose.yml) | Terraform + ArgoCD + Harbor | Zarf + Nix + k3s |

---

## 4. Seçim Rehberi

1. **Önce veri modeli ve güvenlik etiketlerini sabitleyin:** Yanlış veritabanını değiştirmek zordur; eksik güvenlik etiketini sonradan eklemek ise imkansıza yakındır.
2. **Minimum hareketli parça ile başlayın:** Profil A'da uçtan uca füzyon → ontoloji → ABAC → HITL döngüsünü doğrulamadan dağıtık kümeye geçmeyin.
3. **Açık standart arayüzlere yaslanın:** S3, Apache Iceberg, OIDC, MCP, OpenTelemetry ve OCI gibi standartlar gelecekte herhangi bir bileşeni değiştirmeyi ucuzlaştırır.
