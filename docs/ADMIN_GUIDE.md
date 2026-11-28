# Panduan Admin (Staging)

Editor staging ada di `admin/` pada hasil build. Editor ini berjalan di
browser dan tidak memiliki login, jadi gunakan hanya untuk uji coba lokal
atau staging terbatas, bukan sebagai admin produksi.

## Mengubah harga

1. Buka halaman admin staging.
2. Ubah harga pada tabel Editor Harga (angka Rupiah tanpa titik).
3. Perbarui tanggal verifikasi harga.
4. Klik "Unduh content.json", ganti `data/content.json`, lalu jalankan
   `python3 build.py` dan salin hasil `dist/` ke server.

## Menambah promo

1. Isi judul, deskripsi, tanggal mulai/selesai, dan syarat & ketentuan.
2. Klik "Tambah Promo". Promo yang tanggal selesainya sudah lewat otomatis
   tidak ditampilkan sebagai promo aktif saat build.

## Mengubah banner dan popup

- Banner beranda: ubah judul, deskripsi, dan URL gambar pada bagian Banner.
- Popup info terbaru: aktifkan centang dan isi URL gambar. Jika gambar
  terisi, popup tampil sebagai gambar penuh; klik gambar membuka WhatsApp.
  Judul dipakai sebagai teks alternatif gambar, sedangkan teks menjadi
  cadangan jika gambar kosong. Popup tampil sekali per sesi kunjungan dan
  dapat ditutup dengan tombol X, klik di luar, atau tombol Esc.

## CMS staging Python

CMS server staging tersedia di `/subaru-staging-admin/` pada STB setelah
deploy CMS. Admin pertama dibuat melalui halaman setup dengan kode setup
satu kali dari operator. Setelah login, admin dapat mengubah pengaturan,
harga, banner, popup, dan promo; mengupload media aman; lalu publish ke
staging. Publish membuat backup database dan rilis statis baru secara
atomik, dengan rollback ke rilis sebelumnya. CMS ini masih staging dan
belum menggantikan website produksi `/subaru`.
