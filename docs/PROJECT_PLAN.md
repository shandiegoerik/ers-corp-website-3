# Rencana Proyek

## Milestone 1 — Build staging publik (selesai 29 November 2026)

- Audit source v1/v2 lokal dan data harga/spesifikasi.
- Generator statis data-driven dan seluruh halaman publik P0/P1.
- Editor admin staging berbasis browser.
- Verifikasi lokal (link, harga, WhatsApp, SEO, logika promo, HTTP).

## Milestone 2 — Uji staging di STB (menunggu persetujuan pemilik)

- Deploy hasil build ke subfolder staging di STB.
- Periksa tampilan mobile/desktop dan performa pada hosting sebenarnya.
- Cek ketersediaan PHP/SQLite atau Python di STB untuk CMS produksi.

## Milestone 3 — CMS produksi (setelah discovery STB)

- Login admin aman, database SQLite (`schema.sql`), upload media aman.
- Publish atomik dengan rollback dan backup/restore teruji.
- Cutover `/subaru` dari Next.js ke statis hanya setelah persetujuan pemilik.

## Milestone 4 — Konten produksi

- Foto unit asli per model, warna terverifikasi, brosur resmi.
- Promo aktif dengan syarat & ketentuan terverifikasi.
- Konfirmasi ulang alamat showroom dan izin penggunaan gambar.
