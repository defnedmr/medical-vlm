"""
01b_preprocessing_devam.py
--------------------------
01_preprocessing.py ile AYNI pipeline; sadece hedef hasta kümesi farklı.

İlk koşuda "tam 4 pinhole görüntü + etiket" filtresine takılıp islenmeyen
136 hasta (bkz. audit/eksik_hastalar_136.txt) için TÜM pinhole görüntülerini
işler -- görüntü sayısı veya etiket şartı aranmaz (bu, eğitim seti seçim
kriteriydi, preprocessing adımı değil).

Çıktılar:
  03_Calisma/preprocessed_devam/
    {patient_id}/{view}_inst{n}/bilateral.npy / right.npy / left.npy
    preprocessed_devam_index.csv
"""

import re
import numpy as np
import pandas as pd
import pydicom
import cv2
from pathlib import Path

# ── Konfigürasyon ─────────────────────────────────────────────────────────────
ROOT        = Path(r'D:\Masaüstü\Reflü')
AUDIT_CSV   = ROOT / '03_Calisma' / 'audit' / 'data_audit.csv'
MISSING_TXT = ROOT / '03_Calisma' / 'audit' / 'eksik_hastalar_136.txt'
OUT_DIR     = ROOT / '03_Calisma' / 'preprocessed_devam'
OUT_DIR.mkdir(parents=True, exist_ok=True)

TARGET_H, TARGET_W = 224, 448
KIDNEY_W  = 224
MARGIN_PX = 10

# ── Yardımcı fonksiyonlar (01_preprocessing.py ile birebir aynı) ─────────────

def read_dicom_pixels(filepath: str) -> np.ndarray:
    ds  = pydicom.dcmread(filepath)
    img = ds.pixel_array.astype(np.float32)
    slope     = float(getattr(ds, 'RescaleSlope',     1.0))
    intercept = float(getattr(ds, 'RescaleIntercept', 0.0))
    return img * slope + intercept


def background_correction(img: np.ndarray) -> np.ndarray:
    h, w = img.shape
    mid  = w // 2
    img_u8 = cv2.normalize(img, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    _, roi = cv2.threshold(img_u8, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    corrected = img.copy()
    for sl in (slice(None, mid), slice(mid, None)):
        side    = img[:, sl]
        bg_pix  = side[(roi[:, sl] == 0) & (side > 0)]
        bg_mean = float(bg_pix.mean()) if len(bg_pix) > 50 else 0.0
        corrected[:, sl] = np.clip(side - bg_mean, 0, None)
    return corrected.astype(np.float32)


def crop_detection_mask(img_bc: np.ndarray) -> np.ndarray:
    img_u8 = cv2.normalize(img_bc, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    _, mask = cv2.threshold(img_u8, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    mask   = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=1)
    return mask


def crop_region_mask(img: np.ndarray) -> np.ndarray:
    nonzero = img[img > 0]
    if len(nonzero) < 100:
        return np.zeros(img.shape, dtype=np.uint8)
    thresh = float(np.percentile(nonzero, 70))
    mask   = (img >= thresh).astype(np.uint8) * 255
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    mask   = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=3)
    mask   = cv2.morphologyEx(mask, cv2.MORPH_OPEN,  kernel, iterations=1)
    return mask


def bilateral_crop(img: np.ndarray, mask: np.ndarray):
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None, None
    contours = sorted(contours, key=cv2.contourArea, reverse=True)

    if len(contours) >= 2:
        M1 = cv2.moments(contours[0])
        M2 = cv2.moments(contours[1])
        if M1['m00'] == 0 or M2['m00'] == 0:
            return None, None
        cx1 = int(M1['m10'] / M1['m00'])
        cx2 = int(M2['m10'] / M2['m00'])
        midline = (cx1 + cx2) // 2
    else:
        midline = img.shape[1] // 2

    all_pts = np.vstack(contours[:2])
    x, y, bw, bh = cv2.boundingRect(all_pts)

    left_half  = midline - x
    right_half = (x + bw) - midline
    MIN_HALF_W = img.shape[1] // 3
    half_w     = max(left_half, right_half, MIN_HALF_W) + MARGIN_PX

    c1 = max(0, midline - half_w)
    c2 = min(img.shape[1], midline + half_w)
    r1 = max(0, y - MARGIN_PX)
    r2 = min(img.shape[0], y + bh + MARGIN_PX)

    clean  = np.zeros_like(img, dtype=np.float32)
    filled = np.zeros(img.shape, dtype=np.uint8)
    cv2.drawContours(filled, contours[:4], -1, 255, cv2.FILLED)
    k_dil = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))
    filled = cv2.dilate(filled, k_dil, iterations=2)
    clean[filled == 255] = img[filled == 255]

    cropped_raw = clean[r1:r2, c1:c2]
    if cropped_raw.size == 0:
        return None, None

    ch, cw = cropped_raw.shape
    if cw > 0 and ch > 0:
        target_ratio = TARGET_W / TARGET_H
        actual_ratio = cw / ch
        if actual_ratio < target_ratio:
            new_w = int(ch * target_ratio)
            pad   = (new_w - cw) // 2
            cropped_raw = cv2.copyMakeBorder(
                cropped_raw, 0, 0, pad, new_w - cw - pad,
                cv2.BORDER_CONSTANT, value=0)
        elif actual_ratio > target_ratio:
            new_h = int(cw / target_ratio)
            pad   = (new_h - ch) // 2
            cropped_raw = cv2.copyMakeBorder(
                cropped_raw, pad, new_h - ch - pad, 0, 0,
                cv2.BORDER_CONSTANT, value=0)

    cropped = cv2.resize(cropped_raw, (TARGET_W, TARGET_H), interpolation=cv2.INTER_LINEAR)
    return cropped.astype(np.float32), (r1, r2, c1, c2)


