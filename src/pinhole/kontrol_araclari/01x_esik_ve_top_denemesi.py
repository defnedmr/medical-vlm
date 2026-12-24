"""
01_preprocessing copy.py
-------------------------
Threshold deneme script'i — kötü crop çıkan 367 görüntü (kidney_dataset_2_cikarilan)
üzerinde extract_individual_kidney() içindeki sabit eşiği değiştirip karşılaştırma.

Her deneme:
  03_Calisma/threshold_test/thresh_{KIDNEY_SEP_THRESH}/
    {patient_id}/{view}_inst{n}/bilateral.npy, right.npy, left.npy
    {patient_id}/viz.png   <- bilateral + sağ + sol böbrek görselleştirme

KIDNEY_SEP_THRESH değerini değiştirip yeniden çalıştır, viz.png'leri kontrol et.
"""

import numpy as np
import pandas as pd
import pydicom
import cv2
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from pathlib import Path

# ── Konfigürasyon ─────────────────────────────────────────────────────────────
ROOT       = Path(r'D:\Masaüstü\Reflü')
AUDIT_CSV  = ROOT / '03_Calisma' / 'audit' / 'data_audit.csv'
FLAGGED_CSV = ROOT / '03_Calisma' / 'kidney_dataset_2_cikarilan' / 'kidney_dataset_2_cikarilan_index.csv'

KIDNEY_SEP_THRESH = 25   # <-- DEĞİŞTİRİLECEK DEĞER (extract_individual_kidney sabit eşiği)

OUT_DIR = ROOT / '03_Calisma' / 'threshold_test' / f'thresh_{KIDNEY_SEP_THRESH}'
OUT_DIR.mkdir(parents=True, exist_ok=True)

TARGET_H, TARGET_W = 224, 448
KIDNEY_W  = 224
MARGIN_PX = 10

# ── Yardımcı fonksiyonlar (01_preprocessing.py ile aynı) ──────────────────────

def read_dicom_pixels(filepath: str) -> np.ndarray:
    ds  = pydicom.dcmread(filepath)
    img = ds.pixel_array.astype(np.float32)
    slope     = float(getattr(ds, 'RescaleSlope',     1.0))
    intercept = float(getattr(ds, 'RescaleIntercept', 0.0))
    return img * slope + intercept


