"""
04_statik_viz_klasoru.py
------------------------
STATIK_VERI.xlsx'teki her satırın görselini TEK KLASÖRE, sıra id ile adlandırarak yazar
— pinhole'daki kidney_bilateral_dataset_viz/ klasörünün statik karşılığı.

  statik_dataset/{sıra id}.npy   ->   statik_dataset_viz/{sıra id}.png
  (sıra id = 5 olan Excel satırı = 5.npy = 5.png)

Görsel: 224×448, pinhole ile aynı kırmızı kontur (with_contour, ../visualize_crops.py).
PNG üzerinde başlık / hasta ID / etiket YOKTUR.
Hasta klasörlerindeki viz.png dosyalarına DOKUNULMAZ.

İsteğe bağlı: BOBREK = True ise statik_bobrek_dataset/ için de aynısı
  statik_bobrek_dataset/{sıra id}.npy -> statik_bobrek_dataset_viz/{sıra id}.png (224×224)

Yalnızca npy dosyalarını okur (Excel / hasta bilgisi okunmaz).
Var olan PNG klasörünün üzerine yazmaz. Ekrana yalnızca sayım yazdırılır.
"""

from pathlib import Path

import cv2
import numpy as np

from _ortak import with_contour

BASE   = Path(r'D:\Masaüstü\Reflü\03_Calisma')
BOBREK = False      # True: böbrek kırpımları için de ayrı viz klasörü üret

ISLER = [(BASE / 'statik_dataset', BASE / 'statik_dataset_viz')]
if BOBREK:
    ISLER.append((BASE / 'statik_bobrek_dataset', BASE / 'statik_bobrek_dataset_viz'))


def png_yaz(path: Path, rgb_float: np.ndarray) -> None:
    bgr = cv2.cvtColor((np.clip(rgb_float, 0, 1) * 255).astype(np.uint8), cv2.COLOR_RGB2BGR)
    ok, buf = cv2.imencode('.png', bgr)          # Türkçe karakterli yol için imencode + tofile
    if not ok:
        raise RuntimeError('PNG kodlanamadi')
    buf.tofile(str(path))


for kaynak, hedef in ISLER:
    npys = sorted((p for p in kaynak.glob('*.npy') if p.stem.isdigit()), key=lambda p: int(p.stem))
    if hedef.exists() and any(hedef.glob('*.png')):
        print(f"ATLANDI: {hedef.name}/ zaten PNG iceriyor (uzerine yazilmaz).")
        continue
    hedef.mkdir(parents=True, exist_ok=True)
    for i, p in enumerate(npys, 1):
        png_yaz(hedef / f'{p.stem}.png', with_contour(np.load(p)))
        if i % 250 == 0:
            print(f"  {hedef.name}: {i}/{len(npys)}")
    yazilan = len(list(hedef.glob('*.png')))
    print(f"{kaynak.name}/ ({len(npys)} npy)  ->  {hedef.name}/ ({yazilan} png)  "
          f"{'OK' if yazilan == len(npys) else 'SAYI UYUSMUYOR'}")
