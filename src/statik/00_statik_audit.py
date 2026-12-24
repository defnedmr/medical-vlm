"""
00_statik_audit.py
------------------
Pinhole hattındaki 00_data_audit.py'nin STATİK karşılığı.

Tüm hasta DICOM klasörlerini tarar, 'DMSA STATIK' serilerini bulur (boşluklar
normalize edilir: 'DMSA  STATIK' de alınır; '[PERFUSION RESULTS]', 'SAVE_SCREENS',
SPECT serileri alınmaz), her KAREYİ (frame) ayrı satır olarak kaydeder ve etiket
Excel'i ile eşleştirir.

Statik çekimde genelde 2 görüntü vardır: ön (ANT) ve arka (POST). Bunlar ya tek
dosyada 2 kare ya da 2 ayrı tek-kare dosya olarak gelir. Hangi karenin ön/arka
olduğu cihazın ViewCodeSequence kodundan (ANT/Anterior, POST/Posterior) alınır.
Kod yoksa yedek olarak dedektör ImageOrientationPatient satır vektörüne bakılır;
ancak bu cihazda iki dedektöre aynı IOP yazıldığından yedek güvenilir değildir
(2026-11-19 ilk koşu: IOP ile 1175/1175 kare 'ant' çıktı, kodla 587 ANT / 588 POST).

GİZLİLİK: Ekrana YALNIZCA toplu sayım yazdırılır. Hasta adı hiçbir yere
kaydedilmez. audit_statik/ altındaki CSV yerel çalışma dosyasıdır (patient_id ve
klasör yolu içerir) — paylaşılmamalı.

Çıktılar:
  03_Calisma/audit_statik/
    statik_audit.csv       <- her kare bir satır (dosya, kare no, görünüm, etiket)
    eksik_rapor.txt        <- etiketi bulunamayan / görünümü belirsiz (yalnızca patient_id)
"""

from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
import pydicom

# ── Konfigürasyon ─────────────────────────────────────────────────────────────
ROOT       = Path(r'D:\Masaüstü\Reflü')
LABEL_FILE = ROOT / '01_Calisma' / 'Reflu_Temiz.xlsx'      # pinhole audit ile aynı etiket kaynağı
OUT_DIR    = ROOT / '03_Calisma' / 'audit_statik'
SKIP_DIRS  = {'01_Calisma', '02_Calisma', '03_Calisma'}
SECILEN_SERILER = {'DMSA STATIK'}                           # boşluk normalize edildikten sonra

OUT_DIR.mkdir(parents=True, exist_ok=True)


# ── Yardımcılar ───────────────────────────────────────────────────────────────
def seri_adi(ds) -> str:
    return ' '.join(str(getattr(ds, 'SeriesDescription', '')).upper().split())


def kare_gorunumleri(ds) -> list[dict]:
    """Her kare için dedektör no, yönelim, açı, cihazın görünüm kodu ve tahmin."""
    n_frames = int(getattr(ds, 'NumberOfFrames', 1) or 1)
    det_seq = getattr(ds, 'DetectorInformationSequence', None) or []
    det_vec = getattr(ds, 'DetectorVector', None)
    if det_vec is not None:
        det_vec = [int(x) for x in (det_vec if hasattr(det_vec, '__len__') else [det_vec])]

    out = []
    for k in range(n_frames):
        if det_vec and k < len(det_vec):
            det = det_vec[k]
        elif len(det_seq) == n_frames:
            det = k + 1
        else:
            det = 1
        item = det_seq[det - 1] if 0 < det <= len(det_seq) else None

        rx, angle, view_code = None, None, ''
        if item is not None:
            iop = item.get('ImageOrientationPatient', None)
            if iop is not None and len(iop) >= 2:
                rx = float(iop[0])
                angle = round(float(np.degrees(np.arctan2(float(iop[1]), float(iop[0])))), 1)
            vcs = item.get('ViewCodeSequence', None)
            if vcs:
                view_code = str(getattr(vcs[0], 'CodeMeaning', '')).strip()

        # 1) Cihazın kendi görünüm kodu (bu cihazda her karede var: ANT/Anterior, POST/Posterior)
        vc = view_code.upper()
        if vc.startswith('ANT'):
            guess = 'ant'
        elif vc.startswith('POST'):
            guess = 'post'
        # 2) Kod yoksa yedek: IOP satır vektörü. NOT: bu cihazda iki dedektöre de aynı
        #    IOP yazıldığı için (ilk koşuda 1175/1175 'ant') güvenilir DEĞİL.
        elif rx is None:
            guess = 'unknown'
        elif rx > 0.5:
            guess = 'ant'
        elif rx < -0.5:
            guess = 'post'
        else:
            guess = 'unknown'

        out.append({'frame': k, 'n_frames': n_frames, 'detector': det,
                    'iop_rx': rx, 'detector_angle': angle,
                    'view_code': view_code, 'view_guess': guess})
    return out


