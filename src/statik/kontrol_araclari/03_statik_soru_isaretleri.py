"""
03_statik_soru_isaretleri.py
----------------------------
STATIK_VERI.xlsx'te etiketi '?' çıkan böbrekleri, etiket dosyasındaki HAM değerleriyle
birlikte listeler — elle karar vermek için.

Girdi : 03_Calisma/STATIK_VERI.xlsx                       (02_statik_veri_seti.py)
        03_Calisma/statik_dataset/statik_dataset_index.csv
        03_Calisma/statik_preprocessed/statik_index.csv     (ham etiketler)
Çıktı : 03_Calisma/statik_soru_isaretli.xlsx   (YEREL — hasta kayıt id içerir, paylaşmayın)
          Her '?' böbrek bir satır; aynı böbreğin ANT ve POST satırları ayrı görünür.
          Sağdaki boş sütunlara karar yazılabilir:
            karar      : DISLA  ya da  DUZELT
            yeni vur   : VAR / YOK        (DUZELT ise)
            yeni grade : 1–5              (DUZELT ve VAR ise)

Hiçbir dosyayı DEĞİŞTİRMEZ; yalnızca listeyi yazar.
GİZLİLİK: Ekrana hasta kayıt id YAZDIRILMAZ (yalnızca sıra id ve etiket değerleri).
"""

from pathlib import Path

import pandas as pd

BASE      = Path(r'D:\Masaüstü\Reflü\03_Calisma')
VERI_XLSX = BASE / 'STATIK_VERI.xlsx'
DS_INDEX  = BASE / 'statik_dataset' / 'statik_dataset_index.csv'
PRE_INDEX = BASE / 'statik_preprocessed' / 'statik_index.csv'
OUT_XLSX  = BASE / 'statik_soru_isaretli.xlsx'

if OUT_XLSX.exists():
    raise SystemExit(f"DURDU: {OUT_XLSX.name} zaten var (uzerine yazilmaz). "
                     f"Yeniden uretmek icin once dosyayi tasiyin/silin.")

veri = pd.read_excel(VERI_XLSX)
ds   = pd.read_csv(DS_INDEX, dtype={'patient_id': str, 'study_date': str})
pre  = pd.read_csv(PRE_INDEX, dtype={'patient_id': str, 'study_date': str})

# sıra id -> kaynak bilateral yolu -> ham etiketler
ham = (ds[['sira_id', 'source_path']]
       .merge(pre[['bilateral_path', 'vur_durum', 'taraf', 'sag_grade', 'sol_grade']],
              left_on='source_path', right_on='bilateral_path', how='left'))
veri = veri.merge(ham[['sira_id', 'vur_durum', 'taraf', 'sag_grade', 'sol_grade']],
                  left_on='sıra id', right_on='sira_id', how='left').drop(columns='sira_id')

satirlar = []
for taraf_adi, kol in (('SAĞ', 'sağ vur'), ('SOL', 'sol vur')):
    sec = veri[veri[kol] == '?']
    for _, r in sec.iterrows():
        g_bu = r['sag_grade'] if taraf_adi == 'SAĞ' else r['sol_grade']
        satirlar.append({
            'sıra id'        : r['sıra id'],
            'hasta kayıt id' : r['hasta kayıt id'],
            'görüntü'        : r['görüntü'],
            'çekim no'       : r['çekim no'],
            '? olan böbrek'  : taraf_adi,
            'ham vur'        : r['vur_durum'],
            'ham taraf'      : r['taraf'],
            'ham sağ grade'  : r['sag_grade'],
            'ham sol grade'  : r['sol_grade'],
            'neden'          : ('taraf bu bobregi gosteriyor ama derecesi bos/0'
                                if pd.isna(g_bu) or float(g_bu) == 0 else
                                'derece var ama taraf diger bobregi gosteriyor'),
            'karar'          : '',
            'yeni vur'       : '',
            'yeni grade'     : '',
        })

out = pd.DataFrame(satirlar)
if out.empty:
    print("'?' etiketli bobrek yok.")
    raise SystemExit
out = out.sort_values(['hasta kayıt id', 'çekim no', '? olan böbrek', 'görüntü']).reset_index(drop=True)
out.to_excel(OUT_XLSX, index=False)

# ── Ekran: hasta kayıt id YOK ─────────────────────────────────────────────────
print(f"'?' bobrek satiri: {len(out)}  |  farkli bobrek (hasta x cekim x taraf): "
      f"{out.groupby(['hasta kayıt id', 'çekim no', '? olan böbrek']).ngroups}  |  "
      f"hasta: {out['hasta kayıt id'].nunique()}\n")
goster = out.drop(columns=['hasta kayıt id', 'karar', 'yeni vur', 'yeni grade'])
goster.insert(1, 'hasta', out['hasta kayıt id'].astype('category').cat.codes + 1)  # 1,2,3... takma no
print(goster.to_string(index=False))
print(f"\nYazildi: {OUT_XLSX}  (yerel, hasta kayit id icerir — paylasmayin)")
