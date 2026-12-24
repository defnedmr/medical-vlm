"""
visualize_statik.py
-------------------
Pinhole'daki visualize_crops.py'nin STATİK karşılığı — aynı düzen, aynı kırmızı kontur.

Her hasta için statik_preprocessed/{patient_id}/viz.png:
  satır 1: Bilateral (224×448)
  satır 2: Görüntünün solundaki böbrek (224×224)  — başlıkta hastanın hangi böbreği olduğu yazar
  satır 3: Görüntünün sağındaki böbrek (224×224)
  sütunlar: hastanın tüm statik kareleri (çekim tarihi -> ANT, POST)
Kontur çizimi with_contour, doğrudan ../visualize_crops.py'den okunur (_ortak.py).

01_statik_preprocessing.py sonunda otomatik çağrılır; tek başına da çalışır
(preprocessing'i yeniden çalıştırmadan yalnızca görselleri yeniler, viz.png'lerin
üzerine yazar — bunlar yalnızca görsel kontrol dosyasıdır, veri değildir).

GİZLİLİK: viz.png başlığında hasta ID'si ve etiketleri yazar (pinhole ile aynı) —
yerel kontrol içindir, paylaşmayın. Ekrana yalnızca sayım yazdırılır.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from _ortak import with_contour

OUT_DIR   = Path(r'D:\Masaüstü\Reflü\03_Calisma\statik_preprocessed')
INDEX_CSV = OUT_DIR / 'statik_index.csv'

# görüntü tarafı -> hastanın tarafı (01_statik_preprocessing.py ile aynı kural)
HASTA_TARAFI = {('ant', 'sol'): 'hasta SAG', ('ant', 'sag'): 'hasta SOL',
                ('post', 'sol'): 'hasta SOL', ('post', 'sag'): 'hasta SAG'}


def ciz(index_df: pd.DataFrame, out_dir: Path = OUT_DIR) -> int:
    n = 0
    for pid, rows in index_df.groupby('patient_id'):
        rows = rows.sort_values(['study_date', 'view_guess', 'instance_num', 'frame'])
        r0 = rows.iloc[0]
        ncol = len(rows)
        fig, axes = plt.subplots(3, ncol, figsize=(4 * ncol, 10), squeeze=False)
        fig.suptitle(f'Hasta: {pid}  |  VUR: {r0.vur_durum}  Taraf: {r0.taraf}  '
                     f'Sağ Grade: {r0.sag_grade}  Sol Grade: {r0.sol_grade}', fontsize=11)
        for col, r in enumerate(rows.itertuples(index=False)):
            v = str(r.view_guess)
            baslik = f'{v.upper()}  {r.study_date}\nInst={r.instance_num} f{r.frame}  {r.detector_angle}°'
            panels = [
                (r.bilateral_path,    f'Bilateral\n{baslik}'),
                (r.goruntu_solu_path, f'Görüntü solu ({HASTA_TARAFI.get((v, "sol"), "?")})\n{baslik}'),
                (r.goruntu_sagi_path, f'Görüntü sağı ({HASTA_TARAFI.get((v, "sag"), "?")})\n{baslik}'),
            ]
            for row_i, (path, title) in enumerate(panels):
                ax = axes[row_i, col]
                ax.imshow(with_contour(np.load(path)), aspect='auto')
                ax.set_title(title, fontsize=8)
                ax.axis('off')
        plt.tight_layout()
        pid_dir = out_dir / str(pid)
        pid_dir.mkdir(parents=True, exist_ok=True)
        plt.savefig(str(pid_dir / 'viz.png'), dpi=100)
        plt.close()
        n += 1
    return n


if __name__ == '__main__':
    idx = pd.read_csv(INDEX_CSV, dtype={'patient_id': str, 'study_date': str})
    print(f"Gorsellestirilecek hasta: {idx['patient_id'].nunique()}  |  kare: {len(idx)}")
    n = ciz(idx)
    print(f"Tamamlandi: {n} viz.png  ->  {OUT_DIR}\\<hasta>\\viz.png  (yerel, paylasmayin)")
