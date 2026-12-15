"""LabPinjam - backend Flask (data in-memory, tanpa database).

Semua data awal ditulis sebagai dictionary Python. Perubahan saat runtime
hanya tersimpan di memori dan kembali ke data awal saat proses di-restart.
"""
import os
import secrets
from datetime import date
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, request, send_from_directory
from werkzeug.security import check_password_hash, generate_password_hash

BACKEND_DIR = Path(__file__).resolve().parent
load_dotenv(BACKEND_DIR / ".env")
FRONTEND_DIR = BACKEND_DIR.parent / "frontend"
HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "5001"))
APP_DEBUG = os.getenv("APP_DEBUG", "false").lower() in {"1", "true", "yes"}
app = Flask(__name__, static_folder=None)

# ----------------------------------------------------------------- DATA AWAL
ALAT = {
    "A001": {"id_alat": "A001", "nama": "Osiloskop Digital", "kategori": "Elektronika", "kondisi": "Baik"},
    "A002": {"id_alat": "A002", "nama": "Multimeter Fluke", "kategori": "Elektronika", "kondisi": "Baik"},
    "A003": {"id_alat": "A003", "nama": "Router Cisco 2901", "kategori": "Jaringan", "kondisi": "Baik"},
    "A004": {"id_alat": "A004", "nama": "Switch Cisco 2960", "kategori": "Jaringan", "kondisi": "Perlu Servis"},
    "A005": {"id_alat": "A005", "nama": "Raspberry Pi 4", "kategori": "Mikrokontroler", "kondisi": "Baik"},
}
PEMINJAM = {
    "P001": {"id_peminjam": "P001", "nama": "Muhamad Faza Fahri Aziz", "nim": "103112400072"},
    "P002": {"id_peminjam": "P002", "nama": "Achmad Zulvan Nur Hakim", "nim": "103112400070"},
    "P003": {"id_peminjam": "P003", "nama": "Muhammad Gamel Al Ghifari", "nim": "103112400028"},
}
PEMINJAMAN = {
    "T001": {"id_peminjaman": "T001", "id_alat": "A001", "id_peminjam": "P001",
             "tanggal_pinjam": "2026-11-20", "jatuh_tempo": "2026-11-27", "tanggal_kembali": None},
    "T002": {"id_peminjaman": "T002", "id_alat": "A002", "id_peminjam": "P002",
             "tanggal_pinjam": "2026-11-10", "jatuh_tempo": "2026-11-17", "tanggal_kembali": "2026-11-16"},
}
# Akun login. role: "petugas" atau "peminjam". Kata sandi disimpan sebagai hash.
USERS = {
    "petugas": {"nim": "petugas", "nama": "Petugas Lab", "role": "petugas", "id_peminjam": None,
                "password_hash": generate_password_hash("admin123")},
    "103112400072": {"nim": "103112400072", "nama": "Muhamad Faza Fahri Aziz", "role": "peminjam",
                     "id_peminjam": "P001", "password_hash": generate_password_hash("mahasiswa123")},
    "103112400070": {"nim": "103112400070", "nama": "Achmad Zulvan Nur Hakim", "role": "peminjam",
                     "id_peminjam": "P002", "password_hash": generate_password_hash("mahasiswa123")},
    "103112400028": {"nim": "103112400028", "nama": "Muhammad Gamel Al Ghifari", "role": "peminjam",
                     "id_peminjam": "P003", "password_hash": generate_password_hash("mahasiswa123")},
}
SESSIONS = {}  # token -> nim


# ------------------------------------------------------------------- HELPERS
def err(msg, code=400):
    return jsonify({"error": msg}), code


def parse_date(value):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        return None


def next_id(prefix, store):
    n = max([int(k[1:]) for k in store] or [0]) + 1
    return f"{prefix}{n:03d}"


def transaksi_aktif(id_alat, kecuali=None):
    for t in PEMINJAMAN.values():
        if t["id_alat"] == id_alat and t["tanggal_kembali"] is None and t["id_peminjaman"] != kecuali:
            return t
    return None


def alat_view(a):
    aktif = transaksi_aktif(a["id_alat"])
    status = "Dipinjam" if aktif else "Tersedia"
    if aktif and parse_date(aktif["jatuh_tempo"]) < date.today():
        status = "Terlambat"
    return {**a, "status": status}


