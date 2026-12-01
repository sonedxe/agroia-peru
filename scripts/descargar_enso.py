"""Download the monthly El Niño sea-surface temperature indices (NOAA CPC).

Source: https://www.cpc.ncep.noaa.gov/data/indices/sstoi.indices (OISST v2, 1982 to
the last complete month). Public data of the US government (NOAA).
  - nino12_anom: Niño 1+2 anomaly (°C), the region off the Peruvian coast
    ("El Niño costero": 2017, 2023, 2026);
  - nino34_anom: Niño 3.4 anomaly (°C), the classic Pacific-wide index.

Output (versioned): data/enso_nino12.csv and data/enso_fuente.json (with SHA-256).
Usage: python scripts/descargar_enso.py
"""
from __future__ import annotations

import hashlib
import json
import sys
import urllib.request
from datetime import date
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"
URL = "https://www.cpc.ncep.noaa.gov/data/indices/sstoi.indices"


def parsear(texto: str) -> pd.DataFrame:
    filas = []
    for linea in texto.splitlines():
        c = linea.split()
        if len(c) < 10 or not c[0].isdigit():
            continue  # header or malformed line
        filas.append({"fecha": pd.Timestamp(int(c[0]), int(c[1]), 1),
                      "nino12_anom": float(c[3]), "nino34_anom": float(c[9])})
    return pd.DataFrame(filas, columns=["fecha", "nino12_anom", "nino34_anom"])


def main() -> int:
    try:
        with urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "agroia-peru-academic/1.0"}),
                                    timeout=90) as r:
            texto = r.read().decode("ascii", errors="replace")
    except OSError as e:
        print(f"ERROR: {e}; no se escribe nada", file=sys.stderr)
        return 1
    d = parsear(texto)
    if len(d) < 400:
        print(f"ERROR: solo {len(d)} meses; no se escribe nada", file=sys.stderr)
        return 1
    destino = DATA / "enso_nino12.csv"
    d.to_csv(destino, index=False, date_format="%Y-%m-%d")
    meta = {"url": URL, "descargado": date.today().isoformat(), "desde": str(d.fecha.min().date()),
            "hasta": str(d.fecha.max().date()), "meses": len(d),
            "licencia": "Datos públicos de NOAA (gobierno de EE. UU.)",
            "sha256_csv": hashlib.sha256(destino.read_bytes()).hexdigest()}
    (DATA / "enso_fuente.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"OK {destino.name}: {meta['desde']} a {meta['hasta']} ({len(d)} meses)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
