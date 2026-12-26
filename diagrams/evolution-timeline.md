# Evrim Zaman Çizelgesi (2003–2026+)

Bu belge, istihbarat ve karar destek yazılımlarının finansal dolandırıcılık graf analizinden **kendi kendini doğrulayan egemen yapay zekâ ve otonom sensör ağlarına** uzanan evrimini özetler.

---

## 1. Dört Çağlık Mimari Evrim

```mermaid
flowchart LR
    E1["2003–2011\nGraf & Zekâ Artırımı\nFININT -> İstihbarat\nCentaur + FDE Doktrini"] --> E2["2012–2019\nVeri Füzyonu & Lakehouse\nTüm Kaynaklı Pipeline\nHücre Bazlı ABAC + Ontoloji"]
    E2 --> E3["2020–2025\nOtonom CD & İlk Ajanlar\nAir-Gapped Edge Dağıtım\nRAG + Araç Çağrısı + HITL"]
    E3 --> E4["2026+\nEgemen Zekâ & Uç Ağlar\nk-LLM + AI-FDE + Evals\nTipping & Cueing + MR"]
```

---

## 2. Yetenek Evrim Tablosu

| Çağ | Veri Katmanı | Analitik / Zekâ Katmanı | Dağıtım ve Güvenlik | İnsan-Makine İlişkisi |
| :--- | :--- | :--- | :--- | :--- |
| **2003–2011** | İlişkisel depolar, batch ETL, erken graf veritabanları | Bağlantı analizi, harita + zaman çizelgesi | On-prem kapalı sunucular, manuel kurulum | Analist odaklı *Centaur* (manuel sorgu + görselleştirme) |
| **2012–2019** | Dağıtık işleme (Spark/Kafka), erken Lakehouse, *Entity Resolution* | Anlamsal ontoloji, kural motorları, klasik ML | RBAC'tan hücre bazlı **ABAC/MAC** ve *lineage* geçişi | Paylaşımlı operasyon resmi ve kontrollü *writeback* |
| **2020–2025** | Apache Iceberg, çift-zamanlılık, hibrit vektör + graf | Yerel LLM çıkarımı (vLLM/Ollama), ilk MCP araçları | **Air-gapped / DDIL** otonom CD, SBOM, Sigstore | *What-if* simülasyonu ve zorunlu **HITL** onay kapıları |
| **2026+** | Uçta (*edge*) çıkarım, anlamsal olay akışları, otomatik kalite | **`k-LLM`**, **`AI-FDE`**, 4 katmanlı **Evals** | Sıfır Güven, SPIFFE/SPIRE, agresif *node cycling* | Risk eşikli **HITL/HOTL** ve Karma Gerçeklik (MR) komuta |

---

## 3. İlgili Dokümanlar

- [01-history/01-fraud-to-intel.md](../01-history/01-fraud-to-intel.md)
- [01-history/02-intelligence-augmentation.md](../01-history/02-intelligence-augmentation.md)
- [01-history/03-forward-deployed-model.md](../01-history/03-forward-deployed-model.md)
- [03-future-horizon/01-k-llm-sovereign-ai.md](../03-future-horizon/01-k-llm-sovereign-ai.md)
- [03-future-horizon/02-ai-fde-and-evals.md](../03-future-horizon/02-ai-fde-and-evals.md)
- [03-future-horizon/03-autonomous-sensor-grid.md](../03-future-horizon/03-autonomous-sensor-grid.md)
