import json

from django.core.paginator import Paginator
from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .assistant import SARAN, jawab
from .forms import PrediksiForm
from .ml import URUTAN, ModelBelumSiap, muat_metrics, prediksi
from .models import PercakapanAsisten, Prediksi

POSISI_PENANDA = {"Murah": 16.7, "Sedang": 50.0, "Mahal": 83.3}

SARAN = {
    "Murah": "Tarif ini tergolong murah untuk jaraknya, jadi layak diterima. Tetap cek total biaya di aplikasi sebelum memesan.",
    "Sedang": "Tarif ada di kisaran menengah. Bandingkan dengan 1-2 aplikasi lain dan lihat apakah ada promo sebelum memesan.",
    "Mahal": "Tarif ini tergolong mahal. Coba bandingkan di aplikasi lain, geser titik jemput ke tempat yang lebih dekat, atau pesan di luar jam sibuk.",
}


def _siapkan_hasil(obj):
    """Ubah satu objek Prediksi menjadi data siap tampil (angka lebar sebagai teks
    agar tidak berubah jadi koma oleh pengaturan bahasa Indonesia saat dipakai di CSS)."""
    peluang = {"Murah": obj.prob_murah, "Sedang": obj.prob_sedang, "Mahal": obj.prob_mahal}
    keyakinan = max(peluang.values())
    return {
        "obj": obj,
        "keyakinan": keyakinan,
        "perbatasan": keyakinan < 55,
        "kelas_css": obj.kategori.lower(),
        "penanda": f"{POSISI_PENANDA[obj.kategori]:.1f}",
        "saran": SARAN[obj.kategori] + (" Model kurang yakin, jadi anggap ini perkiraan kasar." if keyakinan < 55 else ""),
        "peluang": [
            {"nama": k, "css": k.lower(), "nilai": peluang[k], "lebar": f"{peluang[k]:.1f}"}
            for k in URUTAN
        ],
    }


def _akurasi(metrics):
    return round(metrics["hasil"]["akurasi_uji"] * 100, 1) if metrics else None


def beranda(request):
    form = PrediksiForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            hasil_model = prediksi(form.cleaned_data["jarak_km"], form.cleaned_data["rating_driver"])
        except ModelBelumSiap as galat:
            form.add_error(None, str(galat))
        else:
            p = hasil_model["peluang"]
            obj = Prediksi.objects.create(
                jarak_km=form.cleaned_data["jarak_km"],
                rating_driver=form.cleaned_data["rating_driver"],
                kategori=hasil_model["kategori"], sumber="form",
                prob_murah=p["Murah"], prob_sedang=p["Sedang"], prob_mahal=p["Mahal"],
            )
            return redirect("hasil", pk=obj.pk)  # PRG: refresh tidak menyimpan dua kali
    metrics = muat_metrics()
    return render(request, "klasifikasi/beranda.html", {
        "halaman": "beranda", "form": form, "metrics": metrics, "hasil": None,
        "akurasi": _akurasi(metrics),
    })


def hasil(request, pk):
    obj = get_object_or_404(Prediksi, pk=pk)
    form = PrediksiForm(initial={"jarak_km": obj.jarak_km, "rating_driver": obj.rating_driver})
    metrics = muat_metrics()
    rating_tak_berpengaruh = bool(
        metrics and metrics["kepentingan_fitur"].get("Driver_Rating", 1) < 0.01
    )
    return render(request, "klasifikasi/beranda.html", {
        "halaman": "beranda", "form": form, "metrics": metrics,
        "hasil": _siapkan_hasil(obj), "rating_tak_berpengaruh": rating_tak_berpengaruh,
        "akurasi": _akurasi(metrics),
    })


def asisten(request):
    """Halaman asisten AI layar penuh, memuat percakapan sesi ini."""
    sesi = request.session.session_key
    percakapan = []
    if sesi:
        percakapan = list(PercakapanAsisten.objects.filter(sesi=sesi).order_by("-dibuat")[:15])[::-1]
    return render(request, "klasifikasi/asisten.html", {
        "halaman": "asisten", "percakapan": percakapan, "saran": SARAN, "mode_chat": "page",
    })


