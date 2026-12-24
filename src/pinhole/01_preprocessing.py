"""
01_preprocessing.py
-------------------
MedSwinNet §2.2.2-2.2.4 preprocessing pipeline'ı — pinhole DMSA adaptasyonu.

Her hasta için:
  1. DICOM'dan float32 piksel değerleri (RescaleSlope/Intercept uygulanmış)
  2. Background correction (integral subtraction, Otsu ile ROI/BG ayrımı)
  3. Bilateral böbrek kontur → midline → simetrik extend → crop 224×448
  4. Böbrek separasyonu: koordinat bazlı sağ/sol centroid tespiti
  5. .npy olarak kaydet (bilgi kaybı yok)

Çıktılar:
  03_Calisma/preprocessed/
    {patient_id}_{instance}.npy          <- tam bilateral crop (224×448)
    {patient_id}_{instance}_left.npy     <- sol böbrek crop (224×224)
    {patient_id}_{instance}_right.npy    <- sağ böbrek crop (224×224)
  03_Calisma/preprocessed/preprocessed_index.csv
"""

import os
import numpy as np
import pandas as pd
import pydicom
import cv2
from pathlib import Path

# ── Konfigürasyon ─────────────────────────────────────────────────────────────
ROOT       = Path(r'D:\Masaüstü\Reflü')
AUDIT_CSV  = ROOT / '03_Calisma' / 'audit' / 'data_audit.csv'
OUT_DIR    = ROOT / '03_Calisma' / 'preprocessed'
OUT_DIR.mkdir(parents=True, exist_ok=True)

TARGET_H, TARGET_W = 224, 448   # MedSwinNet standart (2:1 ratio)
KIDNEY_W  = 224                  # Tek böbrek crop boyutu
MARGIN_PX = 10                   # Minimum bounding rect margin (MedSwinNet §2.2.3)

# ── Yardımcı fonksiyonlar ─────────────────────────────────────────────────────

def read_dicom_pixels(filepath: str) -> np.ndarray:
    """DICOM'dan float32 piksel dizisi, RescaleSlope/Intercept uygulanmış."""
    ds  = pydicom.dcmread(filepath)
    img = ds.pixel_array.astype(np.float32)
    slope     = float(getattr(ds, 'RescaleSlope',     1.0))
    intercept = float(getattr(ds, 'RescaleIntercept', 0.0))
    return img * slope + intercept


