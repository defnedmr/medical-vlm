"""
07_statik_yon_panel.py
----------------------
06_statik_yon_kontrol.py'nin ters şüphesi bulduğu çekimler için karşılaştırma paneli.

Her panel (tek satır, 3 görüntü, kırmızı konturlu):
    ÖN (ANT)   |   ÖN — AYNALANMIŞ   |   ARKA (POST)
POST, AYNALANMIŞ ön görüntüye benziyorsa çekim DOĞRU (beklenen);
düz ön görüntüye benziyorsa çekim TERS kaydedilmiş olabilir.
Ortadaki kesikli çizgi görüntünün sol/sağ yarısını ayırır (asimetri bu yarılardan hesaplandı).

Dosya adı en güçlü şüpheliden başlar:  01_ant669_post670.png, 02_..., ...
Başlıkta yalnızca sıra id, fark ve asimetri değerleri yazar — hasta bilgisi YOK.

Girdi : 03_Calisma/statik_yon_kontrol.csv, statik_dataset/*.npy
Çıktı : 03_Calisma/statik_yon_panel/*.png
Hiçbir veri dosyasını değiştirmez; var olan panel klasörünün üzerine yazmaz.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # _ortak.py bir üst klasörde (statik/)
from _ortak import with_contour

BASE     = Path(r'D:\Masaüstü\Reflü\03_Calisma')
DATASET  = BASE / 'statik_dataset'
YON_CSV  = BASE / 'statik_yon_kontrol.csv'
OUT_DIR  = BASE / 'statik_yon_panel'

KARARLAR = ['TERS SUPHESI', 'TERS SUPHESI (zayif)']
# İsterseniz kararsızları da ekleyin:
# KARARLAR += ['KARARSIZ (asimetri beklenen)', 'KARARSIZ (simetrik)', 'BEKLENEN (asimetri ters)']

if OUT_DIR.exists() and any(OUT_DIR.glob('*.png')):
    raise SystemExit(f"DURDU: {OUT_DIR.name}/ zaten panel iceriyor (uzerine yazilmaz). "
                     f"Yeniden uretmek icin klasoru tasiyin/silin.")
OUT_DIR.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(YON_CSV)
sec = df[df['karar'].isin(KARARLAR)].sort_values('fark').reset_index(drop=True)
print(f"Panel uretilecek cekim: {len(sec)}  ({', '.join(KARARLAR)})")

for i, r in sec.iterrows():
    a, p = int(r['ant sira id']), int(r['post sira id'])
    A = np.load(DATASET / f'{a}.npy')
    P = np.load(DATASET / f'{p}.npy')
    panels = [
        (A,            f'ÖN (ANT)  sıra {a}\nasimetri {r["asim_ant"]:+.2f}'),
        (np.fliplr(A), f'ÖN — AYNALANMIŞ\nPOST ile r = {r["r_ayna"]:.3f}'),
        (P,            f'ARKA (POST)  sıra {p}\nasimetri {r["asim_post"]:+.2f}   ön(düz) ile r = {r["r_duz"]:.3f}'),
    ]
    fig, axes = plt.subplots(1, 3, figsize=(15, 3.6))
    for ax, (img, title) in zip(axes, panels):
        ax.imshow(with_contour(img), aspect='auto')
        ax.axvline(img.shape[1] / 2 - 0.5, color='yellow', linestyle='--', linewidth=0.8, alpha=0.7)
        ax.set_title(title, fontsize=9)
        ax.axis('off')
    fig.suptitle(f'#{i+1}  {r["karar"]}   fark = {r["fark"]:+.3f}   '
                 f'(POST aynalı öne benziyorsa DOĞRU, düz öne benziyorsa TERS)', fontsize=10)
    plt.tight_layout()
    plt.savefig(str(OUT_DIR / f'{i+1:02d}_ant{a}_post{p}.png'), dpi=100)
    plt.close()

print(f"Yazildi: {len(list(OUT_DIR.glob('*.png')))} panel  ->  {OUT_DIR}")
