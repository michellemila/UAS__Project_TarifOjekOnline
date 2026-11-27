"""Asisten AI TarifOjol.

Cara kerja (berlapis, semuanya jalan tanpa internet):
1. Kalau pesan memuat jarak (mis. "8 km", "rating 4,5") -> pakai model Decision Tree
   untuk memprediksi, lalu simpan ke tabel Prediksi (terlihat di Django admin).
2. Kalau menanyakan statistik riwayat -> dihitung dari database.
3. Selain itu -> dicocokkan dengan tabel "Pengetahuan asisten" (isi/ubah lewat admin).
4. OPSIONAL: bila variabel lingkungan ANTHROPIC_API_KEY diisi, jawaban dirangkai ulang
   oleh Claude (bahasa lebih luwes). Angka tetap berasal dari model & database sendiri.
   Jika API gagal, otomatis kembali ke jawaban lokal.
"""
import json
import re
import urllib.request

from django.conf import settings
from django.db.models import Avg, Count

from .ml import URUTAN, ModelBelumSiap, muat_metrics, prediksi
from .models import PengetahuanAsisten, PercakapanAsisten, Prediksi

SARAN = [
    "Tarif 8 km rating 4,5 itu murah?",
    "Bandingkan 3 km dan 15 km",
    "Apa arti Murah, Sedang, Mahal?",
    "Seberapa akurat modelnya?",
    "Kenapa rating tidak berpengaruh?",
]

# Dipakai bila tabel Pengetahuan asisten masih kosong. `python manage.py isi_pengetahuan`
# menyalin daftar ini ke database supaya bisa diedit di admin.
DEFAULT_PENGETAHUAN = [
    ("Sapaan", "halo, hai, selamat pagi, selamat siang, selamat malam, assalamualaikum",
     "Halo! Aku asisten TarifOjol. Tulis jarak perjalananmu, misalnya **\"tarif 8 km rating 4,5\"**, "
     "dan aku cek kategorinya. Aku juga bisa menjelaskan akurasi, kategori, data, dan cara kerja model."),
    ("Cara pakai", "cara pakai, cara menggunakan, bagaimana, gimana, mulai, fitur",
     "Ada dua cara: isi jarak dan rating di halaman **Cek tarif**, atau cukup ketik di chat ini, "
     "contoh **\"cek 12 km rating 4,2\"**. Setiap hasil tersimpan di database dan bisa dilihat di Riwayat atau Django admin."),
    ("Arti kategori", "arti kategori, arti, murah, sedang, mahal, ambang, batas, kategori, kelompok",
     "Kategori dibuat dari tarif yang dibagi tiga kelompok sama besar. **Murah**: sampai {batas1}. "
     "**Sedang**: {batas1} sampai {batas2}. **Mahal**: di atas {batas2} (satuan mengikuti dataset)."),
    ("Akurasi model", "akurasi, akurat, seberapa benar, f1, performa, evaluasi",
     "Akurasi pada data uji sekitar **{akurasi}%**, jauh di atas tebakan acak (33%). "
     "Kategori Sedang paling sulit ditebak karena berada di tengah. Rinciannya ada di halaman Evaluasi."),
    ("Pengaruh rating", "rating, bintang, driver, berpengaruh, pengaruh",
     "Di dataset ini rating driver nyaris tidak memengaruhi tarif (korelasi 0,00), sedangkan jarak sangat kuat "
     "(korelasi {korelasi_jarak}). Karena itu mengubah rating hampir tidak mengubah hasil."),
    ("Dataset", "dataset, data, sumber, kaggle, csv, baris",
     "Model dilatih dari **{n_data}** perjalanan selesai pada berkas cab_trips_train.csv. "
     "Perjalanan batal dibuang karena tidak punya tarif. Kota di dataset adalah kota-kota India."),
    ("Metode", "metode, algoritma, decision tree, pohon, machine learning, model",
     "Memakai **Decision Tree** (scikit-learn) dengan 2 masukan: jarak dan rating. Kedalaman 4 dipilih lewat "
     "cross-validation. Pohon dipilih karena mudah dijelaskan dan sama baiknya dengan Random Forest di data ini."),
    ("Database dan admin", "database, admin, django admin, sqlite, simpan, tersimpan",
     "Semua data (riwayat prediksi, pengetahuan asisten, log percakapan) ada di SQLite dan dikelola lewat "
     "**Django admin** di /admin/. Kamu bisa menambah prediksi, mengedit jawaban asisten, dan mengekspor CSV di sana."),
    ("Keterbatasan", "keterbatasan, kelemahan, kekurangan, batasan, kurang",
     "Jenis kendaraan, waktu, lalu lintas, dan surge belum dipakai, padahal sangat memengaruhi tarif. "
     "Label kategori juga hanya pembagian tiga kelompok, bukan standar tarif resmi."),
    ("Terima kasih", "terima kasih, makasih, thanks, thank you",
     "Sama-sama! Kalau mau coba lagi, sebutkan jarak dan rating perjalanannya."),
]

