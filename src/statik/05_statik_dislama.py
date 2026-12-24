"""
05_statik_dislama.py
--------------------
Satırları veri setinden çıkarır — SIRA ID'LER DEĞİŞMEZ
(pinhole'daki gibi: numaralarda boşluk kalır, N.npy hâlâ N. satırdır).

  1) Etiketi '?' olanlar
     Görüntü tablosu (STATIK_VERI.xlsx): 'sağ vur' ya da 'sol vur' = '?' olan satırlar
     (görüntüdeki bir böbreğin etiketi bilinmiyor -> iki etiketli modelde kullanılamaz).
     Böbrek tablosu (STATIK_VERI_bobrek.xlsx): yalnızca vur = '?' olan böbrek satırları.
  2) Görsel kontrolle dışlanan görüntüler (aşağıda; sıra id -> neden)
     EK_DISLA (yön belirsiz / eksik böbrek) ve BELIRSIZ_IDS (bitişik böbrek / farklı bölge):
       görüntü tablosunda o satır, böbrek tablosunda o görüntüden kesilen iki böbrek çıkar.
     MESANE_IDS: görüntü tablosundan çıkar; böbrek kırpımları MESANE_BOBREK_DE_DISLA'ya göre.
  Her satırın nedeni '..._dislanan.xlsx' tablosundaki 'dislama nedeni' sütununa yazılır.

Hiçbir şey SİLİNMEZ:
  - orijinal tablolar          -> STATIK_VERI_yedek.xlsx, STATIK_VERI_bobrek_yedek.xlsx
  - çıkarılan satırlar         -> STATIK_VERI_dislanan.xlsx, STATIK_VERI_bobrek_dislanan.xlsx
  - çıkarılan npy dosyaları    -> statik_dataset_dislanan/, statik_bobrek_dataset_dislanan/  (TAŞINIR)
  - statik_dataset_viz/ PNG'leri yerinde kalır (pinhole viz klasöründe de elenenler duruyordu)

Sonda kalan dosyaların tablo satırlarıyla birebir eşleştiği kontrol edilir.
Ekrana yalnızca sayım ve sıra id yazdırılır (hasta bilgisi yok).
Tekrar çalıştırılırsa: '?' kalmadığı için hiçbir şey yapmaz; yedeklerin üzerine yazmaz.
"""

import shutil
from pathlib import Path

import pandas as pd

BASE = Path(r'D:\Masaüstü\Reflü\03_Calisma')

# ── Görsel kontrolle dışlanan GÖRÜNTÜLER (STATIK_VERI sıra id -> neden) ──────
# 2026-11-19, 07_statik_yon_panel.py panelleri üzerinden kullanıcı kararı.
# Böbrek tablosunda bu görüntülerden kesilen böbrekler de ('görüntü sıra id') dışlanır.
_YON = 'yon belirsiz (gorsel kontrol, 07 paneli) - sag/sol atamasi guvenilmez'
EK_DISLA = {
    221: _YON, 222: _YON,      # panel 4
    489: _YON, 490: _YON,      # panel 8
    611: _YON, 612: _YON,      # panel 10
    597: _YON, 598: _YON,      # panel 13
    447: _YON, 448: _YON,      # panel 14
    157: _YON, 158: _YON,      # panel 16
    993: _YON, 994: _YON,      # panel 26
    730: "POST'ta sag bobrek gorunmuyor (ANT'ta iki bobrek var) - isleme/kirpma sorunu",  # panel 3
}
_SORU = 'etiket ? (bobrek etiketi celiskili, elle karar verilemedi)'

# ── 2026-11-19, statik_dataset_viz üzerinden kullanıcının görsel kontrolü ────
# (listeler kullanıcının yazdığı gibi; daha önce dışlanmış id'ler tabloda olmadığı için etkisiz)
MESANE_IDS = [3, 9, 10, 99, 105, 129, 139, 187, 188, 213, 222, 317, 355, 390, 429, 445, 452,
              597, 599, 652, 711, 759, 773, 823, 876, 887, 897, 1014, 1058]
BELIRSIZ_IDS = [25, 47, 48, 51, 137, 156, 157, 173, 174, 245, 267, 273, 277, 313, 314, 315, 316,
                343, 366, 361, 387, 446, 447, 451, 469, 489, 535, 541, 543, 611, 633, 651, 669,
                670, 677, 690, 775, 837, 875, 913, 953, 954, 993, 1015]
_MESANE   = 'mesane goruntude (gorsel kontrol) - bilateral goruntuyu ve kirpma olcegini bozuyor'
_BITISIK  = 'belirsiz: bitisik bobrekler / farkli bolge (gorsel kontrol) - bobrekler ayrilamiyor'