def peminjaman_view(t):
    alat = ALAT.get(t["id_alat"], {})
    pem = PEMINJAM.get(t["id_peminjam"], {})
    if t["tanggal_kembali"]:
        status = "Dikembalikan"
    elif parse_date(t["jatuh_tempo"]) < date.today():
        status = "Terlambat"
    else:
        status = "Aktif"
    return {**t, "nama_alat": alat.get("nama"), "nama_peminjam": pem.get("nama"), "status": status}


def current_user():
    auth = request.headers.get("Authorization", "")
    token = auth[7:] if auth.startswith("Bearer ") else ""
    nim = SESSIONS.get(token)
    return USERS.get(nim) if nim else None


def require(role=None):
    """Mengembalikan (user, None) bila valid, atau (None, response error)."""
    u = current_user()
    if not u:
        return None, err("Belum login", 401)
    if role and u["role"] != role:
        return None, err("Tidak punya hak akses", 403)
    return u, None


# ---------------------------------------------------------------------- AUTH
@app.post("/api/auth/register")
def register():
    d = request.get_json(silent=True) or {}
    nama, nim, pw, konf = (str(d.get(k, "")).strip() for k in ("nama", "nim", "password", "konfirmasi"))
    if not (nama and nim and pw):
        return err("Nama, NIM, dan kata sandi wajib diisi")
    if not nim.isdigit() or not 8 <= len(nim) <= 15:
        return err("NIM harus berupa angka (8-15 digit)")
    if len(pw) < 6:
        return err("Kata sandi minimal 6 karakter")
    if pw != konf:
        return err("Konfirmasi kata sandi tidak sama")
    if nim in USERS or any(p["nim"] == nim for p in PEMINJAM.values()):
        return err("NIM sudah terdaftar", 409)
    pid = next_id("P", PEMINJAM)
    PEMINJAM[pid] = {"id_peminjam": pid, "nama": nama, "nim": nim}
    USERS[nim] = {"nim": nim, "nama": nama, "role": "peminjam", "id_peminjam": pid,
                  "password_hash": generate_password_hash(pw)}
    return jsonify({"message": "Registrasi berhasil, silakan login"}), 201


@app.post("/api/auth/login")
def login():
    d = request.get_json(silent=True) or {}
    u = USERS.get(str(d.get("nim", "")).strip())
    if not u or not check_password_hash(u["password_hash"], str(d.get("password", ""))):
        return err("NIM atau kata sandi salah", 401)
    token = secrets.token_hex(16)
    SESSIONS[token] = u["nim"]
    return jsonify({"token": token, "user": {k: u[k] for k in ("nim", "nama", "role", "id_peminjam")}})


@app.get("/api/auth/me")
def me():
    u, e = require()
    if e:
        return e
    return jsonify({k: u[k] for k in ("nim", "nama", "role", "id_peminjam")})


@app.post("/api/auth/logout")
def logout():
    auth = request.headers.get("Authorization", "")
    SESSIONS.pop(auth[7:], None)
    return jsonify({"message": "Logout berhasil"})


# ----------------------------------------------------------------- DASHBOARD
@app.get("/api/dashboard")
def dashboard():
    u, e = require()
    if e:
        return e
    views = [alat_view(a) for a in ALAT.values()]
    return jsonify({
        "total_alat": len(views),
        "tersedia": sum(v["status"] == "Tersedia" for v in views),
        "dipinjam": sum(v["status"] in ("Dipinjam", "Terlambat") for v in views),
        "terlambat": sum(v["status"] == "Terlambat" for v in views),
    })


# ---------------------------------------------------------------------- ALAT
def validasi_alat(d, parsial=False):
    out = {}
    for k in ("nama", "kategori", "kondisi"):
        if k in d:
            v = str(d[k]).strip()
            if not v:
                return None, f"{k} tidak boleh kosong"
            out[k] = v
        elif not parsial:
            return None, f"{k} wajib diisi"
    return out, None


@app.get("/api/alat")
def list_alat():
    _, e = require()
    if e:
        return e
    return jsonify([alat_view(a) for a in ALAT.values()])


@app.post("/api/alat")
def create_alat():
    _, e = require("petugas")
    if e:
        return e
    data, msg = validasi_alat(request.get_json(silent=True) or {})
    if msg:
        return err(msg)
    aid = next_id("A", ALAT)
    ALAT[aid] = {"id_alat": aid, **data}
    return jsonify(alat_view(ALAT[aid])), 201


