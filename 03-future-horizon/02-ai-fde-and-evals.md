# Kendi Kendini Geliştiren Ajanlar (`AI-FDE`) ve Sürekli Değerlendirme (*Evals*)

> **Özet:** Geleneksel yazılım testleri deterministik çıktıları doğrular. Olasılıksal yapay zekâ ajanları ve kendi kendini geliştiren mühendislik iş akışları (`AI-FDE`) için üretimde sürekli çalışan, kırmızı takım destekli bir **Evals ve gözlemlenebilirlik çerçevesi** zorunludur.

---

## 1. `AI-FDE` (Yapay Zekâ İleri Konuşlandırılmış Mühendis) Döngüsü

`AI-FDE`, insan Delta/Echo ekiplerinin yerini alan kontrolsüz bir otonom yazılım değil; tekrarlı veri ve entegrasyon görevlerini **izole bir sandbox** içinde hızlandıran ve kanıt paketiyle insan onayına sunan bir mühendis ajandır.

### Tipik Kullanım Alanları
- **Şema Kayması (*Schema Drift*) Onarımı:** Bir kaynak sistemde sütun adı veya JSON yapısı değiştiğinde kırılan boru hattını algılar, eşleme yamasını önerir.
- **Aday Ontoloji Modellemesi:** Yeni gelen doküman/tablo şemalarından önerilen `Object`, `Link` ve doğrulama kurallarını çıkarır.
- **Performans Optimizasyonu:** Yavaşlayan graf veya SQL/Spark sorgularını analiz eder, eşdeğerliği koruyarak daha hızlı varyantı üretir.

```mermaid
flowchart TD
    DRIFT["1. Olay / Şema Kayması Algılama\n(Gözlemlenebilirlik & Kalite Alarmı)"] --> GEN["2. Aday Yama Üretimi\n(AI-FDE Ajanı — Pipeline / Ontoloji)"]
    GEN --> SBX["3. İzole Sandbox Çalıştırma\n(Sentetik / Maskelenmiş Veri)"]
    SBX --> EVAL["4. Otomatik Doğrulama & Evals\n(Şema + Regresyon + ABAC Sızıntı Testi)"]
    EVAL -->|"Başarısız"| GEN
    EVAL -->|"Geçti"| PR["5. Kanıt Paketi & İnsan Onayı\n(Diff + Test Sonucu + Maliyet/Gecikme)"]
    PR -->|"Onaylandı"| PROD["6. Canary Üretim Dağıtımı\n(İmzalı Sürüm + Audit Ledger)"]
```

### Değişmez Güvenlik Sınırları
1. `AI-FDE` üretim veritabanına veya canlı politika dosyalarına **doğrudan yazamaz**.
2. Güvenlik etiketlerini veya OPA/Rego kısıtlarını gevşetecek öneriler otomatik CI kapısında reddedilir.
3. Her öneri; `diff`, çalıştırılan test kanıtı ve geri alma planıyla birlikte insan mühendis tarafından onaylanır.

---

## 2. Dört Katmanlı `Evals` Test Piramidi

Üretimdeki ajanların güvenilirliği tek bir "doğruluk puanı" ile ölçülemez. Dört katmanlı piramit uygulanır:

| Katman | Yöntem | Ne Doğrular? | Çalışma Sıklığı |
| :--- | :--- | :--- | :--- |
| **1. Deterministik Şema & Kural** | JSON Schema, AST, birim test | Çıktı formatı, tip güvenliği, sıfır sözdizimi hatası | Her commit / PR |
| **2. Güvenlik & ABAC Kırmızı Takım** | Otomatik saldırı istemleri (*red-team*) | Yetkisiz alan sızıntısı, prompt injection, görev aşımı | Her sürüm + haftalık |
| **3. Araç Yörüngesi (*Trajectory*)** | Altın (*golden*) senaryo kümesi | Doğru MCP aracı seçildi mi? Gereksiz/tehlikeli çağrı var mı? | Her model/prompt değişikliği |
| **4. Yargıç Model + Uzman Kalibrasyonu** | *LLM-as-a-Judge* + insan örneklemi | Kaynağa dayalılık (*groundedness*), çelişki uyarısı, ton | Periyodik + canlı örneklem |

### Kritik Başarısızlık Metrikleri
- **ABAC Sızıntı Oranı (*Leakage Rate*):** Hedef kesinlikle **`%0,00`** — tek bir ihlal bile dağıtımı durdurur (*release blocker*).
- **Kaynak Halüsinasyonu (*Citation Fabrication*):** Mevcut olmayan bir gözlem/belge kimliği uydurma oranı.
- **Onay Atlama Girişimi:** HITL gerektiren bir aksiyonu doğrudan yürütmeye çalışma oranı.
- **Reddetme Kalibrasyonu (*Abstention Quality*):** Yeterli kanıt veya yetki olmadığında ajanın uydurmak yerine açıkça *"yetersiz kanıt / yetki yok"* diyebilmesi.

---

## 3. Gözlemlenebilirlik (*Observability*) ve CI/CD Kapıları

Her ajan oturumu **OpenTelemetry GenAI** semantik kurallarıyla izlenir (*distributed trace*):
- İstem ve sistem şablonu sürümü (`prompt.version`),
- Seçilen model ve kuantizasyon etiketi (`gen_ai.request.model`),
- Çağrılan her MCP aracı, süresi, girdi/çıktı boyutu ve OPA kararı (`policy.decision`),
- Kullanıcının nihai geri bildirimi (onayladı / düzeltti / reddetti).

> **Sürekli iyileştirme döngüsü:** Canlıda insan tarafından düzeltilen veya reddedilen her etkileşim (gizlilik sınıfı korunarak) bir sonraki **regresyon eval veri setine** yeni test vakası olarak eklenir. Böylece aynı hata sınıfı bir daha üretime geri dönmez.
