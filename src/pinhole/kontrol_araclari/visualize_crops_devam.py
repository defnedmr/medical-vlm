"""visualize_crops.py'nin preprocessed_devam icin uyarlamasi.

Fark: bu hastalarin goruntu sayisi sabit 4 degil (2-16 arasi degisken),
bu yuzden sutun sayisi her hasta icin dinamik olusturuluyor.
Her hasta icin: preprocessed_devam/{pid}/viz.png
"""
import numpy as np
import pandas as pd
import cv2
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from pathlib import Path

OUT_DIR = Path(r'D:\Masaüstü\Reflü\03_Calisma\preprocessed_devam')
index   = pd.read_csv(OUT_DIR / 'preprocessed_devam_index.csv')

patients = index['patient_id'].unique()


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


for pid in patients:
    rows = index[index['patient_id'] == pid].sort_values('instance_num')
    n_cols = len(rows)
    fig, axes = plt.subplots(3, n_cols, figsize=(4 * n_cols, 10), squeeze=False)
    fig.suptitle(f'Hasta: {pid}  |  VUR: {rows.iloc[0].vur_durum}  '
                 f'Taraf: {rows.iloc[0].taraf}  '
                 f'Sağ Grade: {rows.iloc[0].sag_grade}  '
                 f'Sol Grade: {rows.iloc[0].sol_grade}', fontsize=11)

    for col, (_, row) in enumerate(rows.iterrows()):
        bil   = np.load(row['bilateral_path'])
        right = np.load(row['right_path'])
        left  = np.load(row['left_path'])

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
