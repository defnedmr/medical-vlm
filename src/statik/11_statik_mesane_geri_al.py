"""
11_statik_mesane_geri_al.py
---------------------------
Mesanesi KONUM kuralıyla temizlenen (10_statik_mesane_konum.py) ve kullanıcının panellerden
onayladığı görüntüleri veri setine GERİ ALIR — aynı sıra id ile.

Her GERI_AL görüntüsü için:
  Görüntü tablosu : satır STATIK_VERI_dislanan.xlsx'ten STATIK_VERI.xlsx'e geri taşınır
                    (yalnızca dışlama nedeni 'mesane...' ise; başka nedenle dışlananlara DOKUNMAZ)
  Bilateral       : statik_mesane_konum/{id}.npy -> statik_dataset/{id}.npy
                    eski hal -> statik_dataset_dislanan/mesane_oncesi/{id}.npy
  Böbrek kırpımı  : bu görüntünün böbrek satırları tabloda zaten duruyordu (yalnız eski kırpımla);
                    dosyaları temizlenmiş görüntüden kesilenlerle DEĞİŞTİRİLİR
                    (ANT: hastanın sağı = görüntünün solu; POST: hastanın sağı = görüntünün sağı)
                    eski kırpım -> statik_bobrek_dataset/mesane_oncesi/{böbrek sıra id}.npy
  Görsel          : statik_dataset_viz/{id}.png yeniden çizilir (eskisi viz/mesane_oncesi/)
Kayıt: 03_Calisma/statik_mesane_geri_alinan.csv (sıra id + yöntem; hasta bilgisi yok)
Tablolar değişmeden önce yedeklenir: *_yedek_mesane_oncesi.xlsx
Görüntü zaten veri setindeyse (sıfırdan çalıştırmada 05, MESANE_TEMIZLENEN'i dışlamaz):
  tabloya dokunulmaz, yalnızca dosyalar temizlenmiş haliyle değiştirilir; zaten aynıysa atlanır.
Ekrana yalnızca sayım ve sıra id yazdırılır.
"""

import shutil
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

from _ortak import with_contour

BASE        = Path(r'D:\Masaüstü\Reflü\03_Calisma')
VERI        = BASE / 'STATIK_VERI.xlsx'
VERI_DIS    = BASE / 'STATIK_VERI_dislanan.xlsx'
BOBREK      = BASE / 'STATIK_VERI_bobrek.xlsx'
DATASET     = BASE / 'statik_dataset'
DATASET_DIS = BASE / 'statik_dataset_dislanan'
BOB_DATASET = BASE / 'statik_bobrek_dataset'
VIZ         = BASE / 'statik_dataset_viz'
KONUM       = BASE / 'statik_mesane_konum'
KAYIT       = BASE / 'statik_mesane_geri_alinan.csv'

# Kullanıcının panellerden onayladığı (597 hariç: 'yön belirsiz' nedeniyle dışlı kalır)
GERI_AL = [3, 99, 105, 129, 213, 317, 355, 429, 887, 897, 1014]


def png_yaz(path: Path, img: np.ndarray) -> None:
    bgr = cv2.cvtColor((np.clip(with_contour(img), 0, 1) * 255).astype(np.uint8), cv2.COLOR_RGB2BGR)
    ok, buf = cv2.imencode('.png', bgr)
    buf.tofile(str(path))


def yedekle(p: Path):
    y = p.with_name(p.stem + '_yedek_mesane_oncesi.xlsx')
    if not y.exists():
        shutil.copy2(p, y)


veri, dis, bob = pd.read_excel(VERI), pd.read_excel(VERI_DIS), pd.read_excel(BOBREK)
for p in (VERI, VERI_DIS, BOBREK):
    yedekle(p)
for d in (DATASET_DIS / 'mesane_oncesi', BOB_DATASET / 'mesane_oncesi', VIZ / 'mesane_oncesi'):
    d.mkdir(parents=True, exist_ok=True)

def kirpimlari_yenile(sid: int, gorunum: str) -> int:
    """Görüntünün böbrek kırpımlarını temizlenmiş halden kesilenlerle değiştirir."""
    bob_sat = bob[bob['görüntü sıra id'] == sid]
    for _, b in bob_sat.iterrows():
        hasta_sag = str(b['taraf']).upper().startswith('SA')
        if gorunum == 'ANT':
            kaynak = 'goruntu_solu' if hasta_sag else 'goruntu_sagi'
        else:
            kaynak = 'goruntu_sagi' if hasta_sag else 'goruntu_solu'
        kid = int(b['sıra id'])
        hedef = BOB_DATASET / f'{kid}.npy'
        if hedef.exists() and not (BOB_DATASET / 'mesane_oncesi' / f'{kid}.npy').exists():
            shutil.move(str(hedef), str(BOB_DATASET / 'mesane_oncesi' / f'{kid}.npy'))
        shutil.copy2(KONUM / f'{sid}_{kaynak}.npy', hedef)
    return len(bob_sat)


