"""
append_bilateral_npy_devam.py
-----------------------------
preprocessed_devam'daki SADECE bilateral.npy dosyalarini, VERİ_FİNAL.xlsx'e
eklenen 439 yeni satirla AYNI sirada (append_veri_final_devam.py ile birebir
ayni gruplama: patient_id string-sirali, her hastada instance_num sirali),
kidney_bilateral_dataset/ klasorune {sira_id}.npy olarak kopyalar.

Sadece YENI sira_id'ler (1551-1989) eklenir; mevcut 1-1550 dosyalara dokunulmaz.
"""
import shutil
import pandas as pd
from pathlib import Path

VERI_PATH = Path('VERİ_FİNAL.xlsx')
IDX_PATH  = Path('preprocessed_devam/preprocessed_devam_index.csv')
DATASET   = Path('kidney_bilateral_dataset')

veri = pd.read_excel(VERI_PATH)
veri.columns = ['sira_id', 'hasta_id', 'vur', 'grade']
last_old_sira = 1550   # bu calismadan once VERI_FINAL'in son sirasi
new_sira_ids  = veri.loc[veri['sira_id'] > last_old_sira, 'sira_id'].tolist()
print(f"VERİ_FİNAL'deki yeni satir sayisi: {len(new_sira_ids)}  (sira {new_sira_ids[0]}-{new_sira_ids[-1]})")

idx = pd.read_csv(IDX_PATH)
idx['patient_id'] = idx['patient_id'].astype(str)

# append_veri_final_devam.py ile BIREBIR ayni siralama: patient_id string-sirali,
# her grup icinde instance_num sirali (preprocessed_devam_index zaten bu sirada
# yazilmisti, garanti olsun diye tekrar sort ediyoruz)
ordered_paths = []
for pid, group in idx.groupby('patient_id', sort=True):
    group = group.sort_values('instance_num')
    ordered_paths.extend(group['bilateral_path'].tolist())

print(f"preprocessed_devam'daki bilateral sayisi: {len(ordered_paths)}")
assert len(ordered_paths) == len(new_sira_ids), "Sayilar uyusmuyor -- siralama bozuk olabilir!"

for sira_id, src in zip(new_sira_ids, ordered_paths):
    dst = DATASET / f"{int(sira_id)}.npy"
    shutil.copy2(src, str(dst))

print(f"\nKopyalandi: {len(ordered_paths)} dosya -> {DATASET}")
print(f"Aralik: {new_sira_ids[0]}.npy - {new_sira_ids[-1]}.npy")

total = len(list(DATASET.glob('*.npy')))
print(f"kidney_bilateral_dataset toplam .npy: {total}")
