# TarifOjol: Sistem Klasifikasi Kategori Tarif Ojek Online

## Masalah yang Diselesaikan

Penumpang sering kesulitan menilai apakah tarif ojek online tergolong murah, sedang, atau mahal. Aplikasi web ini menerima input berupa **jarak perjalanan** dan **rating driver**, kemudian memprediksi kategori tarif (Murah / Sedang / Mahal) beserta tingkat keyakinan model.

Setiap hasil pengecekan disimpan ke database SQLite dan dapat dilihat kembali melalui halaman Riwayat.

## Dataset

- **Nama Dataset:** Ride-Hailing Cab Trip Dataset
- **Sumber:** Kaggle
- **Pembuat Dataset:** tharishreddy22
- **Link Dataset:** https://www.kaggle.com/datasets/tharishreddy22/ride-hailing-cab-trip-dataset
- **Lisensi Dataset:** Belum diverifikasi (mengikuti lisensi asli yang tercantum pada halaman Kaggle).
- **Jumlah Data:** 500.000 baris (468.671 perjalanan selesai digunakan).

Berkas dataset yang digunakan: `cab_trips_train.csv`.

Fitur yang digunakan:
- `Distance_KM`: Jarak perjalanan.
- `Driver_Rating`: Rating pengemudi.

Label kategori dibuat berdasarkan nilai `Total_Fare`.

Kota dalam dataset merupakan kota-kota di India, sehingga satuan tarif mengikuti mata uang yang digunakan dalam dataset asli.

### Preprocessing Data

1. Menghapus perjalanan yang dibatalkan sebanyak 31.329 baris karena tidak memiliki nilai tarif.
2. Membagi nilai `Total_Fare` menjadi tiga kelompok berdasarkan pembagian tiga kuantil yang sama:
   - Murah: tarif ≤ 81,56.
   - Sedang: tarif > 81,56 hingga ≤ 156,59.
   - Mahal: tarif > 156,59.
3. Membagi dataset menjadi 80% data latih (374.936 data) dan 20% data uji (93.735 data) menggunakan stratified split dengan `random_state=42`.

## Metode

Aplikasi menggunakan metode klasifikasi **Decision Tree** dari library Scikit-learn.

Model menggunakan dua fitur, yaitu jarak perjalanan dan rating driver, dengan kedalaman maksimum 4. Pemilihan kedalaman dilakukan melalui cross-validation 5 lipatan pada data latih untuk mendapatkan model sederhana dengan performa yang baik.

Teknologi yang digunakan:
- Python sebagai bahasa pemrograman.
- Django sebagai framework pengembangan aplikasi web.
- Scikit-learn untuk proses Machine Learning.
- SQLite sebagai database.
- HTML, CSS, dan sedikit JavaScript untuk tampilan aplikasi.

## Hasil dan Evaluasi

Hasil pengujian model pada data uji:

| Ukuran Evaluasi | Nilai |
|---|---:|
| Akurasi data uji | 65,3% |
| Akurasi data latih | 65,1% |
| F1-score rata-rata (macro) | 65,3% |
| Murah: Precision / Recall | 71,1% / 71,8% |
| Sedang: Precision / Recall | 50,5% / 49,5% |
| Mahal: Precision / Recall | 73,9% / 74,7% |

Hasil pembanding pada data uji:
- Model dengan fitur jarak saja: 65,3%.
- Random Forest: 64,3%.
- Prediksi menggunakan kelas terbanyak: 33,3%.

Matriks konfusi, tabel pengujian, dan grafik evaluasi dapat dilihat melalui halaman **Evaluasi Model** pada aplikasi.

## Cara Menjalankan Aplikasi

Pastikan Python sudah terpasang di komputer.

### 1. Membuat Virtual Environment

```bash
python -m venv venv
```

### 2. Mengaktifkan Virtual Environment

Windows:

```bash
venv\Scripts\activate
```

Linux/Mac:

```bash
source venv/bin/activate
```

### 3. Menginstal Library

```bash
pip install -r requirements.txt
```

### 4. Menyiapkan Dataset

Letakkan file `cab_trips_train.csv` di dalam folder `data/`.

### 5. Melatih Model

```bash
python ml/train_model.py
```

### 6. Menjalankan Migrasi Database

```bash
python manage.py makemigrations klasifikasi
python manage.py migrate
```

### 7. Mengisi Pengetahuan Asisten AI

```bash
python manage.py isi_pengetahuan
```

### 8. Membuat Akun Administrator

```bash
python manage.py createsuperuser
```

### 9. Menjalankan Aplikasi

```bash
python manage.py runserver
```

Buka aplikasi melalui browser:

- Halaman utama: http://127.0.0.1:8000/
- Django Admin: http://127.0.0.1:8000/admin/

**Catatan:** Jika menggunakan database `db.sqlite3` lama yang tidak sesuai dengan struktur terbaru, lakukan penyesuaian migrasi sebelum menjalankan aplikasi.

