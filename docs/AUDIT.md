# Audit (Discovery) — 29 November 2026

Audit ini didasarkan pada source lokal yang tersedia di workspace Muse dan
catatan deployment sebelumnya. Pemeriksaan langsung di STB belum dilakukan
pada build staging ini; item yang membutuhkan STB ditandai sebagai belum
terkonfirmasi dan tidak diasumsikan.

## Temuan dari source lokal

- Website v1 (statis HTML/CSS/JS) ada di `ers-corp-website/` dan live di
  https://ers-corp.my.id. Data model/harga di `script.js` dicatat sebagai
  bersumber dari subaruindonesia.com dan dicek 28 November 2026.
- Website v2 (Next.js 15 + React 19) ada di `ers-corp-website-2/` dan live di
  https://ers-corp.my.id/subaru, berjalan sebagai service Node di STB
  (systemd `subaru-v2`, port 3200) di belakang nginx dan Cloudflare Tunnel.
- Data harga/spesifikasi v1 dan v2 konsisten untuk 6 model: Crosstrek,
  Forester, Outback, BRZ, WRX Sedan, WRX Wagon.
- Foto profil asli Mas Erik tersedia di v2 (`public/images/erik.jpg`).
- Gambar model saat ini memakai URL S3 gambar resmi Subaru Indonesia
  (hotlink), sama seperti v1/v2.

## Lingkungan build staging (Muse VM, bukan STB)

- Python 3.12 tersedia; PHP tidak tersedia di VM ini.
- SQLite CLI tersedia di VM ini.
- Node v24 tersedia, tetapi build staging sengaja tidak membutuhkannya.

## Belum terkonfirmasi di STB (perlu dicek sebelum CMS produksi)

- Ketersediaan dan versi PHP serta ekstensi PDO SQLite.
- Ketersediaan Python 3 di STB.
- Ruang disk dan RAM bebas saat ini.
- Konfigurasi cache Cloudflare untuk path `/subaru/`.

Perintah cek yang disarankan di STB (read-only):

```bash
php -v; php -m | grep -i sqlite; python3 --version
free -h; df -h /var/www; nginx -v
```

## Kesimpulan

Arsitektur static-first kompatibel dengan lingkungan yang diketahui
(nginx + Cloudflare Tunnel sudah berjalan). Public site hasil build tidak
membutuhkan PHP, Node, atau database saat diakses pengunjung. CMS produksi
dengan login dan database baru diputuskan setelah hasil cek STB di atas.
Tidak ada layanan produksi yang diubah pada build staging ini.