# ── Etiketler ─────────────────────────────────────────────────────────────────
labels = pd.read_excel(LABEL_FILE)
labels.columns = ['patient_id', 'vur_durum', 'taraf', 'sag_grade', 'sol_grade']
labels['patient_id'] = labels['patient_id'].astype(str)
label_map = labels.drop_duplicates('patient_id').set_index('patient_id').to_dict('index')

# ── Tarama ────────────────────────────────────────────────────────────────────
patient_dirs = sorted(d for d in ROOT.iterdir() if d.is_dir() and d.name not in SKIP_DIRS)
print(f"Taranan hasta klasoru: {len(patient_dirs)}")

records, unreadable = [], 0
for i, pdir in enumerate(patient_dirs):
    if (i + 1) % 100 == 0:
        print(f"  {i+1}/{len(patient_dirs)} klasor...")
    droot = pdir / 'DICOM'
    if not droot.exists():
        continue
    for fp in droot.rglob('*'):
        if not fp.is_file():
            continue
        try:
            ds = pydicom.dcmread(str(fp), stop_before_pixels=True)
        except Exception:
            unreadable += 1
            continue
        if str(getattr(ds, 'Modality', '')) != 'NM' or seri_adi(ds) not in SECILEN_SERILER:
            continue
        pid = str(getattr(ds, 'PatientID', ''))
        lab = label_map.get(pid, {})
        for fr in kare_gorunumleri(ds):
            records.append({
                'folder'      : pdir.name,
                'patient_id'  : pid,
                'study_date'  : str(getattr(ds, 'StudyDate', '')),
                'filepath'    : str(fp),
                'instance_num': int(getattr(ds, 'InstanceNumber', 0) or 0),
                'rows'        : int(getattr(ds, 'Rows', 0) or 0),
                'cols'        : int(getattr(ds, 'Columns', 0) or 0),
                **fr,
                'vur_durum'   : lab.get('vur_durum'),
                'taraf'       : lab.get('taraf'),
                'sag_grade'   : lab.get('sag_grade'),
                'sol_grade'   : lab.get('sol_grade'),
            })

df = pd.DataFrame(records)
df.to_csv(OUT_DIR / 'statik_audit.csv', index=False)

# ── Eksik raporu (yalnızca patient_id, klasör adı YOK) ────────────────────────
no_label = sorted(df.loc[df['vur_durum'].isna(), 'patient_id'].unique()) if len(df) else []
unk_view = sorted(df.loc[df['view_guess'] == 'unknown', 'patient_id'].unique()) if len(df) else []
with open(OUT_DIR / 'eksik_rapor.txt', 'w', encoding='utf-8') as f:
    f.write(f"=== ETIKETI BULUNAMAYAN HASTA ({len(no_label)}) ===\n")
    f.writelines(f"  PatientID={p}\n" for p in no_label)
    f.write(f"\n=== GORUNUMU BELIRSIZ KARESI OLAN HASTA ({len(unk_view)}) ===\n")
    f.writelines(f"  PatientID={p}\n" for p in unk_view)

# ── Ekran özeti: YALNIZCA SAYIM ───────────────────────────────────────────────
print(f"\nOkunamayan dosya: {unreadable}")
if not len(df):
    print("Statik seri bulunamadi.")
    raise SystemExit
print(f"Statik dosya : {df['filepath'].nunique()}")
print(f"Statik kare  : {len(df)}")
print(f"Hasta (ID)   : {df['patient_id'].nunique()}   klasor: {df['folder'].nunique()}")
print(f"Etiketli hasta: {df.dropna(subset=['vur_durum'])['patient_id'].nunique()}   "
      f"etiketsiz: {len(no_label)}")

print("\nKare sayisi / dosya:", dict(Counter(df.drop_duplicates('filepath')['n_frames'])))
print("Gorunum tahmini (kare):", dict(Counter(df['view_guess'])))
print("Dedektor no (kare):", dict(Counter(df['detector'])))

print("\nCihaz gorunum kodu x tahmin (uyum kontrolu):")
ct = pd.crosstab(df['view_code'].replace('', '(yok)'), df['view_guess'])
print(ct.to_string())

print("\nDedektor acisi dagilimi (yuvarlanmis, kare):")
print(dict(Counter(df['detector_angle'].round(0)).most_common(8)))

per_study = df.groupby(['folder'])['view_guess'].apply(lambda s: '+'.join(sorted(s)))
print("\nKlasor basina gorunum birlesimi:", dict(Counter(per_study).most_common(8)))

print(f"\nKaydedildi: {OUT_DIR / 'statik_audit.csv'}  (yerel dosya, paylasmayin)")
