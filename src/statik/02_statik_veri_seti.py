"""
02_statik_veri_seti.py
----------------------
Statik veri setini ve etiket tablosunu oluşturur — pinhole'daki
kidney_bilateral_dataset/ + VERİ_FİNAL_2.xlsx düzeninin statik karşılığı.

Girdi : 03_Calisma/statik_preprocessed/statik_index.csv  (01_statik_preprocessing.py)
        (etiketler index'te zaten var: vur_durum, taraf, sag_grade, sol_grade —
         00_statik_audit.py, Reflu_Temiz.xlsx'ten eşleştirdi)

Çıktı :
  03_Calisma/STATIK_VERI.xlsx            ANA TABLO — her GÖRÜNTÜ bir satır (hasta başına 2: ANT + POST)
      sıra id | hasta kayıt id | görüntü | sağ vur | sağ grade | sol vur | sol grade | çekim no
  03_Calisma/statik_dataset/{sıra id}.npy           bilateral görüntü (224×448)
  03_Calisma/statik_dataset/statik_dataset_index.csv  (yerel; kaynak yolları — paylaşmayın)

  03_Calisma/STATIK_VERI_bobrek.xlsx     BÖBREK TABLOSU — her BÖBREK bir satır (hasta başına 4)
      sıra id | görüntü sıra id | hasta kayıt id | görüntü | taraf | vur | grade | çekim no
      (pinhole VERİ_FİNAL_2.xlsx ile aynı biçim: vur / grade / taraf)
  03_Calisma/statik_bobrek_dataset/{sıra id}.npy    tek böbrek kırpımı (224×224)

Sağ/sol sütunları her zaman HASTANIN sağı/soludur (görüntüdeki konumu değil).
Böbrek kırpımının hangisi olduğu statik_index.csv'deki hasta_sag_path / hasta_sol_path'ten
gelir (ANT: görüntünün solu = hastanın sağı; POST: görüntünün sağı = hastanın sağı).
01'deki "Yön kontrolü" BEKLENMEYEN çıktıysa TARAF_TERS = True yapın.

ETİKET KURALI (böbrek başına; sağ için sag_grade, sol için sol_grade):
  hasta vur = YOK                                   -> YOK
  hasta vur = VAR ve taraf o tarafı kapsıyor
      (BİLATERAL ya da o taraf) ve grade 1–5        -> VAR, grade
      ... ama grade boş/0                           -> ?   (çelişki: taraf var diyor, derece yok)
  hasta vur = VAR ve taraf DİĞER taraf
      grade boş/0                                   -> YOK
      grade 1–5                                     -> ?   (çelişki: derece var, taraf yok diyor)
  hasta vur = VAR ve taraf boş/YOK/tanımsız
      grade 1–5 -> VAR ; diğer tarafta grade 1–5 -> YOK ; ikisi de yok -> ?
  hasta vur = ? / boş                               -> ?
'?' satırlar tabloda kalır; hangi böbreğin dışlanacağına siz karar verirsiniz.

Etiketsiz hastalar (vur_durum boş) varsayılan olarak ALINMAZ (pinhole'da da alınmadı).
Aynı hastanın birden çok çekimi varsa hepsi alınır, 'çekim no' (1, 2, ...) ayırt eder.

GİZLİLİK: Ekrana yalnızca sayım yazdırılır. Var olan çıktıların üzerine YAZMAZ
(TEKRAR_YAZ = True yapılmadıkça).
"""

import shutil
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

# ── Konfigürasyon ─────────────────────────────────────────────────────────────
BASE        = Path(r'D:\Masaüstü\Reflü\03_Calisma')
INDEX_CSV   = BASE / 'statik_preprocessed' / 'statik_index.csv'
VERI_XLSX   = BASE / 'STATIK_VERI.xlsx'
BOBREK_XLSX = BASE / 'STATIK_VERI_bobrek.xlsx'
DATASET     = BASE / 'statik_dataset'
BOB_DATASET = BASE / 'statik_bobrek_dataset'

