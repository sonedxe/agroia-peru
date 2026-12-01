#!/bin/bash
# AgroIA Perú — arranque en 3 pasos (ver docs/manual-instalacion.md).
# Uso: bash start.sh   (backend :8000, frontend :5173)
set -e
cd "$(dirname "$0")"
[ -d .venv ] || python3 -m venv .venv
source .venv/bin/activate
pip install --no-cache-dir -q -r requirements.txt
[ -f data/boletin_midagri_ejemplo.txt ] || python scripts/make_demo_data.py
[ -f data/precios_midagri.csv ] || python scripts/descargar_precios.py
[ -f data/cultivo_peru_distritos.csv ] || python scripts/descargar_cultivo_peru.py
[ -f models/cultivo_peru.pkl ] || python scripts/train_cultivo.py
[ -f models/precios_papa.json ] || python scripts/train_precios.py
[ -f models/grupos.json ] || python scripts/train_grupos.py
# The leaf model ships in the repo; rebuild the ONNX extractor first if it was deleted.
[ -f models/mobilenetv2_features.onnx ] || python scripts/preparar_mobilenet.py
[ -f models/hojas_cabeza.npz ] || python scripts/train_hojas.py
(.venv/bin/python -m uvicorn backend.main:app --port 8000 &)
(cd frontend && npm install --no-audit --no-fund && npm run dev -- --port 5173)
