"""
00_data_audit.py
----------------
Tüm hasta DICOM klasörlerini tarar, DMSA PIN-HOLE serilerini bulur,
etiket Excel'i ile join yapar ve QC raporu üretir.

Çıktılar:
  03_Calisma/audit/
    data_audit.csv          <- tüm görüntüler, QC metrikleri, etiketler
    grade_distribution.png  <- grade dağılımı
    qc_violin.png           <- MedSwinNet Tablo-1 formatında QC violin
    missing_report.txt      <- etiket eşleşmeyen veya eksik görüntülü hastalar
"""

import os
import sys
import numpy as np
import pandas as pd
import pydicom
import cv2
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from pathlib import Path

# ── Konfigürasyon ────────────────────────────────────────────────────────────
ROOT        = Path(r'D:\Masaüstü\Reflü')
LABEL_FILE  = ROOT / '01_Calisma' / 'Reflu_Temiz.xlsx'
OUT_DIR     = ROOT / '03_Calisma' / 'audit'
SKIP_DIRS   = {'01_Calisma', '02_Calisma', '03_Calisma'}

OUT_DIR.mkdir(parents=True, exist_ok=True)

# ── Etiket yükle ─────────────────────────────────────────────────────────────
labels = pd.read_excel(LABEL_FILE)
labels.columns = ['patient_id', 'vur_durum', 'taraf', 'sag_grade', 'sol_grade']
labels['patient_id'] = labels['patient_id'].astype(str)
print(f"Etiket dosyası yüklendi: {len(labels)} hasta")

# ── Yardımcı fonksiyonlar ────────────────────────────────────────────────────
def compute_qc(img: np.ndarray) -> dict:
    """MedSwinNet Table-1 ile aynı QC metrikleri."""
    flat = img.flatten().astype(np.float32)
    p05, p95 = np.percentile(flat, 5), np.percentile(flat, 95)
    lap_var = cv2.Laplacian(img.astype(np.float32), cv2.CV_32F).var()

    # Entropi (normalized histogram)
    hist, _ = np.histogram(flat, bins=256, density=True)
    hist = hist[hist > 0]
    entropy = float(-np.sum(hist * np.log2(hist + 1e-12)))

    total_pix = flat.size
    return {
        'mean_grey'  : float(flat.mean()),
        'std_grey'   : float(flat.std()),
        'dyn_range'  : float(p95 - p05),
        'sharpness'  : float(lap_var),
        'entropy'    : float(entropy),
        'pct_black'  : float((flat <= 5).sum() / total_pix),
        'pct_white'  : float((flat >= 250).sum() / total_pix),
    }


def find_pinhole_series(patient_dir: Path):
    """Hasta klasöründeki DMSA PIN-HOLE DICOM dosyalarını döndürür."""
    dicom_root = patient_dir / 'DICOM'
    if not dicom_root.exists():
        return []

    pinhole = []
    for fp in dicom_root.rglob('*'):
        if not fp.is_file():
            continue
        try:
            ds = pydicom.dcmread(str(fp), stop_before_pixels=True)
            desc = str(getattr(ds, 'SeriesDescription', '')).upper()
            if 'PIN' in desc:
                det = getattr(ds, 'DetectorInformationSequence', None)
                angle = None
                if det:
                    iop = det[0].get('ImageOrientationPatient', None)
                    if iop:
                        angle = round(np.degrees(
                            np.arctan2(float(iop[1]), float(iop[0]))), 1)
                pinhole.append({
                    'filepath'    : str(fp),
                    'patient_id'  : str(getattr(ds, 'PatientID', '')),
                    'patient_name': str(getattr(ds, 'PatientName', '')),
                    'study_date'  : str(getattr(ds, 'StudyDate', '')),
                    'instance_num': int(getattr(ds, 'InstanceNumber', 0)),
                    'detector_angle': angle,
                    'rows'        : int(getattr(ds, 'Rows', 0)),
                    'cols'        : int(getattr(ds, 'Columns', 0)),
                    'bits'        : int(getattr(ds, 'BitsAllocated', 0)),
                    'series_desc' : str(getattr(ds, 'SeriesDescription', '')),
                })
        except Exception:
            pass
    return pinhole


# ── Ana tarama döngüsü ───────────────────────────────────────────────────────
records = []
missing_label  = []
missing_images = []

patient_dirs = sorted([
    d for d in ROOT.iterdir()
    if d.is_dir() and d.name not in SKIP_DIRS
])

print(f"Taranacak klasör sayısı: {len(patient_dirs)}")

