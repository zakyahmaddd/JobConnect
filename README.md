# JobConnect

JobConnect adalah portal lowongan kerja berbasis Flask + MySQL dengan tiga peran: kandidat, perusahaan, dan admin.

## Fitur
- Registrasi dan login dengan password hashing.
- Pencarian lowongan berdasarkan kata kunci dan lokasi.
- Dashboard kandidat dan riwayat lamaran.
- Dashboard perusahaan, publikasi lowongan, tutup lowongan, dan pengelolaan kandidat.
- Upload CV PDF.
- Dashboard ringkas admin.

## Persiapan
1. Install Python 3.10+ dan MySQL 8+.
2. Buat virtual environment:
   `python -m venv venv`
3. Aktifkan:
   - Windows: `venv\\Scripts\\activate`
   - macOS/Linux: `source venv/bin/activate`
4. Install dependency: `pip install -r requirements.txt`
5. Import database: `mysql -u root -p < schema.sql`
6. Salin `.env.example` menjadi `.env`, lalu atur environment variable sesuai MySQL Anda.
   Untuk menjalankan sederhana, set variabel di terminal sebelum `python app.py`.
7. Jalankan: `python app.py`
8. Buka `http://127.0.0.1:5000`.

## Membuat akun admin
Daftar akun melalui halaman registrasi sebagai kandidat atau perusahaan. Setelah itu ubah role akun yang dituju melalui MySQL:
`UPDATE users SET role='admin' WHERE email='email-anda@example.com';`

## Catatan pengembangan
- Untuk produksi, gunakan SECRET_KEY acak, `debug=False`, HTTPS, CSRF protection, batas ukuran upload, validasi MIME file, dan penyimpanan CV privat di luar direktori publik.
- Tambahkan pagination, email verification, reset password, audit log, dan rate limiting sebelum deployment publik.
- `.env` dibaca dari environment shell. Jika ingin otomatis membaca file `.env`, tambahkan `python-dotenv` dan `load_dotenv()`.