def _find_split_col(blob_mask: np.ndarray, mid: int) -> int:
    col_profile = blob_mask.sum(axis=0).astype(np.float32)
    kernel = np.ones(11) / 11.0
    smooth = np.convolve(col_profile, kernel, mode='same')
    w  = blob_mask.shape[1]
    lo = max(0, mid - w // 4)
    hi = min(w, mid + w // 4)
    return lo + int(smooth[lo:hi].argmin())


def extract_individual_kidney(img: np.ndarray, side: str):
    h, w = img.shape
    mid  = w // 2

    img_u8 = cv2.normalize(img, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    _, mask = cv2.threshold(img_u8, 8, 255, cv2.THRESH_BINARY)
    k3 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, k3, iterations=1)

    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cnts = [c for c in cnts if cv2.contourArea(c) > 50]
    if not cnts:
        return None

    def centroid_x(cnt):
        M = cv2.moments(cnt)
        return int(M['m10'] / M['m00']) if M['m00'] > 0 else 0

    split_cnts = []
    for cnt in cnts:
        tmp = np.zeros((h, w), dtype=np.uint8)
        cv2.drawContours(tmp, [cnt], -1, 255, cv2.FILLED)
        left_px  = cv2.countNonZero(tmp[:, :mid])
        right_px = cv2.countNonZero(tmp[:, mid:])
        total    = left_px + right_px
        if total > 300 and min(left_px, right_px) > 0.20 * total:
            sc = _find_split_col(tmp, mid)
            left_half = tmp.copy();  left_half[:, sc:] = 0
            right_half = tmp.copy(); right_half[:, :sc] = 0
            for half_mask in (left_half, right_half):
                hc, _ = cv2.findContours(half_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                split_cnts.extend([c for c in hc if cv2.contourArea(c) > 30])
        else:
            split_cnts.append(cnt)
    cnts = split_cnts if split_cnts else cnts

    top2 = sorted(cnts, key=cv2.contourArea, reverse=True)[:2]
    if len(top2) == 2:
        dynamic_mid = (centroid_x(top2[0]) + centroid_x(top2[1])) // 2
    else:
        dynamic_mid = mid

    if side == 'right':
        candidates = [c for c in cnts if centroid_x(c) < dynamic_mid]
    else:
        candidates = [c for c in cnts if centroid_x(c) >= dynamic_mid]
    if not candidates:
        return None

    target = max(candidates, key=cv2.contourArea)

    clean = np.zeros(img.shape, dtype=np.float32)
    fill  = np.zeros(img.shape, dtype=np.uint8)
    cv2.drawContours(fill, [target], -1, 255, cv2.FILLED)
    clean[fill == 255] = img[fill == 255]

    x, y, bw, bh = cv2.boundingRect(target)
    m  = MARGIN_PX + 5
    r1 = max(0, y - m);  r2 = min(h, y + bh + m)
    c1 = max(0, x - m);  c2 = min(w, x + bw + m)
    crop = clean[r1:r2, c1:c2]
    if crop.size == 0:
        return None

    ch, cw = crop.shape
    s  = max(ch, cw)
    sq = np.zeros((s, s), dtype=np.float32)
    sq[(s - ch) // 2:(s - ch) // 2 + ch,
       (s - cw) // 2:(s - cw) // 2 + cw] = crop
    return cv2.resize(sq, (KIDNEY_W, TARGET_H), interpolation=cv2.INTER_LINEAR).astype(np.float32)


def percentile_normalize(img: np.ndarray, p_low: float = 2.0, p_high: float = 98.0) -> np.ndarray:
    lo = np.percentile(img, p_low)
    hi = np.percentile(img, p_high)
    if hi - lo < 1e-6:
        return np.zeros_like(img)
    return np.clip((img - lo) / (hi - lo), 0, 1).astype(np.float32)


def find_pinhole_file(patient_dir: Path, target_instance: int):
    dicom_root = patient_dir / 'DICOM'
    if not dicom_root.exists():
        return None
    for fp in dicom_root.rglob('*'):
        if not fp.is_file():
            continue
        try:
            ds = pydicom.dcmread(str(fp), stop_before_pixels=True)
            desc = str(getattr(ds, 'SeriesDescription', '')).upper()
            inst = int(getattr(ds, 'InstanceNumber', -1))
            if 'PIN' in desc and inst == target_instance:
                return str(fp)
        except Exception:
            pass
    return None


# ── Hedef hasta kümesi: eksik_hastalar_136.txt'teki PatientID'ler ────────────
txt = MISSING_TXT.read_text(encoding='utf-8')
target_pids = set(re.findall(r'PatientID=(\d+)', txt))
print(f"Hedef hasta sayisi (eksik_hastalar_136.txt): {len(target_pids)}")

audit = pd.read_csv(AUDIT_CSV)
audit['patient_id'] = audit['patient_id'].astype(str)
audit_target = audit[audit['patient_id'].isin(target_pids)]
print(f"data_audit.csv'de eslesen goruntu satiri: {len(audit_target)}")
print(f"data_audit.csv'de eslesen hasta         : {audit_target['patient_id'].nunique()}")
print(f"  -- etiketi olan  : {audit_target.groupby('patient_id')['vur_durum'].apply(lambda s: s.notna().any()).sum()}")
print(f"  -- etiketi olmayan: {audit_target.groupby('patient_id')['vur_durum'].apply(lambda s: s.isna().all()).sum()}")

records = []
errors  = []

for pid, group in audit_target.groupby('patient_id'):
    group = group.sort_values('instance_num')
    folder = group.iloc[0]['folder']
    patient_dir = ROOT / folder

    for _, row in group.iterrows():
        inst = int(row['instance_num'])
        fp   = find_pinhole_file(patient_dir, inst)
        if fp is None:
            errors.append({'patient_id': pid, 'instance': inst, 'error': 'dicom_not_found'})
            continue
        view = row['view_guess']

        try:
            img    = read_dicom_pixels(fp)
            img_bc = background_correction(img)

            mask = crop_detection_mask(img_bc)
            if cv2.countNonZero(mask) == 0:
                mask = crop_region_mask(img)
            bilateral, bbox = bilateral_crop(img_bc, mask)
            if bilateral is None:
                errors.append({'patient_id': pid, 'instance': inst, 'error': 'crop_failed'})
                continue

            bilateral_norm = percentile_normalize(bilateral)

            view_dir = OUT_DIR / str(pid) / f'{view}_inst{inst}'
            view_dir.mkdir(parents=True, exist_ok=True)

            bil_path = view_dir / 'bilateral.npy'
            np.save(str(bil_path), bilateral_norm)

            right_raw = extract_individual_kidney(bilateral, 'right')
            left_raw  = extract_individual_kidney(bilateral, 'left')
            if right_raw is None:
                right_raw = np.zeros((TARGET_H, KIDNEY_W), dtype=np.float32)
            if left_raw is None:
                left_raw  = np.zeros((TARGET_H, KIDNEY_W), dtype=np.float32)
            right_crop = percentile_normalize(right_raw)
            left_crop  = percentile_normalize(left_raw)

            r_path = view_dir / 'right.npy'
            l_path = view_dir / 'left.npy'
            np.save(str(r_path), right_crop)
            np.save(str(l_path), left_crop)

            records.append({
                'patient_id'    : pid,
                'folder'        : folder,
                'instance_num'  : inst,
                'view_guess'    : view,
                'detector_angle': row['detector_angle'],
                'bilateral_path': str(bil_path),
                'right_path'    : str(r_path),
                'left_path'     : str(l_path),
                'sep_method'    : 'contour',
                'vur_durum'     : row['vur_durum'],
                'taraf'         : row['taraf'],
                'sag_grade'     : row['sag_grade'],
                'sol_grade'     : row['sol_grade'],
                'bbox'          : str(bbox),
            })

        except Exception as e:
            errors.append({'patient_id': pid, 'instance': inst, 'error': str(e)})

    processed = len(set(r['patient_id'] for r in records))
    if processed % 20 == 0 and processed > 0:
        print(f"  {processed} hasta tamamlandi...")

# ── İndeks CSV ────────────────────────────────────────────────────────────────
index_df = pd.DataFrame(records)
index_path = OUT_DIR / 'preprocessed_devam_index.csv'
index_df.to_csv(index_path, index=False)

errors_df = pd.DataFrame(errors)
if len(errors_df):
    errors_df.to_csv(OUT_DIR / 'preprocessing_devam_errors.csv', index=False)

print(f"\n=== PREPROCESSING (DEVAM) TAMAMLANDI ===")
print(f"Basarili: {len(records)} goruntu  |  {index_df['patient_id'].nunique() if len(index_df) else 0} hasta")
print(f"Hata    : {len(errors)}")
print(f"Indeks  : {index_path}")
if len(errors_df):
    print(f"Hatalar : {OUT_DIR / 'preprocessing_devam_errors.csv'}")

if len(index_df):
    print("\nView guess dagilimi:")
    print(index_df['view_guess'].value_counts())
