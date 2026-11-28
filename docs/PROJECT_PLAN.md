# Rencana Proyek

## Milestone 1 — Build staging publik (selesai 29 November 2026)

- Audit source v1/v2 lokal dan data harga/spesifikasi.
- Generator statis data-driven dan seluruh halaman publik P0/P1.
- Editor admin staging berbasis browser.
- Verifikasi lokal (link, harga, WhatsApp, SEO, logika promo, HTTP).

## Milestone 2 — Uji staging di STB (selesai 29 November 2026)

- Deploy hasil build ke subfolder staging di STB dan verifikasi publik.
- Periksa tampilan desktop dan performa lokal STB; pemeriksaan visual
  mobile oleh pemilik tetap dianjurkan sebelum cutover.
- Discovery PHP/SQLite/Python selesai; hasil dan rekomendasi CMS ada di
  `STB_DISCOVERY.md`.

## Milestone 3 — CMS staging Python (dibangun 29 November 2026)

- Login admin aman, database SQLite (`schema.sql`), upload media aman.
- Publish atomik ke staging dengan rollback dan backup database.
- Cutover `/subaru` dari Next.js ke statis hanya setelah persetujuan pemilik.

## Milestone 4 — Konten produksi

- Foto unit asli per model, warna terverifikasi, brosur resmi.
- Promo aktif dengan syarat & ketentuan terverifikasi.
- Konfirmasi ulang alamat showroom dan izin penggunaan gambar.
