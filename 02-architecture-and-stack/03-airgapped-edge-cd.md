# İnternetsiz (*Air-Gapped*) ve Uçta (*Edge*) Otonom Sürekli Dağıtım

> **Özet:** Ticari bulut yazılımları kesintisiz internet, merkezi konteyner kayıt defteri ve 7/24 SRE ekibi varsayar. İstihbarat ve taktik saha sistemleri ise **DDIL** ortamlarında, insan müdahalesi olmadan ve kriptografik olarak doğrulanmış biçimde güncellenmek zorundadır.

---

## 1. DDIL ve *Air-Gapped* Ortamların Gerçekliği

**DDIL (*Denied, Degraded, Intermittent, Limited*)** iletişim koşulları dört temel kısıt üretir:

| Kısıt | Açıklama | Mimari Sonucu |
| :--- | :--- | :--- |
| **Denied (Engelli)** | İnternet veya üst komuta bağı tamamen kesik | Yerel kayıt defteri, yerel PKI/CA, yerel model ağırlıkları |
| **Degraded (Bozulmuş)** | Yüksek paket kaybı ve yüksek gecikme | Asenkron, yeniden başlatılabilir (*resumable*) senkronizasyon |
| **Intermittent (Kesintili)** | Kısa pencere bağlantıları (uydu geçişi, üs dönüşü) | İnce delta paketler, *store-and-forward* kuyrukları |
| **Limited (Kısıtlı)** | Dar bant genişliği, sınırlı güç/CPU/RAM | Katman tekilleştirme (*content-addressed*), hafif dağıtımlar (`k3s`) |

---

## 2. Otonom Sürekli Dağıtım (*Autonomous CD*) Yaşam Döngüsü

```mermaid
flowchart LR
    DEV["Geliştirme / CI\n(Derleme & Test)"] --> PKG["OCI Paketleme\n+ SBOM + SLSA Kanıtı"]
    PKG --> SIGN["Kriptografik İmza\n(Sigstore / Cosign)"]
    SIGN --> GATE["Aktarım Kapısı\n(Data Diode / Fiziksel Medya)"]
    GATE --> REG["Yerel Registry\n(Harbor / Zot)"]
    REG --> REC["Otonom Uzlaştırıcı\n(ArgoCD / Flux + Kısıt Çözücü)"]
    REC --> CAN["Canary Dağıtım\n+ Sağlık Probu"]
    CAN -->|"Sağlıklı"| LIVE["Kararlı Durum\n(Telemetri Özeti)"]
    CAN -->|"Başarısız"| RB["Otomatik Rollback\n(Önceki İmzalı Sürüm)"]
```

### Temel Tasarım Prensipleri

1. **Tekrarlanabilir Derleme (*Reproducible Builds*):** Aynı kaynak kod ve bağımlılık kilidi, her ortamda bit düzeyinde aynı artefaktı üretir (**Nix**, sabitlenmiş OCI digest'leri `sha256:...`). Etiket (`:latest`) kullanımı kesinlikle yasaktır.
2. **Tedarik Zinciri Bütünlüğü:** Her sürüm paketi şu üç kanıtla taşınır:
   - **SBOM** (*Software Bill of Materials* — CycloneDX / SPDX): Paket içindeki tüm bağımlılık listesi.
   - **SLSA Provenance**: Paketin hangi kaynak commit'inden ve hangi izole CI ortamında üretildiğinin kanıtı.
   - **Kriptografik İmza** (Sigstore / Cosign veya donanım destekli HSM/GPG): Hedef ortam, imzasız hiçbir imajı çalıştırmaz (*admission controller* reddi).
3. **Bağımlılık Kısıt Çözücü (*Constraint Solver*):** Onlarca mikroservisin bir arada çalıştığı ortamlarda servis `A v2.4`, `B >= 1.8` ve `şema >= v12` gerektirir. Yerel uzlaştırıcı (*reconciler*) yalnızca tüm kısıtları aynı anda sağlayan bir sürüm planını uygular; eksik bağımlılık varsa güvenli biçimde bekler.
4. **Sürekli Sağlık Doğrulama ve Otomatik *Rollback*:** Yeni sürüm küçük dilimde (*canary*) açılır; hata oranı, gecikme veya şema uyum testi eşiği aşarsa **ağ bağlantısı gerekmeden** önceki imzalı sürüme otomatik dönülür.

---

## 3. Değişmez Altyapı ve Agresif Düğüm Yenileme (*Node Cycling*)

Uzun süre çalışan sunucular iki risk biriktirir: **yapılandırma kayması (*configuration drift*)** ve **kalıcı siber sızma (*persistence*)**.

- **Değişmez Altyapı (*Immutable Infrastructure*):** Çalışan makinelere SSH ile bağlanıp yama yapılmaz. Güncelleme, yeni imzalı makine imajının (OS + runtime) devreye alınması demektir.
- **Agresif Düğüm Yenileme (*Node Cycling*):** Durumsuz (*stateless*) servis düğümleri periyodik olarak (ör. her birkaç günde bir) kontrollü biçimde yok edilir ve sıfırdan temiz imajla ayağa kaldırılır. Bu pratik, bellek içi veya dosya sistemi tabanlı kalıcı tehditlerin ömrünü sert biçimde sınırlar.
- **Kısa Ömürlü Kimlik (*Workload Identity*):** Uzun ömürlü statik API anahtarları yerine **SPIFFE/SPIRE** ile dakikalık/saatlik otomatik yenilenen X.509 mTLS sertifikaları kullanılır.

---

## 4. Çevrimdışı Paketleme Araçları

| İhtiyaç | Açık Kaynak Araç / Standart |
| :--- | :--- |
| Hafif Edge Kubernetes | `k3s`, `RKE2` |
| Deklaratif Air-Gap Paketleme | `Zarf`, `OCI Bundles`, `Nix` |
| Yerel İmaj Kayıt Defteri | `Harbor`, `Zot` |
| GitOps / Sürekli Uzlaştırma | `ArgoCD`, `Flux` |
| İmza & Politika Doğrulama | `Sigstore (Cosign)`, `Kyverno`, `OPA Gatekeeper` |
| Makine ve Ağ Kimliği | `SPIFFE / SPIRE`, `HashiCorp Vault` |
| Altyapı Tanımı | `Terraform` / `OpenTofu` |

---

## 5. Tek Yönlü Güncelleme ve Geri Bildirim Sınırı

Yüksek güvenlikli ağlarda güncelleme paketi içeri girebilir; ancak telemetri ve hata logları her zaman dışarı çıkamaz (*data diode*). Bu durumda:
- Hata teşhis ve log toplama tamamen **yerel gözlemlenebilirlik yığınında** (OpenTelemetry + Prometheus + Loki/Grafana) yapılır;
- Dışarıya aktarılması gerekiyorsa yalnızca sınıflandırmadan arındırılmış (*sanitized*) ve insan incelemesinden geçmiş özet paketler çıkarılır.
