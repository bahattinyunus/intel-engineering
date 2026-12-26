# Katkı Rehberi (*Contributing*)

`intel-engineering` deposu, satıcıdan bağımsız (*vendor-neutral*) bir istihbarat mühendisliği ve karar destek referans atlasıdır. Katkı sağlamadan önce aşağıdaki ilkeleri kontrol edin.

## Temel İlkeler

1. **Satıcı ve Marka Bağımsızlığı:** Katkılarda kapalı kaynak ticari istihbarat/savunma yazılımı markaları, kurucu adları veya belirli müşteri/olay referansları yer almamalıdır. Yalnızca açık kaynak araçlar, açık standartlar ve genel mühendislik kavramları kullanılır.
2. **Dil ve Kodlama:** Dokümantasyon ve kod yorumları **Türkçe** yazılır; yerleşik İngilizce teknik terimler parantez içinde verilir. Tüm metin dosyaları BOM'suz **UTF-8** olmalıdır.
3. **Air-Gapped Dostu Örnekler:** Prototipler mümkün olduğunca sıfır/asgari dış bağımlılıkla çalışmalı; web ve görsel varlıklar harici CDN veya `<script>`/`<foreignObject>` içeren SVG kullanmamalıdır.
4. **Mermaid Standardı:** Parantez, iki nokta veya özel karakter içeren Mermaid düğüm etiketleri çift tırnak içine alınır (`id["Etiket (Detay)"]`).

## Yerel Doğrulama Adımları

Pull request açmadan önce aşağıdaki komutların sıfır hatayla geçtiğini doğrulayın:

```powershell
python examples/mini-ontology-engine/demo.py
python examples/entity-resolution-lab/fellegi_sunter.py
python examples/agent-evals-harness/eval_runner.py
python -m pytest -v
```
