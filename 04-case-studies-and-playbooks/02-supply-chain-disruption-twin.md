# Vaka Oyun Kitabı 02: Kinetik Tedarik Zinciri Kesinti Dijital İkizi

> **Senaryo:** Kritik bir liman kapanması veya tedarikçi arızası yaşandığında, klasik ERP raporları sorunun günler sonra fark edilmesini sağlar. **Kinetik ontoloji** ise etki yayılımını saniyeler içinde simüle edip insan onaylı yeniden yönlendirme üretir.

---

## 1. Ontoloji Modellemesi

- **Nesneler:** `Asset`, `SupplyOrder`, `Mission`, `Warehouse`, `Supplier`
- **Bağlantılar:** `requires_part`, `supplied_by`, `routed_through`, `assigned_to`
- **Aksiyonlar:** `reroute_asset` (HITL + görev ayrılığı zorunlu), `update_order_priority` (düşük risk)

```mermaid
flowchart LR
    EVT["Dış Kesinti Olayı\n(Hava / Liman / Arıza Akışı)"] --> ONT["Ontoloji Etki Yayılımı\n(Çok-Atlamalı Graf Sorgusu)"]
    ONT --> SIM["What-If Dry-Run Simülasyonu\n(ETA, Maliyet, Kritik Görev Etkisi)"]
    SIM --> HITL["HITL Onay Kapısı\n(Görev Ayrılığı: Planner -> Commander)"]
    HITL --> WB["Atomik Writeback + ERP Overlay\n(Audit Ledger Kaydı)"]
```

---

## 2. Etki Yayılımı ve Simülasyon Adımları

1. **Çok-Atlamalı Bağımlılık Taraması:** Kapanan düğümden itibaren `traverse_links(..., max_hops=3)` çalıştırılarak etkilenen tüm `SupplyOrder`, `Asset` ve kritik `Mission` nesneleri listelenir.
2. **Yetki-Farkındalıklı Görünüm:**
   - Lojistik planlayıcı (`LOGISTICS` kompartmanı) yedek parça ve ETA etkisini görür;
   - Yüksek öncelikli görev isimleri yalnızca `SECRET {OPS}` yetkili komutanlara görünür (*no existence leakage*).
3. **Paralel Senaryo Karşılaştırması (*Scenario Fork*):**
   - *Senaryo A:* Mevcut limanın açılmasını bekle (+18 saat gecikme, 2 görev riske girer).
   - *Senaryo B:* Alternatif liman `Guvenli-Liman-B` yönlendirmesi (+4,5 saat gecikme, 0 görev kesintisi).
4. **Atomik Uygulama ve *Action Overlay*:** Komutan onayladığında değişiklik canlı ERP'nin üzerine ezilmeyecek şekilde *overlay* katmanında işaretlenir ve kurumsal sisteme olay kuyruğundan geri yazılır.
