# Rapor şeması kullanım planı

Şema: `src/data/schemas/dmsa_report.schema.json` · Doğrulayıcı: `src/validation/report_checks.py`

## 1. Temel fikir

Model **her zaman tam şemayı** doldurur. Kullanıcının sorusu, bu şemadan seçilen alanlarla cevaplanır.

```
görüntü(ler) → LingShu: tam şema JSON → check_report → önbellek (muayene başına 1 kez)
soru → ilgili alanlar → alanları seç → akıcı cevap (şablon)
```

## 2. Eğitim verisi

- **Kaynak:** rapor metni → şema JSON (yerel çıkarım, harici API yok). `check_report`'tan geçmeyen rapor eğitime girmez.
- **Görüntü ile rapor aynı muayeneye ait olmalı.**
- **Örnek türleri** (aynı JSON'dan):
  - Tam rapor: soru "Raporla", cevap `kidneys` + `impression`.
  - Tek alan: soru "Sol böbrekte defekt var mı?", cevap yalnızca o alan.
    Bu örnekler yalnızca eğitimi güçlendirmek içindir; çıkarımda kullanılmaz.
- **Cevap formatı:** sıkıştırılmış JSON, şemadaki enum değerleri, İngilizce.
- **Format:** LLaMA-Factory ShareGPT (`messages` + `images`). Görüntüler `.npy` → uint8 PNG.

## 3. Alanları kim doldurur

| Alan | Doldurulma |
|---|---|
| `kidneys.*`, `impression` | Model |
| `case_id`, `report_meta.technical_notes` | Hat (girdiden bilinir) |
| `evidence`, `unmapped` | Eğitimde `[]` |
| `split_function` | `null` (model yüzde uydurmasın) |
| `report_meta.comparison` | Önceki çekim verilmedikçe `null` |

## 4. "Bilmiyorum" kuralı

`null` = raporda geçmiyor, belirsiz demek değil. İki durum ayrı tutulur:

| Durum | Cevap |
|---|---|
| Raporda geçmiyor | `"not_reported"` |
| Raporda belirsiz | `certainty: "possible"`, `interpretation: "indeterminate"`, `technical_notes: "suboptimal"` |

- Bağlı alanlar birlikte sorulur: `uptake` + `uptake_severity` + `uptake_extent`, `size` + `size_severity`, `defects.present` + `sites`.
- Tek alan sorularında anormal cevaplar daha sık örneklenir.
- Soru cevabı içermez; taraf ve görüntü türü soruda verilir.
- **Hocaya/hekime sorulacak:** raporda yazılmaması "normal" mi demek? Öyleyse bazı alanlarda `null` → `normal`.

## 5. Görüntü birimi

- **Statik (ANT/POST):** iki böbrek birlikte görünür, tam şema doldurulur. İlk ince ayar burada.
- **Pinhole:** tek böbrek görünür, hedef yalnızca `kidneys.<taraf>`. Tablolarda tarih olmadığı için muayene bazlı birleştirme şimdilik yapılamaz.
- **VUR/grade şemaya eklenmez.** Ayrı bir soru-cevap görevi olarak eğitilir.

## 6. Çıkarım (agent)

`report → validate → answer` (ayrıntı: [agent_plani.md](agent_plani.md))

1. Model tam şemayı üretir, `check_report` ile doğrulanır. Hatalı çıktı yeniden üretilir ya da işaretlenir.
2. **Answer:** LingShu (görüntüsüz) yalnızca şema JSON'u ve soruyla cevaplar, `used_fields` ile birlikte. Cevap otomatik kontrol edilir; başarısızsa şablonla kurulan cevaba dönülür. Şemada olmayan bilgi istenirse "not available in the report" denir. Kullanılan alanlar cevabın yanında gösterilir.

## 7. Değerlendirme

- Alan bazlı doğruluk/F1 (`defects.present`, `uptake`, `interpretation`…), şema geçerlilik oranı.
- `not_reported` oranı (coverage) doğrulukla birlikte raporlanır.
- ROUGE/BERTScore yalnızca `impression` için.
- Zero-shot baseline aynı promptla ölçülür.

## 8. Yapılacaklar

- [ ] Rapor metinlerinin yerini ve muayeneyle eşleşmesini netleştir (`rapor_kavram_taraf.csv` → şema eşlemesi).
- [ ] Rapor → şema JSON çıkarımı
- [ ] JSON → ShareGPT eğitim dosyası (tam rapor + tek alan örnekleri)
- [ ] Hasta bazlı bölme (pinhole + statik birlikte)
- [ ] Alt şemayla tek alan doğrulama fonksiyonu
- [ ] Alan → cümle şablonları