_ANGKA = r"(\d+(?:[.,]\d+)?)"


def _num(teks):
    return float(teks.replace(",", "."))


def _koma(x, desimal=1):
    return f"{x:.{desimal}f}".replace(".", ",")


# ---------- ekstraksi masukan dari kalimat ----------
def ekstrak(teks):
    """Kembalikan (daftar_jarak, rating atau None) dari kalimat bebas."""
    t = teks.lower()
    jarak = [_num(m) for m in re.findall(_ANGKA + r"\s*(?:km|kilometer|kilo)\b", t)]
    if not jarak:
        m = re.search(r"jarak(?:nya)?\s*(?:=|:|sekitar|kira-kira)?\s*" + _ANGKA, t)
        if m:
            jarak = [_num(m.group(1))]
    m = (re.search(r"rating(?:nya)?\s*(?:driver)?\s*(?:=|:|nya|sekitar)?\s*" + _ANGKA, t)
         or re.search(_ANGKA + r"\s*(?:bintang|star)", t))
    rating = _num(m.group(1)) if m else None
    return jarak[:4], rating


# ---------- konteks angka untuk jawaban ----------
def _konteks():
    m = muat_metrics()
    try:
        total = Prediksi.objects.count()
    except Exception:
        total = 0
    if not m:
        return {"batas1": "-", "batas2": "-", "akurasi": "-", "n_data": "-", "korelasi_jarak": "-", "total_cek": total}
    return {
        "batas1": _koma(m["ambang"]["batas_murah_sedang"], 2),
        "batas2": _koma(m["ambang"]["batas_sedang_mahal"], 2),
        "akurasi": _koma(m["hasil"]["akurasi_uji"] * 100),
        "n_data": f'{m["data"]["baris_selesai"]:,}'.replace(",", "."),
        "korelasi_jarak": _koma(m["data"]["korelasi_jarak_tarif"], 2),
        "total_cek": total,
    }


def _isi(teks, ctx):
    return re.sub(r"\{(\w+)\}", lambda mm: str(ctx.get(mm.group(1), mm.group(0))), teks)


def _kartu(obj):
    p = {"Murah": obj.prob_murah, "Sedang": obj.prob_sedang, "Mahal": obj.prob_mahal}
    return {
        "kategori": obj.kategori, "css": obj.kategori.lower(),
        "jarak": _koma(obj.jarak_km), "rating": _koma(obj.rating_driver),
        "keyakinan": round(max(p.values())),
        "peluang": [{"nama": k, "css": k.lower(), "nilai": round(p[k])} for k in URUTAN],
    }


# ---------- jalur prediksi ----------
def _jawab_prediksi(jarak_list, rating, ctx):
    pakai_default = rating is None
    r = 4.5 if pakai_default else rating
    if not 1 <= r <= 5:
        return {"jawaban": "Rating driver harus di antara 1 dan 5. Coba tulis ulang ya.", "kartu": None, "prediksi": None}
    for j in jarak_list:
        if not 0.5 <= j <= 600:
            return {"jawaban": "Jarak harus di antara 0,5 dan 600 km. Coba tulis ulang ya.", "kartu": None, "prediksi": None}

    if len(jarak_list) > 1:  # perbandingan, tidak disimpan
        baris = []
        for j in jarak_list:
            h = prediksi(j, r)
            baris.append(f"- {_koma(j)} km: **{h['kategori']}** (yakin {round(h['peluang'][h['kategori']])}%)")
        return {"jawaban": f"Perbandingan untuk driver berating {_koma(r)}:\n" + "\n".join(baris)
                + "\nSemakin jauh jarak, semakin mahal kategorinya.", "kartu": None, "prediksi": None}

    j = jarak_list[0]
    h = prediksi(j, r)
    p = h["peluang"]
    obj = Prediksi.objects.create(
        jarak_km=j, rating_driver=r, kategori=h["kategori"], sumber="asisten",
        prob_murah=p["Murah"], prob_sedang=p["Sedang"], prob_mahal=p["Mahal"],
    )
    yakin = round(max(p.values()))
    teks = (f"Untuk jarak **{_koma(j)} km** dengan rating driver **{_koma(r)}**, tarifnya diperkirakan "
            f"**{h['kategori']}** (keyakinan {yakin}%).")
    if yakin < 55:
        teks += " Model kurang yakin karena jarak ini ada di perbatasan dua kategori."
    if pakai_default:
        teks += " Kamu tidak menyebut rating, jadi aku pakai 4,5."
    teks += " Hasilnya sudah tersimpan di riwayat."
    return {"jawaban": teks, "kartu": _kartu(obj), "prediksi": obj}


def _jawab_statistik(ctx):
    n = ctx["total_cek"]
    if not n:
        return "Riwayat masih kosong. Coba cek satu perjalanan dulu, misalnya **\"tarif 10 km\"**."
    jumlah = {r["kategori"]: r["n"] for r in Prediksi.objects.values("kategori").annotate(n=Count("id"))}
    rata = Prediksi.objects.aggregate(a=Avg("jarak_km"))["a"] or 0
    rincian = ", ".join(f"{k} {jumlah.get(k, 0)}" for k in URUTAN)
    return f"Sudah ada **{n}** pengecekan tersimpan ({rincian}). Rata-rata jaraknya {_koma(rata)} km."


