"""Lapisan prediksi: memuat model hasil ml/train_model.py dan memakainya."""
import json
from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "ml" / "model.joblib"
METRICS_PATH = ROOT / "ml" / "metrics.json"
FITUR = ["Distance_KM", "Driver_Rating"]
URUTAN = ["Murah", "Sedang", "Mahal"]


class ModelBelumSiap(Exception):
    """Model belum ada atau tidak bisa dibaca di komputer ini."""


@lru_cache(maxsize=1)
def _muat_model():
    if not MODEL_PATH.exists():
        raise ModelBelumSiap("Model belum dilatih. Jalankan: python ml/train_model.py")
    try:
        return joblib.load(MODEL_PATH)
    except Exception as exc:  # versi scikit-learn berbeda, berkas rusak, dsb.
        raise ModelBelumSiap(
            "Model tidak bisa dibaca (kemungkinan beda versi scikit-learn). "
            "Latih ulang dengan: python ml/train_model.py"
        ) from exc


@lru_cache(maxsize=1)
def muat_metrics():
    if not METRICS_PATH.exists():
        return None
    return json.loads(METRICS_PATH.read_text(encoding="utf-8"))


def prediksi(jarak_km, rating_driver):
    """Kembalikan kategori + peluang (dalam persen) tiap kelas."""
    model = _muat_model()
    x = pd.DataFrame([[jarak_km, rating_driver]], columns=FITUR)
    peluang = model.predict_proba(x)[0]
    persen = {str(k): float(p) * 100 for k, p in zip(model.classes_, peluang)}
    kategori = max(persen, key=persen.get)
    return {"kategori": kategori, "peluang": {k: persen.get(k, 0.0) for k in URUTAN}}
