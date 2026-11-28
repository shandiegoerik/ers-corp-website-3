# Deployment

## Status

Build ini adalah staging. Website produksi (v2 Next.js di `/subaru` dan
v1 statis di root) tidak diubah. Cutover hanya setelah persetujuan pemilik.

## Deploy staging di STB (uji coba, tanpa mengganggu produksi)

Source staging ada di repo GitHub `shandiegoerik/ers-corp-website-3`,
termasuk hasil build siap salin di folder `dist-staging/` (base path
`/subaru-staging`). Di STB jalankan:

```bash
cd /var/www/ers-corp.my.id
git clone https://github.com/shandiegoerik/ers-corp-website-3.git subaru-staging-repo
mkdir -p public/subaru-staging
cp -r subaru-staging-repo/dist-staging/. public/subaru-staging/
rm -rf public/subaru-staging/admin
cp subaru-app/.next/standalone/public/images/erik.jpg public/subaru-staging/assets/erik.jpg
curl -I http://127.0.0.1/subaru-staging/ -H "Host: ers-corp.my.id"
```

Catatan:

- Folder `admin` sengaja tidak ikut dipublikasikan di staging publik.
- Foto `erik.jpg` tidak ikut ter-push ke GitHub (batas file teks pada
  jalur push), jadi disalin dari foto yang sudah ada di STB.
- Update berikutnya: `git -C subaru-staging-repo pull`, lalu ulangi
  perintah `cp`, `rm`, dan `cp` foto di atas.

Lalu buka https://ers-corp.my.id/subaru-staging/ untuk memeriksa tampilan.
Hapus folder `public/subaru-staging` setelah selesai uji coba.

## Cutover produksi (nanti, setelah persetujuan)

1. Backup direktori dan konfigurasi nginx saat ini.
2. Build dengan base `/subaru`, salin `dist/` ke direktori rilis baru.
3. Arahkan `location /subaru/` di nginx ke direktori statis baru
   (menggantikan proxy ke service Node), uji `nginx -t`, lalu reload.
4. Verifikasi halaman utama, model, harga, dan tautan WhatsApp dari luar.
5. Simpan rilis sebelumnya untuk rollback; service Node v2 dapat dimatikan
   setelah masa pemantauan.

Catatan: jangan menaruh file backup konfigurasi di dalam
`sites-enabled` (nginx memuatnya dan nama server bisa bentrok), sesuai
pengalaman deployment v2 sebelumnya.
