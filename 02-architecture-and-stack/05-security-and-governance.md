# Güvenlik, Sıfır Güven (*Zero-Trust*) ve Yönetişim Mimarisi

> **Özet:** İstihbarat mühendisliğinde güvenlik sonradan eklenen bir ağ duvarı (*perimeter firewall*) değildir; her veri hücresine, her graf kenarına ve her yapay zekâ araç çağrısına gömülü **matematiksel bir değişmez (*invariant*)** olmalıdır.

![Zero-Trust ABAC kafesi ve SHA-256 denetim izi](../assets/images/zero-trust-abac-lattice.svg)

---

## 1. Sıfır Güven (*Zero-Trust*) İlkeleri

Klasik *"iç ağ güvenilir, dış ağ güvensiz"* modeli yüksek riskli ortamlarda çöker. Sıfır Güven dört kesin kural uygular:

1. **Her İsteği Doğrula:** Kullanıcı, mikroservis ve yapay zekâ ajanı dâhil her aktör kriptografik kimlikle (OIDC + mTLS / SPIFFE) doğrulanır.
2. **En Az Ayrıcalık (*Least Privilege*):** Oturumlar yalnızca mevcut görev için gereken minimum veri kompartmanına ve süreye sahiptir.
3. **İhlal Varsayımı (*Assume Breach*):** Ağ içi yanal hareketi durdurmak için servisler arası iletişim de yetkilendirilir ve düğümler düzenli yenilenir.
4. **Değiştirilemez Hesap Verebilirlik:** Kim, ne zaman, hangi politika kararıyla, hangi veriye erişti veya hangi aksiyonu onayladı — silinemez biçimde kaydedilir.

---

## 2. Erişim Kontrol Modellerinin Karşılaştırılması

| Model | Karar Temeli | Güçlü Yönü | İstihbarat Sistemindeki Eksikliği |
| :--- | :--- | :--- | :--- |
| **RBAC** (Rol Bazlı) | `rol` (ör. `analist`, `komutan`) | Yönetimi ve anlaşılması kolay | Rol patlaması (*role explosion*); veri gizliliğini ayıramaz |
| **ABAC** (Öznitelik Bazlı) | Kullanıcı + kaynak + bağlam (zaman, konum, görev) | Dinamik, esnek ve hücre seviyesine inebilir | Politika testi ve yönetimi disiplin ister |
| **ReBAC** (İlişki Bazlı) | Nesne-kullanıcı paylaşım grafı | Takım/belge paylaşımı ve miras alma | Zorunlu gizlilik etiketlerini tek başına garanti etmez |
| **MAC** (Zorunlu Kontrol) | Sınıflandırma hiyerarşisi + kompartmanlar (Bell-LaPadula / Biba) | Gizlilik sızıntısına karşı matematiksel garanti | Tek başına operasyonel esnekliği düşük |

**Önerilen Birleşik Model:** Çekirdekte **MAC (Sınıflandırma + Kompartman)** sert sınırı, üzerinde **ABAC (OPA/Rego)** bağlamsal kuralları ve işbirliği alanlarında opsiyonel **ReBAC** kullanımı.

---

## 3. Hücre, Satır ve Kenar Bazlı Etiketleme (*Security Markings*)

Tek bir varlık nesnesi içinde bile farklı alanların gizlilik seviyesi farklı olabilir:

```json
{
  "object_id": "asset-001",
  "object_marking": { "classification": "RESTRICTED", "compartments": ["OPS"] },
  "properties": {
    "name": "Kuzey-1 Lojistik Gemisi",
    "status": "EN_ROUTE",
    "last_known_port": "Trabzon",
    "precise_route_coords": [41.21, 39.84]
  },
  "cell_markings": {
    "precise_route_coords": { "classification": "SECRET", "compartments": ["OPS", "SIGINT"] }
  }
}
```

