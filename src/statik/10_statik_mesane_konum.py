"""
10_statik_mesane_konum.py
-------------------------
Mesaneyi KONUMA göre çıkarır (09'daki top2 boyuta göre seçtiği için başarısız oldu:
mesane bir böbrekten büyük olduğunda küçük böbreği silip mesaneyi tuttu).

Yöntem (ham kare, preprocessing ile aynı adımlar; pinhole fonksiyonları değişmez):
  1. DICOM -> background_correction -> crop_detection_mask   (aynı)
  2. Maskede lekeler (kontur) bulunur. MESANE = en büyük 4 lekeden, başka İKİ lekenin
     yatayda ARASINDA ve ikisinden de AŞAĞIDA duran leke (o iki leke = böbrekler;
     aralarında en az görüntü genişliğinin %15'i kadar yatay mesafe olmalı).
  3. Mesane lekesi (5×5 ile hafif genişletilmiş, böbrek pikselleri hariç) hem MASKEDEN hem
     GÖRÜNTÜDEN sıfırlanır -> bilateral_crop (aynı, contours[:4]) -> normalize.
     Böylece kırpma kutusu ve orta çizgi iki böbreğe göre hesaplanır; böbrek maskesinin
     ~10 px genişletilmesi mesane kenarını geri getiremez.
  Mesane bulunamazsa (ör. böbreğe yapışık) görüntü DEĞİŞTİRİLMEZ.

Kontrol:
  - K=4 (değişiklik yok) yeniden üretim mevcut görüntüyle birebir aynı mı (doğru kaynak)
  - Kırpmayı belirleyen en büyük iki leke gerçekten böbrek sayılan iki leke mi (ham maskede)
    (09'daki hata: sonuç görüntüsünde yarıya düşen mesane "böbrek" sanılmıştı)
  Karar: TEMIZLENDI / SUPHELI (kırpma böbrek çiftinden hesaplanmadı) / MESANE BULUNAMADI
  SON KARAR PANELLERDEN: HAM (yeşil = böbrek sayılan, kırmızı = mesane sayılan) | ÖNCE | SONRA

YALNIZCA MESANE_IDS'e uygulanır. VERİ SETİNE DOKUNMAZ.
Çıktı : 03_Calisma/statik_mesane_konum/{id}.npy, {id}_goruntu_solu.npy, {id}_goruntu_sagi.npy, sonuc.csv
        03_Calisma/statik_mesane_konum_panel/{id}.png
Ekrana yalnızca sayım ve sıra id yazdırılır. Var olan çıktı klasörünün üzerine yazmaz.
"""

from collections import Counter
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import pydicom
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from _ortak import (background_correction, crop_detection_mask, crop_region_mask,
                    bilateral_crop, extract_individual_kidney, percentile_normalize,
                    with_contour, mesane_olc, TARGET_H, KIDNEY_W)

BASE      = Path(r'D:\Masaüstü\Reflü\03_Calisma')
ESKI_DIR  = BASE / 'statik_dataset_dislanan'
DS_INDEX  = BASE / 'statik_dataset' / 'statik_dataset_index.csv'
PRE_INDEX = BASE / 'statik_preprocessed' / 'statik_index.csv'
AUDIT_CSV = BASE / 'audit_statik' / 'statik_audit.csv'
OUT_DIR   = BASE / 'statik_mesane_konum'
PANEL_DIR = BASE / 'statik_mesane_konum_panel'

MESANE_IDS = [3, 9, 10, 99, 105, 129, 139, 187, 188, 213, 222, 317, 355, 390, 429, 445, 452,
              597, 599, 652, 711, 759, 773, 823, 876, 887, 897, 1014, 1058]
MIN_ALAN       = 30      # ham maskede dikkate alınacak en küçük leke (piksel)
MIN_AYRIM      = 0.15    # iki böbrek arası yatay mesafe >= genişlik × bu oran
MIN_BOBREK_ORN = 0.25    # sonuçta küçük böbrek alanı >= büyüğün bu oranı

if OUT_DIR.exists() and any(OUT_DIR.glob('*.npy')):
    raise SystemExit(f"DURDU: {OUT_DIR.name}/ zaten dolu (uzerine yazilmaz).")
OUT_DIR.mkdir(parents=True, exist_ok=True)
PANEL_DIR.mkdir(parents=True, exist_ok=True)


def read_frame(filepath: str, frame: int) -> np.ndarray:
    ds = pydicom.dcmread(filepath)
    arr = ds.pixel_array
    img = (arr[frame] if arr.ndim == 3 else arr).astype(np.float32)
    return img * float(getattr(ds, 'RescaleSlope', 1.0)) + float(getattr(ds, 'RescaleIntercept', 0.0))


