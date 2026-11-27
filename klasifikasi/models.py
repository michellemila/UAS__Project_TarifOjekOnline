from django.db import models


class Prediksi(models.Model):
    """Satu baris riwayat prediksi (SQLite). Bisa dikelola penuh lewat Django admin."""

    KATEGORI = [("Murah", "Murah"), ("Sedang", "Sedang"), ("Mahal", "Mahal")]
    SUMBER = [("form", "Formulir"), ("asisten", "Asisten AI"), ("admin", "Admin")]

    jarak_km = models.FloatField("Jarak (km)")
    rating_driver = models.FloatField("Rating driver")
    kategori = models.CharField("Kategori tarif", max_length=10, choices=KATEGORI)
    prob_murah = models.FloatField("Peluang Murah (%)")
    prob_sedang = models.FloatField("Peluang Sedang (%)")
    prob_mahal = models.FloatField("Peluang Mahal (%)")
    sumber = models.CharField("Asal data", max_length=10, choices=SUMBER, default="form")
    dibuat = models.DateTimeField("Waktu", auto_now_add=True)

    class Meta:
        ordering = ["-dibuat"]
        verbose_name = "Prediksi"
        verbose_name_plural = "Riwayat prediksi"

    def __str__(self):
        return f"{self.jarak_km} km, rating {self.rating_driver} -> {self.kategori}"

    @property
    def keyakinan(self):
        return max(self.prob_murah, self.prob_sedang, self.prob_mahal)


class PengetahuanAsisten(models.Model):
    """Bahan jawaban asisten AI. Tambah / ubah langsung di admin tanpa menyentuh kode."""

    judul = models.CharField("Topik", max_length=120, unique=True)
    kata_kunci = models.CharField(
        "Kata kunci", max_length=300,
        help_text="Pisahkan dengan koma. Contoh: akurasi, seberapa akurat, benar",
    )
    jawaban = models.TextField(
        "Jawaban",
        help_text="Boleh pakai **tebal**. Isian otomatis: {batas1} {batas2} {akurasi} {n_data} {korelasi_jarak} {total_cek}",
    )
    aktif = models.BooleanField("Aktif", default=True)
    urutan = models.PositiveSmallIntegerField("Urutan", default=100, help_text="Angka kecil dicek lebih dulu.")

    class Meta:
        ordering = ["urutan", "judul"]
        verbose_name = "Pengetahuan asisten"
        verbose_name_plural = "Pengetahuan asisten"

    def __str__(self):
        return self.judul


class PercakapanAsisten(models.Model):
    """Catatan tanya jawab dengan asisten AI (dipantau lewat admin)."""

    SUMBER = [("lokal", "Asisten lokal"), ("claude", "Claude API")]

    sesi = models.CharField("Sesi", max_length=40, db_index=True)
    pesan = models.TextField("Pertanyaan")
    jawaban = models.TextField("Jawaban")
    sumber = models.CharField("Mesin jawaban", max_length=10, choices=SUMBER, default="lokal")
    prediksi = models.ForeignKey(
        Prediksi, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="percakapan", verbose_name="Prediksi terkait",
    )
    dibuat = models.DateTimeField("Waktu", auto_now_add=True)

    class Meta:
        ordering = ["-dibuat"]
        verbose_name = "Percakapan asisten"
        verbose_name_plural = "Percakapan asisten"

    def __str__(self):
        return f"{self.dibuat:%d/%m %H:%M} - {self.pesan[:40]}"
