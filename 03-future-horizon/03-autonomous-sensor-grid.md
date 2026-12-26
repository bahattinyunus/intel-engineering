# Otonom Sensör Ağı, Uçta Çıkarım ve Karma Gerçeklik Komuta

> **Özet:** Yeni nesil istihbarat mimarilerinde sensörler artık pasif veri kayıt cihazları değildir. Uydu (EO/SAR/RF), İHA ve yer/deniz düğümleri **uçta çıkarım** ve **dinamik görevlendirme (*tipping & cueing*)** ile birbirini besleyen dağıtık bir ağ oluşturur.

![Otonom çok katmanlı sensör ağı ve Tipping & Cueing](../assets/images/autonomous-sensor-grid.svg)

---

## 1. Çok Katmanlı Sensör Mimarisi ve *Tipping & Cueing*

Farklı sensör tipleri farklı fiziksel avantaj ve kısıtlara sahiptir. **Tipping & Cueing**, düşük maliyetli / geniş alanlı bir sensördeki anomalinin, yüksek çözünürlüklü / dar alanlı bir başka sensörü otomatik olarak hedef bölgeye yönlendirmesidir:

| Katman | Sensör Tipi | Kapsama | Çözünürlük / Maliyet | Tipik Rolü |
| :--- | :--- | :--- | :--- | :--- |
| **Uzay (Düşük Yörünge)** | SAR, RF, geniş alan EO | Çok geniş | Orta – Yüksek / Yüksek | *Tipping*: Bulutlu/gece dahil anomali tarama |
| **Hava (Orta/Yüksek İrtifa)** | İHA EO/IR, FMV, sinyal röle | Orta | Çok Yüksek / Orta | *Cueing*: Kalıcı doğrulama ve izleme |
| **Deniz / Kara (Uç)** | Radar, akustik, AIS, sabit kamera | Dar | Gerçek zamanlı / Düşük | Anlık tespit ve yerel uyarı |

```mermaid
sequenceDiagram
    participant S1 as "Geniş Alan Sensörü (RF / SAR)"
    participant FUS as "Uç / Merkez Füzyon Motoru"
    participant ONT as "Ontoloji & Risk Motoru"
    participant HUM as "Operatör (HITL / HOTL)"
    participant S2 as "Dar Alan Sensörü (İHA EO/IR)"

    S1->>FUS: "Anomali olayı (Metadata, Konum, Güven)"
    FUS->>ONT: "Mevcut izle eşleştirme + Etiket yayılımı (LUB)"
    ONT->>HUM: "Görevlendirme önerisi + Maliyet/Kapsama simülasyonu"
    HUM-->>ONT: "Onay (veya HOTL kuralı kapsamında veto yok)"
    ONT->>S2: "task_sensor komutu (Bölge, Pencere, Öncelik)"
    S2->>FUS: "Yüksek çözünürlüklü doğrulama olayı"
```

---

## 2. Uçta (*Edge*) Çıkarım ve Bant Genişliği Sıkıştırma

Ham 4K tam hareketli video veya çok bantlı SAR görüntüsünü DDIL uydu bağlantısıyla merkeze taşımak fiziksel olarak imkânsızdır.

- **Eski Model:** `Ham Video (50–200 Mbps) → Merkez Sunucu → Tespit`
- **Yeni Model:** `Ham Video → Uçta Yerel NPU/GPU Çıkarım → Anlamsal Olay (1–10 Kbps JSON/Protobuf) → Merkez Ontoloji`

| İletilen İçerik | Yaklaşık Bant İhtiyacı | İçerik |
| :--- | :--- | :--- |
| Ham EO/IR akışı | `10 – 100+ Mbps` | Sürekli piksel akışı |
| Sıkıştırılmış anlamsal olaylar | `1 – 20 Kbps` | Sınıf, koordinat, hız vektörü, güven skoru, zaman |
| İsteğe bağlı doğrulama klibi | `100 – 500 KB / olay` | Yalnızca yüksek öncelikli anomali anındaki kırpılmış kesit |

Bu mimari **1000×–10.000×** bant genişliği tasarrufu sağlar; operatör ihtiyaç duyduğunda yalnızca ilgili 5 saniyelik doğrulama kesitini (*pull-on-demand*) ister.

---

## 3. Karma Gerçeklik (*Mixed Reality / MR*) Komuta Arayüzleri

Klasik duvar ekranlı komuta odaları yüksek fiziksel ayak izi ve sabit altyapı gerektirir. Hafif MR başlıkları ve taşınabilir hesaplama düğümleri:

- **Anlık Sahra Komuta Merkezi:** Dar bir araç içinde veya saha noktasında 3B arazi, hava koridoru, sensör kapsama konileri ve zaman ekseni aynı mekânda paylaşılır.
- **Ortak Durumsal Farkındalık:** Farklı lokasyonlardaki uzmanlar aynı ontoloji dijital ikizini aynı anda inceler (her kullanıcı yalnızca kendi **ABAC/MAC** yetkisindeki katmanları görür).
- **Bilişsel Yük Kontrolü:** Ekrandaki nesne sayısı stres altında otomatik sadeleştirilir (*decluttering*); yalnızca değişen ve öncelikli olaylar vurgulanır.

---

## 4. Otonomi Eşiği Matrisi: `HITL` vs `HOTL`

Otonom sensör ve görevlendirme sistemlerinde "insan ne kadar döngüde olmalı?" sorusu duygusal değil, **üç eksenli mühendislik matrisiyle** yanıtlanır:

| Risk Seviyesi | Geri Döndürülebilirlik | Zaman Baskısı | Zorunlu Mod | Örnek |
| :--- | :--- | :--- | :--- | :--- |
| **Düşük** | Yüksek (anında tersine çevrilir) | Saniye – Dakika | **HOTL** (*Human-on-the-Loop*) | Pasif kamera/sensör açı ayarı, veri toplama önceliği |
| **Orta** | Orta | Dakika – Saat | **HITL** (Tek onay) | Lojistik rota değişikliği, İHA bölge yeniden görevlendirme |
| **Yüksek** | Düşük / Geri döndürülemez | Değişken | **HITL** (Çift onay + görev ayrılığı) | Kritik sistem durdurma, yüksek gizlilik paylaşımı, fiziksel etki |

> **Temel ilke:** Geri döndürülemez ve yüksek riskli aksiyonlarda zaman baskısı bahane edilerek tam otonomiye geçilmez; bunun yerine sistem karar öncesi hazırlığı (füzyon, simülasyon, kanıt özeti) otomatikleştirerek **insan onay süresini** saniyelere indirir.