geri, yenilenen, atla, kayit = [], [], [], []
for sid in GERI_AL:
    satir = dis[dis['sıra id'] == sid]
    if sid in set(veri['sıra id']):
        # Sıfırdan çalıştırmada 05 bu görüntüyü dışlamaz (MESANE_TEMIZLENEN) -> tablo değişmez,
        # yalnızca dosyalar temizlenmiş haliyle değiştirilir. Zaten aynıysa dokunulmaz.
        yeni_p, mevcut = KONUM / f'{sid}.npy', DATASET / f'{sid}.npy'
        if yeni_p.exists() and mevcut.exists() and not np.array_equal(np.load(yeni_p), np.load(mevcut)):
            if not (DATASET_DIS / 'mesane_oncesi' / f'{sid}.npy').exists():
                shutil.move(str(mevcut), str(DATASET_DIS / 'mesane_oncesi' / f'{sid}.npy'))
            shutil.copy2(yeni_p, mevcut)
            gor = str(veri.loc[veri['sıra id'] == sid, 'görüntü'].iloc[0]).upper()
            n = kirpimlari_yenile(sid, gor)
            if (VIZ / f'{sid}.png').exists() and not (VIZ / 'mesane_oncesi' / f'{sid}.png').exists():
                shutil.move(str(VIZ / f'{sid}.png'), str(VIZ / 'mesane_oncesi' / f'{sid}.png'))
            png_yaz(VIZ / f'{sid}.png', np.load(mevcut))
            yenilenen.append(sid)
            kayit.append({'sıra id': sid, 'görüntü': gor, 'böbrek kırpımı yenilenen': n,
                          'yöntem': 'mesane konum kurali (10_statik_mesane_konum.py) - dosya yenilendi'})
        else:
            atla.append((sid, 'zaten veri setinde, temizlenmis haliyle ayni'))
        continue
    if satir.empty:
        atla.append((sid, 'dislanan tablosunda yok')); continue
    if not str(satir.iloc[0]['dislama nedeni']).startswith('mesane'):
        atla.append((sid, 'dislama nedeni mesane degil -> dokunulmadi')); continue
    yeni_p = KONUM / f'{sid}.npy'
    if not yeni_p.exists():
        atla.append((sid, 'temizlenmis dosya yok')); continue

    # bilateral
    eski_p = DATASET_DIS / f'{sid}.npy'
    if eski_p.exists():
        shutil.move(str(eski_p), str(DATASET_DIS / 'mesane_oncesi' / f'{sid}.npy'))
    shutil.copy2(yeni_p, DATASET / f'{sid}.npy')

    # böbrek kırpımları
    gorunum = str(satir.iloc[0]['görüntü']).upper()
    n_bob = kirpimlari_yenile(sid, gorunum)

    # görsel
    if (VIZ / f'{sid}.png').exists():
        shutil.move(str(VIZ / f'{sid}.png'), str(VIZ / 'mesane_oncesi' / f'{sid}.png'))
    png_yaz(VIZ / f'{sid}.png', np.load(DATASET / f'{sid}.npy'))

    geri.append(sid)
    kayit.append({'sıra id': sid, 'görüntü': gorunum, 'böbrek kırpımı yenilenen': n_bob,
                  'yöntem': 'mesane konum kurali (10_statik_mesane_konum.py): iki bobregin arasinda ve '
                            'altindaki leke maskeden ve goruntuden silindi, kirpma yeniden yapildi'})

if geri:
    geri_sat = dis[dis['sıra id'].isin(geri)].drop(columns=['dislama nedeni'])
    veri = pd.concat([veri, geri_sat], ignore_index=True).sort_values('sıra id').reset_index(drop=True)
    dis = dis[~dis['sıra id'].isin(geri)]
    veri.to_excel(VERI, index=False)
    dis.to_excel(VERI_DIS, index=False)
if kayit:
    onceki = pd.read_csv(KAYIT) if KAYIT.exists() else pd.DataFrame()
    pd.concat([onceki, pd.DataFrame(kayit)], ignore_index=True).to_csv(KAYIT, index=False)

# ── Ekran ─────────────────────────────────────────────────────────────────────
print(f"Geri alinan (tabloya eklenen): {len(geri)}  {geri}")
print(f"Dosyasi yenilenen (zaten tablodaydi): {len(yenilenen)}  {yenilenen}")
for sid, neden in atla:
    print(f"  ATLANDI {sid}: {neden}")
for tablo, klasor, kol in ((VERI, DATASET, 'sıra id'), (BOBREK, BOB_DATASET, 'sıra id')):
    t = pd.read_excel(tablo)
    dosya = {int(p.stem) for p in klasor.glob('*.npy') if p.stem.isdigit()}
    sat = set(t[kol].astype(int))
    print(f"{tablo.name}: {len(t)} satir, {len(dosya)} npy  ->  "
          f"{'ESLESME TAM' if dosya == sat else 'ESLESME BOZUK: ' + str(len(dosya ^ sat)) + ' fark'}")
print(f"Kayit: {KAYIT.name}")
