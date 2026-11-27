# Panduan tanya jawab kode (10 poin pemahaman)

Baca kodenya sambil menjawab pertanyaan ini dengan kata-katamu sendiri.

**1. Dari mana label Murah/Sedang/Mahal berasal?**
Dari kolom `Total_Fare` yang dibagi tiga kelompok sama besar dengan `quantile(1/3)` dan `quantile(2/3)`
di `ml/train_model.py`. Ambangnya 81,56 dan 156,59.

**2. Kenapa perjalanan batal dibuang?**
Perjalanan batal tidak punya `Total_Fare`, jadi tidak bisa diberi label.

**3. Apa itu train/test split dan kenapa stratified?**
Data dipisah 80% untuk belajar dan 20% untuk menguji. `stratify=y` menjaga proporsi tiga kelas tetap sama di kedua bagian.

**4. Kenapa Decision Tree?**
Mudah dijelaskan (rangkaian aturan jika-maka), cepat, dan hasilnya sama baik dengan Random Forest pada data ini.

**5. Bagaimana kedalaman pohon dipilih?**
Cross-validation 5 lipatan hanya pada data latih, supaya data uji tidak bocor ke proses memilih.

**6. Kenapa akurasi hanya 65%?**
Tarif hampir sepenuhnya ditentukan jarak (korelasi 0,91), sedangkan rating tidak berpengaruh (0,00).
Jenis kendaraan juga menentukan tarif tetapi tidak dipakai. Kelas Sedang berada di tengah sehingga paling sering tertukar.

**7. Apakah model overfitting?**
Tidak. Akurasi latih 65,1% hampir sama dengan akurasi uji 65,3%.

**8. Apa arti precision dan recall?**
Precision: dari yang ditebak sebuah kelas, berapa yang benar. Recall: dari yang sebenarnya kelas itu, berapa yang tertangkap.

**9. Apa yang terjadi saat tombol "Cek kategori tarif" ditekan?**
`views.beranda` memvalidasi `PrediksiForm`, memanggil `ml.prediksi()` (memuat `model.joblib`, `predict_proba`),
menyimpan hasil ke model `Prediksi` (SQLite), lalu redirect ke `views.hasil`. Redirect (pola PRG) mencegah data tersimpan dua kali saat halaman di-refresh.

**10. Kenapa rating diubah tapi hasilnya sama?**
Pohon tidak pernah memakai `Driver_Rating` untuk membagi data (importance 0). Itu temuan data, bukan error.

**11. Di mana database dipakai?**
`klasifikasi/models.py` (kelas `Prediksi`), dikonfigurasi di `config/settings.py` (`DATABASES`, engine sqlite3), tabelnya dibuat oleh `makemigrations` dan `migrate`.

**12. Bagaimana asisten AI bekerja?**
`klasifikasi/assistant.py`: regex membaca jarak dan rating dari kalimat, lalu `ml.prediksi()` dipanggil dan hasilnya disimpan ke `Prediksi`. Pertanyaan umum dicocokkan dengan kata kunci di tabel `PengetahuanAsisten`. Chat dikirim lewat `fetch` ke `views.asisten_kirim` (JSON) dan dicatat di `PercakapanAsisten`.

**13. Kenapa database dikelola lewat admin?**
`klasifikasi/admin.py` mendaftarkan ketiga model dengan tampilan khusus (lencana warna, filter, ekspor CSV, hitung ulang), jadi data bisa diubah tanpa kode tambahan.
