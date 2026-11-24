#!/bin/bash
# AgroIA Perú — arranque en 3 pasos (ver docs/manual-instalacion.md).
# Uso: bash start.sh   (backend :8000, frontend :5173)
set -e
cd "$(dirname "$0")"
[ -d .venv ] || python3 -m venv .venv
source .venv/bin/activate
pip install --no-cache-dir -q -r requirements.txt
for f in data/cultivo_recomendacion.csv data/precios_midagri.csv; do
  [ -f "$f" ] || python scripts/make_demo_data.py
done
[ -f models/rf_cultivo.pkl ] || python scripts/train_cultivo.py
ls models/sarima_papa.pkl >/dev/null 2>&1 || python scripts/train_precios.py
[ -f models/kmeans_grupos.pkl ] || python scripts/train_grupos.py
[ -f models/hojas_sklearn.pkl ] || python scripts/train_hojas.py
(.venv/bin/python -m uvicorn backend.main:app --port 8000 &)
(cd frontend && npm install --no-audit --no-fund && npm run dev -- --port 5173)
