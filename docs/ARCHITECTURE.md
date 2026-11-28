# Arsitektur

## Prinsip

- Static-first: pengunjung menerima HTML statis dari nginx; tidak ada query
  database atau rendering server pada request publik normal.
- Konten terpisah dari presentasi: seluruh konten ada di `data/content.json`.
- Data-driven: halaman model, harga, teknologi, dan artikel dihasilkan dari
  data yang sama, sehingga harga konsisten di semua halaman.
- Ringan: generator hanya memakai Python 3 stdlib; CSS dan JS publik kecil.

## Alur publish (staging)

1. Konten diubah di `data/content.json` (langsung atau lewat editor staging).
2. `python3 build.py` menghasilkan `dist/` (halaman statis + sitemap + robots).
3. Isi `dist/` disalin ke direktori web STB; rilis sebelumnya tetap disimpan
   sebagai cadangan untuk rollback.

## Rute publik

- `/subaru/` beranda
- `/subaru/model/` katalog + `/subaru/model/{slug}/` detail
- `/subaru/harga/` daftar harga
- `/subaru/promo/` promo (promo kedaluwarsa otomatis tidak tampil)
- `/subaru/teknologi/` + detail per teknologi
- `/subaru/berita/` + detail artikel
- `/subaru/tentang/`, `/subaru/kontak/`, `/subaru/privasi/`
- `/subaru/admin/` editor staging (noindex; bukan admin produksi)

## CMS produksi (milestone berikutnya)

Skema SQLite tersedia di `schema.sql` (settings, vehicles, variants,
promotions, banners, articles, media, revisions). Discovery STB selesai
(lihat `STB_DISCOVERY.md`): Python 3.13 dengan modul `sqlite3` siap tanpa
instalasi tambahan. CMS staging Python di `cms/cms.py` memakai SQLite
untuk draft konten, user/session, media, revisi, dan log publish;
publish membangun HTML statis ke rilis baru lalu menukar symlink rilis
aktif secara atomik. Cutover produksi tetap menunggu persetujuan pemilik.