@require_POST
def asisten_kirim(request):
    """Endpoint JSON untuk widget chat dan halaman asisten."""
    try:
        data = json.loads(request.body or b"{}")
    except ValueError:
        data = {}
    pesan = str(data.get("pesan", "")).strip()[:500]
    if not pesan:
        return JsonResponse({"galat": "Pesan kosong."}, status=400)
    if not request.session.session_key:
        request.session.create()
    return JsonResponse(jawab(pesan, request.session.session_key))


def riwayat(request):
    pilihan = request.GET.get("kategori", "")
    qs = Prediksi.objects.all()
    if pilihan in URUTAN:
        qs = qs.filter(kategori=pilihan)
    jumlah = {r["kategori"]: r["n"] for r in Prediksi.objects.values("kategori").annotate(n=Count("id"))}
    halaman = Paginator(qs, 10).get_page(request.GET.get("page"))
    return render(request, "klasifikasi/riwayat.html", {
        "halaman": "riwayat", "page_obj": halaman, "pilihan": pilihan,
        "total": sum(jumlah.values()),
        "filter": [{"nama": k, "css": k.lower(), "n": jumlah.get(k, 0)} for k in URUTAN],
    })


def _persen(x):
    return round(x * 100, 1)


def evaluasi(request):
    metrics = muat_metrics()
    konteks = {"halaman": "evaluasi", "metrics": metrics}
    if metrics:
        hasil_m, kelas = metrics["hasil"], metrics["hasil"]["kelas"]
        matriks = []
        for i, baris in enumerate(hasil_m["matriks"]):
            total = sum(baris) or 1
            matriks.append({
                "nama": kelas[i],
                "sel": [{"n": n, "persen": n / total * 100, "alfa": f"{0.10 + 0.75 * n / total:.2f}",
                         "benar": i == j} for j, n in enumerate(baris)],
            })
        pb = metrics["pembanding"]
        pembanding = [
            ("Decision Tree: jarak + rating (dipakai di aplikasi)", hasil_m["akurasi_uji"], True),
            ("Decision Tree: jarak saja", pb["jarak_saja"], False),
            ("Random Forest: jarak + rating", pb["random_forest"], False),
            ("Menebak kelas terbanyak", pb["tebakan_mayoritas"], False),
        ]
        terpilih = str(metrics["model"]["max_depth"])
        konteks.update({
            "matriks": matriks,
            "ringkas": {
                "uji": _persen(hasil_m["akurasi_uji"]), "latih": _persen(hasil_m["akurasi_latih"]),
                "f1": _persen(hasil_m["f1_macro"]),
            },
            "laporan": [{"nama": k, "css": k.lower(), "precision": _persen(v["precision"]),
                         "recall": _persen(v["recall"]), "f1": _persen(v["f1-score"]),
                         "support": v["support"]} for k, v in hasil_m["laporan"].items()],
            "pembanding": [{"nama": n, "nilai": _persen(v), "lebar": f"{v * 100:.1f}", "utama": u}
                           for n, v, u in pembanding],
            "cv": [{"depth": d, "nilai": _persen(v), "lebar": f"{v * 100:.1f}", "dipilih": d == terpilih}
                   for d, v in metrics["cv_kedalaman"].items()],
            "fitur": [{"nama": {"Distance_KM": "Jarak (km)", "Driver_Rating": "Rating driver"}.get(k, k),
                       "persen": _persen(v), "lebar": f"{v * 100:.1f}"}
                      for k, v in metrics["kepentingan_fitur"].items()],
            "profil": [{"nama": k, "css": k.lower(), **v} for k, v in metrics["profil_kelas"].items()],
        })
    return render(request, "klasifikasi/evaluasi.html", konteks)


def tentang(request):
    return render(request, "klasifikasi/tentang.html", {
        "halaman": "tentang", "metrics": muat_metrics(),
    })