## Tampilan dan Font

Aplikasi menggunakan tema cerah dengan perpaduan warna hijau sage semu biru, gradasi hijau tua pada sidebar, serta aksen kuning helm, koral, dan biru langit.

Font menggunakan urutan Maison Neue, Google Sans, dan Outfit. Maison Neue merupakan font berlisensi berbayar dan Google Sans tidak selalu tersedia di Google Fonts. Font tersebut digunakan apabila sudah tersedia di perangkat.

Pengaturan font dapat diubah melalui variabel `--font` pada file:

`klasifikasi/static/klasifikasi/css/style.css`

## Asisten AI

Aplikasi menyediakan fitur **Tanya Asisten** pada bagian pojok kanan bawah dan halaman `/asisten/`.

Fitur Asisten AI meliputi:
- Membaca input seperti "tarif 8 km rating 4,5", kemudian memprosesnya menggunakan model Decision Tree dan menyimpan hasil prediksi.
- Membandingkan beberapa jarak perjalanan.
- Menjawab pertanyaan mengenai akurasi model, kategori tarif, dataset, metode, dan statistik riwayat.

Jawaban pertanyaan umum diambil dari tabel **Pengetahuan Asisten** yang dapat dikelola melalui Django Admin.

Seluruh percakapan disimpan pada tabel **Percakapan Asisten**.

Penggunaan API Claude bersifat opsional. Pengguna dapat mengatur `ANTHROPIC_API_KEY` dan `ANTHROPIC_MODEL` melalui variabel lingkungan agar jawaban dirangkai menggunakan Claude.

Angka hasil prediksi tetap berasal dari model dan database aplikasi. Jika API gagal digunakan, asisten akan kembali menggunakan jawaban lokal.

## Database di Django Admin

Aplikasi memiliki tiga tabel utama:

1. **Riwayat Prediksi:** Menyimpan hasil prediksi. Data dapat ditambahkan dengan mengisi jarak dan rating, sedangkan kategori dihitung secara otomatis. Tersedia juga fitur hitung ulang dan ekspor CSV.
2. **Pengetahuan Asisten:** Menyimpan kumpulan informasi yang digunakan untuk menjawab pertanyaan umum.
3. **Percakapan Asisten:** Menyimpan riwayat percakapan antara pengguna dan asisten AI.

**Catatan:** Model pada `ml/model.joblib` dilatih menggunakan Scikit-learn versi 1.9.1. Jika versi berbeda menyebabkan model gagal dibaca, jalankan kembali `python ml/train_model.py`.

## Lisensi

### 1. Lisensi Kode Sumber Aplikasi

Kode sumber aplikasi TarifOjol menggunakan **MIT License**.

Copyright (c) 2026 Michelle Milanello.

Dengan lisensi MIT, kode aplikasi dapat digunakan, disalin, dimodifikasi, dan didistribusikan sesuai dengan ketentuan lisensi MIT.

Informasi lengkap mengenai ketentuan penggunaan kode sumber dapat dilihat pada file `LICENSE` di folder utama proyek.

### 2. Lisensi Dataset

Dataset Ride-Hailing Cab Trip Dataset diperoleh dari Kaggle dengan pembuat dataset `tharishreddy22`.

Penggunaan dataset tetap mengikuti ketentuan lisensi yang ditetapkan oleh pemilik dataset pada halaman Kaggle.

Sumber dataset:
https://www.kaggle.com/datasets/tharishreddy22/ride-hailing-cab-trip-dataset

Lisensi dataset tidak termasuk dalam MIT License aplikasi ini.

## Refleksi Singkat

### Yang Berhasil

- Aplikasi berhasil menjalankan alur input, pemrosesan, dan output prediksi.
- Model memiliki akurasi sekitar 65%, lebih baik dibandingkan tebakan kelas terbanyak sebesar 33,3%.
- Hasil prediksi berhasil disimpan ke database SQLite.
- Aplikasi menyediakan halaman riwayat, evaluasi model, dan asisten AI.

### Keterbatasan

- Rating driver tidak memiliki korelasi yang berarti dengan tarif pada dataset ini (r = 0,00), sehingga model lebih banyak mengandalkan jarak perjalanan.
- Kategori Sedang menjadi kategori yang paling sulit diprediksi dengan F1-score sebesar 50%.
- Label kategori dibuat berdasarkan pembagian tiga kelompok data, bukan berdasarkan standar tarif resmi ojek online.
- Jenis kendaraan sangat memengaruhi tarif, tetapi belum digunakan sebagai fitur utama dalam model.

### Rencana Perbaikan

Pengembangan selanjutnya dapat dilakukan dengan menambahkan fitur jenis kendaraan, waktu perjalanan, kondisi lalu lintas, dan surge multiplier. Pada percobaan sebelumnya, penambahan fitur jenis kendaraan mampu meningkatkan akurasi hingga sekitar 89%.