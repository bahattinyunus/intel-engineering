<div align="center">

![intel-engineering hero banner](assets/images/hero-banner.svg)

<br/>

[![CI](https://github.com/bahattinyunus/intel-engineering/actions/workflows/ci.yml/badge.svg)](https://github.com/bahattinyunus/intel-engineering/actions/workflows/ci.yml)
![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)
![Vendor-Neutral](https://img.shields.io/badge/Architecture-Vendor--Neutral-2ea44f.svg)
![Open-Source Stack](https://img.shields.io/badge/Stack-Open--Source-0969da.svg)
![Air-Gapped Web Dashboard](https://img.shields.io/badge/Dashboard-Air--Gapped%20HTML-00b8d9.svg)
![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776ab.svg)

**[1. Dünü](#1-dünü-kökenler-ve-doktrin-20032020) · [2. Bugünü](#2-bugünü-çekirdek-mimari-ve-teknoloji-yığını-20202026) · [3. Yarını](#3-yarını-otonom-ve-egemen-zekâ-ufku-2026) · [4. Vaka Oyun Kitapları](#4-vaka-oyun-kitapları) · [Laboratuvarlar](#hızlı-başlangıç-laboratuvarlar-ve-web-paneli) · [Web Paneli](dashboard/index.html) · [Sözlük](GLOSSARY.md)**

</div>

---

> **İstihbarat yazılımları, tüm kaynaklı veri füzyonu (*All-Source Fusion*), anlamsal ontoloji mimarileri ve otonom karar destek sistemlerinin dünü, bugünü ve yarını üzerine satıcıdan bağımsız (*vendor-neutral*) mühendislik ve araştırma atlası.**

## Amaç ve Kapsam

Geleneksel kurumsal yazılımlar (ERP, CRM, Data Warehouse) veriyi **depolamak ve raporlamak** (*Systems of Record*) için tasarlanmıştır. **İstihbarat mühendisliği** ise belirsiz, gürültülü, dağınık ve düşmanca ortamlardaki veriyi **gerçek zamanlı karar ve aksiyona** (*Systems of Action*) dönüştürme disiplinidir.

| Boyut | Kayıt Sistemleri (*Systems of Record*) | Eylem Sistemleri (*Systems of Action*) |
| :--- | :--- | :--- |
| **Temel Amaç** | Veri depolama, geriye dönük raporlama (BI) | Gerçek zamanlı füzyon, nedensel anlama ve kontrollü aksiyon |
| **Veri Modeli** | Düz tablolar, yıldız/kar tanesi şema | Anlamsal ve kinetik ontoloji (Nesne + Bağlantı + Aksiyon + Mantık) |
| **Yetkilendirme** | Tablo/rol bazlı kaba erişim (RBAC) | Satır, hücre ve kenar bazlı dinamik erişim (ABAC / MAC) |
| **Zaman Modeli** | Tek boyutlu güncel durum veya anlık görüntü | Çift-zamanlılık (*Bi-Temporal*: `valid_time` + `transaction_time`) |
| **Yapay Zekâ Rolü** | Serbest metin özetleme, sohbet eklentisi | Yetki-sınırlı araç çağrısı (MCP), 4 katmanlı `Evals` ve *HITL* |
| **Dağıtım Ortamı** | Sürekli bağlı bulut (*always-online cloud*) | On-prem, DDIL ve tamamen internetsiz (*air-gapped*) uç ortamlar |

---

## 1. Dünü: Kökenler ve Doktrin (2003–2020)

Modern istihbarat yazılım mimarileri klasik bir SaaS ürünü olarak değil, **adaptif tehditlere** (dolandırıcılık ağları, siber saldırılar, asimetrik çatışmalar) karşı geliştirilen savunma yöntemlerinden doğdu:

- **Finanstan İstihbarata Algoritmik Transfer:** Ödeme ağlarındaki şüpheli hareketleri graf analizi ve zamansal örüntü tanımayla yakalama mantığı, heterojen istihbarat akışlarına (SIGINT, IMINT, OSINT, HUMINT, FININT) uyarlandı.
- **Zekâ Artırımı (*Intelligence Augmentation*):** *"Algoritmalar tek başına adaptif bir rakibi yenemez"* teziyle tam otomasyon yerine analisti merkeze alan **İnsan + Makine (Centaur)** modeli ve çoklu görünüm senkronizasyonu (graf + harita + zaman çizelgesi) benimsendi.
- **İleri Konuşlandırılmış Mühendislik (*Forward Deployed Engineering*):** Uzaktan lisans teslimi yerine iki rollü saha hücreleri — **Saha Mühendisi (FDE / Delta)** ve **Dağıtım Stratejisti (Echo)** — doğrudan operasyon ortamına girerek sahadan çekirdek platforma ürünleşme döngüsünü işletti.

**Derinlemesine okuma:**
- [01-history/01-fraud-to-intel.md](01-history/01-fraud-to-intel.md) — Finansal anomali grafından tüm kaynaklı istihbarata evrim
- [01-history/02-intelligence-augmentation.md](01-history/02-intelligence-augmentation.md) — Centaur modeli, bilişsel önyargılar, ACH ve OODA döngüsü
- [01-history/03-forward-deployed-model.md](01-history/03-forward-deployed-model.md) — Delta/Echo saha hücresi ve saha odaklı ürünleşme doktrini

---

## 2. Bugünü: Çekirdek Mimari ve Teknoloji Yığını (2020–2026)

![3 katmanlı semantik ve kinetik istihbarat mimarisi](assets/images/three-layer-architecture.svg)

### Açık Kaynak ve Endüstri Standardı Teknoloji Haritası

| Katman | Mimari İşlev | Açık Kaynak / Endüstri Standardı Araçlar |
| :--- | :--- | :--- |
| **Veri Akışı (*Streaming*)** | Gerçek zamanlı olay ve sensör alımı | Apache Kafka, Redpanda, Apache Flink |
| **Toplu İşleme (*Batch*)** | Dağıtık dönüşüm ve ETL/ELT | Apache Spark, Polars, DuckDB, dbt |
| **Depolama (*Lakehouse*)** | Versiyonlu ve ölçeklenebilir tablolar | Apache Iceberg, Delta Lake, MinIO (S3) |
| **Ontoloji & Graf** | Nesne-ilişki modeli ve bağlantı analizi | Neo4j, TypeDB, TerminusDB, Apache AGE |
| **Coğrafi & Arama (RAG)** | Harita, zaman serisi ve hibrit vektör arama | PostGIS, Deck.gl, OpenSearch, Qdrant, pgvector |
| **İş Akışı Orkestrasyonu** | Uzun ömürlü veri ve görev akışları | Apache Airflow, Dagster, Temporal |
| **Model & Ajan Katmanı** | Yerel/egemen LLM ve araç orkestrasyonu | vLLM, Ollama, LangGraph, MCP |
| **Sürekli Dağıtım (CD)** | Air-gapped, on-prem ve edge orkestrasyon | Kubernetes (k3s / RKE2), ArgoCD, Nix, Terraform |
| **Güvenlik & Gözlem** | Zero-Trust, politika motoru ve denetim izi | OPA (Rego), Keycloak, Vault, OpenTelemetry, SPIFFE/SPIRE |
| **Tedarik Zinciri Güvenliği** | İmzalı artefakt ve derleme kanıtı | SLSA, Sigstore / Cosign, SBOM (SPDX / CycloneDX) |

### Sıfır Güven, Hücre Bazlı ABAC ve Denetim İzi

![Zero-Trust ABAC kafesi ve SHA-256 denetim izi](assets/images/zero-trust-abac-lattice.svg)

- **Hücre ve Kenar Bazlı Dinamik Yetkilendirme (ABAC / MAC):** Türetilmiş veriler **En Küçük Üst Sınır (*Least Upper Bound*)** kuralıyla otomatik etiket yükseltmesine tabi tutulur; gizli kenarlar *existence leakage* olmadan filtrelenir.
- **Değiştirilemez Denetim İzi (*Tamper-Evident Audit Trail*):** Her karar önerisi, sorgu ve aksiyon SHA-256 hash zinciriyle geriye dönük doğrulanabilir şekilde kayıt altına alınır.
- **İnsan Döngüde (*Human-in-the-Loop*):** Kritik operasyonlarda ajan doğrudan yazma yapamaz; etki simülasyonu (*dry-run*) üretip görev ayrılığıyla insan onayına sunar.
- **Air-Gapped & DDIL Dayanıklılığı:** Dış ağ bağlantısı olmayan kapalı ağlarda yerel ağırlıklı modeller ve imzalı OCI paketleriyle kesintisiz çalışır.

**Derinlemesine okuma:**
- [02-architecture-and-stack/01-all-source-fusion.md](02-architecture-and-stack/01-all-source-fusion.md) — JDL Seviye 0–4, varlık çözümleme, çift-zamanlılık ve *lineage*
- [02-architecture-and-stack/02-ontology-engine.md](02-architecture-and-stack/02-ontology-engine.md) — Nesne/Bağlantı/Aksiyon motoru, sıcak-soğuk senkronizasyon ve *writeback*
- [02-architecture-and-stack/03-airgapped-edge-cd.md](02-architecture-and-stack/03-airgapped-edge-cd.md) — DDIL kısıtları, SLSA/Sigstore, *node cycling* ve otonom CD
- [02-architecture-and-stack/04-open-source-matrix.md](02-architecture-and-stack/04-open-source-matrix.md) — Ödünleşim analizleri ve 3 referans dağıtım profili
- [02-architecture-and-stack/05-security-and-governance.md](02-architecture-and-stack/05-security-and-governance.md) — Zero-Trust, RBAC/ABAC/ReBAC/MAC, OPA/Rego ve hash-zincirli denetim

---

## 3. Yarını: Otonom ve Egemen Zekâ Ufku (2026+)

![Otonom çok katmanlı sensör ağı ve Tipping & Cueing](assets/images/autonomous-sensor-grid.svg)

- **`k-LLM` ve Model Bağımsızlığı:** Tek bir model sağlayıcısına kilitlenmeden; yerel açık ağırlıklı modellerin gecikme, maliyet, gizlilik ve akıl yürütme kriterlerine göre aynı yetki duvarı arkasında dinamik yönlendirilmesi.
- **AI-FDE ve Sürekli Değerlendirme (*Evals*):** Şema kaymasını (*schema drift*) algılayıp izole sandbox'ta aday yama üreten ajanlar ve 4 katmanlı otomatik değerlendirme piramidi.
- **Otonom Sensör Görevlendirme (*Tipping & Cueing*):** Uydu (EO/SAR/RF), İHA ve yer sensörlerinden gelen akışların uçta çıkarımla ~1000× sıkıştırılması ve HITL/HOTL eşikleriyle dinamik görevlendirilmesi.

**Derinlemesine okuma:**
- [03-future-horizon/01-k-llm-sovereign-ai.md](03-future-horizon/01-k-llm-sovereign-ai.md) — Model yönlendirme, kuantizasyon ve ontoloji-destekli MCP grounding
- [03-future-horizon/02-ai-fde-and-evals.md](03-future-horizon/02-ai-fde-and-evals.md) — Kendi kendini geliştiren ajanlar ve 4 katmanlı `Evals` çerçevesi
- [03-future-horizon/03-autonomous-sensor-grid.md](03-future-horizon/03-autonomous-sensor-grid.md) — *Tipping & cueing*, uç çıkarım, karma gerçeklik ve HITL/HOTL matrisi

---

## 4. Vaka Oyun Kitapları

- [04-case-studies-and-playbooks/01-maritime-dark-vessel-fusion.md](04-case-studies-and-playbooks/01-maritime-dark-vessel-fusion.md) — AIS kapatan deniz varlıklarının SAR + RF + OSINT füzyonu ve kinematik filtreleme
- [04-case-studies-and-playbooks/02-supply-chain-disruption-twin.md](04-case-studies-and-playbooks/02-supply-chain-disruption-twin.md) — Kinetik tedarik zinciri kesinti dijital ikizi, *what-if* ve HITL yeniden yönlendirme
- [04-case-studies-and-playbooks/03-airgapped-incident-response-playbook.md](04-case-studies-and-playbooks/03-airgapped-incident-response-playbook.md) — *Air-gapped* ortamda olay müdahalesi, *node cycling* ve adli inceleme kontrol listesi

---

## Görsel Diyagramlar & Referans Belgeler

- [diagrams/evolution-timeline.md](diagrams/evolution-timeline.md) — 2003–2026+ mimari ve yetenek evrim zaman çizelgesi
- [diagrams/reference-architecture.md](diagrams/reference-architecture.md) — 3 katmanlı mimari, MCP+OPA+HITL sekans diyagramı ve air-gapped CD akışı
- [GLOSSARY.md](GLOSSARY.md) — 48 temel istihbarat mühendisliği teriminin Türkçe-İngilizce teknik sözlüğü
- [CONTRIBUTING.md](CONTRIBUTING.md) — Satıcı bağımsızlığı, Mermaid ve yerel doğrulama katkı kuralları

---

## Dizin Yapısı

```text
intel-engineering/
├── README.md
├── GLOSSARY.md
├── CONTRIBUTING.md
├── LICENSE
├── .gitignore
├── .github/workflows/ci.yml
├── assets/images/
│   ├── hero-banner.svg
│   ├── three-layer-architecture.svg
│   ├── zero-trust-abac-lattice.svg
│   └── autonomous-sensor-grid.svg
├── dashboard/
│   └── index.html
├── 01-history/
│   ├── 01-fraud-to-intel.md
│   ├── 02-intelligence-augmentation.md
│   └── 03-forward-deployed-model.md
├── 02-architecture-and-stack/
│   ├── 01-all-source-fusion.md
│   ├── 02-ontology-engine.md
│   ├── 03-airgapped-edge-cd.md
│   ├── 04-open-source-matrix.md
│   └── 05-security-and-governance.md
├── 03-future-horizon/
│   ├── 01-k-llm-sovereign-ai.md
│   ├── 02-ai-fde-and-evals.md
│   └── 03-autonomous-sensor-grid.md
├── 04-case-studies-and-playbooks/
│   ├── 01-maritime-dark-vessel-fusion.md
│   ├── 02-supply-chain-disruption-twin.md
│   └── 03-airgapped-incident-response-playbook.md
├── diagrams/
│   ├── evolution-timeline.md
│   └── reference-architecture.md
└── examples/
    ├── README.md
    ├── ontology-schema.yaml
    ├── docker-compose.yml
    ├── policies/abac_policy.rego
    ├── mini-ontology-engine/
    │   ├── engine.py
    │   ├── demo.py
    │   └── test_engine.py
    ├── entity-resolution-lab/
    │   ├── fellegi_sunter.py
    │   └── test_fellegi_sunter.py
    ├── agent-evals-harness/
    │   ├── eval_runner.py
    │   └── test_evals.py
    ├── opa-integration/
    │   ├── opa_bridge.py
    │   └── test_opa_bridge.py
    ├── ai-fde-sandbox/
    │   ├── ai_fde_sandbox.py
    │   └── test_ai_fde_sandbox.py
    └── k-llm-router/
        ├── router.py
        └── test_router.py
```

---

## Hızlı Başlangıç: Laboratuvarlar ve Web Paneli

Tüm Python laboratuvarları **sıfır dış bağımlılıkla** Python 3.12+ standart kütüphanesi üzerinde çalışır.

```powershell
# 1. Ontoloji Motoru + ABAC + MCP + HITL + Çift-Zamanlılık + Unmerge Demosu
python examples/mini-ontology-engine/demo.py

# 2. Fellegi-Sunter Varlık Çözümleme ve Spoofing Engel Benchmark Laboratuvarı
python examples/entity-resolution-lab/fellegi_sunter.py

# 3. 4 Katmanlı Ajan Evals ve ABAC Kırmızı Takım Test Çerçevesi
python examples/agent-evals-harness/eval_runner.py

# 4. Canlı OPA (abac_policy.rego) & Docker Compose Entegrasyon Köprüsü
python examples/opa-integration/opa_bridge.py

# 5. AI-FDE Şema Kayması (Schema Drift) Otomatik Yama Sandbox Demosu
python examples/ai-fde-sandbox/ai_fde_sandbox.py

# 6. k-LLM Egemen Model Yönlendirici ve DDIL/Air-Gap Düşüş Demosu
python examples/k-llm-router/router.py

# 7. Tüm otomatik test paketi
python -m pytest -v
```

### Etkileşimli *Air-Gapped* Komuta Web Paneli

Harici hiçbir CDN veya sunucu gerektirmeyen [dashboard/index.html](dashboard/index.html) dosyasını doğrudan tarayıcınızda açarak:
- Yetki profili (`UNCLASSIFIED` → `TOP_SECRET`) değiştikçe gizli graf kenarlarının ve `[REDACTED]` hücrelerin anlık filtrelenmesini,
- Senkronize **Graf + Mini Harita + Zaman Çizelgesi** etkileşimini,
- **HITL + Görev Ayrılığı** simülatörünü,
- Gerçek **SHA-256 hash zinciri** doğrulama ve kurcalama tespitini (*Simulate Tamper*) canlı deneyebilirsiniz.

Opsiyonel Docker Compose laboratuvarı ve tüm servis portları için [examples/README.md](examples/README.md) dosyasına bakın.

---

## Yol Haritası

- [x] `01-history/` tarihsel ve doktrinel araştırma notları
- [x] `02-architecture-and-stack/` çekirdek mimari, güvenlik ve açık kaynak karşılaştırma matrisi
- [x] `03-future-horizon/` altında `k-LLM`, `AI-FDE`, `Evals` ve otonom sensör ağı dokümantasyonu
- [x] `04-case-studies-and-playbooks/` altında deniz *dark vessel*, tedarik zinciri ikizi ve *air-gapped* olay müdahale oyun kitapları
- [x] `assets/images/` altında özel yüksek çözünürlüklü vektör SVG teknik görselleri
- [x] `dashboard/index.html` etkileşimli *air-gapped* web komuta paneli
- [x] `examples/mini-ontology-engine/` — çift-zamanlı `as_of`, geri alınabilir `unmerge`, MCP ve SHA-256 audit
- [x] `examples/entity-resolution-lab/` — Fellegi-Sunter sentetik çok kaynaklı benchmark ve kinematik *spoofing* engeli
- [x] `examples/agent-evals-harness/` — 4 katmanlı `Evals` ve `ABAC Leakage Rate = 0%` kırmızı takım kapısı
- [x] `GLOSSARY.md`, `CONTRIBUTING.md` ve `.github/workflows/ci.yml` otomatik CI hattı
- [x] `examples/opa-integration/` — `docker-compose.yml` servislerini canlı `abac_policy.rego` (fail-closed PDP + air-gapped stub) ve Python çekirdeğine bağlayan entegrasyon köprüsü
- [x] `examples/ai-fde-sandbox/` — `AI-FDE` şema kayması (*schema drift*) otomatik yama üreten, etiket gevşetmeyi engelleyen ve canary/rollback destekli sandbox demosu
- [x] `examples/k-llm-router/` — MAC/ABAC gizlilik sınırları ve DDIL/air-gapped düşüşlü `k-LLM` egemen model yönlendirici laboratuvarı

---

<p align="center">
  <em>“İnsan bu dünyaya ilim ve dua vasıtasıyla tekemmül etmek için gelmiştir.”</em><br>
  <sub>— Bediüzzaman Said Nursî</sub>
</p>
