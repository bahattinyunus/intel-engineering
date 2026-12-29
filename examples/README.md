# Örnekler, Şemalar, Laboratuvarlar ve Çalışan Prototipler

Bu klasör, `intel-engineering` mimari dokümanlarında anlatılan kavramların **somut, doğrulanabilir ve çalıştırılabilir** karşılıklarını içerir.

## İçerik

| Dosya / Klasör | Açıklama | Gereksinim |
| :--- | :--- | :--- |
| [ontology-schema.yaml](ontology-schema.yaml) | Nesne, bağlantı, aksiyon, hücre bazlı etiketleme ve varlık çözümleme kurallarını tanımlayan referans şema | YAML uyumlu |
| [policies/abac_policy.rego](policies/abac_policy.rego) | Clearance hiyerarşisi, kompartman kontrolü, hücre redaksiyonu, HITL ve LUB yayılımını tanımlayan OPA politikası | OPA (opsiyonel) |
| [docker-compose.yml](docker-compose.yml) | Lokal laboratuvar altyapısı: Redpanda, MinIO, Neo4j, Qdrant, OPA ve opsiyonel Ollama (`ai` profili) | Docker Engine |
| [mini-ontology-engine/](mini-ontology-engine/engine.py) | Sıfır dış bağımlılıklı ontoloji çekirdeği (ABAC/MAC, LUB, graf gezinme, çift-zamanlı `as_of`, geri alınabilir `unmerge`, MCP, HITL, SHA-256 audit) | Python 3.12+ |
| [entity-resolution-lab/](entity-resolution-lab/fellegi_sunter.py) | Fellegi-Sunter log-olabilirlik ağırlıkları, Jaro-Winkler, Haversine ve kinematik *spoofing* engeli benchmark laboratuvarı | Python 3.12+ |
| [agent-evals-harness/](agent-evals-harness/eval_runner.py) | 4 katmanlı Ajan `Evals` ve `ABAC Leakage Rate = 0%` kırmızı takım test çerçevesi | Python 3.12+ |
| [opa-integration/](opa-integration/opa_bridge.py) | Canlı OPA (`abac_policy.rego`) fail-closed PDP köprüsü, Docker Compose port sağlık kontrolü ve air-gapped stub | Python 3.12+ |
| [ai-fde-sandbox/](ai-fde-sandbox/ai_fde_sandbox.py) | 6 aşamalı `AI-FDE` şema kayması algılama, aday yama, etiket gevşetme engeli, canary ve rollback demosu | Python 3.12+ |
| [k-llm-router/](k-llm-router/router.py) | MAC/ABAC veri sızıntısı korumalı ve DDIL/air-gapped düşüşlü `k-LLM` egemen model yönlendirici | Python 3.12+ |
| [../dashboard/index.html](../dashboard/index.html) | Harici CDN gerektirmeyen etkileşimli *air-gapped* web komuta ve ontoloji paneli | Modern tarayıcı |

---

## 1. Python Laboratuvarlarını Çalıştırma (Kurulum Gerektirmez)

Proje kök dizininden:

```powershell
# Ontoloji Motoru (6 aşamalı demo: LUB, MCP, HITL, Audit, As-Of, Unmerge)
python examples/mini-ontology-engine/demo.py

# Fellegi-Sunter Çok Kaynaklı Varlık Çözümleme Benchmark'ı
python examples/entity-resolution-lab/fellegi_sunter.py

# 4 Katmanlı Ajan Evals ve ABAC Kırmızı Takım Testleri
python examples/agent-evals-harness/eval_runner.py

# Canlı OPA (abac_policy.rego) & Docker Compose Entegrasyon Köprüsü
python examples/opa-integration/opa_bridge.py

# AI-FDE Şema Kayması Otomatik Yama Sandbox Demosu
python examples/ai-fde-sandbox/ai_fde_sandbox.py

# k-LLM Egemen Model Yönlendirici Demosu
python examples/k-llm-router/router.py

# Tüm otomatik test paketini çalıştır
python -m pytest -v
```

---

## 2. Etkileşimli *Air-Gapped* Web Paneli

[../dashboard/index.html](../dashboard/index.html) dosyasını doğrudan tarayıcınızda açın. İnternet bağlantısı veya derleme adımı gerekmez.

---

## 3. Lokal Laboratuvar Yığınını Başlatma (Opsiyonel)

Docker kurulu bir ortamda `examples/` dizininden:

```powershell
cd examples
docker compose up -d
# Yerel LLM servisini (Ollama) de dahil etmek için:
docker compose --profile ai up -d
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