for i, pd_dir in enumerate(patient_dirs):
    if (i + 1) % 50 == 0:
        print(f"  {i+1}/{len(patient_dirs)} işlendi...")

    pinhole_files = find_pinhole_series(pd_dir)

    if not pinhole_files:
        continue  # Pinhole serisi yok (SPECT-only hasta vs)

    # PatientID'yi ilk dosyadan al
    pid = pinhole_files[0]['patient_id']

    # Etiket eşleştir
    lrow = labels[labels['patient_id'] == pid]
    if lrow.empty:
        missing_label.append({'folder': pd_dir.name, 'patient_id': pid})
        label_dict = {'vur_durum': None, 'taraf': None,
                      'sag_grade': None, 'sol_grade': None}
    else:
        r = lrow.iloc[0]
        label_dict = {
            'vur_durum': r['vur_durum'],
            'taraf'    : r['taraf'],
            'sag_grade': r['sag_grade'],
            'sol_grade': r['sol_grade'],
        }

    if len(pinhole_files) != 4:
        missing_images.append({
            'folder': pd_dir.name,
            'patient_id': pid,
            'num_pinhole_files': len(pinhole_files)
        })

    # Her görüntü için QC hesapla
    for pf in pinhole_files:
        try:
            ds  = pydicom.dcmread(pf['filepath'])
            img = ds.pixel_array.astype(np.float32)
            slope     = float(getattr(ds, 'RescaleSlope',     1.0))
            intercept = float(getattr(ds, 'RescaleIntercept', 0.0))
            img = img * slope + intercept

            # View tipi tahmini (açıya göre)
            ang = pf['detector_angle']
            if ang is not None:
                if 16.5 <= ang <= 19.5:
                    view_guess = 'post'
                elif ang < 16.5:
                    view_guess = 'obl_small'
                else:
                    view_guess = 'obl_large'
            else:
                view_guess = 'unknown'

            rec = {
                'folder'       : pd_dir.name,
                **{k: pf[k] for k in ['patient_id', 'study_date',
                                       'instance_num', 'detector_angle',
                                       'rows', 'cols', 'bits']},
                'view_guess'   : view_guess,
                **label_dict,
                **compute_qc(img),
            }
            records.append(rec)
        except Exception as e:
            print(f"  HATA {pf['filepath']}: {e}")

# ── CSV kaydet ───────────────────────────────────────────────────────────────
df = pd.DataFrame(records)
out_csv = OUT_DIR / 'data_audit.csv'
df.to_csv(out_csv, index=False)
print(f"\nAudit CSV kaydedildi: {out_csv}")
print(f"Toplam görüntü: {len(df)}")
print(f"Benzersiz hasta: {df['patient_id'].nunique()}")

# ── Eksik raporu ─────────────────────────────────────────────────────────────
with open(OUT_DIR / 'missing_report.txt', 'w', encoding='utf-8') as f:
    f.write(f"=== ETİKET BULUNAMAYAN HASTALAR ({len(missing_label)}) ===\n")
    for m in missing_label:
        f.write(f"  {m['folder']}  PatientID={m['patient_id']}\n")
    f.write(f"\n=== YANLIŞ GÖRÜNTÜ SAYISI ({len(missing_images)}) ===\n")
    for m in missing_images:
        f.write(f"  {m['folder']}  PID={m['patient_id']}  "
                f"N={m['num_pinhole_files']}\n")

print(f"Etiket eksik hasta: {len(missing_label)}")
print(f"Görüntü sayısı hatalı hasta: {len(missing_images)}")

# ── Grade dağılımı grafiği ───────────────────────────────────────────────────
has_label = df.dropna(subset=['vur_durum']).drop_duplicates('patient_id')

fig, axes = plt.subplots(1, 3, figsize=(14, 4))

# VUR durumu
vc = has_label['vur_durum'].value_counts()
axes[0].bar(vc.index, vc.values, color=['#4CAF50', '#F44336', '#2196F3'])
axes[0].set_title('VUR Durumu')
axes[0].set_ylabel('Hasta sayısı')

# Sağ grade
sg = has_label['sag_grade'].dropna().astype(int).value_counts().sort_index()
axes[1].bar(sg.index.astype(str), sg.values, color='#2196F3')
axes[1].set_title('Sağ Böbrek Grade Dağılımı')
axes[1].set_xlabel('Grade')

# Sol grade
sol = has_label['sol_grade'].dropna().astype(int).value_counts().sort_index()
axes[2].bar(sol.index.astype(str), sol.values, color='#9C27B0')
axes[2].set_title('Sol Böbrek Grade Dağılımı')
axes[2].set_xlabel('Grade')

plt.tight_layout()
plt.savefig(OUT_DIR / 'grade_distribution.png', dpi=120)
plt.close()
print("grade_distribution.png kaydedildi.")

# ── QC violin grafikleri (MedSwinNet Figure-5 formatı) ───────────────────────
qc_cols = ['mean_grey', 'std_grey', 'dyn_range', 'sharpness',
           'entropy', 'pct_black', 'pct_white']
qc_labels = ['Mean grey', 'Std grey', 'Dyn range (p95-p05)',
             'Sharpness (Lap var)', 'Entropy', 'Pct black ≤5', 'Pct white ≥250']

fig, axes = plt.subplots(2, 4, figsize=(18, 8))
axes = axes.flatten()

# view_guess bazında grupla
groups = {v: df[df['view_guess'] == v] for v in df['view_guess'].unique()}
colors = {'post': '#4CAF50', 'obl_small': '#2196F3',
          'obl_large': '#FF9800', 'unknown': '#9E9E9E'}

for idx, (col, lbl) in enumerate(zip(qc_cols, qc_labels)):
    ax = axes[idx]
    data_by_group = [g[col].dropna().values for g in groups.values()]
    group_names   = list(groups.keys())
    parts = ax.violinplot(data_by_group, showmedians=True)
    for pc, name in zip(parts['bodies'], group_names):
        pc.set_facecolor(colors.get(name, '#9E9E9E'))
        pc.set_alpha(0.7)
    ax.set_xticks(range(1, len(group_names) + 1))
    ax.set_xticklabels(group_names, fontsize=8)
    ax.set_title(lbl, fontsize=9)

axes[-1].axis('off')
plt.suptitle('QC Metrikleri — View Type Bazında', fontsize=12)
plt.tight_layout()
plt.savefig(OUT_DIR / 'qc_violin.png', dpi=120)
plt.close()
print("qc_violin.png kaydedildi.")

print("\n=== AUDIT TAMAMLANDI ===")
print(f"Çıktılar: {OUT_DIR}")
