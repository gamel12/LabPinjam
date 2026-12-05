# LabPinjam

Aplikasi web peminjaman alat laboratorium (Tugas 11 - Komputasi Awan dan Terdistribusi).

- **Frontend**: HTML, CSS, JavaScript (folder `frontend/`)
- **Backend**: Python Flask, REST API di `/api` (folder `backend/`)
- **Data**: in-memory (dictionary Python), tanpa database. Data kembali ke nilai awal saat server restart.
- **Komunikasi**: HTTP (fetch dari frontend ke `/api`), frontend dan API satu origin.

## Menjalankan

### macOS / Linux
```bash
cd labpinjam/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py            # buka http://localhost:5001
```

### Windows
```bash
cd labpinjam\backend
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Port bawaan 5001 (port 5000 dipakai AirPlay di macOS). Ganti dengan `PORT=8000 python app.py`.
Untuk produksi: `gunicorn -w 1 -b 0.0.0.0:5001 app:app` (satu worker karena data in-memory).

## Akun demo
| Peran | NIM / username | Kata sandi |
|---|---|---|
| Petugas | `petugas` | `admin123` |
| Mahasiswa | `103112400072`, `103112400070`, `103112400028` | `mahasiswa123` |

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
```bash
cd backend && python test_api.py
```
