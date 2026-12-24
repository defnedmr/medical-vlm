"""
06_statik_yon_kontrol.py
------------------------
Her statik çekimde ARKA (POST) görüntünün, ÖN (ANT) görüntünün yatay aynası olup
olmadığını İKİ ölçütle kontrol eder. Taraf ataması (hasta sağ/sol) bu varsayıma dayanır;
ters kaydedilmiş bir çekimde böbrek tablosundaki sağ/sol etiketleri yer değiştirmiş olur.

Ölçüt 1 — görüntü benzerliği (01'deki kontrolün aynısı):
    fark = corr(ayna(ANT), POST) - corr(ANT, POST)       > 0 ise beklenen yön
Ölçüt 2 — böbrek tutulum asimetrisi (göreli fonksiyon mantığı):
    asim = (sol yarı toplamı - sağ yarı toplamı) / toplam   (görüntü yarıları)
    Ayna ilişkisinde ANT ve POST asimetrisi ZIT işaretli olmalı.
    |asim| < ASIM_ESIK ise böbrekler simetrik -> bu ölçüt bilgi vermez.

Karar:
  BEKLENEN                     : fark > 0 ve asimetri çelişmiyor
  BEKLENEN (asimetri ters)     : fark > 0 ama asimetri aynı işaretli  -> göz atılabilir
  KARARSIZ (simetrik)          : fark <= 0, böbrekler simetrik (ölçüt 2 bilgi vermiyor)
  KARARSIZ (asimetri beklenen) : fark <= 0 ama asimetri ayna ilişkisini destekliyor
  TERS ŞÜPHESİ                 : fark <= -FARK_ESIK ve asimetri de aynı işaretli (iki ölçüt de ters)
  TERS ŞÜPHESİ (zayıf)         : fark <= 0 (eşiğin altında) ve asimetri aynı işaretli

Girdi : statik_dataset/statik_dataset_index.csv (çekim eşleştirmesi için), statik_dataset/*.npy
        (dışlanan, npy'si taşınmış görüntüler atlanır)
Çıktı : 03_Calisma/statik_yon_kontrol.csv   (yalnızca sıra id + ölçütler, hasta bilgisi YOK)
Ekrana yalnızca sayım ve sıra id yazdırılır. Hiçbir veri dosyasını değiştirmez.
"""

from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

BASE      = Path(r'D:\Masaüstü\Reflü\03_Calisma')
DATASET   = BASE / 'statik_dataset'
DS_INDEX  = DATASET / 'statik_dataset_index.csv'
OUT_CSV   = BASE / 'statik_yon_kontrol.csv'

FARK_ESIK = 0.02    # korelasyon farkı bundan küçükse "güçlü" sayılmaz
ASIM_ESIK = 0.05    # |asimetri| bundan küçükse böbrekler simetrik kabul edilir


def asimetri(img: np.ndarray) -> float:
    h, w = img.shape
    sol, sag = float(img[:, : w // 2].sum()), float(img[:, w // 2:].sum())
    return (sol - sag) / (sol + sag) if sol + sag > 0 else 0.0


def corr(a: np.ndarray, b: np.ndarray) -> float:
    a, b = a.ravel(), b.ravel()
    if a.std() == 0 or b.std() == 0:
        return float('nan')
    return float(np.corrcoef(a, b)[0, 1])


idx = pd.read_csv(DS_INDEX, dtype={'patient_id': str, 'study_date': str})
idx = idx[idx['sira_id'].apply(lambda s: (DATASET / f'{int(s)}.npy').exists())]

rows = []
for _, g in idx.groupby(['patient_id', 'study_date']):
    a = g[g['view'] == 'ant'].sort_values('sira_id')
    p = g[g['view'] == 'post'].sort_values('sira_id')
    if a.empty or p.empty:
        continue
    sa, sp = int(a.iloc[0]['sira_id']), int(p.iloc[0]['sira_id'])
    A, P = np.load(DATASET / f'{sa}.npy'), np.load(DATASET / f'{sp}.npy')

    r_duz, r_ayna = corr(A, P), corr(np.fliplr(A), P)
    fark = r_ayna - r_duz
    asA, asP = asimetri(A), asimetri(P)
    bilgili = max(abs(asA), abs(asP)) >= ASIM_ESIK
    ayni_isaret = bilgili and np.sign(asA) == np.sign(asP) and asA != 0 and asP != 0

    if fark > 0:
        karar = 'BEKLENEN (asimetri ters)' if ayni_isaret else 'BEKLENEN'
    elif ayni_isaret:
        karar = 'TERS SUPHESI' if fark <= -FARK_ESIK else 'TERS SUPHESI (zayif)'
    elif bilgili:
        karar = 'KARARSIZ (asimetri beklenen)'
    else:
        karar = 'KARARSIZ (simetrik)'

    rows.append({'ant sira id': sa, 'post sira id': sp,
                 'r_duz': round(r_duz, 4), 'r_ayna': round(r_ayna, 4), 'fark': round(fark, 4),
                 'asim_ant': round(asA, 4), 'asim_post': round(asP, 4), 'karar': karar})

df = pd.DataFrame(rows).sort_values(['karar', 'fark']).reset_index(drop=True)
df.to_csv(OUT_CSV, index=False)

# ── Ekran: yalnızca sayım + sıra id ───────────────────────────────────────────
print(f"Eslesen cekim (ANT+POST): {len(df)}\n")
sira = ['BEKLENEN', 'BEKLENEN (asimetri ters)', 'KARARSIZ (simetrik)',
        'KARARSIZ (asimetri beklenen)', 'TERS SUPHESI (zayif)', 'TERS SUPHESI']
say = Counter(df['karar'])
for k in sira:
    print(f"  {say.get(k, 0):4d}  {k}")

for k in ('TERS SUPHESI', 'TERS SUPHESI (zayif)'):
    t = df[df['karar'] == k].sort_values('fark')
    if len(t):
        print(f"\n{k} -- gorsellere bakin (statik_dataset_viz/<sira id>.png), en guclu ustte:")
        print(t[['ant sira id', 'post sira id', 'fark', 'asim_ant', 'asim_post']].to_string(index=False))

print(f"\nYazildi: {OUT_CSV}  (sira id + olcutler; hasta bilgisi yok)")
