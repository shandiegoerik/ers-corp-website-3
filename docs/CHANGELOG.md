# Changelog

## 2026-11-29 — CMS staging Python

- CMS Python stdlib + SQLite di `cms/cms.py`: login single-owner, setup
  admin satu kali, editor draft, upload media aman, publish statis
  atomik, rollback, dan backup database.
- Build mendukung path media lokal `assets/uploads/...` untuk popup,
  banner, model, dan artikel.
- Unit systemd CMS staging dan backup harian ditambahkan di `deploy/`.

## 2026-11-29 — Build staging pertama dari PRD

- Generator statis `build.py` (Python stdlib) dari `data/content.json`.
- Halaman: beranda, katalog model + 6 halaman detail, daftar harga, promo,
  teknologi + 4 detail, berita + 3 artikel, tentang, kontak, privasi, 404.
- Filter kategori model, komposer test drive via WhatsApp, tombol WhatsApp
  melayang, popup info terbaru berupa gambar penuh yang dapat diklik ke
  WhatsApp (aktif dengan konten generik; gambar dapat diganti untuk
  event/promo terverifikasi).
- SEO: judul/meta unik, canonical, Open Graph, JSON-LD, sitemap, robots.
- Editor admin staging berbasis browser dengan ekspor/impor `content.json`.
- Dokumentasi audit, arsitektur, design system, sumber konten, deployment,
  dan panduan admin.
- Skema SQLite `schema.sql` untuk CMS produksi berikutnya.
