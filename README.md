# ERS Subaru Jakarta Website — Build Staging dari PRD

Build staging website personal sales consultant Mas Erik Subaru Jakarta
(Plaza Subaru Kebon Jeruk), dibuat 29 November 2026 mengikuti PRD
`plan.md` (ERS Subaru Jakarta Website V2).

Status: **staging lokal, belum menggantikan website produksi.**
Website produksi saat ini tetap v2 Next.js di https://ers-corp.my.id/subaru
dan v1 statis di https://ers-corp.my.id.

## Isi proyek

- `data/content.json` — satu-satunya sumber konten (situs, model, varian,
  harga, spesifikasi, teknologi, artikel, promo, banner, popup).
- `build.py` — generator halaman statis (Python 3 stdlib, tanpa Node.js,
  tanpa database). Menulis hasil ke `dist/`.
- `assets/style.css`, `assets/app.js` — CSS dan JavaScript publik yang ringan.
- `assets/erik.jpg` — foto asli Mas Erik dari website v2.
- `admin/` — editor staging berbasis browser (edit harga/promo/banner/popup,
  ekspor `content.json`). Belum memiliki login server.
- `schema.sql` — skema SQLite untuk CMS produksi (milestone berikutnya).
- `docs/` — audit, arsitektur, design system, sumber konten, deployment,
  panduan admin, laporan tes, dan changelog.

## Cara build

```bash
cd ers-subaru-plan-v2
python3 build.py            # base path /subaru, output dist/
python3 build.py --base ""  # untuk pratinjau lokal di root
```

Pratinjau lokal:

```bash
python3 build.py --base ""
python3 -m http.server 8000 --directory dist
# buka http://localhost:8000
```

## Cara update konten (staging)

1. Buka `admin/` dari hasil build, ubah harga/promo/banner/popup.
2. Unduh `content.json`, ganti `data/content.json`.
3. Jalankan `python3 build.py` lagi, lalu salin `dist/` ke server.

## Yang belum termasuk

- Login admin server, database SQLite aktif, upload media, dan publish
  otomatis di STB (membutuhkan discovery STB terlebih dahulu, lihat
  `docs/AUDIT.md` dan `docs/DEPLOYMENT.md`).
- Foto unit asli per model/warna dan brosur resmi (saat ini gambar memakai
  URL gambar resmi Subaru Indonesia yang sama dengan website v1/v2).
- Cutover produksi: hanya setelah persetujuan pemilik.
