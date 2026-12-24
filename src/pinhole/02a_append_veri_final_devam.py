"""
append_veri_final_devam.py
--------------------------
VERİ_FİNAL.xlsx'in en altına, preprocessed_devam klasöründeki 86 etiketli
hasta için satır ekler. Her hasta için kendi instance (görüntü) sayısı kadar
satır eklenir; sıra id mevcut son değerden devam eder.

grade kuralı (mevcut VERİ_FİNAL'deki BİLATERAL/SAĞ/SOL örüntüsüyle uyumlu):
  taraf BİLATERAL veya SAĞ → sag_grade
  taraf SOL                → sol_grade
  taraf YOK / VUR yok      → NaN
"""
import pandas as pd
from pathlib import Path

VERI_PATH = Path('VERİ_FİNAL.xlsx')
IDX_PATH  = Path('preprocessed_devam/preprocessed_devam_index.csv')

veri = pd.read_excel(VERI_PATH)
orig_cols = veri.columns.tolist()           # orijinal (bozuk encode) sutun adlarini koru
veri.columns = ['sira_id', 'hasta_id', 'vur', 'grade']
last_sira = int(veri['sira_id'].max())
print(f"Mevcut son sira_id: {last_sira}  |  mevcut satir: {len(veri)}")

idx = pd.read_csv(IDX_PATH)
idx['patient_id'] = idx['patient_id'].astype(str)

g = idx.groupby('patient_id', sort=True).agg(
    inst_count=('instance_num', 'size'),
    vur=('vur_durum', 'first'),
    taraf=('taraf', 'first'),
    sag=('sag_grade', 'first'),
    sol=('sol_grade', 'first'),
)

new_rows = []
sira = last_sira
for pid, row in g.iterrows():
    if row['taraf'] in ('BİLATERAL', 'SAĞ'):
        grade = row['sag']
    elif row['taraf'] == 'SOL':
        grade = row['sol']
    else:
        grade = float('nan')

    for _ in range(int(row['inst_count'])):
        sira += 1
        new_rows.append({'sira_id': sira, 'hasta_id': int(pid), 'vur': row['vur'], 'grade': grade})

new_df = pd.DataFrame(new_rows)
print(f"Eklenecek satir: {len(new_df)}  |  hasta: {g.shape[0]}")
print(f"  VAR: {(new_df['vur']=='VAR').sum()}   YOK: {(new_df['vur']=='YOK').sum()}")
print(f"Yeni sira_id araligi: {last_sira+1} - {sira}")

combined = pd.concat([veri, new_df], ignore_index=True)
combined.columns = orig_cols                # orijinal sutun basliklarini geri yaz
combined.to_excel(VERI_PATH, index=False)
print(f"\nKaydedildi: {VERI_PATH}  |  toplam satir: {len(combined)}")