@app.get("/api/alat/<aid>")
def get_alat(aid):
    _, e = require()
    if e:
        return e
    return jsonify(alat_view(ALAT[aid])) if aid in ALAT else err("Alat tidak ditemukan", 404)


@app.patch("/api/alat/<aid>")
def update_alat(aid):
    _, e = require("petugas")
    if e:
        return e
    if aid not in ALAT:
        return err("Alat tidak ditemukan", 404)
    data, msg = validasi_alat(request.get_json(silent=True) or {}, parsial=True)
    if msg:
        return err(msg)
    ALAT[aid].update(data)
    return jsonify(alat_view(ALAT[aid]))


@app.delete("/api/alat/<aid>")
def delete_alat(aid):
    _, e = require("petugas")
    if e:
        return e
    if aid not in ALAT:
        return err("Alat tidak ditemukan", 404)
    if any(t["id_alat"] == aid for t in PEMINJAMAN.values()):
        return err("Alat sudah dirujuk transaksi dan tidak bisa dihapus", 409)
    del ALAT[aid]
    return jsonify({"message": "Alat dihapus"})


# ------------------------------------------------------------------ PEMINJAM
def validasi_peminjam(d, parsial=False, id_sendiri=None):
    out = {}
    for k in ("nama", "nim"):
        if k in d:
            v = str(d[k]).strip()
            if not v:
                return None, f"{k} tidak boleh kosong"
            out[k] = v
        elif not parsial:
            return None, f"{k} wajib diisi"
    if "nim" in out:
        if not out["nim"].isdigit():
            return None, "NIM harus berupa angka"
        if any(p["nim"] == out["nim"] and p["id_peminjam"] != id_sendiri for p in PEMINJAM.values()):
            return None, "NIM sudah terdaftar"
    return out, None


@app.get("/api/peminjam")
def list_peminjam():
    u, e = require()
    if e:
        return e
    if u["role"] == "petugas":
        return jsonify(list(PEMINJAM.values()))
    return jsonify([PEMINJAM[u["id_peminjam"]]])


@app.post("/api/peminjam")
def create_peminjam():
    _, e = require("petugas")
    if e:
        return e
    data, msg = validasi_peminjam(request.get_json(silent=True) or {})
    if msg:
        return err(msg)
    pid = next_id("P", PEMINJAM)
    PEMINJAM[pid] = {"id_peminjam": pid, **data}
    return jsonify(PEMINJAM[pid]), 201


@app.get("/api/peminjam/<pid>")
def get_peminjam(pid):
    u, e = require()
    if e:
        return e
    if u["role"] == "peminjam" and pid != u["id_peminjam"]:
        return err("Tidak punya hak akses", 403)
    return jsonify(PEMINJAM[pid]) if pid in PEMINJAM else err("Peminjam tidak ditemukan", 404)


@app.patch("/api/peminjam/<pid>")
def update_peminjam(pid):
    _, e = require("petugas")
    if e:
        return e
    if pid not in PEMINJAM:
        return err("Peminjam tidak ditemukan", 404)
    data, msg = validasi_peminjam(request.get_json(silent=True) or {}, True, pid)
    if msg:
        return err(msg)
    PEMINJAM[pid].update(data)
    return jsonify(PEMINJAM[pid])


@app.delete("/api/peminjam/<pid>")
def delete_peminjam(pid):
    _, e = require("petugas")
    if e:
        return e
    if pid not in PEMINJAM:
        return err("Peminjam tidak ditemukan", 404)
    if any(t["id_peminjam"] == pid for t in PEMINJAMAN.values()):
        return err("Peminjam sudah dirujuk transaksi dan tidak bisa dihapus", 409)
    nim = PEMINJAM[pid]["nim"]
    del PEMINJAM[pid]
    USERS.pop(nim, None)
    for tok in [t for t, n in SESSIONS.items() if n == nim]:
        del SESSIONS[tok]
    return jsonify({"message": "Peminjam dihapus"})


# --------------------------------------------------------------- PEMINJAMAN
@app.get("/api/peminjaman")
def list_peminjaman():
    u, e = require()
    if e:
        return e
    items = PEMINJAMAN.values()
    if u["role"] == "peminjam":
        items = [t for t in items if t["id_peminjam"] == u["id_peminjam"]]
    return jsonify([peminjaman_view(t) for t in items])


