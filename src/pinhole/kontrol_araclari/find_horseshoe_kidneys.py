"""
find_horseshoe_kidneys.py
--------------------------
kidney_bilateral_dataset/*.npy icinde, sol ve sag bobreklerin ortada
birlesik (at nali / horseshoe) oldugu goruntuleri tespit eder.

Yontem:
  - bilateral.npy (224x448) binarize edilir
  - connected components bulunur
  - midline (x=224) sutununu KESEN ve her iki tarafta da yeterli
    genislige sahip bir komponent varsa -> aday "fused" goruntu

Cikti:
  - kidney_bilateral_dataset icindeki tum adaylarin sira_id'si
  - VERI_FINAL.xlsx'den hasta_id (patient_id)
  - o hastada kacinci inst oldugu (instance_num)
"""
import numpy as np
import pandas as pd
import cv2
import re
from pathlib import Path

ROOT     = Path(r"D:\Masaüstü\Reflü\03_Calisma")
DATASET  = ROOT / "kidney_bilateral_dataset"
EMPTY_THR = 0.03
BIN_THR   = 8        # 0-255 uint8 esik
MIN_AREA  = 150       # gurultu filtresi
MIN_SPAN  = 8         # midline'in her iki yaninda en az bu kadar piksel

# ── 1) sira_id -> hasta_id (VERI_FINAL.xlsx) ─────────────────────────────────
veri = pd.read_excel(ROOT / "VERİ_FİNAL.xlsx")
veri.columns = ["sira_id", "hasta_id", "vur", "grade"]
veri["hasta_id"] = veri["hasta_id"].astype(str)

# ── 2) sira_id -> instance_num ───────────────────────────────────────────────
# 1551-1989: preprocessed_devam_index.csv (append_bilateral_npy_devam.py ile ayni siralama)
idx_devam = pd.read_csv(ROOT / "preprocessed_devam" / "preprocessed_devam_index.csv")
idx_devam["patient_id"] = idx_devam["patient_id"].astype(str)

ordered_devam = []
for pid, group in idx_devam.groupby("patient_id", sort=True):
    group = group.sort_values("instance_num")
    for _, row in group.iterrows():
        ordered_devam.append((pid, int(row["instance_num"])))

sira_to_inst = {}
new_sira_ids = veri.loc[veri["sira_id"] > 1550, "sira_id"].tolist()
assert len(new_sira_ids) == len(ordered_devam), \
    f"{len(new_sira_ids)} vs {len(ordered_devam)}"
for sira_id, (pid, inst_num) in zip(new_sira_ids, ordered_devam):
    sira_to_inst[sira_id] = inst_num

# 1-1550: preprocessed/<hasta_id>/ klasorlerinden *_instN klasorlerini bul,
# instance_num'a gore sirala, hasta_id grubu icindeki sira ile eslestir.
INST_RE = re.compile(r"inst(\d+)$")

for hasta_id, grp in veri[veri["sira_id"] <= 1550].groupby("hasta_id", sort=False):
    pdir = ROOT / "preprocessed" / hasta_id
    inst_nums = []
    if pdir.exists():
        for sub in pdir.iterdir():
            if sub.is_dir() and (sub / "bilateral.npy").exists():
                m = INST_RE.search(sub.name)
                if m:
                    inst_nums.append(int(m.group(1)))
    inst_nums = sorted(inst_nums)
    sira_ids = grp["sira_id"].tolist()
    if len(inst_nums) != len(sira_ids):
        print(f"UYARI hasta {hasta_id}: {len(sira_ids)} satir vs {len(inst_nums)} inst klasoru")
        # eslesmiyorsa, olabildigince esle (min uzunluk)
    for sid, inum in zip(sira_ids, inst_nums):
        sira_to_inst[sid] = inum

print(f"Toplam sira_id -> inst_num eslesmesi: {len(sira_to_inst)} / {len(veri)}")

# ── 3) Fused / horseshoe tespiti ─────────────────────────────────────────────
results = []
for sira_id in range(1, 1990):
    p = DATASET / f"{sira_id}.npy"
    if not p.exists():
        continue
    arr = np.load(p).astype(np.float32)
    h, w = arr.shape
    mid = w // 2

    l_mean = float(arr[:, :mid].mean())
    r_mean = float(arr[:, mid:].mean())
    if l_mean < EMPTY_THR or r_mean < EMPTY_THR:
        continue  # tek bobrek -> fused olamaz

    img_u8 = cv2.normalize(arr, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    _, mask = cv2.threshold(img_u8, BIN_THR, 255, cv2.THRESH_BINARY)
    k3 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, k3, iterations=1)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k3, iterations=2)

    n_labels, labels = cv2.connectedComponents(mask)
    fused = False
    cross_width = 0
    for lbl in range(1, n_labels):
        comp = (labels == lbl)
        area = int(comp.sum())
        if area < MIN_AREA:
            continue
        left_px  = int(comp[:, :mid].sum())
        right_px = int(comp[:, mid:].sum())
        if left_px >= MIN_SPAN and right_px >= MIN_SPAN:
            fused = True
            cross_width = max(cross_width, area)

    if fused:
        hasta_id = veri.loc[veri["sira_id"] == sira_id, "hasta_id"].iloc[0]
        inst_num = sira_to_inst.get(sira_id, "?")
        results.append({
            "sira_id": sira_id,
            "hasta_id": hasta_id,
            "inst_num": inst_num,
            "comp_area": cross_width,
        })

print(f"\nFused/horseshoe adayi: {len(results)} goruntu")
for r in results:
    print(f"  sira_id={r['sira_id']:4d}  hasta_id={r['hasta_id']:>9}  inst={r['inst_num']}  alan={r['comp_area']}")

out_df = pd.DataFrame(results)
out_df.to_csv(ROOT / "horseshoe_candidates.csv", index=False)
print(f"\nKaydedildi: {ROOT / 'horseshoe_candidates.csv'}")
