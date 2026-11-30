"""Download the real Crop Recommendation dataset and verify its integrity.

Source: "Crop Recommendation dataset" (Figshare, CC BY 4.0), data credited to the
Indian Chamber of Food and Agriculture (ICFA); same file as the well-known Kaggle
dataset (2200 rows, 22 crops x 100). Origin is India: declared as a limitation.

The download is checked against a pinned SHA-256: if the file changes, nothing is
written and the script exits with an error.

Outputs: data/cultivo_recomendacion.csv, data/cultivo_fuente.json
Usage: python scripts/descargar_cultivo.py
"""
from __future__ import annotations

import hashlib
import json
import sys
import urllib.request
from datetime import date
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"
URL = "https://ndownloader.figshare.com/files/47707906"
PAGINA = "https://figshare.com/articles/dataset/Crop_Recommendation_dataset/26308696"
SHA256 = "54a5a6e5408668e668667efc50de2fc867c1b875e0431b4f54dd331b0a109a4e"


def _bajar(url: str = URL, timeout: int = 60) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "agroia-peru-academic/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def main(argv: list[str] | None = None) -> int:
    contenido = _bajar()
    sha = hashlib.sha256(contenido).hexdigest()
    if sha != SHA256:
        print(f"ERROR: SHA-256 inesperado ({sha}); no se escribe nada", file=sys.stderr)
        return 1
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "cultivo_recomendacion.csv").write_bytes(contenido)
    meta = {"fuente": "Crop Recommendation dataset (Figshare); datos atribuidos a ICFA (India)",
            "url": PAGINA, "descarga": URL, "licencia": "CC BY 4.0", "sha256": sha,
            "descargado": date.today().isoformat(),
            "limitacion": "Datos de India; rangos de lluvia (20-300 mm) no son lluvia anual"}
    (DATA / "cultivo_fuente.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2),
                                             encoding="utf-8")
    print("OK data/cultivo_recomendacion.csv (sha256 verificado)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