def merkez(c):
    M = cv2.moments(c)
    return (M['m10'] / M['m00'], M['m01'] / M['m00']) if M['m00'] > 0 else (0.0, 0.0)


def mesane_bul(mask: np.ndarray):
    """(mesane konturu ya da None, böbrek sayılan iki kontur listesi)."""
    w = mask.shape[1]
    cs, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cs = sorted([c for c in cs if cv2.contourArea(c) >= MIN_ALAN], key=cv2.contourArea, reverse=True)[:4]
    bilgi = [(c, *merkez(c)) for c in cs]
    adaylar = []
    for i, (c, cx, cy) in enumerate(bilgi):
        digerleri = [b for j, b in enumerate(bilgi) if j != i]
        for a in range(len(digerleri)):
            for b in range(a + 1, len(digerleri)):
                (ca, xa, ya), (cb, xb, yb) = digerleri[a], digerleri[b]
                if (abs(xa - xb) >= MIN_AYRIM * w and min(xa, xb) < cx < max(xa, xb)
                        and cy > max(ya, yb)):
                    adaylar.append((cv2.contourArea(ca) + cv2.contourArea(cb), c, [ca, cb]))
    if not adaylar:
        return None, []
    _, mes, bob = max(adaylar, key=lambda t: t[0])     # en büyük böbrek çiftine göre
    return mes, bob


def mesaneyi_cikar(bc: np.ndarray, m: np.ndarray, mes, bob):
    """Mesaneyi hem MASKEDEN hem GÖRÜNTÜDEN sıfırlar (böbrek pikselleri korunur).
    Görüntüden de silinir çünkü bilateral_crop böbrek maskesini ~10 px genişletir;
    mesane böbreğe yakınsa kenarı aksi halde geri gelirdi."""
    f_mes = np.zeros(m.shape, np.uint8)
    cv2.drawContours(f_mes, [mes], -1, 255, cv2.FILLED)
    f_mes = cv2.dilate(f_mes, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)), iterations=2)
    f_bob = np.zeros(m.shape, np.uint8)
    cv2.drawContours(f_bob, bob, -1, 255, cv2.FILLED)
    f_mes[f_bob > 0] = 0                       # böbreğe asla dokunma
    bc2, m2 = bc.copy(), m.copy()
    bc2[f_mes > 0] = 0
    m2[f_mes > 0] = 0
    return bc2, m2


