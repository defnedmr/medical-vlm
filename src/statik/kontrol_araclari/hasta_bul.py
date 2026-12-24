"""
hasta_bul.py
------------
Verilen sıra id'lerin (STATIK_VERI.xlsx) hangi hastaya ait olduğunu, hasta
kayıt id'si ve DICOM klasör adıyla (SOYAD, AD, tarih) EKRANA yazar.

!! Çıktı hasta adı içerir — yalnızca kendi ekranınızda bakın,
!! sohbete / başka bir yere YAPIŞTIRMAYIN. Hiçbir dosyaya yazmaz.

Kullanım:
  python hasta_bul.py                    (varsayılan: '?' etiketli 3 hasta)
  python hasta_bul.py 359 627 641        (istediğiniz sıra id'ler)
"""

import sys
from pathlib import Path

import pandas as pd

BASE = Path(r'D:\Masaüstü\Reflü\03_Calisma')
SIRA_IDLER = [int(x) for x in sys.argv[1:]] or [359, 627, 641]   # takma hasta 1, 2, 3

veri  = pd.read_excel(BASE / 'STATIK_VERI.xlsx')
audit = pd.read_csv(BASE / 'audit_statik' / 'statik_audit.csv', dtype={'patient_id': str})

sec = veri[veri['sıra id'].isin(SIRA_IDLER)][['sıra id', 'hasta kayıt id', 'görüntü', 'çekim no']].copy()
sec['hasta kayıt id'] = sec['hasta kayıt id'].astype(str)
klasor = audit[['patient_id', 'folder', 'study_date']].drop_duplicates()
out = sec.merge(klasor, left_on='hasta kayıt id', right_on='patient_id', how='left') \
         .drop(columns='patient_id').rename(columns={'folder': 'DICOM klasörü (ad)', 'study_date': 'çekim tarihi'})

pd.set_option('display.width', 200)
print(out.to_string(index=False))
print("\n!! Bu cikti hasta adi icerir - paylasmayin.")