def _cocokkan(pesan, ctx):
    t = pesan.lower()
    entri = list(PengetahuanAsisten.objects.filter(aktif=True))
    kandidat = [(e.kata_kunci, e.jawaban, e.urutan) for e in entri]
    if not kandidat:
        kandidat = [(k, j, 100 + i) for i, (_, k, j) in enumerate(DEFAULT_PENGETAHUAN)]
    terbaik, skor_terbaik = None, 0
    for kunci, jawaban, _urut in kandidat:
        skor = sum(len(k.strip()) for k in kunci.split(",") if k.strip() and k.strip().lower() in t)
        if skor > skor_terbaik:
            terbaik, skor_terbaik = jawaban, skor
    return _isi(terbaik, ctx) if terbaik else None


# ---------- jalur opsional: Claude API ----------
def _tanya_claude(pesan, sesi, fakta):
    kunci = getattr(settings, "ANTHROPIC_API_KEY", "")
    if not kunci:
        return None
    riwayat = list(PercakapanAsisten.objects.filter(sesi=sesi).order_by("-dibuat")[:4])[::-1]
    pesan_api = []
    for c in riwayat:
        pesan_api += [{"role": "user", "content": c.pesan}, {"role": "assistant", "content": c.jawaban}]
    pesan_api.append({"role": "user", "content": pesan})
    sistem = (
        "Kamu asisten aplikasi TarifOjol, yang mengklasifikasikan tarif ojek online menjadi Murah/Sedang/Mahal "
        "dari jarak dan rating driver memakai Decision Tree. Jawab dalam bahasa Indonesia santai, singkat (maks 4 kalimat), "
        "boleh pakai **tebal**. Pakai HANYA fakta berikut, jangan mengarang angka lain:\n" + fakta
    )
    body = json.dumps({
        "model": getattr(settings, "ANTHROPIC_MODEL", "claude-sonnet-5-5"),
        "max_tokens": 500, "system": sistem, "messages": pesan_api,
    }).encode()
    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages", data=body, method="POST",
        headers={"content-type": "application/json", "x-api-key": kunci, "anthropic-version": "2023-06-01"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read())
        return "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text").strip() or None
    except Exception:
        return None  # apa pun masalahnya, kembali ke jawaban lokal


def _fakta(ctx, lokal):
    daftar = [
        f"Batas kategori: Murah sampai {ctx['batas1']}, Sedang {ctx['batas1']} sampai {ctx['batas2']}, Mahal di atas {ctx['batas2']}.",
        f"Akurasi data uji {ctx['akurasi']}%. Data latih {ctx['n_data']} perjalanan. Korelasi jarak-tarif {ctx['korelasi_jarak']}, rating-tarif 0,00.",
        f"Total pengecekan tersimpan: {ctx['total_cek']}.",
        f"Jawaban lokal yang sudah dihitung (jadikan acuan angka): {lokal}",
    ]
    for e in PengetahuanAsisten.objects.filter(aktif=True)[:15]:
        daftar.append(f"{e.judul}: {_isi(e.jawaban, ctx)}")
    return "\n".join(daftar)


# ---------- pintu masuk ----------
def jawab(pesan, sesi):
    """Proses satu pertanyaan. Kembalikan dict untuk JSON: jawaban, kartu, sumber, saran."""
    ctx = _konteks()
    jarak, rating = ekstrak(pesan)
    obj = None
    kartu = None
    try:
        if jarak:
            hasil = _jawab_prediksi(jarak, rating, ctx)
            teks, kartu, obj = hasil["jawaban"], hasil["kartu"], hasil["prediksi"]
        elif re.search(r"riwayat|statistik|berapa (?:kali|banyak)|total cek|sudah (?:cek|dicek)", pesan.lower()):
            teks = _jawab_statistik(ctx)
        else:
            teks = _cocokkan(pesan, ctx) or (
                "Aku belum menemukan jawaban pasti untuk itu. Coba tulis jarak perjalanan, misalnya "
                "**\"tarif 8 km rating 4,5\"**, atau tanya soal akurasi, kategori, rating, data, dan metode."
            )
    except ModelBelumSiap as galat:
        teks = f"Maaf, model belum siap. {galat}"

    sumber = "lokal"
    if getattr(settings, "ANTHROPIC_API_KEY", ""):
        dari_claude = _tanya_claude(pesan, sesi, _fakta(ctx, teks))
        if dari_claude:
            teks, sumber = dari_claude, "claude"

    PercakapanAsisten.objects.create(sesi=sesi, pesan=pesan, jawaban=teks, sumber=sumber, prediksi=obj)
    return {"jawaban": teks, "kartu": kartu, "sumber": sumber, "saran": SARAN[:3] if not jarak else []}
