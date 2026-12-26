# Referans Mimari Diyagramları

Bu belge, `intel-engineering` referans mimarisinin üç kritik görünümünü Mermaid diyagramları olarak içerir: uçtan uca 3 katmanlı yapı, yetki-sınırlı MCP + OPA + HITL sekans akışı ve air-gapped sürekli dağıtım hattı.

---

## 1. Uçtan Uca 3 Katmanlı Referans Mimari

```mermaid
flowchart TD
    subgraph SRC["Veri ve Sensör Kaynakları"]
        S1["ERP / SQL / CDC"]
        S2["AIS / ADS-B / RF / IoT"]
        S3["EO / SAR / Video (IMINT)"]
        S4["Doküman / PDF / OSINT"]
    end

    subgraph L1["1. Veri Entegrasyon ve Füzyon Katmanı"]
        ING["Akış & Batch Alım\n(Redpanda / Kafka / Flink / Spark)"]
        LAKE["Bronze–Silver–Gold Lakehouse\n(MinIO + Apache Iceberg)"]
        ER["Varlık Çözümleme & Lineage\n(Fellegi-Sunter + Bi-Temporal + LUB)"]
    end

    subgraph L2["2. Semantik + Kinetik Ontoloji Katmanı"]
        ONT["Ontoloji Motoru\n(Objects / Links / Actions / Logic)"]
        GRF["Sıcak İndeksler\n(Neo4j / TypeDB / Qdrant / OpenSearch)"]
        WB["Atomik Writeback & Simülasyon\n(Overlay + Dry-Run)"]
    end

    subgraph L3["3. Uygulama, Egemen YZ ve Yönetişim"]
        UI["Analist Çalışma Alanı\n(Graf + GIS + Zaman Çizelgesi / MR)"]
        LLM["k-LLM Yerel Çıkarım\n(vLLM / Ollama)"]
        MCP["MCP Tool Gateway\n(Zorunlu UserContext)"]
    end

    subgraph SEC["Çapraz Kesit: Sıfır Güven ve Denetim"]
        OPA["OPA / Rego Politika Motoru\n(ABAC / MAC / Hücre Bazlı)"]
        AUD["SHA-256 Hash-Zincirli\nAudit Ledger"]
    end

    S1 --> ING
    S2 --> ING
    S3 --> LAKE
    S4 --> ING
    ING --> LAKE
    LAKE --> ER
    ER --> ONT
    ONT --> GRF
    ONT --> WB
    WB --> LAKE
    GRF --> UI
    GRF --> MCP
    LLM <--> MCP
    MCP --> WB
    UI --> WB
    MCP --> OPA
    WB --> OPA
    OPA --> AUD
    WB --> AUD
```

---

## 2. Yetki-Sınırlı Ajan + MCP + OPA + HITL Sekans Diyagramı

```mermaid
sequenceDiagram
    participant U as "Analist (UserContext)"
    participant A as "Yerel LLM Ajanı"
    participant G as "MCP Tool Gateway"
    participant P as "OPA / ABAC Motoru"
    participant O as "Ontoloji Motoru"
    participant H as "Yetkili Onaylayıcı (Komutan)"
    participant L as "SHA-256 Audit Ledger"

    U->>A: "Varlığı analiz et ve rota öner"
    A->>G: "invoke_tool(get_object, asset-001)"
    G->>P: "evaluate(subject=U, resource=asset-001, action=read)"
    P-->>G: "allow + redact=[precise_route_coords]"
    G->>O: "Hücre bazlı filtrelenmiş nesne getir"
    O-->>G: "Redakte edilmiş görünüm"
    G->>L: "append(TOOL_READ, hash_chain)"
    G-->>A: "Güvenli bağlam (gizli alan yok)"

    A->>G: "invoke_tool(propose_action, reroute_asset)"
    G->>P: "evaluate(subject=U, action=reroute_asset)"
    P-->>G: "allow_propose (HITL_REQUIRED)"
    G->>O: "Dry-run etki simülasyonu oluştur"
    O-->>G: "proposal_id (status=PENDING_APPROVAL)"
    G->>L: "append(ACTION_PROPOSED, hash_chain)"

    H->>O: "approve_action(proposal_id, decision=APPROVE)"
    O->>P: "check_separation_of_duties(proposer != approver)"
    P-->>O: "allow_execute"
    O->>O: "Atomik durum güncelleme"
    O->>L: "append(ACTION_EXECUTED, hash_chain)"
    O-->>H: "Onaylandı ve uygulandı"
```

---

## 3. Air-Gapped / Edge Sürekli Dağıtım Akışı

```mermaid
flowchart LR
    CI["CI/CD Derleme\n(Nix / Sabit Digest)"] --> SBOM["SBOM + SLSA\nProvenance"]
    SBOM --> COS["Sigstore / Cosign\nİmza Doğrulama"]
    COS --> DIODE["Aktarım Kapısı\n(Fiziksel Medya / Data Diode)"]
    DIODE --> HBR["Yerel OCI Registry\n(Harbor / Zot)"]
    HBR --> ARGO["ArgoCD / Flux\n(Kısıt Çözücü + Admission)"]
    ARGO --> K3S["k3s / RKE2 Kümesi\n(Node Cycling + SPIFFE)"]
    K3S --> PRB["Sağlık Probu\n(Başarısızsa Otomatik Rollback)"]
```