def background_correction(img: np.ndarray) -> np.ndarray:
    h, w   = img.shape
    mid    = w // 2
    img_u8 = cv2.normalize(img, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    _, roi  = cv2.threshold(img_u8, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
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


def extract_individual_kidney(img: np.ndarray, side: str) -> np.ndarray | None:
    h, w = img.shape
    mid  = w // 2

    img_u8 = cv2.normalize(img, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    _, mask = cv2.threshold(img_u8, KIDNEY_SEP_THRESH, 255, cv2.THRESH_BINARY)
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


def find_pinhole_file(patient_dir: Path, target_instance: int) -> str | None:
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


def with_contour(img_norm: np.ndarray) -> np.ndarray:
    img_u8 = (img_norm * 255).astype(np.uint8)
    _, mask = cv2.threshold(img_u8, 15, 255, cv2.THRESH_BINARY)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN,  k, iterations=1)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k, iterations=1)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    rgb = np.stack([img_u8, img_u8, img_u8], axis=-1)
    if contours:
        cv2.drawContours(rgb, contours, -1, (255, 0, 0), 1)
    return rgb.astype(np.float32) / 255.0


# ── Sadece kötü crop çıkan 367 görüntüyü işle ─────────────────────────────────
flagged = pd.read_csv(FLAGGED_CSV, encoding='utf-8')
flagged['view'] = flagged['instance_folder'].str.rsplit('_inst', n=1).str[0]
flagged['inst'] = flagged['instance_folder'].str.rsplit('_inst', n=1).str[1].astype(int)

audit = pd.read_csv(AUDIT_CSV, encoding='utf-8')
audit_lookup = audit.set_index(['patient_id', 'instance_num'])

print(f"KIDNEY_SEP_THRESH = {KIDNEY_SEP_THRESH}")
print(f"İşlenecek görüntü: {len(flagged)}  |  hasta: {flagged['patient_id'].nunique()}")

records = []
errors  = []

for pid, group in flagged.groupby('patient_id'):
    audit_rows = audit[audit['patient_id'] == pid]
    if audit_rows.empty:
        errors.append({'patient_id': pid, 'error': 'audit_not_found'})
        continue
    folder = audit_rows.iloc[0]['folder']
    patient_dir = ROOT / folder

    for _, row in group.sort_values('inst').iterrows():
        inst = int(row['inst'])
        view = row['view']
        try:
            arow = audit_lookup.loc[(pid, inst)]
            if isinstance(arow, pd.DataFrame):
                arow = arow.iloc[0]
        except KeyError:
            arow = None

        fp = find_pinhole_file(patient_dir, inst)
        if fp is None:
            errors.append({'patient_id': pid, 'instance': inst, 'error': 'dicom_not_found'})
            continue

        try:
            img = read_dicom_pixels(fp)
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
            np.save(str(view_dir / 'bilateral.npy'), bilateral_norm)

            right_raw = extract_individual_kidney(bilateral, 'right')
            left_raw  = extract_individual_kidney(bilateral, 'left')
            if right_raw is None:
                right_raw = np.zeros((TARGET_H, KIDNEY_W), dtype=np.float32)
            if left_raw is None:
                left_raw  = np.zeros((TARGET_H, KIDNEY_W), dtype=np.float32)
            right_crop = percentile_normalize(right_raw)
            left_crop  = percentile_normalize(left_raw)

            np.save(str(view_dir / 'right.npy'), right_crop)
            np.save(str(view_dir / 'left.npy'), left_crop)

            records.append({
                'patient_id'   : pid,
                'folder'       : folder,
                'instance_num' : inst,
                'view_guess'   : view,
                'bilateral_path': str(view_dir / 'bilateral.npy'),
                'right_path'   : str(view_dir / 'right.npy'),
                'left_path'    : str(view_dir / 'left.npy'),
                'vur_durum'    : arow['vur_durum'] if arow is not None else None,
                'taraf'        : arow['taraf'] if arow is not None else None,
                'sag_grade'    : arow['sag_grade'] if arow is not None else None,
                'sol_grade'    : arow['sol_grade'] if arow is not None else None,
            })
        except Exception as e:
            errors.append({'patient_id': pid, 'instance': inst, 'error': str(e)})

index_df = pd.DataFrame(records)
index_df.to_csv(OUT_DIR / 'index.csv', index=False)

print(f"Başarılı: {len(records)}  |  Hata: {len(errors)}")
if errors:
    pd.DataFrame(errors).to_csv(OUT_DIR / 'errors.csv', index=False)
    print("Hatalar:", errors[:10])

# ── Görselleştirme: hasta başına viz.png ──────────────────────────────────────
for pid in index_df['patient_id'].unique():
    rows = index_df[index_df['patient_id'] == pid].sort_values('instance_num')
    n = len(rows)
    fig, axes = plt.subplots(3, n, figsize=(4 * n, 10), squeeze=False)
    fig.suptitle(f'Hasta: {pid}  |  VUR: {rows.iloc[0].vur_durum}  '
                 f'Taraf: {rows.iloc[0].taraf}  '
                 f'Sağ Grade: {rows.iloc[0].sag_grade}  '
                 f'Sol Grade: {rows.iloc[0].sol_grade}  '
                 f'(thresh={KIDNEY_SEP_THRESH})', fontsize=11)

    for col, (_, row) in enumerate(rows.iterrows()):
        bil   = np.load(row['bilateral_path'])
        right = np.load(row['right_path'])
        left  = np.load(row['left_path'])
        col_title = f'{row.view_guess}\nInst={row.instance_num}'

        axes[0, col].imshow(with_contour(bil), aspect='auto')
        axes[0, col].set_title(f'Bilateral\n{col_title}', fontsize=8)
        axes[0, col].axis('off')

        axes[1, col].imshow(with_contour(right), aspect='auto')
        axes[1, col].set_title(f'Sağ böbrek\n{col_title}', fontsize=8)
        axes[1, col].axis('off')

        axes[2, col].imshow(with_contour(left), aspect='auto')
        axes[2, col].set_title(f'Sol böbrek\n{col_title}', fontsize=8)
        axes[2, col].axis('off')

    plt.tight_layout()
    pid_dir = OUT_DIR / str(pid)
    plt.savefig(str(pid_dir / 'viz.png'), dpi=100)
    plt.close()

print(f"\nGörselleştirme tamamlandı: {OUT_DIR}")
