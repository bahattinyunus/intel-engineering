# Örnekler, Şemalar ve Çalışan Referans Prototip

Bu klasör, `intel-engineering` mimari dokümanlarında anlatılan kavramların **somut, doğrulanabilir ve çalıştırılabilir** karşılıklarını içerir.

## İçerik

| Dosya / Klasör | Açıklama | Gereksinim |
| :--- | :--- | :--- |
| [ontology-schema.yaml](ontology-schema.yaml) | Nesne, bağlantı, aksiyon, hücre bazlı etiketleme ve varlık çözümleme kurallarını tanımlayan referans şema | YAML uyumlu |
| [policies/abac_policy.rego](policies/abac_policy.rego) | Clearance hiyerarşisi, kompartman kontrolü, hücre redaksiyonu, HITL ve LUB yayılımını tanımlayan OPA politikası | OPA (opsiyonel) |
| [docker-compose.yml](docker-compose.yml) | Lokal laboratuvar altyapısı: Redpanda, MinIO, Neo4j, Qdrant, OPA ve opsiyonel Ollama (`ai` profili) | Docker Engine |
| [mini-ontology-engine/engine.py](mini-ontology-engine/engine.py) | Sıfır dış bağımlılıklı Python referans çekirdeği (ABAC/MAC, LUB, graf gezinme, MCP ağ geçidi, HITL, SHA-256 audit) | Python 3.12+ |
| [mini-ontology-engine/demo.py](mini-ontology-engine/demo.py) | 5 aşamalı uçtan uca senaryo demosu | Python 3.12+ |
| [mini-ontology-engine/test_engine.py](mini-ontology-engine/test_engine.py) | ABAC, LUB, MCP, HITL, kurcalama tespiti ve YAML şema doğrulama testleri | `pytest` veya `unittest` |

---

## 1. Python Referans Prototipini Çalıştırma (Kurulum Gerektirmez)

Proje kök dizininden:

```powershell
# Uçtan uca 5 aşamalı demo
python examples/mini-ontology-engine/demo.py

# Otomatik test paketi (pytest)
python -m pytest -v examples/mini-ontology-engine/test_engine.py

# Alternatif olarak stdlib unittest ile
python -m unittest discover -s examples/mini-ontology-engine -v
```

---

## 2. Lokal Laboratuvar Yığınını Başlatma (Opsiyonel)

Docker kurulu bir ortamda `examples/` dizininden:

```powershell
cd examples

# Çekirdek veri füzyonu + graf + vektör + OPA servisleri
docker compose up -d

# Yerel LLM servisini (Ollama) de dahil etmek için
docker compose --profile ai up -d

# Durum kontrolü
docker compose ps

# Kapatma (verileri silmeden)
docker compose down
```

### Varsayılan Servis Portları

| Servis | Port | Görevi |
| :--- | :--- | :--- |
| Redpanda | `19092` | Kafka-uyumlu gerçek zamanlı olay akışı |
| MinIO API / Console | `9000` / `9001` | S3-uyumlu Lakehouse ham ve versiyonlu depolama |
| Neo4j Browser / Bolt | `7474` / `7687` | Operasyonel graf ve bağlantı analizi |
| Qdrant HTTP | `6333` | Hibrit / vektör arama motoru |
| OPA | `8181` | `policies/abac_policy.rego` politika karar noktası |
| Ollama (`ai` profili) | `11434` | Yerel/egemen açık ağırlıklı LLM çıkarımı |