def kirpma_bobreklerden(m2: np.ndarray, bob) -> bool:
    """Kırpmayı belirleyen en büyük iki leke gerçekten 'böbrek' sayılan iki leke mi?
    (bilateral_crop orta çizgiyi ve kutuyu contours[:2]'den hesaplar)"""
    cs, _ = cv2.findContours(m2, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cs = sorted(cs, key=cv2.contourArea, reverse=True)[:2]
    if len(cs) < 2 or len(bob) < 2:
        return False
    hedef = sorted(merkez(c) for c in bob)
    simdi = sorted(merkez(c) for c in cs)
    return all(abs(a[0] - b[0]) <= 3 and abs(a[1] - b[1]) <= 3 for a, b in zip(hedef, simdi))


ds  = pd.read_csv(DS_INDEX, usecols=['sira_id', 'source_path'])
pre = pd.read_csv(PRE_INDEX, usecols=['bilateral_path', 'folder', 'instance_num', 'frame', 'view_guess'])
aud = pd.read_csv(AUDIT_CSV, usecols=['filepath', 'folder', 'instance_num', 'frame', 'view_guess'])
ANAHTAR = ['folder', 'instance_num', 'frame', 'view_guess']
if aud.duplicated(ANAHTAR).any():
    raise SystemExit("DURDU: audit'te tekrarli anahtar - eslesme tek degil.")
kay = ds.merge(pre.merge(aud, on=ANAHTAR, how='left'),
               left_on='source_path', right_on='bilateral_path', how='left').set_index('sira_id')

rows = []
for sid in MESANE_IDS:
    # mevcut (mesaneli) hal: dışlananlarda ya da — sıfırdan çalıştırmada, 05 bu id'yi
    # MESANE_TEMIZLENEN nedeniyle dışlamadıysa — veri setinde ya da mesane_oncesi yedeğinde
    adaylar = [ESKI_DIR / 'mesane_oncesi' / f'{sid}.npy', ESKI_DIR / f'{sid}.npy',
               BASE / 'statik_dataset' / f'{sid}.npy']
    eski_p = next((p for p in adaylar if p.exists()), adaylar[1])
    if not eski_p.exists() or sid not in kay.index or not isinstance(kay.loc[sid, 'filepath'], str):
        rows.append({'sıra id': sid, 'karar': 'ATLANDI (dosya/kaynak yok)'})
        continue
    r = kay.loc[sid]
    eski = np.load(eski_p)
    img = read_frame(r['filepath'], int(r['frame']))
    bc = background_correction(img)
    m = crop_detection_mask(bc)
    if cv2.countNonZero(m) == 0:
        m = crop_region_mask(img)

    k4, _ = bilateral_crop(bc, m)
    if k4 is not None and not np.array_equal(percentile_normalize(k4), eski):
        # eski_p zaten temizlenmiş olabilir (veri setine geri alınmış) -> mesaneli hali K=4'tür
        eski = percentile_normalize(k4)
    ayni = k4 is not None and np.array_equal(percentile_normalize(k4), eski)

    mes, bob = mesane_bul(m)
    dogru_cift = False
    if mes is None:
        yeni, bil = eski, None
        karar = 'MESANE BULUNAMADI'
    else:
        bc2, m2 = mesaneyi_cikar(bc, m, mes, bob)
        bil, _ = bilateral_crop(bc2, m2)
        if bil is None:
            rows.append({'sıra id': sid, 'karar': 'HATA (kirpma basarisiz)'})
            continue
        yeni = percentile_normalize(bil)
        dogru_cift = kirpma_bobreklerden(m2, bob)
        karar = 'TEMIZLENDI' if dogru_cift else 'SUPHELI'
        np.save(OUT_DIR / f'{sid}.npy', yeni)
        g_sol = extract_individual_kidney(bil, 'right')     # pinhole: 'right' = görüntünün solu
        g_sag = extract_individual_kidney(bil, 'left')
        z = np.zeros((TARGET_H, KIDNEY_W), np.float32)
        np.save(OUT_DIR / f'{sid}_goruntu_solu.npy', percentile_normalize(g_sol if g_sol is not None else z))
        np.save(OUT_DIR / f'{sid}_goruntu_sagi.npy', percentile_normalize(g_sag if g_sag is not None else z))

    rows.append({'sıra id': sid, 'görüntü': str(r['view_guess']).upper(), 'yeniden_uretim_ayni': ayni,
                 'mesane_bulundu': mes is not None, 'kirpma_bobrek_ciftinden': dogru_cift, 'karar': karar})

    # panel: HAM (tespit) | ÖNCE | SONRA
    u8 = cv2.normalize(bc, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    ham = cv2.cvtColor(u8, cv2.COLOR_GRAY2RGB)
    if bob:
        cv2.drawContours(ham, bob, -1, (0, 255, 0), 1)
    if mes is not None:
        cv2.drawContours(ham, [mes], -1, (255, 0, 0), 1)
    fig, axes = plt.subplots(1, 3, figsize=(15, 3.8), gridspec_kw={'width_ratios': [1, 2, 2]})
    axes[0].imshow(ham); axes[0].set_title('HAM: yeşil=böbrek, kırmızı=mesane', fontsize=8)
    axes[1].imshow(with_contour(eski), aspect='auto'); axes[1].set_title('ÖNCE (mevcut)', fontsize=9)
    axes[2].imshow(with_contour(yeni), aspect='auto')
    axes[2].set_title('SONRA (mesane maskeden çıkarıldı)' if mes is not None else 'SONRA = ÖNCE (mesane bulunamadı)', fontsize=9)
    for ax in axes:
        ax.axis('off')
    fig.suptitle(f'sıra {sid}  {str(r["view_guess"]).upper()}  ->  {karar}', fontsize=10)
    plt.tight_layout(); plt.savefig(str(PANEL_DIR / f'{sid}.png'), dpi=100); plt.close()

out = pd.DataFrame(rows)
out.to_csv(OUT_DIR / 'sonuc.csv', index=False)

print(f"Islenen: {len(out)}  (MESANE_IDS)\n")
if 'yeniden_uretim_ayni' in out:
    yu = out['yeniden_uretim_ayni'].dropna()
    print(f"Kontrol - K=4 yeniden uretim mevcut goruntuyle BIREBIR ayni: {int(yu.sum())} / {len(yu)}\n")
for k, v in Counter(out['karar']).most_common():
    print(f"  {v:3d}  {k:20s} {out.loc[out['karar'] == k, 'sıra id'].astype(int).tolist()}")
print(f"\nPaneller: {PANEL_DIR}  (HAM tespit | ONCE | SONRA)")
print(f"Sonuclar: {OUT_DIR / 'sonuc.csv'}   -- veri setine DOKUNULMADI")
