# LabPinjam — Tugas 13

Aplikasi web peminjaman alat laboratorium yang berasal dari proyek Tugas 11, dengan penerapan tiga prinsip Twelve-Factor App untuk Tugas 13.

- **Frontend**: HTML, CSS, JavaScript (folder `frontend/`), dibangun menggunakan esbuild.
- **Backend**: Python Flask, REST API di `/api` (folder `backend/`).
- **Data**: in-memory (dictionary Python), tanpa database. Data kembali ke nilai awal saat server restart.
- **Komunikasi**: HTTP (fetch dari frontend ke REST API); secara bawaan frontend dan API berada pada origin yang sama.

## Tampilan

Dashboard petugas (statistik alat, pencarian, dan CRUD alat):

![Dashboard petugas](screenshots/dashboard-petugas.png)

Dashboard mahasiswa (hanya bisa melihat alat dan meminjam):

![Dashboard mahasiswa](screenshots/dashboard-mahasiswa.png)

Form tambah alat (khusus petugas):

![Tambah alat](screenshots/tambah-alat.png)

## Menjalankan pada macOS

Pastikan Node.js 22+ dan Python 3.10+ tersedia. Di VS Code, buka folder proyek (yang berisi `frontend/` dan `backend/`), lalu buka Terminal. Cara cepat: jalankan `bash run-mac.sh`. Skrip akan memasang dependensi, membangun front-end, dan menjalankan server. Alternatif manual:

```bash
cd frontend
npm ci
cp .env.example .env
npm run build
cd ../backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
python app.py
```

Buka http://127.0.0.1:5001 di Chrome. Jangan tutup terminal saat server sedang berjalan. Jika sebelumnya sudah menyiapkan .env, tidak perlu menyalin ulang file contoh tersebut.

## Menjalankan pada Windows

```powershell
cd frontend
npm ci
Copy-Item .env.example .env
npm run build
cd ../backend
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.venv\Scripts\python.exe app.py
```

Buka http://127.0.0.1:5001. Untuk produksi, contoh menjalankan Gunicorn: `gunicorn -w 1 -b 0.0.0.0:5001 app:app` (satu worker karena data in-memory). Gunakan konfigurasi server/deployment yang sesuai. Akun di bawah hanya untuk demo lokal, bukan layanan produksi.

## Prinsip Twelve-Factor App

1. **Codebase**: front-end dan back-end disimpan dalam satu repositori Git. Hasil build, dependensi yang terpasang, virtual environment, dan .env lokal tidak dimasukkan ke Git.
2. **Dependencies**: front-end mendeklarasikan esbuild serta dotenv dalam `frontend/package.json` dan `package-lock.json`, dipasang kembali dengan `npm ci`. Back-end mendeklarasikan Flask, Werkzeug, Gunicorn, dan python-dotenv beserta versi tepatnya di `backend/requirements.txt`, dipasang di lingkungan virtual Python.
3. **Development Configuration**: front-end membaca `PUBLIC_API_BASE` dari environment atau `frontend/.env` saat build; back-end membaca `HOST`, `PORT`, dan `APP_DEBUG` dari environment atau `backend/.env`. `.env.example` di masing-masing bagian mendokumentasikan pengaturan.

## Akun demo lokal

| Peran | NIM / username | Kata sandi |
|---|---|---|
| Petugas | `petugas` | `admin123` |
| Mahasiswa | Daftar sendiri lewat halaman Register | Bebas (minimal 6 karakter) |

## Endpoint utama

| Method | Path | Keterangan |
|---|---|---|
| POST | /api/auth/register, /api/auth/login, /api/auth/logout | Autentikasi (token Bearer) |
| GET | /api/auth/me, /api/dashboard | Info pengguna dan ringkasan |
| GET POST | /api/alat | Daftar / tambah alat (tambah: petugas) |
| GET PATCH DELETE | /api/alat/<id> | Detail / ubah / hapus alat |
| GET POST | /api/peminjam | Daftar / tambah peminjam |
| GET PATCH DELETE | /api/peminjam/<id> | Detail / ubah / hapus peminjam |
| GET POST | /api/peminjaman | Riwayat / catat peminjaman |
| GET PATCH DELETE | /api/peminjaman/<id> | Detail / ubah jatuh tempo atau pengembalian / hapus |

## Fitur

Register, login, dashboard dengan statistik, CRUD alat, CRUD peminjam, CRUD transaksi, validasi ketersediaan alat, validasi tanggal jatuh tempo, pembatasan hak akses petugas dan mahasiswa.

## Pengujian

Setelah front-end dibangun dan dependensi back-end dipasang:

```bash
cd backend
source .venv/bin/activate
python test_api.py
```

Tes mencakup autentikasi, otorisasi, CRUD, validasi peminjaman, serta penyajian asset front-end.
