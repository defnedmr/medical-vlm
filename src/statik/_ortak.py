"""
_ortak.py
---------
Statik hattın pinhole ile BİREBİR AYNI ayarları kullanmasını garanti eder.

İşleme fonksiyonları kopyalanmaz; doğrudan ../pinhole/01_preprocessing.py dosyasından
okunur (yalnızca import'lar, fonksiyonlar ve boyut sabitleri — o dosyanın ana
döngüsü ÇALIŞMAZ, hiçbir şey yazılmaz). Pinhole kodu değişirse statik de aynı
kodu kullanır.

Kullanılanlar:
  read_dicom_pixels, background_correction, crop_detection_mask,
  crop_region_mask, bilateral_crop (contours[:4]), extract_individual_kidney,
  percentile_normalize (%2–%98)
  TARGET_H=224, TARGET_W=448, KIDNEY_W=224, MARGIN_PX=10
  with_contour  (../visualize_crops.py — kırmızı kontur, görsel kontrol için)
  bilateral_crop_topk(k)  bilateral_crop'un maskesi contours[:k] olan hali (top1/top2)
  mesane_olc(img)         08_statik_mesane_olcum.py'deki mesane ölçütü
"""

import ast
from pathlib import Path

# kod_son düzeni: kod_son/pinhole/ ve kod_son/statik/ kardeş klasörler
_PINHOLE_SRC = Path(__file__).resolve().parents[1] / "pinhole" / "01_preprocessing.py"
_PINHOLE_VIZ = Path(__file__).resolve().parents[1] / "pinhole" / "visualize_crops.py"
_SABITLER = {"TARGET_H", "TARGET_W", "KIDNEY_W", "MARGIN_PX"}


def _pinhole_fonksiyonlarini_yukle(src: Path = _PINHOLE_SRC, degistir: dict | None = None) -> dict:
    text = src.read_text(encoding="utf-8")
    for eski, yeni in (degistir or {}).items():
        if eski not in text:
            raise ValueError(f"{src.name} icinde bulunamadi: {eski!r}")
        text = text.replace(eski, yeni)
    tree = ast.parse(text)
    keep = []
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom, ast.FunctionDef)):
            keep.append(node)
        elif isinstance(node, ast.Assign):
            names = []
            for t in node.targets:
                if isinstance(t, ast.Name):
                    names.append(t.id)
                elif isinstance(t, ast.Tuple):
                    names += [e.id for e in t.elts if isinstance(e, ast.Name)]
            if names and set(names) <= _SABITLER:
                keep.append(node)
    ns = {"__name__": "pinhole_ortak"}
    exec(compile(ast.Module(body=keep, type_ignores=[]), str(src), "exec"), ns)
    return ns


_ns = _pinhole_fonksiyonlarini_yukle()

read_dicom_pixels         = _ns["read_dicom_pixels"]
background_correction     = _ns["background_correction"]
crop_detection_mask       = _ns["crop_detection_mask"]
crop_region_mask          = _ns["crop_region_mask"]
bilateral_crop            = _ns["bilateral_crop"]
extract_individual_kidney = _ns["extract_individual_kidney"]
percentile_normalize      = _ns["percentile_normalize"]

# Görsel kontrol: pinhole visualize_crops.py'deki kırmızı kontur çizimi (eşik 15, 1 px)
with_contour = _pinhole_fonksiyonlarini_yukle(_PINHOLE_VIZ)["with_contour"]

TARGET_H  = _ns["TARGET_H"]
TARGET_W  = _ns["TARGET_W"]
KIDNEY_W  = _ns["KIDNEY_W"]
MARGIN_PX = _ns["MARGIN_PX"]


def bilateral_crop_topk(k: int):
    """Pinhole bilateral_crop'un AYNISI; tek fark maskede contours[:4] yerine contours[:k].
    k=1 -> pinhole top1 (01c_top1.py), k=2 -> top2 (iki böbrek kalır, mesane vb. silinir).
    Kırpma kutusu ve orta çizgi zaten contours[:2]'den hesaplanır; bu değişmez."""
    ns = _pinhole_fonksiyonlarini_yukle(
        degistir={"cv2.drawContours(filled, contours[:4]": f"cv2.drawContours(filled, contours[:{int(k)}]"})
    return ns["bilateral_crop"]


def mesane_olc(img):
    """08_statik_mesane_olcum.py ile aynı ölçüt (224×448 bilateral, [0,1]).
    Döner: leke_sayisi, mesane_leke (0/1), leke_alan_orani, alt_orta_sinyal."""
    import cv2
    import numpy as np
    h, w = img.shape
    k3 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    u8 = (np.clip(img, 0, 1) * 255).astype(np.uint8)
    _, m = cv2.threshold(u8, 15, 255, cv2.THRESH_BINARY)
    m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_OPEN, k3), cv2.MORPH_CLOSE, k3)
    n, _, st, cen = cv2.connectedComponentsWithStats(m)
    blobs = [(i, st[i, cv2.CC_STAT_AREA], cen[i][0], cen[i][1]) for i in range(1, n)
             if st[i, cv2.CC_STAT_AREA] > 50]
    sol = max((b for b in blobs if b[2] < w / 2), key=lambda b: b[1], default=None)
    sag = max((b for b in blobs if b[2] >= w / 2), key=lambda b: b[1], default=None)
    bob = [b for b in (sol, sag) if b is not None]
    ids = {b[0] for b in bob}
    ort = np.mean([b[1] for b in bob]) if bob else 0
    alt = max((b[3] for b in bob), default=0.6 * h)
    aday = [b for b in blobs if b[0] not in ids and 0.30 * w <= b[2] <= 0.70 * w
            and b[3] > alt and ort > 0 and b[1] >= 0.05 * ort]
    eb = max(aday, key=lambda b: b[1], default=None)
    top = float(img.sum())
    return {'leke_sayisi': len(blobs), 'mesane_leke': int(eb is not None),
            'leke_alan_orani': round(float(eb[1] / ort), 3) if eb else 0.0,
            'alt_orta_sinyal': round(float(img[int(.65 * h):, int(.35 * w):int(.65 * w)].sum()) / top, 4)
                               if top > 0 else 0.0}