# Mesaneli görüntülerin BÖBREK kırpımları da dışlansın mı?
#   False: yalnızca bilateral görüntü çıkar; tek böbrek kırpımları kalır
#          (kırpım her böbreği kendi sınırına göre keser, mesane girmemeli)
#   True : böbrek kırpımları da çıkar
MESANE_BOBREK_DE_DISLA = False

# Mesanesi konum kuralıyla temizlenip (10_statik_mesane_konum.py) kullanıcı onayıyla veri setine
# GERİ ALINAN görüntüler (11_statik_mesane_geri_al.py) — bu betik yeniden çalışırsa tekrar dışlamasın.
# (597 de temiz çıktı ama 'yön belirsiz' olduğu için EK_DISLA'da kalıyor.)
MESANE_TEMIZLENEN = [3, 99, 105, 129, 213, 317, 355, 429, 887, 897, 1014]

GORUNTU_DISLA = {**{i: _BITISIK for i in BELIRSIZ_IDS},
                 **{i: _MESANE for i in MESANE_IDS if i not in MESANE_TEMIZLENEN},
                 **EK_DISLA}
BOBREK_DISLA  = {**{i: _BITISIK for i in BELIRSIZ_IDS},
                 **({i: _MESANE for i in MESANE_IDS if i not in MESANE_TEMIZLENEN}
                    if MESANE_BOBREK_DE_DISLA else {}),
                 **EK_DISLA}


def _goruntu_sec(d):
    neden = pd.Series('', index=d.index)
    neden[(d['sağ vur'] == '?') | (d['sol vur'] == '?')] = _SORU
    ek = d['sıra id'].astype(int).map(GORUNTU_DISLA)
    neden[ek.notna()] = ek[ek.notna()]
    return neden


def _bobrek_sec(d):
    neden = pd.Series('', index=d.index)
    neden[d['vur'] == '?'] = _SORU
    ek = d['görüntü sıra id'].astype(int).map(BOBREK_DISLA)
    neden[ek.notna()] = ek[ek.notna()]
    return neden


ISLER = [
    # (tablo, görüntü klasörü, satır başına dışlama nedeni ('' = kalır), açıklama)
    ('STATIK_VERI.xlsx', 'statik_dataset', _goruntu_sec,
     'goruntu (? etiketli bobrek / gorsel kontrol)'),
    ('STATIK_VERI_bobrek.xlsx', 'statik_bobrek_dataset', _bobrek_sec,
     'bobrek (vur = ? / dislanan goruntuden kesilmis)'),
]

for tablo_adi, klasor_adi, kural, aciklama in ISLER:
    tablo  = BASE / tablo_adi
    klasor = BASE / klasor_adi
    yedek     = tablo.with_name(tablo.stem + '_yedek.xlsx')
    dislanan  = tablo.with_name(tablo.stem + '_dislanan.xlsx')
    dis_klsr  = BASE / f'{klasor_adi}_dislanan'

    df = pd.read_excel(tablo)
    neden = kural(df)
    sec = neden != ''
    print(f"\n== {tablo_adi}: {len(df)} satir, cikarilacak {int(sec.sum())} -- {aciklama}")
    if not sec.any():
        print("   dislanacak satir yok (daha once dislanmis olabilir), degisiklik yapilmadi.")
        continue
    for k, v in neden[sec].value_counts().items():
        print(f"   {v:4d}  {k}")

    if not yedek.exists():
        shutil.copy2(tablo, yedek)
        print(f"   yedek: {yedek.name}")

    cikan, kalan = df[sec].copy(), df[~sec].copy()
    cikan['dislama nedeni'] = neden[sec]
    if dislanan.exists():                                  # önceki dışlamalarla birleştir
        cikan = pd.concat([pd.read_excel(dislanan), cikan], ignore_index=True)
    cikan.to_excel(dislanan, index=False)

    dis_klsr.mkdir(exist_ok=True)
    tasinan = 0
    for sid in df.loc[sec, 'sıra id'].astype(int):
        src = klasor / f'{sid}.npy'
        if src.exists():
            shutil.move(str(src), str(dis_klsr / f'{sid}.npy'))
            tasinan += 1

    kalan.to_excel(tablo, index=False)                     # sıra id'ler AYNEN kalır

    dosyalar = {int(p.stem) for p in klasor.glob('*.npy') if p.stem.isdigit()}
    satirlar = set(kalan['sıra id'].astype(int))
    print(f"   cikan sira id: {sorted(df.loc[sec, 'sıra id'].astype(int).tolist())}")
    print(f"   tasinan npy: {tasinan} -> {dis_klsr.name}/")
    print(f"   kalan: {len(kalan)} satir, {len(dosyalar)} npy  ->  "
          f"{'ESLESME TAM' if dosyalar == satirlar else 'ESLESME BOZUK: ' + str(len(dosyalar ^ satirlar)) + ' fark'}")