- `RESTRICTED / [OPS]` yetkili bir analist nesneyi, adını ve durumunu görür; `precise_route_coords` hücresi **`[REDACTED]`** olarak maskelenir.
- Bir **graf kenarı** (`corroborated_by`) yüksek gizlilikli ise kenar ve yalnızca o kenar üzerinden ulaşılabilen hedef varlık, yetkisiz sorgularda **hiç var olmamış gibi** filtrelenir (*no existence leakage*).

### Türetilmiş Veride Otomatik Etiket Yayılımı (*Least Upper Bound*)
İki veya daha fazla kaynak birleştirildiğinde (ör. varlık çözümleme, SQL `JOIN`, RAG özeti, LLM yanıtı), çıktı etiketi matematiksel bir **kafes (*lattice*)** birleşimiyle hesaplanır:

$$\text{LUB}(M_1, M_2) = \Big(\max(\text{class}_1, \text{class}_2),\; \text{comp}_1 \cup \text{comp}_2\Big)$$

Örnek:
- Kaynak A: `(UNCLASSIFIED, {})` (açık kaynak haber)
- Kaynak B: `(SECRET, {"SIGINT"})` (sinyal raporu)
- Birleşik Varlık / LLM Özeti: `(SECRET, {"SIGINT"})`

> **Kritik kural:** Kullanıcıya ait bir ajan `SECRET / {SIGINT}` kaynağını okuyup bir özet ürettiğinde, bu özetin güvenliği asla otomatik olarak `UNCLASSIFIED` seviyesine düşürülemez (*no silent downgrade*). Sınıflandırma düşürme (*declassification*) yalnızca ayrı ve denetimli bir insan onay süreciyle yapılabilir.

---

## 4. Politika-olarak-Kod (*Policy-as-Code* — OPA / Rego)

Yetkilendirme mantığı uygulama kodunun içine dağınık `if` blokları olarak gömülmez; merkezi ve test edilebilir bir **OPA/Rego** politikasında tutulur.

```mermaid
flowchart LR
    REQ["Kullanıcı / MCP Ajan İsteği\n(JWT + Görev Bağlamı)"] --> PEP["Politika Uygulama Noktası\n(API Gateway / Ontoloji Engine)"]
    PEP -->|"Girdi JSON (subject, object, action)"| OPA["Politika Karar Noktası\n(OPA + abac_policy.rego)"]
    OPA -->|"allow / deny + redacted_fields"| PEP
    PEP -->|"İzinli Alt Küme"| DATA["Graf / Arama / Lakehouse"]
    PEP -->|"Karar Kaydı"| AUDIT["SHA-256 Hash-Zincirli Audit Ledger"]
```

Depodaki somut Rego politikası: [examples/policies/abac_policy.rego](../examples/policies/abac_policy.rego).

---

## 5. Kurcalama-Kanıtlı Denetim İzi (*Tamper-Evident Audit Trail*)

Her sorgu, erişim reddi, varlık birleştirme, model araç çağrısı ve HITL onayı **append-only (yalnızca eklemeli)** bir deftere yazılır. Her kayıt bir önceki kaydın özetini içerir:

$$H_n = \text{SHA-256}\big(H_{n-1} \,\|\, \text{canonical\_json}(\text{entry}_n)\big)$$

Bu basit ama güçlü kriptografik zincir:
- Aradan bir satır silindiğinde,
- Bir kullanıcı kimliği veya zaman damgası değiştirildiğinde,
- Yeni bir sahte onay kaydı enjekte edildiğinde

zincir doğrulamasını (`verify_integrity()`) **anında** bozar. Üretim ortamında zincir başlığı periyodik olarak ayrı bir WORM (*Write-Once-Read-Many*) deposuna veya donanım imzalı zaman damgası servisine mühürlenir.

Çalışan Python doğrulaması için bkz. [examples/mini-ontology-engine/engine.py](../examples/mini-ontology-engine/engine.py) ve [examples/mini-ontology-engine/test_engine.py](../examples/mini-ontology-engine/test_engine.py).