DAHIL_ETIKETSIZ = False   # etiketsiz hastaları da tabloya al
TARAF_TERS      = False   # 01'deki yön kontrolü BEKLENMEYEN çıkarsa True
TEKRAR_YAZ      = False   # var olan çıktıların üzerine yazmaya izin ver


# ── Güvenlik: üzerine yazma yok ───────────────────────────────────────────────
var_olan = [p.name for p in (VERI_XLSX, BOBREK_XLSX) if p.exists()]
var_olan += [p.name for p in (DATASET, BOB_DATASET) if p.exists() and any(p.glob('*.npy'))]
if var_olan and not TEKRAR_YAZ:
    raise SystemExit(f"DURDU: bu ciktilar zaten var -> {var_olan}. "
                     f"Uzerine yazmak icin TEKRAR_YAZ = True yapin.")
DATASET.mkdir(exist_ok=True)
BOB_DATASET.mkdir(exist_ok=True)


# ── Etiket normalizasyonu ─────────────────────────────────────────────────────
def norm(s) -> str:
    if s is None or (isinstance(s, float) and np.isnan(s)):
        return ''
    s = str(s).strip().upper()
    return s.replace('İ', 'I').replace('Ğ', 'G').replace('Ş', 'S').replace('Ü', 'U').replace('Ö', 'O').replace('Ç', 'C')


def gecerli_grade(g):
    try:
        g = float(g)
    except (TypeError, ValueError):
        return None
    return int(g) if 1 <= g <= 5 and g == int(g) else None


def bobrek_etiketi(vur, taraf, g_bu, g_diger, bu_taraf):
    """(vur, grade, durum) — durum: tutarlılık sayımı için kısa açıklama."""
    vur, taraf = norm(vur), norm(taraf)
    gb, gd = gecerli_grade(g_bu), gecerli_grade(g_diger)
    if vur == 'YOK':
        return 'YOK', None, 'hasta VUR yok'
    if vur != 'VAR':
        return '?', None, 'hasta etiketi ?/bos'
    if taraf in ('BILATERAL', 'SAG', 'SOL'):
        kapsiyor = taraf == 'BILATERAL' or taraf == bu_taraf
        if kapsiyor:
            return ('VAR', gb, 'tutarli VAR') if gb else ('?', None, 'CELISKI: taraf var, derece yok')
        return ('YOK', None, 'tutarli YOK (diger taraf)') if not gb else ('?', None, 'CELISKI: derece var, taraf diger')
    # taraf bos / YOK / tanimsiz -> derecelere bak
    if gb:
        return 'VAR', gb, 'taraf bos, dereceden VAR'
    if gd:
        return 'YOK', None, 'taraf bos, dereceden YOK'
    return '?', None, 'taraf ve derece bos'


# ── Girdi ─────────────────────────────────────────────────────────────────────
idx = pd.read_csv(INDEX_CSV, dtype={'patient_id': str, 'study_date': str})
print(f"Preprocessing index: {len(idx)} kare  |  hasta: {idx['patient_id'].nunique()}")
idx = idx[idx['view_guess'].isin(['ant', 'post'])].copy()
if not DAHIL_ETIKETSIZ:
    once = idx['patient_id'].nunique()
    idx = idx[idx['vur_durum'].notna()]
    print(f"Etiketsiz hasta cikarildi: {once - idx['patient_id'].nunique()}")

# Sıralama (pinhole ile aynı mantık): patient_id metin sıralı -> çekim tarihi -> ANT, POST
idx['view_ord'] = idx['view_guess'].map({'ant': 0, 'post': 1})
idx = idx.sort_values(['patient_id', 'study_date', 'view_ord', 'instance_num', 'frame']).reset_index(drop=True)
idx['cekim_no'] = idx.groupby('patient_id')['study_date'].transform(
    lambda s: s.rank(method='dense').astype(int))


