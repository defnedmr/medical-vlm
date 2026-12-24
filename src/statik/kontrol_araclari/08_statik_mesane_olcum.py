"""
08_statik_mesane_olcum.py
-------------------------
Statik görüntülerde MESANE ne kadar yaygın? (görsel kontrolde 27 şüpheli çekimin 7'sinde
ANT görüntüde, böbreklerin altında mesane görüldü). YALNIZCA ÖLÇER, hiçbir şeyi değiştirmez.

İki ölçüt (224×448 bilateral, normalize [0,1]):
  1) Ayrı leke  : with_contour ile aynı maske (eşik 15/255, açma+kapama 3×3).
                  Böbrekler = sol yarıdaki ve sağ yarıdaki en büyük leke.
                  Mesane adayı = böbrek olmayan, merkezi yatayda orta bantta
                  (genişliğin %30–70'i) ve böbreklerin altında duran, en az
                  MIN_ORAN × (ortalama böbrek alanı) büyüklüğünde leke.
                  (Mesane böbreğe yapışıksa bu ölçüt kaçırır.)
  2) Alt-orta sinyal: toplam sinyalin alt-orta bölgedeki payı
                  (yatay %35–65, dikey alt %35). Yapışık mesaneyi de yakalar.

Doğrulama: kullanıcının mesane gördüğü 7 ANT görüntü (BILINEN) ne kadar yakalanıyor?
Alt-orta sinyal için eşik, bilinen 7'nin en küçük değeri alınarak da sayılır.

Girdi : statik_dataset/*.npy, statik_dataset/statik_dataset_index.csv (yalnızca görünüm için)
Çıktı : 03_Calisma/statik_mesane_olcum.csv  (sıra id + ölçütler; hasta bilgisi YOK)
Ekrana yalnızca sayım ve sıra id yazdırılır.
"""

from collections import Counter
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

BASE     = Path(r'D:\Masaüstü\Reflü\03_Calisma')
DATASET  = BASE / 'statik_dataset'
DS_INDEX = DATASET / 'statik_dataset_index.csv'
OUT_CSV  = BASE / 'statik_mesane_olcum.csv'

BILINEN  = [599, 317, 105, 99, 3, 129, 355]   # görsel kontrolde mesane görülen ANT sıra id'leri
MIN_ORAN = 0.05                               # aday leke >= ortalama böbrek alanının %5'i
K3 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))


def olc(img: np.ndarray) -> dict:
    h, w = img.shape
    u8 = (np.clip(img, 0, 1) * 255).astype(np.uint8)
    _, m = cv2.threshold(u8, 15, 255, cv2.THRESH_BINARY)          # with_contour ile aynı
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, K3)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, K3)
    n, lab, st, cen = cv2.connectedComponentsWithStats(m)
    blobs = [(i, st[i, cv2.CC_STAT_AREA], cen[i][0], cen[i][1]) for i in range(1, n)
             if st[i, cv2.CC_STAT_AREA] > 50]

    sol = max((b for b in blobs if b[2] < w / 2), key=lambda b: b[1], default=None)
    sag = max((b for b in blobs if b[2] >= w / 2), key=lambda b: b[1], default=None)
    bobrekler = [b for b in (sol, sag) if b is not None]
    bob_ids = {b[0] for b in bobrekler}
    ort_alan = np.mean([b[1] for b in bobrekler]) if bobrekler else 0
    alt_sinir = max((b[3] for b in bobrekler), default=0.6 * h)    # böbrek merkezlerinin en altı

    aday = [b for b in blobs if b[0] not in bob_ids
            and 0.30 * w <= b[2] <= 0.70 * w and b[3] > alt_sinir
            and ort_alan > 0 and b[1] >= MIN_ORAN * ort_alan]
    en_buyuk = max(aday, key=lambda b: b[1], default=None)

    toplam = float(img.sum())
    bolge = img[int(0.65 * h):, int(0.35 * w):int(0.65 * w)]
    return {'leke_sayisi': len(blobs),
            'mesane_leke': int(en_buyuk is not None),
            'leke_alan_orani': round(en_buyuk[1] / ort_alan, 3) if en_buyuk else 0.0,
            'alt_orta_sinyal': round(float(bolge.sum()) / toplam, 4) if toplam > 0 else 0.0}


idx = pd.read_csv(DS_INDEX, usecols=['sira_id', 'view'])
idx = idx[idx['sira_id'].apply(lambda s: (DATASET / f'{int(s)}.npy').exists())]

rows = [{'sıra id': int(r.sira_id), 'görüntü': str(r.view).upper(),
         **olc(np.load(DATASET / f'{int(r.sira_id)}.npy'))} for r in idx.itertuples(index=False)]
df = pd.DataFrame(rows).sort_values('sıra id')
df.to_csv(OUT_CSV, index=False)

# ── Ekran: yalnızca sayım + sıra id ───────────────────────────────────────────
print(f"Olculen goruntu: {len(df)}  {dict(Counter(df['görüntü']))}\n")

print("1) AYRI LEKE olarak mesane adayi:")
for v, g in df.groupby('görüntü'):
    print(f"   {v:5s}: {g['mesane_leke'].sum():4d} / {len(g)}  (%{100 * g['mesane_leke'].mean():.1f})")

print("\n2) ALT-ORTA SINYAL payi (ceyrekler):")
for v, g in df.groupby('görüntü'):
    q = g['alt_orta_sinyal'].quantile([.25, .5, .75, .9, .99]).round(4).tolist()
    print(f"   {v:5s}: %25={q[0]}  %50={q[1]}  %75={q[2]}  %90={q[3]}  %99={q[4]}")

b = df[df['sıra id'].isin(BILINEN)]
print(f"\nDOGRULAMA - bilinen {len(BILINEN)} mesaneli ANT (bulunan {len(b)}):")
print(b[['sıra id', 'görüntü', 'mesane_leke', 'leke_alan_orani', 'alt_orta_sinyal']].to_string(index=False))
print(f"   ayri leke olarak yakalanan: {int(b['mesane_leke'].sum())} / {len(b)}")

if len(b):
    esik = float(b['alt_orta_sinyal'].min())
    print(f"\nAlt-orta sinyal >= {esik} (bilinenlerin en kucugu) olan goruntu:")
    for v, g in df.groupby('görüntü'):
        k = (g['alt_orta_sinyal'] >= esik)
        print(f"   {v:5s}: {k.sum():4d} / {len(g)}  (%{100 * k.mean():.1f})")

for v, n in (('ANT', 15), ('POST', 5)):
    t = df[df['görüntü'] == v].nlargest(n, 'alt_orta_sinyal')
    print(f"\nEn yuksek alt-orta sinyal - {v} (statik_dataset_viz/<sira id>.png ile bakin):")
    print('   ' + ', '.join(f"{int(s)} ({a:.3f})" for s, a in zip(t['sıra id'], t['alt_orta_sinyal'])))

print(f"\nYazildi: {OUT_CSV}  (sira id + olcutler; hasta bilgisi yok)")
