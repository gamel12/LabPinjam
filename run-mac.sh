#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if ! command -v node >/dev/null || ! command -v npm >/dev/null; then
  echo "Node.js 22+ dan npm diperlukan." >&2
  exit 1
fi
if ! command -v python3 >/dev/null; then
  echo "Python 3.10+ diperlukan." >&2
  exit 1
fi

cd frontend
[ -f .env ] || cp .env.example .env
npm ci
npm run build

cd ../backend
[ -f .env ] || cp .env.example .env
[ -x .venv/bin/python ] || python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
echo "LabPinjam akan berjalan. Alamat default: http://127.0.0.1:5001"
exec .venv/bin/python app.py
