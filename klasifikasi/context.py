"""Data yang dipakai di semua halaman (navbar, ringkasan riwayat)."""
from django.db import OperationalError, ProgrammingError
from django.db.models import Count

from .ml import muat_metrics
from .models import Prediksi


def sidebar(request):
    jumlah = {}
    try:
        jumlah = {r["kategori"]: r["n"] for r in Prediksi.objects.values("kategori").annotate(n=Count("id"))}
    except (OperationalError, ProgrammingError):
        pass  # tabel belum dibuat (migrate belum dijalankan)
    metrics = muat_metrics()
    kelas = [{"nama": k, "css": k.lower(), "n": v["n"]} for k, v in metrics["profil_kelas"].items()] if metrics else []
    return {"sb": {
        "total": sum(jumlah.values()), "murah": jumlah.get("Murah", 0),
        "sedang": jumlah.get("Sedang", 0), "mahal": jumlah.get("Mahal", 0),
        "metrics": metrics, "kelas": kelas,
    }}
