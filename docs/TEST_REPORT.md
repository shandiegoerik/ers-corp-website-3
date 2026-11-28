# Laporan Tes — 29 November 2026

Pengujian dilakukan lokal pada hasil build staging (`dist/`), bukan di STB
produksi.

## Hasil

- Build: `python3 build.py` berhasil menghasilkan 24 halaman HTML
  (termasuk admin staging dan 404) tanpa error.
- Link internal: seluruh link `/subaru/...` pada 24 halaman ter-resolve ke
  file yang ada; tidak ada link internal rusak.
- WhatsApp: satu-satunya nomor `wa.me` yang ditemukan di seluruh halaman
  adalah 62895420110010 (nomor terpusat dari data).
- Harga & spesifikasi: seluruh harga varian (9 varian dari 6 model) dan
  spesifikasi utama muncul konsisten di halaman Harga dan halaman detail
  model, sesuai `data/content.json`.
- Klaim promo: tidak ditemukan klaim promo tidak terverifikasi
  (bunga 0%, voucher, diskon khusus, DP ringan, free service) pada hasil build.
- SEO: setiap halaman publik memiliki title unik, meta description, dan
  canonical; sitemap berisi 22 URL publik; admin tidak masuk sitemap dan
  diblokir di robots.txt.
- Ukuran aset: CSS 9.655 byte (target PRD < 50 KB), JS 4.398 byte
  (target PRD < 80 KB).
- Popup info terbaru: aktif; jika gambar terisi tampil sebagai gambar penuh
  yang dapat diklik ke WhatsApp, sekali per sesi, dan dapat ditutup dengan
  tombol X, klik di luar, atau Esc.
- Logika promo: pengujian dengan data uji menunjukkan promo aktif tampil,
  sedangkan promo kedaluwarsa dan promo draft tidak ditampilkan.
- HTTP lokal: server statis lokal mengembalikan status 200 untuk beranda,
  model, detail BRZ/WRX, harga, promo, teknologi, berita, tentang, kontak,
  privasi, admin, dan sitemap.

## CMS staging Python

- Tes end-to-end lokal (`python3 -m unittest tests.test_cms`) lolos:
  setup admin, login, edit popup, publish atomik ke symlink staging,
  penolakan upload SVG, upload PNG valid, pemakaian media untuk popup,
  publish ulang, dan rollback.
- Hasil publish CMS tidak menyertakan folder admin browser lama.

## Belum diuji

- Lighthouse pada lingkungan hosting sebenarnya.
- Cutover produksi `/subaru` (menunggu persetujuan pemilik).
