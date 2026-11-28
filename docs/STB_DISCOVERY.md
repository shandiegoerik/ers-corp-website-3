# Discovery STB — 29 November 2026

Discovery dilakukan read-only lewat SSH/Tailscale. Tidak ada perubahan
konfigurasi, instalasi paket, atau perubahan website produksi.

## Lingkungan

- Armbian 26.5.1 (Debian trixie), arsitektur aarch64.
- Disk `/`: 116 GB total, 101 GB tersedia.
- RAM: 1,7 GB total, sekitar 757 MB available saat pemeriksaan.
- nginx 1.26.3 aktif; `nginx -t` berhasil.
- Service `nginx`, `cloudflared`, dan `subaru-v2` aktif.

## Runtime untuk CMS

- PHP 8.4.21 CLI tersedia.
- PHP-FPM 8.4 aktif dan enabled; socket `/run/php/php8.4-fpm.sock`,
  pool `www-data`, `pm.max_children = 5`.
- Ekstensi PHP yang relevan dan sudah termuat: curl, fileinfo, json,
  mbstring, openssl, PDO, pdo_mysql, session.
- Ekstensi PHP `sqlite3`, `pdo_sqlite`, dan `gd` belum termuat.
  Paket `php8.4-sqlite3` dan `php8.4-gd` tersedia di apt
  (candidate 8.4.27-1~deb13u1), tetapi belum dipasang.
- Batas upload PHP saat ini: `upload_max_filesize = 2M`,
  `post_max_size = 8M`, `max_file_uploads = 20`.
- SQLite CLI 3.46.1 tersedia.
- Python 3.13.5 tersedia; modul `sqlite3` Python berfungsi
  (SQLite 3.46.1), sehingga generator dan CMS berbasis Python dapat
  memakai SQLite tanpa instalasi paket tambahan.
- Node v20.19.2 dan npm tersedia (dipakai website v2 saat ini).

## Routing dan direktori

- Vhost `ers-corp.my.id` memakai root
  `/var/www/ers-corp.my.id/public`.
- Route `/` melayani file statis v1.
- Route `= /subaru` dan `/subaru/` mem-proxy ke Node v2 di
  `127.0.0.1:3200`.
- Belum ada location PHP/FastCGI pada vhost ini.
- Direktori `private/` ada tetapi masih milik root dan belum disiapkan
  sebagai lokasi database/upload CMS.

## Performa lokal STB

- Beranda staging: HTTP 200, sekitar 0,0016 detik, 15.592 byte HTML.
- `app.js` staging: HTTP 200, sekitar 0,0015 detik, 4.873 byte.
- Beranda v2 Node: HTTP 200, sekitar 0,48 detik, 58.572 byte.

## Rekomendasi CMS

Ada dua jalur yang layak:

1. **Python + SQLite (tanpa instalasi paket)** — memakai Python 3.13 dan
   modul `sqlite3` yang sudah siap, tetap static-first untuk pengunjung.
   CMS berjalan sebagai service kecil terpisah di belakang nginx, menulis
   konten ke SQLite, lalu publish atomik menghasilkan HTML statis.
2. **PHP-FPM + SQLite (perlu instalasi)** — memakai PHP-FPM yang sudah
   aktif, tetapi perlu memasang `php8.4-sqlite3` (dan `php8.4-gd` bila
   pemrosesan gambar diperlukan), menaikkan batas upload, dan menambah
   location FastCGI khusus admin.

Jalur Python direkomendasikan untuk tahap berikutnya karena tidak
membutuhkan instalasi paket dan menyatu dengan generator `build.py`
yang sudah ada. Instalasi paket PHP, perubahan nginx/systemd, dan
cutover `/subaru` tetap memerlukan persetujuan pemilik.