def hasta_id(pid):
    return int(pid) if str(pid).isdigit() else pid


# ── Tablolar + kopyalama ──────────────────────────────────────────────────────
veri_rows, bob_rows, ds_index = [], [], []
durum = Counter()
bob_sira = 0
for sira, r in enumerate(idx.itertuples(index=False), 1):
    sag = bobrek_etiketi(r.vur_durum, r.taraf, r.sag_grade, r.sol_grade, 'SAG')
    sol = bobrek_etiketi(r.vur_durum, r.taraf, r.sol_grade, r.sag_grade, 'SOL')
    durum[sag[2]] += 1
    durum[sol[2]] += 1
    gorunum = r.view_guess.upper()

    veri_rows.append({'sıra id': sira, 'hasta kayıt id': hasta_id(r.patient_id), 'görüntü': gorunum,
                      'sağ vur': sag[0], 'sağ grade': sag[1], 'sol vur': sol[0], 'sol grade': sol[1],
                      'çekim no': int(r.cekim_no)})
    shutil.copy2(r.bilateral_path, DATASET / f'{sira}.npy')
    ds_index.append({'sira_id': sira, 'patient_id': r.patient_id, 'study_date': r.study_date,
                     'view': r.view_guess, 'instance_num': r.instance_num, 'frame': r.frame,
                     'source_path': r.bilateral_path})

    sag_path, sol_path = r.hasta_sag_path, r.hasta_sol_path
    if TARAF_TERS:
        sag_path, sol_path = sol_path, sag_path
    for taraf_adi, etiket, src in (('SAĞ', sag, sag_path), ('SOL', sol, sol_path)):
        if not isinstance(src, str) or not Path(src).exists():
            continue
        bob_sira += 1
        bob_rows.append({'sıra id': bob_sira, 'görüntü sıra id': sira,
                         'hasta kayıt id': hasta_id(r.patient_id), 'görüntü': gorunum,
                         'taraf': taraf_adi, 'vur': etiket[0], 'grade': etiket[1],
                         'çekim no': int(r.cekim_no)})
        shutil.copy2(src, BOB_DATASET / f'{bob_sira}.npy')

veri = pd.DataFrame(veri_rows)
bob = pd.DataFrame(bob_rows)
veri.to_excel(VERI_XLSX, index=False)
bob.to_excel(BOBREK_XLSX, index=False)
pd.DataFrame(ds_index).to_csv(DATASET / 'statik_dataset_index.csv', index=False)

# ── Ekran özeti: YALNIZCA SAYIM ───────────────────────────────────────────────
print("\n=== STATIK VERI SETI OLUSTURULDU ===")
print(f"STATIK_VERI.xlsx       : {len(veri)} goruntu satiri  |  hasta: {veri['hasta kayıt id'].nunique()}")
print(f"  goruntu: {dict(Counter(veri['görüntü']))}")
print(f"  hasta basina satir: {dict(sorted(Counter(veri.groupby('hasta kayıt id').size()).items()))}")
print(f"  birden cok cekimi olan hasta: {(veri.groupby('hasta kayıt id')['çekim no'].max() > 1).sum()}")
print(f"  sag vur: {dict(Counter(veri['sağ vur']))}   sol vur: {dict(Counter(veri['sol vur']))}")
print(f"STATIK_VERI_bobrek.xlsx: {len(bob)} bobrek satiri")
if len(bob):
    print(f"  vur: {dict(Counter(bob['vur']))}")
    print(f"  grade (VAR): {dict(sorted(Counter(bob.loc[bob['vur'] == 'VAR', 'grade'].astype(int)).items()))}")
print("\nEtiket kurali sonuclari (bobrek x goruntu):")
for k, v in durum.most_common():
    print(f"  {v:5d}  {k}")
print(f"\nTARAF_TERS = {TARAF_TERS}")
print(f"Klasorler: {DATASET.name}/ ({len(veri)} npy), {BOB_DATASET.name}/ ({len(bob)} npy)")
