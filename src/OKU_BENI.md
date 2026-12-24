# kod_son — veri setlerini üreten kodların son hali

Oluşturma: 19.11.2026. Buradaki dosyalar `code/` altındaki asılların **kopyasıdır**. Asıllar yerinde duruyor; model hattı (`code/vur`, `code/stages`) onları kullanır.
Hangi veri dosyasının geçerli olduğu: `../VERİ_SETLERİ_OKU_BENİ.md`.

```
kod_son/
  pinhole/   -> kidney_bilateral_dataset/ + VERİ_FİNAL_2.xlsx        (1769 görüntü)
    kontrol_araclari/   tek seferlik araçlar ve denemeler (yeniden üretimde gerekmez)
  statik/    -> statik_dataset/ + STATIK_VERI.xlsx                    (982 görüntü)
                statik_bobrek_dataset/ + STATIK_VERI_bobrek.xlsx      (2005 böbrek)
    kontrol_araclari/   tek seferlik karar araçları (yeniden üretimde gerekmez)
```

---

## pinhole/

| Sıra | Dosya | Görevi | Asıl adı |
|---|---|---|---|
| 0 | `00_data_audit.py` | DICOM tarama (PIN-HOLE serileri) + etiket eşleştirme → `audit/data_audit.csv` | aynı |
| 1 | `01_preprocessing.py` | Ön işleme: arka plan düzeltme → 224×448 bilateral kırpma (`contours[:4]`) → %2–98 normalizasyon. İlk 1550 görüntü → `preprocessed/` | aynı |
| 1b | `01b_preprocessing_devam.py` | Aynı işlem, ilk filtreye takılan 136 hasta → `preprocessed_devam/` | aynı |
| 2a | `02a_append_veri_final_devam.py` | 439 yeni görüntüyü Excel'e ekler (sıra id 1551–1989) | `append_veri_final_devam.py` |
| 2b | `02b_append_bilateral_npy_devam.py` | Aynı 439 görüntüyü `kidney_bilateral_dataset/`'e kopyalar | `append_bilateral_npy_devam.py` |
| 1c | `01c_top1.py` | Karşı böbrek temizliği: aynı ön işleme, maske `contours[:1]` (470 görüntü, görsel kontrolle seçildi) | aynı |
| — | `visualize_crops.py` | Kırmızı konturlu kontrol görselleri. **Ana klasörde kalmalı:** statik `_ortak.py` kontur çizimini buradan okur. | aynı |

**Yeniden üretim sırası:** `00 → 01 → 01b → 02a → 02b → 01c`. Arada elle yapılan adımlar var, aşağıda listeleniyor.

### pinhole/kontrol_araclari/ — tek seferlik araçlar ve denemeler

Yeniden üretimde gerekmez. Kararların nasıl verildiğinin kaydı olarak saklanıyor.

| Dosya | Ne için kullanıldı | Asıl adı |
|---|---|---|
| `03_taraf_etiketle.py` | Görüntünün hangi böbreği gösterdiğini klavyeyle elle etiketleme → `taraf` sütunu | `taraf_etiketle.py` |
| `01x_esik_ve_top_denemesi.py` | 367 kötü kırpımda böbrek ayırma eşiği denemesi (`threshold_test/thresh_*`). Aynı dosyada `contours[:1]`/`[:2]` yapılarak `bilateral_top1` / `bilateral_top2` üretildi. Top1 seçildi → `01c_top1.py` | `01_preprocessing copy.py` |
| `visualize_crops_devam.py` | `preprocessed_devam` için görsel kontrol | aynı |
| `find_horseshoe_kidneys.py` | Orta hatta birleşik (at nalı) böbrek adaylarını bulma | aynı |

Alınmayanlar (`code/` içinde duruyor): `recrop_test.py` (uygulanmayan sıkı kırpma denemesi), `create_kidney_dataset.py` (eski `kidney_dataset/`), keşif ve hata ayıklama betikleri (`explore_dicom.py`, `debug_pipeline.py`, `check_audit.py`, `save_pngs.py`).

**Kodu olmayan, elle yapılan adımlar:**
- İlk 1550 görüntünün `preprocessed/`'tan `kidney_bilateral_dataset/{sıra id}.npy` olarak kopyalanması. Dosyalar birebir kopya, doğrulandı.
- Top1 sonuçlarının veri setine konması. `threshold_test/bilateral_top1` ile birebir aynı, doğrulandı.
- 178 tekrar ve 42 yönü belirsiz görüntünün çıkarılması. Listeler `kidney_bilateral_dataset_tekrar_silinen/` ve `_belirsiz/` klasörlerinde.
- `taraf` sütununun `VERİ_FİNAL_2.xlsx`'e eklenmesi.

