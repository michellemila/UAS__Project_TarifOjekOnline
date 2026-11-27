"""
Melatih model klasifikasi kategori tarif ojek online (Murah / Sedang / Mahal).

Jalankan dari folder utama proyek:
    python ml/train_model.py                      # membaca data/cab_trips_train.csv
    python ml/train_model.py path/ke/dataset.csv  # atau lokasi lain

Keluaran:
    ml/model.joblib   -> model Decision Tree terlatih
    ml/metrics.json   -> metrik evaluasi yang ditampilkan di halaman "Evaluasi"
"""
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.tree import DecisionTreeClassifier

ROOT = Path(__file__).resolve().parents[1]
CSV = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "cab_trips_train.csv"
FITUR = ["Distance_KM", "Driver_Rating"]
KELAS = ["Murah", "Sedang", "Mahal"]
SEED = 42


def main():
    # 1. Muat data ---------------------------------------------------------
    df = pd.read_csv(CSV)
    n_mentah = len(df)
    n_id_ganda = int(df["Trip_ID"].duplicated().sum())

    # 2. Preprocessing -----------------------------------------------------
    # Perjalanan yang dibatalkan tidak punya tarif (Total_Fare kosong) -> dibuang.
    d = df[df["Trip_Status"] == "Completed"].dropna(subset=FITUR + ["Total_Fare"]).copy()
    n_selesai = len(d)

    # Label: bagi Total_Fare menjadi 3 kelas berukuran sama (tersil / tercile).
    q1, q2 = d["Total_Fare"].quantile([1 / 3, 2 / 3]).values
    d["Kategori"] = pd.cut(d["Total_Fare"], [-np.inf, q1, q2, np.inf], labels=KELAS)

    X, y = d[FITUR], d["Kategori"].astype(str)

    # 3. Train / test split (80 : 20, berimbang per kelas) ------------------
    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=SEED
    )

    # 4. Pilih kedalaman pohon dengan cross-validation pada DATA LATIH saja
    cv = {}
    for depth in range(2, 9):
        skor = cross_val_score(
            DecisionTreeClassifier(max_depth=depth, random_state=SEED),
            X_tr, y_tr, cv=5, n_jobs=-1,
        )
        cv[depth] = float(skor.mean())
    terbaik = max(cv.values())
    depth = min(k for k, v in cv.items() if v >= terbaik - 0.0005)  # pohon paling sederhana

    model = DecisionTreeClassifier(max_depth=depth, random_state=SEED).fit(X_tr, y_tr)

    # 5. Evaluasi pada data uji ---------------------------------------------
    pred = model.predict(X_te)
    acc_uji = accuracy_score(y_te, pred)
    acc_latih = accuracy_score(y_tr, model.predict(X_tr))
    matriks = confusion_matrix(y_te, pred, labels=KELAS).tolist()
    laporan = classification_report(y_te, pred, labels=KELAS, output_dict=True, zero_division=0)

    # Pembanding (baseline) agar hasil bisa dibaca dengan jujur
    rf = RandomForestClassifier(100, max_depth=depth, n_jobs=-1, random_state=SEED).fit(X_tr, y_tr)
    acc_rf = accuracy_score(y_te, rf.predict(X_te))
    dt_jarak = DecisionTreeClassifier(max_depth=depth, random_state=SEED).fit(X_tr[["Distance_KM"]], y_tr)
    acc_jarak_saja = accuracy_score(y_te, dt_jarak.predict(X_te[["Distance_KM"]]))
    mayoritas = float(y_te.value_counts(normalize=True).max())

    profil = {}
    for k in KELAS:
        s = d[d["Kategori"] == k]
        profil[k] = {
            "n": int(len(s)),
            "tarif_min": round(float(s["Total_Fare"].min()), 2),
            "tarif_maks": round(float(s["Total_Fare"].max()), 2),
            "jarak_median": round(float(s["Distance_KM"].median()), 2),
            "rating_median": round(float(s["Driver_Rating"].median()), 2),
        }

    # Tabel uji kasus (contoh masukan -> keluaran model)
    contoh = [(1.5, 4.8), (3, 3.2), (6, 4.5), (9, 4.0), (12, 4.7), (20, 4.4), (45, 3.9), (120, 4.6)]
    uji_kasus = []
    for jarak, rating in contoh:
        p = model.predict_proba(pd.DataFrame([[jarak, rating]], columns=FITUR))[0]
        uji_kasus.append({"jarak": jarak, "rating": rating,
                          "kategori": str(model.classes_[int(p.argmax())]),
                          "keyakinan": round(float(p.max()) * 100, 1)})

    metrics = {
        "data": {
            "baris_mentah": n_mentah, "trip_id_ganda": n_id_ganda,
            "baris_selesai": n_selesai, "baris_dibatalkan": n_mentah - n_selesai,
            "n_latih": int(len(X_tr)), "n_uji": int(len(X_te)),
            "jarak_min": round(float(d["Distance_KM"].min()), 2),
            "jarak_maks": round(float(d["Distance_KM"].max()), 2),
            "jarak_median": round(float(d["Distance_KM"].median()), 2),
            "rating_min": round(float(d["Driver_Rating"].min()), 2),
            "rating_maks": round(float(d["Driver_Rating"].max()), 2),
            "korelasi_jarak_tarif": round(float(d["Distance_KM"].corr(d["Total_Fare"])), 3),
            "korelasi_rating_tarif": round(float(d["Driver_Rating"].corr(d["Total_Fare"])), 3),
        },
        "ambang": {"batas_murah_sedang": round(float(q1), 2), "batas_sedang_mahal": round(float(q2), 2)},
        "model": {"nama": "Decision Tree", "max_depth": int(depth), "seed": SEED,
                  "fitur": FITUR, "split": "80% latih : 20% uji (stratified)"},
        "cv_kedalaman": {str(k): round(v, 4) for k, v in cv.items()},
        "hasil": {
            "akurasi_uji": round(float(acc_uji), 4), "akurasi_latih": round(float(acc_latih), 4),
            "f1_macro": round(float(f1_score(y_te, pred, average="macro")), 4),
            "matriks": matriks, "kelas": KELAS,
            "laporan": {k: {m: round(float(laporan[k][m]), 4) for m in ("precision", "recall", "f1-score")}
                        | {"support": int(laporan[k]["support"])} for k in KELAS},
        },
        "pembanding": {"random_forest": round(float(acc_rf), 4),
                       "jarak_saja": round(float(acc_jarak_saja), 4),
                       "tebakan_mayoritas": round(mayoritas, 4)},
        "kepentingan_fitur": {f: round(float(v), 4) for f, v in zip(FITUR, model.feature_importances_)},
        "profil_kelas": profil,
        "uji_kasus": uji_kasus,
    }

    joblib.dump(model, ROOT / "ml" / "model.joblib")
    (ROOT / "ml" / "metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Data selesai: {n_selesai:,} | latih {len(X_tr):,} | uji {len(X_te):,}")
    print(f"Ambang tarif: Murah <= {q1:.2f} < Sedang <= {q2:.2f} < Mahal")
    print(f"max_depth={depth} | akurasi uji={acc_uji:.4f} | akurasi latih={acc_latih:.4f}")
    print("Pembanding:", metrics["pembanding"])
    print("Kepentingan fitur:", metrics["kepentingan_fitur"])


if __name__ == "__main__":
    main()
