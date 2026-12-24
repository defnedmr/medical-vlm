"""
01_statik_preprocessing.py
--------------------------
Pinhole hattındaki 01_preprocessing.py'nin STATİK karşılığı — AYNI AYARLAR.

İşleme adımları _ortak.py üzerinden doğrudan 01_preprocessing.py'den gelir:
  1. DICOM pikselleri (RescaleSlope/Intercept)       — çok kareli dosyada ilgili kare
  2. Arka plan düzeltmesi (Otsu, yarı bazlı)
  3. İki böbrek kontur -> orta çizgi -> simetrik genişletme -> 224×448 kırpma
     (maske contours[:4]; top1 temizliği YOK — statikte iki böbrek birlikte görünür)
  4. %2–%98 yüzdelik normalizasyon -> [0, 1]
  5. Tek tek böbrek kırpımı (224×224), pinhole ile aynı fonksiyon

Fark yalnızca hasta/görüntü seçimi ve TARAF ADLANDIRMASI:
  - Filtre yok: audit'teki TÜM statik kareler işlenir (veri seti seçimi sonraki adım).
  - Pinhole kodundaki extract_individual_kidney 'right' = GÖRÜNTÜNÜN SOLU demektir.
    Statikte ön/arka görünümde hastanın sağı görüntünün farklı tarafına düşer:
        POST: görüntünün solu = hastanın SOLU,  görüntünün sağı = hastanın SAĞI
        ANT : görüntünün solu = hastanın SAĞI,  görüntünün sağı = hastanın SOLU
    Karışıklık olmasın diye dosyalar görüntü tarafına göre adlandırılır
    (goruntu_solu.npy / goruntu_sagi.npy) ve index'e hastanın sağ/sol böbreğinin
    hangi dosya olduğu ayrıca yazılır (hasta_sag_path / hasta_sol_path).
    Görüntüler ÇEVRİLMEZ (flip yok).

Girdi : 03_Calisma/audit_statik/statik_audit.csv   (00_statik_audit.py)
Çıktı : 03_Calisma/statik_preprocessed/
          {patient_id}/{study_date}/{view}_i{instance}_f{frame}/
              bilateral.npy        (224×448)
              goruntu_solu.npy     (224×224)
              goruntu_sagi.npy     (224×224)
          {patient_id}/viz.png     (görsel kontrol: visualize_statik.py — kırmızı kontur,
                                    pinhole ile aynı; hasta ID'li, paylaşmayın)
          statik_index.csv
          statik_errors.csv

GİZLİLİK: Ekrana yalnızca sayım yazdırılır.
"""

from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
import pydicom
import cv2
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from _ortak import (background_correction, crop_detection_mask, crop_region_mask,
                    bilateral_crop, extract_individual_kidney, percentile_normalize,
                    TARGET_H, KIDNEY_W)

# ── Konfigürasyon ─────────────────────────────────────────────────────────────
ROOT      = Path(r'D:\Masaüstü\Reflü')
AUDIT_CSV = ROOT / '03_Calisma' / 'audit_statik' / 'statik_audit.csv'
OUT_DIR   = ROOT / '03_Calisma' / 'statik_preprocessed'
GORSEL    = True            # hasta başına viz.png üret

OUT_DIR.mkdir(parents=True, exist_ok=True)


def read_frame(filepath: str, frame: int) -> np.ndarray:
    """read_dicom_pixels ile aynı (slope/intercept), çok kareli dosyada tek kare."""
    ds  = pydicom.dcmread(filepath)
    arr = ds.pixel_array
    img = (arr[frame] if arr.ndim == 3 else arr).astype(np.float32)
    slope     = float(getattr(ds, 'RescaleSlope',     1.0))
    intercept = float(getattr(ds, 'RescaleIntercept', 0.0))
    return img * slope + intercept


def zeros_kidney():
    return np.zeros((TARGET_H, KIDNEY_W), dtype=np.float32)


# ── Ana döngü ─────────────────────────────────────────────────────────────────
audit = pd.read_csv(AUDIT_CSV, dtype={'patient_id': str, 'study_date': str})
print(f"Islenecek kare: {len(audit)}  |  hasta: {audit['patient_id'].nunique()}")

