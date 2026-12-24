"""Tüm hastalar için bilateral ve böbrek crop'larını konturlu görselleştir.
Her hasta için: preprocessed/{pid}/viz.png
"""
import numpy as np
import pandas as pd
import cv2
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from pathlib import Path

OUT_DIR = Path(r'D:\Masaüstü\Reflü\03_Calisma\preprocessed')
index   = pd.read_csv(OUT_DIR / 'preprocessed_index.csv')

patients = index['patient_id'].unique()


def with_contour(img_norm: np.ndarray) -> np.ndarray:
    """Normalize [0,1] gri görüntü → kırmızı konturlu RGB float."""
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


for pid in patients:
    rows = index[index['patient_id'] == pid].sort_values('instance_num')
    fig, axes = plt.subplots(3, 4, figsize=(16, 10))
    fig.suptitle(f'Hasta: {pid}  |  VUR: {rows.iloc[0].vur_durum}  '
                 f'Taraf: {rows.iloc[0].taraf}  '
                 f'Sağ Grade: {rows.iloc[0].sag_grade}  '
                 f'Sol Grade: {rows.iloc[0].sol_grade}', fontsize=11)

    for col, (_, row) in enumerate(rows.iterrows()):
        bil   = np.load(row['bilateral_path'])
        right = np.load(row['right_path'])
        left  = np.load(row['left_path'])

        # Sütun başlığı: view tipi + instance numarası + açı
        col_title = f'{row.view_guess}\nInst={row.instance_num}  {row.detector_angle}°'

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
    pid_dir.mkdir(parents=True, exist_ok=True)
    out = pid_dir / 'viz.png'
    plt.savefig(str(out), dpi=100)
    plt.close()
    print(f"Kaydedildi: {out}")

print("Görselleştirme tamamlandı.")
