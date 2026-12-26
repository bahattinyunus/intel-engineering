# `k-LLM` Paradigması ve Egemen Yapay Zekâ (*Sovereign AI*)

> **Özet:** Tek bir model sağlayıcısına veya dış bulut API'sine bağımlı karar destek sistemleri hem güvenlik hem de stratejik süreklilik riski taşır. **`k-LLM`** mimarisi, birden çok yerel ve açık ağırlıklı modeli **aynı yetki ve ontoloji duvarı arkasında** tak-çıkar biçimde yönetir.

---

## 1. Neden `k-LLM` (Modelden Bağımsız Mimari)?

Üretim ortamında "tek bir en iyi model" yoktur; her görevin gecikme, gizlilik, bellek ve akıl yürütme profili farklıdır:

| Görev Tipi | Gizlilik | Gecikme Hedefi | Uygun Model Sınıfı |
| :--- | :--- | :--- | :--- |
| **Olay sınıflandırma / etiketleme** | Yüksek (Edge/On-Prem) | `< 150 ms` | Küçük yoğun model (3B–8B, Q4/FP8) |
| **Metinden varlık çıkarımı (NER)** | Yüksek (On-Prem) | `< 500 ms` | Orta boyutlu ince ayarlı model (8B–14B) |
| **Çok adımlı ontoloji sorgusu / araç çağrısı** | Çok Yüksek (Air-Gapped) | `1–5 sn` | Büyük açık ağırlıklı model (32B–70B, AWQ/FP8) |
| **Derin hipotez / senaryo sentezi** | Çok Yüksek (Komuta) | `5–30 sn` | Akıl yürütme (*reasoning*) odaklı yerel model / MoE |
| **Çok kipli (EO/SAR + Metin) analiz** | Çok Yüksek | `1–10 sn` | Görsel-dil modeli (VLM, yerel çıkarım) |

```mermaid
flowchart TD
    REQ["Kullanıcı / İş Akışı İsteği\n(UserContext + Marking + Görev Tipi)"] --> RTR["k-LLM Model Yönlendirici\n(Gizlilik + Gecikme + Maliyet Politikası)"]
    RTR -->|"Düşük Gecikme / Edge"| M1["Küçük Yerel Model\n(Ollama / llama.cpp)"]
    RTR -->|"Kurumsal Standart"| M2["Orta/Büyük Açık Model\n(vLLM - FP8/AWQ)"]
    RTR -->|"Çok Kipli Görüntü"| M3["Yerel VLM\n(EO/SAR + Doküman)"]
    M1 --> MCP["Yetki-Sınırlı MCP Tool Gateway\n(OPA + Ontoloji)"]
    M2 --> MCP
    M3 --> MCP
```

### Sıcak Model Değişimi (*Hot-Swapping*)
İş mantığı ve istem şablonları (*prompt templates*) doğrudan belirli bir modelin iç davranışına gömülmez. Bir model yeni sürümle değiştirildiğinde:
1. Standart OpenAI-uyumlu yerel API katmanı sabit kalır.
2. Otomatik `Evals` regresyon paketi yeni modelin şema, araç çağrısı ve ABAC uyumluluğunu doğrular (bkz. [02-ai-fde-and-evals.md](02-ai-fde-and-evals.md)).
3. Kanarya yönlendirmeyle trafik kademeli kaydırılır; metrik düşerse anında eski modele dönülür.

---

## 2. Egemen Yapay Zekâ (*Sovereign AI*) Altyapısı

Egemenlik üç boyutta sağlanır:

1. **Veri Egemenliği:** Ham istihbarat, sorgu logları, gömme vektörleri (*embeddings*) ve ajan bellekleri kurumun fiziksel kontrolündeki şifreli depolama dışına asla çıkmaz.
2. **Model Egemenliği:** Açık ağırlıklı modeller çevrimdışı ortamda digest doğrulanmış (`sha256:...`) olarak saklanır ve **vLLM / Ollama / llama.cpp** üzerinde çalıştırılır.
3. **Çıkarım ve Kuantizasyon Disiplini:**
   - **FP8 / BF16:** Veri merkezi GPU kümelerinde maksimum doğruluk ve yüksek throughput.
   - **AWQ / GPTQ (4-bit):** Orta ölçekli on-prem sunucularda bellek yarıya düşerken anlam kaybı minimize edilir.
   - **GGUF (Q4_K_M / Q5_K_M):** Taktik edge ve CPU+GPU hibrit saha bilgisayarları için idealdir.

---

## 3. Ontoloji-Destekli *Grounding* ve MCP Araç Katmanı

Düz vektör RAG (*chunk retrieval*) iki kritik zafiyete sahiptir:
- Yapısal ilişkileri ve zaman geçerliliğini kaybeder,
- Hücre/kenar bazlı yetki sınırlarını parçalanmış metinlerde kolayca sızdırır.

**Ontoloji + MCP (*Model Context Protocol*)** yaklaşımı bu zafiyeti kapatır:

- Ajan serbest metin tahmin etmek yerine tipli araçları çağırır (`query_object`, `traverse_links`, `propose_action`).
- **Zorunlu Kimlik İletimi:** MCP ağ geçidi, çağrıyı yapan kullanıcının `UserContext` nesnesini oturum katmanından alır — LLM prompt'una **asla** güvenmez.
- **Prompt Injection ve Dolaylı Zehirlenme Savunması:**
  1. Veritabanından veya saha raporundan okunan metinler *güvenilmeyen veri* (*untrusted data*) olarak etiketlenir ve sistem talimatlarından ayrılır.
  2. Yetki kontrolü model içinde değil, **deterministik politika motorunda (OPA)** uygulanır.
  3. Yüksek riskli her yazma aracı *Human-in-the-Loop* onay kapısına takılır.
  4. Okunan tüm kaynakların güvenlik etiketleri **Least Upper Bound** kuralıyla yanıta taşınır.

> **Altın kural:** Bir LLM'in "bu veriyi gizle" talimatına uyacağına güvenilmez; gizlenmesi gereken veri **modelin bağlam penceresine hiç sokulmaz**.