def background_correction(img: np.ndarray) -> np.ndarray:
    """MedSwinNet §2.2.2 — per-side background subtraction.

    Köşe tabanlı eski yaklaşım NM görüntülerinde dead-zone (0 count) ölçüyor,
    bg_mean=0 çıkıyor ve düzeltme yapılmıyor.

    Doğru yaklaşım (makale Fig. a):
      1. Otsu ile böbrek ROI maskesi oluştur
      2. Her yarı (sol/sağ) için ROI dışı, sıfır olmayan pixellerin ortalamasını al
      3. Her yarıya kendi background değerini çıkar
    """
    h, w   = img.shape
    mid    = w // 2

    # Böbrek ROI — Otsu (tek böbrek bulussa bile bg hesabı için yeterli)
    img_u8 = cv2.normalize(img, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    _, roi  = cv2.threshold(img_u8, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    corrected = img.copy()
    for sl in (slice(None, mid), slice(mid, None)):
        side    = img[:, sl]
        bg_pix  = side[(roi[:, sl] == 0) & (side > 0)]   # non-ROI non-zero
        bg_mean = float(bg_pix.mean()) if len(bg_pix) > 50 else 0.0
        corrected[:, sl] = np.clip(side - bg_mean, 0, None)

    return corrected.astype(np.float32)


def otsu_kidney_mask(img: np.ndarray) -> np.ndarray:
    """Böbrek konturları için Otsu binary mask (separate_kidneys içinde kullanılır)."""
    img_u8 = cv2.normalize(img, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    _, mask = cv2.threshold(img_u8, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    mask   = cv2.morphologyEx(mask, cv2.MORPH_OPEN,  kernel, iterations=2)
    mask   = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)
    return mask


def crop_detection_mask(img_bc: np.ndarray) -> np.ndarray:
    """Bilateral crop tespiti için mask.

    Eski yaklaşım (otsu + büyük CLOSE): iki böbreği tek blob'a birleştiriyordu.
    Tek blob → midline = görüntü merkezi → bilateral crop bir böbreğin üzerine
    denk geliyor → sabit split o böbreği ikiye kesiyor.

    Yeni yaklaşım: Sadece küçük OPEN (gürültü temizle), CLOSE YOK.
    İki böbrek ayrı blob olarak kalır → bilateral_crop doğru midline bulur.
    """
    img_u8 = cv2.normalize(img_bc, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    _, mask = cv2.threshold(img_u8, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    mask   = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=1)
    return mask


def crop_region_mask(img: np.ndarray) -> np.ndarray:
    """Fallback: ham görüntüden geniş kapsam maskesi (her iki böbrek dahil)."""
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
    """
    MedSwinNet §2.2.3 — midline + simetrik extend + crop 224×448.

    Returns:
        cropped (224×448 float32) veya None (böbrek bulunamazsa)
        bbox: (r1, r2, c1, c2) orijinal koordinatlarda
    """
    # Kontur bul
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL,
                                   cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None, None

    # En az iki kontur (iki böbrek) — yoksa en büyük ikisini al
    contours = sorted(contours, key=cv2.contourArea, reverse=True)

    if len(contours) >= 2:
        # İki böbreğin merkezi
        M1 = cv2.moments(contours[0])
        M2 = cv2.moments(contours[1])
        if M1['m00'] == 0 or M2['m00'] == 0:
            return None, None
        cx1 = int(M1['m10'] / M1['m00'])
        cx2 = int(M2['m10'] / M2['m00'])
        midline = (cx1 + cx2) // 2
    else:
        # Tek böbrek — midline görüntü ortası
        midline = img.shape[1] // 2

    # Tüm kontur noktalarının bounding box'ı
    all_pts = np.vstack(contours[:2])
    x, y, bw, bh = cv2.boundingRect(all_pts)

    # Simetrik extend midline'a göre
    left_half  = midline - x
    right_half = (x + bw) - midline
    # Minimum half_w: görüntü genişliğinin 1/3'ü — tek böbrek fallback durumunda
    # bile karşı taraf dahil edilsin
    MIN_HALF_W = img.shape[1] // 3
    half_w     = max(left_half, right_half, MIN_HALF_W) + MARGIN_PX

    c1 = max(0, midline - half_w)
    c2 = min(img.shape[1], midline + half_w)
    r1 = max(0, y - MARGIN_PX)
    r2 = min(img.shape[0], y + bh + MARGIN_PX)

    # Arka plan sıfırlama: kontur dışı = 0
    # Otsu konturu dim VUR piksellerini kaçırabilir → dilate ile kenarları genişlet
    clean  = np.zeros_like(img, dtype=np.float32)
    filled = np.zeros(img.shape, dtype=np.uint8)
    cv2.drawContours(filled, contours[:4], -1, 255, cv2.FILLED)
    k_dil = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))
    filled = cv2.dilate(filled, k_dil, iterations=2)
    clean[filled == 255] = img[filled == 255]

    cropped_raw = clean[r1:r2, c1:c2]
    if cropped_raw.size == 0:
        return None, None

    # 2:1 aspect ratio zorla ve resize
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

    cropped = cv2.resize(cropped_raw, (TARGET_W, TARGET_H),
                         interpolation=cv2.INTER_LINEAR)
    return cropped.astype(np.float32), (r1, r2, c1, c2)


def _find_split_col(blob_mask: np.ndarray, mid: int) -> int:
    """Yapışık iki böbreğin maskesinde kolon projeksiyonu vadiyi bul."""
    col_profile = blob_mask.sum(axis=0).astype(np.float32)
    kernel = np.ones(11) / 11.0
    smooth = np.convolve(col_profile, kernel, mode='same')
    w  = blob_mask.shape[1]
    lo = max(0, mid - w // 4)
    hi = min(w, mid + w // 4)
    return lo + int(smooth[lo:hi].argmin())


def extract_individual_kidney(img: np.ndarray, side: str) -> np.ndarray | None:
    """
    Tam görüntüde kontur bul, ağırlık merkezine göre sağ/sol ata.
    Görüntü ORTADAN BÖLÜNMEZ — konturun centroid x < mid → sağ böbrek (görüntü solu).
    Yapışık böbrek: tek blob her iki yarıya da yayılıyorsa kolon projeksiyonuyla böl.
    """
    h, w = img.shape
    mid  = w // 2

    # Bilateral arka planı zaten 0 — sabit düşük eşik dim VUR böbreğini de yakalar.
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

    # Yapışık böbrek: blob her iki yarıya da yayılıyorsa kolon projeksiyonuyla böl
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
                hc, _ = cv2.findContours(half_mask, cv2.RETR_EXTERNAL,
                                         cv2.CHAIN_APPROX_SIMPLE)
                split_cnts.extend([c for c in hc if cv2.contourArea(c) > 30])
        else:
            split_cnts.append(cnt)
    cnts = split_cnts if split_cnts else cnts

    # Dinamik orta nokta: sabit mid=224 yerine iki büyük blob'un centroid ortalaması.
    # bilateral_crop böbrekleri her zaman tam ortaya yerleştiremiyor;
    # dinamik mid her iki blob da sol yarıda olsa bile doğru ayırım yapar.
    top2 = sorted(cnts, key=cv2.contourArea, reverse=True)[:2]
    if len(top2) == 2:
        dynamic_mid = (centroid_x(top2[0]) + centroid_x(top2[1])) // 2
    else:
        dynamic_mid = mid  # tek böbrek: orijinal mid yeterli

    if side == 'right':
        candidates = [c for c in cnts if centroid_x(c) < dynamic_mid]
    else:
        candidates = [c for c in cnts if centroid_x(c) >= dynamic_mid]

    if not candidates:
        return None

    target = max(candidates, key=cv2.contourArea)

    # Sadece bu böbreğin piksellerini tut
    clean = np.zeros(img.shape, dtype=np.float32)
    fill  = np.zeros(img.shape, dtype=np.uint8)
    cv2.drawContours(fill, [target], -1, 255, cv2.FILLED)
    clean[fill == 255] = img[fill == 255]

    # Tight bbox crop
    x, y, bw, bh = cv2.boundingRect(target)
    m  = MARGIN_PX + 5
    r1 = max(0, y - m);  r2 = min(h, y + bh + m)
    c1 = max(0, x - m);  c2 = min(w, x + bw + m)
    crop = clean[r1:r2, c1:c2]
    if crop.size == 0:
        return None

    # Kare pad → 224×224
    ch, cw = crop.shape
    s  = max(ch, cw)
    sq = np.zeros((s, s), dtype=np.float32)
    sq[(s - ch) // 2:(s - ch) // 2 + ch,
       (s - cw) // 2:(s - cw) // 2 + cw] = crop

    return cv2.resize(sq, (KIDNEY_W, TARGET_H),
                      interpolation=cv2.INTER_LINEAR).astype(np.float32)


def percentile_normalize(img: np.ndarray,
                         p_low: float = 2.0,
                         p_high: float = 98.0) -> np.ndarray:
    """Per-image percentile normalizasyon → [0, 1]."""
    lo = np.percentile(img, p_low)
    hi = np.percentile(img, p_high)
    if hi - lo < 1e-6:
        return np.zeros_like(img)
    return np.clip((img - lo) / (hi - lo), 0, 1).astype(np.float32)


def find_pinhole_file(patient_dir: Path, target_instance: int) -> str | None:
    """Patient klasöründe belirli InstanceNumber'a sahip pinhole DICOM dosyasını bul."""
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


# ── Ana işlem döngüsü ─────────────────────────────────────────────────────────
audit = pd.read_csv(AUDIT_CSV)

# Sadece tam 4 görüntülü ve etiketi olan hastaları işle
valid_pids = (
    audit.groupby('patient_id').size()
         .loc[lambda s: s == 4]
         .index
)
audit_valid = audit[
    audit['patient_id'].isin(valid_pids) &
    audit['vur_durum'].notna()
]
print(f"İşlenecek hasta: {audit_valid['patient_id'].nunique()}")
print(f"İşlenecek görüntü: {len(audit_valid)}")

records = []
errors  = []

for pid, group in audit_valid.groupby('patient_id'):
    group = group.sort_values('instance_num')
    folder = group.iloc[0]['folder']
    patient_dir = ROOT / folder

    for _, row in group.iterrows():
        inst     = int(row['instance_num'])
        fp       = find_pinhole_file(patient_dir, inst)
        if fp is None:
            errors.append({'patient_id': pid, 'instance': inst,
                           'error': 'dicom_not_found'})
            continue
        view     = row['view_guess']   # post / obl_small / obl_large

        try:
            # 1. DICOM piksel
            img = read_dicom_pixels(fp)

            # 2. Background correction
            img_bc = background_correction(img)

            # 3. Crop tespiti: OPEN-only mask (CLOSE iki böbreği birleştiriyordu)
            # Fallback: sıfır maske çıkarsa ham görüntüden geniş kapsam maskesi
            mask = crop_detection_mask(img_bc)
            if cv2.countNonZero(mask) == 0:
                mask = crop_region_mask(img)
            bilateral, bbox = bilateral_crop(img_bc, mask)
            if bilateral is None:
                errors.append({'patient_id': pid, 'instance': inst,
                                'error': 'crop_failed'})
                continue

            # 4. Normalizasyon
            bilateral_norm = percentile_normalize(bilateral)

            # 5. Klasör: preprocessed/{pid}/{view}_inst{n}/
            view_dir = OUT_DIR / str(pid) / f'{view}_inst{inst}'
            view_dir.mkdir(parents=True, exist_ok=True)

            bil_path = view_dir / 'bilateral.npy'
            np.save(str(bil_path), bilateral_norm)

            # 6. Bireysel böbrek
            right_raw = extract_individual_kidney(bilateral, 'right')
            left_raw  = extract_individual_kidney(bilateral, 'left')
            if right_raw is None:
                right_raw = np.zeros((TARGET_H, KIDNEY_W), dtype=np.float32)
            if left_raw is None:
                left_raw  = np.zeros((TARGET_H, KIDNEY_W), dtype=np.float32)
            right_crop = percentile_normalize(right_raw)
            left_crop  = percentile_normalize(left_raw)
            sep_method = 'contour'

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
                'sep_method'    : sep_method,
                'vur_durum'     : row['vur_durum'],
                'taraf'         : row['taraf'],
                'sag_grade'     : row['sag_grade'],
                'sol_grade'     : row['sol_grade'],
                'bbox'          : str(bbox),
            })

        except Exception as e:
            errors.append({'patient_id': pid, 'instance': inst,
                           'error': str(e)})

    # İlerleme
    processed = len(set(r['patient_id'] for r in records))
    if processed % 50 == 0 and processed > 0:
        print(f"  {processed} hasta tamamlandı...")

# ── İndeks CSV ────────────────────────────────────────────────────────────────
index_df = pd.DataFrame(records)
index_path = OUT_DIR / 'preprocessed_index.csv'
index_df.to_csv(index_path, index=False)

errors_df = pd.DataFrame(errors)
if len(errors_df):
    errors_df.to_csv(OUT_DIR / 'preprocessing_errors.csv', index=False)

print(f"\n=== PREPROCESSING TAMAMLANDI ===")
print(f"Başarılı: {len(records)} görüntü")
print(f"Hata    : {len(errors)}")
print(f"İndeks  : {index_path}")
if len(errors_df):
    print(f"Hatalar : {OUT_DIR / 'preprocessing_errors.csv'}")

# ── Separasyon yöntemi özeti ──────────────────────────────────────────────────
if len(index_df):
    print("\nSeparasyon yöntemi dağılımı:")
    print(index_df['sep_method'].value_counts())
    print("\nView guess dağılımı:")
    print(index_df['view_guess'].value_counts())
