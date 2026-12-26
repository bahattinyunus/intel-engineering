# Vaka Oyun Kitabı 01: AIS Kapatan (*Dark Vessel*) Deniz Varlığı Füzyonu

> **Senaryo:** Açık denizde bir ticari lojistik gemisi **AIS vericisini kapatarak** (*dark activity*) radar/açık kaynak takibinden çıkmaktadır. Amaç; **JDL Seviye 0–4** veri füzyonu, kinematik filtreleme ve **Tipping & Cueing** ile gemiyi doğrulamak ve insan onaylı aksiyon üretmektir.

---

## 1. Veri Kaynakları ve Güvenlik Etiketleri

| Kaynak | Sinyal / Veri | Başlangıç Etiketi | Rol |
| :--- | :--- | :--- | :--- |
| **OSINT** | Liman çıkış bildirimi, manifesto | `UNCLASSIFIED` | Temel kimlik ve beklenen rota |
| **AIS** | Son bilinen MMSI, hız, pruva | `RESTRICTED {OPS}` | Son doğrulanan konum ve kesilme anı |
| **LEO SAR** | Bulut/gece delici radar yansıması | `SECRET {IMINT}` | AIS kapalı alanda fiziksel metalik iz |
| **SIGINT / RF** | Gemi haberleşme / seyir radarı izi | `SECRET {OPS, SIGINT}` | Kimlik korelasyonu ve yön kestirimi |
| **İHA EO/IR** | Görevlendirilen yakın doğrulama | `SECRET {OPS, IMINT}` | Yüksek güvenilirlikli görsel doğrulama |

---

## 2. Uçtan Uca Operasyonel Akış

```mermaid
flowchart TD
    A["1. AIS Kesinti Algılama\n(Redpanda + Flink Zaman Penceresi)"] --> B["2. Olası Erişim Konisi Hesabı\n(Maksimum Hız × Geçen Süre)"]
    B --> C["3. LEO SAR & RF Taraması\n(JDL Seviye 0–1 Aday İzler)"]
    C --> D["4. Fellegi-Sunter + Kinematik Filtre\n(İmkânsız Hız / Spoofing Reddi)"]
    D --> E["5. Birleşik Varlık + LUB Etiket\n(SECRET {OPS, SIGINT, IMINT})"]
    E --> F{"6. Belirsizlik / Risk Kapısı"}
    F -->|"Orta Güven"| G["İHA Tipping & Cueing Önerisi\n(HITL Onaylı task_sensor)"]
    F -->|"Yüksek Güven + Risk"| H["Rota/Müdahale Simülasyonu\n(Görev Ayrılıklı HITL Onay)"]
    G --> E
```

---

## 3. Adım Adım Mühendislik Uygulaması

1. **Kesinti ve Kinematik Arama Alanı:**
   - Son AIS kaydından sonra `Δt` süre geçtiyse, olası yarıçap `r = v_max × Δt` olarak hesaplanır (ör. 25 knot ≈ 46 km/saat).
   - Aynı IMO/MMSI'yi paylaşan ancak bu koninin dışında görünen herhangi bir kayıt **spoofing/klonlama** olarak reddedilir (çalışan örnek: [fellegi_sunter.py](../examples/entity-resolution-lab/fellegi_sunter.py)).
2. **Otomatik Etiket Yükseltme (*No Silent Downgrade*):**
   - `UNCLASSIFIED` liman kaydı + `SECRET {OPS, SIGINT}` RF izi birleştiğinde birleşik varlığın nesne etiketi `SECRET {OPS, SIGINT}` olur.
   - Daha düşük yetkili analistler yalnızca `RESTRICTED {OPS}` seviyesindeki izinli özet alanları görür; hassas koordinatlar `[REDACTED]` kalır.
3. **Geri Alınabilir Birleştirme (*Unmerge*) Hazırlığı:**
   - SAR yansımasının yanlış gemiye bağlandığı anlaşılırsa, ham gözlemler bozulmadan `unmerge()` çalıştırılır ve tüm türetilmiş uyarılar yeniden hesaplanır.
4. **Çift-Zamanlı Adli Kayıt:**
   - Karar anında hangi izlerin bilindiği `get_object_as_of()` ile geriye dönük kanıtlanır ve tüm adımlar SHA-256 hash zincirine yazılır.

---

## 4. Başarı Metrikleri

- **Tespit Gecikmesi (*Time-to-Cue*):** AIS kesintisinden ilk SAR/İHA görevlendirme önerisine kadar geçen süre.
- **Spoofing Red Oranı:** Kinematik olarak imkânsız çiftlerin otomatik elenme yüzdesi (hedef: `%100`).
- **ABAC Sızıntı Oranı:** Kısıtlı kullanıcıya sızan `SECRET` koordinat/kenar sayısı (hedef: `0`).