records, errors = [], []
for n, row in enumerate(audit.itertuples(index=False), 1):
    if n % 200 == 0:
        print(f"  {n}/{len(audit)} kare...")
    view = row.view_guess
    try:
        img    = read_frame(row.filepath, int(row.frame))
        img_bc = background_correction(img)
        mask   = crop_detection_mask(img_bc)
        if cv2.countNonZero(mask) == 0:
            mask = crop_region_mask(img)
        bilateral, bbox = bilateral_crop(img_bc, mask)
        if bilateral is None:
            errors.append({'patient_id': row.patient_id, 'filepath': row.filepath,
                           'frame': row.frame, 'error': 'crop_failed'})
            continue
        bilateral_norm = percentile_normalize(bilateral)

        vdir = (OUT_DIR / str(row.patient_id) / str(row.study_date)
                / f'{view}_i{int(row.instance_num)}_f{int(row.frame)}')
        vdir.mkdir(parents=True, exist_ok=True)
        np.save(str(vdir / 'bilateral.npy'), bilateral_norm)

        # extract_individual_kidney(..., 'right') -> GÖRÜNTÜNÜN SOLU (pinhole kodu böyle)
        g_sol = extract_individual_kidney(bilateral, 'right')
        g_sag = extract_individual_kidney(bilateral, 'left')
        g_sol = percentile_normalize(g_sol if g_sol is not None else zeros_kidney())
        g_sag = percentile_normalize(g_sag if g_sag is not None else zeros_kidney())
        np.save(str(vdir / 'goruntu_solu.npy'), g_sol)
        np.save(str(vdir / 'goruntu_sagi.npy'), g_sag)

        if view == 'post':
            hasta_sag, hasta_sol = vdir / 'goruntu_sagi.npy', vdir / 'goruntu_solu.npy'
        elif view == 'ant':
            hasta_sag, hasta_sol = vdir / 'goruntu_solu.npy', vdir / 'goruntu_sagi.npy'
        else:
            hasta_sag = hasta_sol = None        # görünüm belirsiz -> taraf atanmaz

        records.append({
            'patient_id'    : row.patient_id,
            'folder'        : row.folder,
            'study_date'    : row.study_date,
            'instance_num'  : row.instance_num,
            'frame'         : row.frame,
            'view_guess'    : view,
            'detector_angle': row.detector_angle,
            'bilateral_path': str(vdir / 'bilateral.npy'),
            'goruntu_solu_path': str(vdir / 'goruntu_solu.npy'),
            'goruntu_sagi_path': str(vdir / 'goruntu_sagi.npy'),
            'hasta_sag_path': str(hasta_sag) if hasta_sag else None,
            'hasta_sol_path': str(hasta_sol) if hasta_sol else None,
            'vur_durum'     : row.vur_durum,
            'taraf'         : row.taraf,
            'sag_grade'     : row.sag_grade,
            'sol_grade'     : row.sol_grade,
            'bbox'          : str(bbox),
        })
    except Exception as e:
        errors.append({'patient_id': row.patient_id, 'filepath': row.filepath,
                       'frame': row.frame, 'error': f'{type(e).__name__}: {e}'})

index_df = pd.DataFrame(records)
index_df.to_csv(OUT_DIR / 'statik_index.csv', index=False)
pd.DataFrame(errors).to_csv(OUT_DIR / 'statik_errors.csv', index=False)

# ── Görsel kontrol: hasta başına viz.png (pinhole ile aynı: kırmızı kontur, 3 satır) ──
if GORSEL and len(index_df):
    from visualize_statik import ciz
    ciz(index_df, OUT_DIR)

# ── Yön kontrolü: POST, ANT'ın aynası mı? (taraf ataması bu varsayıma dayanır) ──
# Aynı çekimdeki ön ve arka görüntü, standart gösterimde birbirinin yatay aynasıdır.
# POST, aynalanmış ANT'a aynalanmamış ANT'tan daha çok benziyorsa varsayım doğrudur.
ayna = Counter()
if len(index_df):
    for (_, _), g in index_df.groupby(['patient_id', 'study_date']):
        a = g[g.view_guess == 'ant']; p = g[g.view_guess == 'post']
        if a.empty or p.empty:
            ayna['ant/post eksik'] += 1
            continue
        A = np.load(a.iloc[0].bilateral_path).ravel(); P = np.load(p.iloc[0].bilateral_path)
        Af = np.fliplr(np.load(a.iloc[0].bilateral_path)).ravel(); P = P.ravel()
        if A.std() == 0 or P.std() == 0:
            ayna['bos goruntu'] += 1
            continue
        r_duz, r_ayna = np.corrcoef(A, P)[0, 1], np.corrcoef(Af, P)[0, 1]
        ayna['POST = ANT aynasi (beklenen)' if r_ayna > r_duz else 'POST = ANT duz (BEKLENMEYEN)'] += 1

# ── Ekran özeti: YALNIZCA SAYIM ───────────────────────────────────────────────
print("\n=== STATIK PREPROCESSING TAMAMLANDI ===")
print(f"Basarili kare: {len(index_df)}  |  hata: {len(errors)}")
if len(index_df):
    print(f"Hasta: {index_df['patient_id'].nunique()}")
    print("Gorunum:", dict(Counter(index_df['view_guess'])))
if errors:
    print("Hata turleri:", dict(Counter(e['error'].split(':')[0] for e in errors)))
print("\nYon kontrolu (cekim basina):", dict(ayna))
print("  Cogunluk 'beklenen' degilse hasta_sag_path / hasta_sol_path atamasi TERS demektir.")
print(f"Index: {OUT_DIR / 'statik_index.csv'}  (yerel dosya, paylasmayin)")