**Notlar:**
- Pinhole kodları tam yol kullanır (`D:\Masaüstü\Reflü\...`), klasörden bağımsız çalışır.
- **İstisna:** `02a` ve `02b` göreli yol kullanır, `03_Calisma` klasöründen çalıştırılmalı.
- `01c_top1.py` orijinal klasörün üzerine yazmamak için `threshold_test/bilateral_top1_yeniden/` klasörüne yazar.

---

## statik/

Ayarlar pinhole ile **birebir aynı**. `_ortak.py`, işleme fonksiyonlarını kopyalamadan doğrudan `../pinhole/01_preprocessing.py` ve `../pinhole/visualize_crops.py` dosyalarından okur. Bu yüzden `pinhole/` ve `statik/` klasörleri **yan yana kalmalı**.

**Sıfırdan yeniden üretim sırası:** `00 → 01 → 02 → 05 → 10 → 11` (+ isteğe bağlı `04`)

| Sıra | Dosya | Görevi |
|---|---|---|
| — | `_ortak.py` | Ortak fonksiyonlar (pinhole'dan) + `bilateral_crop_topk`, `mesane_olc` |
| 0 | `00_statik_audit.py` | `DMSA STATIK` serileri. Her kare bir satır. ANT/POST cihazın görünüm kodundan (`ViewCodeSequence`) alınır. |
| 1 | `01_statik_preprocessing.py` | Pinhole ile aynı ön işleme (top1 yok, iki böbrek birlikte) + böbrek kırpımları + hasta başına görsel |
| 2 | `02_statik_veri_seti.py` | `STATIK_VERI.xlsx` (görüntü başına: sağ/sol vur-grade) ve böbrek tablosu, sıra id'li klasörler |
| 5 | `05_statik_dislama.py` | Tüm dışlamalar, gerekçeleriyle. Görsel kontrol kararları dosyada sabit listeler halinde. |
| 10 | `10_statik_mesane_konum.py` | Mesane temizliği: iki böbreğin arasında ve altındaki bileşen maskeden ve görüntüden silinir, kırpma yeniden yapılır |
| 11 | `11_statik_mesane_geri_al.py` | Onaylanan 11 temizlenmiş görüntüyü aynı sıra id ile veri setine geri koyar |
| 4 | `04_statik_viz_klasoru.py` | `statik_dataset_viz/{sıra id}.png` (isteğe bağlı) |
| — | `visualize_statik.py` | Hasta başına kırmızı konturlu görseller (01 çağırır) |

### statik/kontrol_araclari/ — TEK SEFERLİK karar araçları

Veriyi değiştirmezler, yeniden üretimde **gerekmezler**. Görsel kontrolde verilen kararlar `05` ve `11`'in içine sabit listeler halinde yazıldı. Bu araçlar, kararların nasıl verildiğinin kaydı olarak saklanıyor.

| Dosya | Ne için kullanıldı | Sonucu |
|---|---|---|
| `03_statik_soru_isaretleri.py` | "?" etiketli böbrekleri ham etiketleriyle listelemek | 05: "?" kuralı (3 hasta) |
| `06_statik_yon_kontrol.py` | ANT/POST ayna kontrolü (korelasyon + tutulum asimetrisi) → 27 şüpheli | 05: `EK_DISLA` (yön belirsiz) |
| `07_statik_yon_panel.py` | Şüpheliler için ÖN / ÖN-AYNALI / ARKA panelleri (görsel karar) | aynı |
| `08_statik_mesane_olcum.py` | Mesane yaygınlığı ölçümü | 05: `MESANE_IDS` |
| `hasta_bul.py` | Sıra id'den hasta adını bulmak. **Çıktısı hasta adı içerir, yalnızca kendi ekranınızda bakın.** | — |

**Alınmayan:** `09_statik_mesane_top2.py`. Başarısız bir denemeydi, mesanenin yerine küçük böbreği siliyordu. Asıl klasörde (`code/statik/`) kayıt için duruyor.

---

## Dikkat

- **Buradaki kodlar asıllarıyla aynı çıktı yollarına yazar** (`D:\Masaüstü\Reflü\03_Calisma\...`). Yani bir kopya değil, gerçek veri setini etkiler.
  - Çoğu betik var olan çıktının üzerine yazmaz, durur.
  - `05` ve `11` tekrar çalıştırılırsa yapılmış işi algılar ve bir şey değiştirmez.
  - Yine de buradan bir şey çalıştırmadan önce `../VERİ_SETLERİ_OKU_BENİ.md`'ye bakın.
- **Asıl kopya hangisi:** `code/statik/_ortak.py` pinhole dosyalarını `code/` içinde arar, buradaki kopya `kod_son/pinhole/` içinde. İkisi de çalışır. Bir düzeltme yapılırsa iki yerde de yapılmalı.
- **Gizlilik:** Ara CSV'lerde (`audit/`, `audit_statik/`, index dosyaları) DICOM klasör adları, yani hasta adları var. Paylaşmayın.
