"""
taraf_etiketle.py
-----------------
kidney_bilateral_dataset icindeki her goruntu icin bobregin tarafini (SAG/SOL)
etiketler. Klavye ile hizli calisir, her tusta kaydeder (kesintiye dayanikli).

Ekranda iki panel:
  SOL panel  -> KAYNAK bilateral goruntu (iki bobrek de gorunur), ortadan cizgi
  SAG panel  -> VERI SETINDEKI goruntu (modelin gordugu hali)

Kaynak ile dataset goruntusunu karsilastirinca, kirpmanin hangi bobrege
odaklandigi genelde kolayca gorulur.

Tuslar:
  Sol ok   -> SOL bobrek
  Sag ok   -> SAG bobrek
  b        -> BILATERAL (iki bobrek de esit derecede cerceve icinde)
  x        -> BELIRSIZ / atla
  Enter    -> onerilen degeri kabul et (oblik goruntulerde onceden doldurulmus)
  Backspace-> bir onceki goruntuye don
  q        -> kaydet ve cik

Cikti: taraf_etiket.csv  (sira_id, hasta_id, view, taraf, kaynak)
  kaynak = "manuel" | "oneri_kabul"
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
import matplotlib.pyplot as plt

BASE       = Path(r"d:\Masaüstü\Reflü\03_Calisma")
DATA_DIR   = BASE / "kidney_bilateral_dataset"
INDEX_CSV  = DATA_DIR / "kidney_bilateral_dataset_index.csv"
LABEL_FILE = BASE / "VERİ_FİNAL.xlsx"
OUT_CSV    = BASE / "taraf_etiket.csv"

# obl_large -> SOL, obl_small -> SAG  (%91.2 tutarlilikla dogrulandi)
VIEW_ONERI = {"obl_large": "SOL", "obl_small": "SAG"}

# Posterior goruntuler once gelsin (oneri yok, elle gerekiyor)
ONCELIK = {"post": 0, "obl_large": 1, "obl_small": 2}


def yukle():
    idx = pd.read_csv(INDEX_CSV)
    idx["view"] = idx["instance_folder"].str.replace(r"_inst\d+", "", regex=True)

    veri = pd.read_excel(LABEL_FILE)
    veri.columns = ["sira_id", "hasta_id", "vur", "grade"]
    veri = veri[veri["vur"].isin(["VAR", "YOK"])]

    df = veri.merge(idx[["sira_id", "view", "source_path"]], on="sira_id", how="inner")
    df["oneri"] = df["view"].map(VIEW_ONERI).fillna("")
    df["_sira"] = df["view"].map(ONCELIK).fillna(9)
    df = df.sort_values(["_sira", "hasta_id", "sira_id"]).reset_index(drop=True)
    return df


def kayit_yukle():
    if OUT_CSV.exists():
        d = pd.read_csv(OUT_CSV)
        return {int(r["sira_id"]): (r["taraf"], r["kaynak"]) for _, r in d.iterrows()}
    return {}


def kayit_yaz(df, sonuc):
    rows = []
    for _, r in df.iterrows():
        sid = int(r["sira_id"])
        if sid in sonuc:
            t, k = sonuc[sid]
            rows.append({"sira_id": sid, "hasta_id": int(r["hasta_id"]),
                         "view": r["view"], "vur": r["vur"], "taraf": t, "kaynak": k})
    pd.DataFrame(rows).to_csv(OUT_CSV, index=False)


def main():
    df = yukle()
    sonuc = kayit_yukle()

    kalan = [i for i in range(len(df)) if int(df.iloc[i]["sira_id"]) not in sonuc]
    if not kalan:
        print(f"Tum goruntuler etiketlenmis. ({len(sonuc)} kayit) -> {OUT_CSV}")
        return

    print(f"Toplam {len(df)} goruntu | etiketli {len(sonuc)} | kalan {len(kalan)}")
    print("Tuslar: <- SOL | -> SAG | b BILATERAL | x BELIRSIZ | Enter oneri | Backspace geri | q cik")
    print()

    state = {"pos": 0}

    fig, axes = plt.subplots(1, 2, figsize=(15, 5))
    fig.canvas.manager.set_window_title("Taraf etiketleme")

    def ciz():
        i = kalan[state["pos"]]
        r = df.iloc[i]
        sid = int(r["sira_id"])

        for a in axes:
            a.clear(); a.axis("off")

        # sol panel: kaynak (iki bobrek)
        sp = BASE / r["source_path"]
        if sp.exists():
            src = np.load(sp)
            axes[0].imshow(src, cmap="gray")
            axes[0].axvline(src.shape[1] / 2, color="yellow", lw=1.2, ls="--")
            axes[0].set_title("KAYNAK (iki bobrek)", fontsize=10)
        else:
            axes[0].set_title("kaynak bulunamadi", fontsize=10)

        # sag panel: dataset goruntusu
        dp = DATA_DIR / f"{sid}.npy"
        if dp.exists():
            axes[1].imshow(np.load(dp), cmap="gray")
        axes[1].set_title("VERI SETI (modelin gordugu)", fontsize=10)

        kalanN = len(kalan) - state["pos"]
        oneri = r["oneri"] if r["oneri"] else "-"
        fig.suptitle(
            f"[{state['pos']+1}/{len(kalan)}]  sira_id={sid}  hasta={int(r['hasta_id'])}  "
            f"view={r['view']}  VUR={r['vur']}   |   oneri: {oneri}   (kalan {kalanN})",
            fontsize=11)
        fig.canvas.draw_idle()

    def kaydet_ve_ilerle(taraf, kaynak):
        i = kalan[state["pos"]]
        sonuc[int(df.iloc[i]["sira_id"])] = (taraf, kaynak)
        kayit_yaz(df, sonuc)
        if state["pos"] + 1 >= len(kalan):
            print(f"\nBitti. {len(sonuc)} kayit -> {OUT_CSV}")
            plt.close(fig)
            return
        state["pos"] += 1
        ciz()

    def on_key(event):
        k = event.key
        if k == "left":
            kaydet_ve_ilerle("SOL", "manuel")
        elif k == "right":
            kaydet_ve_ilerle("SAG", "manuel")
        elif k == "b":
            kaydet_ve_ilerle("BILATERAL", "manuel")
        elif k == "x":
            kaydet_ve_ilerle("BELIRSIZ", "manuel")
        elif k == "enter":
            r = df.iloc[kalan[state["pos"]]]
            if r["oneri"]:
                kaydet_ve_ilerle(r["oneri"], "oneri_kabul")
            else:
                print("  bu goruntude oneri yok (posterior) - elle secin")
        elif k == "backspace":
            if state["pos"] > 0:
                state["pos"] -= 1
                sonuc.pop(int(df.iloc[kalan[state["pos"]]]["sira_id"]), None)
                kayit_yaz(df, sonuc)
                ciz()
        elif k == "q":
            kayit_yaz(df, sonuc)
            print(f"\nKaydedildi: {len(sonuc)} kayit -> {OUT_CSV}")
            plt.close(fig)

    fig.canvas.mpl_connect("key_press_event", on_key)
    ciz()
    plt.show()


if __name__ == "__main__":
    main()