@app.post("/api/peminjaman")
def create_peminjaman():
    u, e = require()
    if e:
        return e
    d = request.get_json(silent=True) or {}
    id_peminjam = u["id_peminjam"] if u["role"] == "peminjam" else d.get("id_peminjam")
    id_alat = d.get("id_alat")
    if id_alat not in ALAT:
        return err("ID alat tidak valid", 404)
    if id_peminjam not in PEMINJAM:
        return err("ID peminjam tidak valid", 404)
    tgl_pinjam = d.get("tanggal_pinjam") or date.today().isoformat()
    tp, jt = parse_date(tgl_pinjam), parse_date(d.get("jatuh_tempo"))
    if not tp or not jt:
        return err("Format tanggal harus YYYY-MM-DD")
    if jt < tp:
        return err("Jatuh tempo tidak boleh lebih awal dari tanggal pinjam")
    if ALAT[id_alat]["kondisi"] != "Baik":
        return err("Alat sedang tidak dalam kondisi baik", 409)
    if transaksi_aktif(id_alat):
        return err("Alat sedang dipinjam", 409)
    tid = next_id("T", PEMINJAMAN)
    PEMINJAMAN[tid] = {"id_peminjaman": tid, "id_alat": id_alat, "id_peminjam": id_peminjam,
                       "tanggal_pinjam": tgl_pinjam, "jatuh_tempo": jt.isoformat(), "tanggal_kembali": None}
    return jsonify(peminjaman_view(PEMINJAMAN[tid])), 201


@app.get("/api/peminjaman/<tid>")
def get_peminjaman(tid):
    u, e = require()
    if e:
        return e
    t = PEMINJAMAN.get(tid)
    if not t:
        return err("Transaksi tidak ditemukan", 404)
    if u["role"] == "peminjam" and t["id_peminjam"] != u["id_peminjam"]:
        return err("Tidak punya hak akses", 403)
    return jsonify(peminjaman_view(t))


@app.patch("/api/peminjaman/<tid>")
def update_peminjaman(tid):
    _, e = require("petugas")
    if e:
        return e
    t = PEMINJAMAN.get(tid)
    if not t:
        return err("Transaksi tidak ditemukan", 404)
    d = request.get_json(silent=True) or {}
    jt = parse_date(d["jatuh_tempo"]) if "jatuh_tempo" in d else parse_date(t["jatuh_tempo"])
    tk = t["tanggal_kembali"]
    if "tanggal_kembali" in d:
        tk = d["tanggal_kembali"] or None
        if tk and not parse_date(tk):
            return err("Format tanggal kembali harus YYYY-MM-DD")
    if not jt:
        return err("Format jatuh tempo harus YYYY-MM-DD")
    if jt < parse_date(t["tanggal_pinjam"]):
        return err("Jatuh tempo tidak boleh lebih awal dari tanggal pinjam")
    if tk and parse_date(tk) < parse_date(t["tanggal_pinjam"]):
        return err("Tanggal kembali tidak boleh lebih awal dari tanggal pinjam")
    if tk is None and transaksi_aktif(t["id_alat"], kecuali=tid):
        return err("Alat sudah punya transaksi aktif lain", 409)
    t["jatuh_tempo"], t["tanggal_kembali"] = jt.isoformat(), tk
    return jsonify(peminjaman_view(t))


@app.delete("/api/peminjaman/<tid>")
def delete_peminjaman(tid):
    _, e = require("petugas")
    if e:
        return e
    if tid not in PEMINJAMAN:
        return err("Transaksi tidak ditemukan", 404)
    del PEMINJAMAN[tid]
    return jsonify({"message": "Transaksi dihapus"})


# ------------------------------------------------------------------ FRONTEND
@app.get("/")
def index():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.get("/<path:name>")
def static_files(name):
    if name.startswith("api/"):
        return err("Endpoint tidak ditemukan", 404)
    # Hanya asset web yang boleh disajikan; .env dan node_modules tidak boleh diakses browser.
    if name not in {"style.css", "dist/app.js"}:
        return err("File tidak ditemukan", 404)
    return send_from_directory(FRONTEND_DIR, name)


if __name__ == "__main__":
    # Gunakan satu proses saja: data in-memory tidak dibagi antar worker.
    # Port 5000 dipakai AirPlay Receiver di macOS, jadi bawaan memakai 5001.
    app.run(host=HOST, port=PORT, debug=APP_DEBUG)
