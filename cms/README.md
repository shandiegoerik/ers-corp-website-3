# CMS Python Staging

CMS staging berbasis Python 3 stdlib + SQLite untuk ERS Subaru Jakarta.
Pengunjung publik tetap menerima HTML statis; CMS hanya dipakai admin
untuk mengubah draft lalu publish ke staging.

## Fitur

- Login single-owner dengan password PBKDF2, session cookie HttpOnly,
  CSRF token, dan rate limit percobaan login.
- Setup admin pertama memakai kode setup satu kali; hash kode disimpan
  di environment service, bukan di repo.
- Draft konten tersimpan di SQLite dan divalidasi sebelum publish.
- Editor pengaturan situs, harga semua varian, banner, popup gambar
  penuh, dan promo.
- Upload media aman (JPG, PNG, WebP, PDF; maksimal 5 MB) dengan nama
  file acak di luar direktori publik.
- Publish atomik: backup database, build statis ke rilis baru,
  pemeriksaan dasar, lalu tukar symlink rilis aktif. Jika build gagal,
  rilis publik terakhir tetap dipertahankan.
- Rollback ke rilis sebelumnya dan unduh backup database manual.

## Menjalankan lokal

```bash
CMS_DATA_DIR=/tmp/ers-cms CMS_PUBLIC_LINK=/tmp/ers-public/subaru-staging \
CMS_COOKIE_PATH=/ CMS_SECURE_COOKIE=0 CMS_SETUP_TOKEN_HASH=<sha256-token> \
python3 cms/cms.py serve
```

Hash token setup dibuat dari token acak pilihan operator:

```bash
python3 -c "import hashlib; print(hashlib.sha256(b'TOKEN').hexdigest())"
```

## Deploy staging STB

Service berjalan sebagai `www-data` di `127.0.0.1:3210` dan diakses
lewat nginx pada `/subaru-staging-admin/`. Database, upload, backup,
dan rilis berada di
`/var/www/ers-corp.my.id/private/subaru-cms-staging/`.
Publik staging adalah symlink ke rilis aktif CMS.

Unit systemd tersedia di `deploy/ers-subaru-cms-staging.service`.
Backup terjadwal memakai `deploy/ers-subaru-cms-staging-backup.timer`.
