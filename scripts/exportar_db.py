"""Exporta el historial de la DB (data/agroia.db, ignorada por git) a
docs/historial_ejemplo.json (sí versionado) como evidencia entregable.

Uso:
    .venv/bin/python scripts/exportar_db.py [--limite 50]

Lo llama scripts/smoke.py ANTES de vaciar la DB, para que la evidencia
persista aunque el smoke limpie el historial al final.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

from backend.db import contar as _contar  # noqa: E402
from backend.db import ultimas as _ultimas  # noqa: E402

DESTINO = BASE / "docs" / "historial_ejemplo.json"


def exportar(limite: int = 50) -> dict:
    registros = _ultimas(limite)
    total = _contar()
    payload = {
        "generado": datetime.now(timezone.utc).isoformat(),
        "total_en_db": total,
        "mostradas": len(registros),
        "nota": ("Exportado desde data/agroia.db (ignorada por git) como "
                 "evidencia versionada. La DB puede vaciarse tras el smoke."),
        "consultas": [
            {
                "id": r.get("id"),
                "modulo": r.get("modulo"),
                "created_at": r.get("created_at"),
                "entrada": r.get("entrada"),
                # Salida resumida: top-level keys + tipos, sin volcar blobs.
                "salida_resumen": (
                    {k: (v if isinstance(v, (str, int, float, bool)) else type(v).__name__)
                     for k, v in (r.get("salida") or {}).items()}
                    if isinstance(r.get("salida"), dict) else r.get("salida")
                ),
            }
            for r in registros
        ],
    }
    DESTINO.write_text(json.dumps(payload, ensure_ascii=False, indent=2),
                       encoding="utf-8")
    return payload


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Exporta historial a docs/historial_ejemplo.json")
    ap.add_argument("--limite", type=int, default=50)
    args = ap.parse_args()
    p = exportar(args.limite)
    print(f"{DESTINO} OK: {p['mostradas']} consultas (total en DB: {p['total_en_db']})")
