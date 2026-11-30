"""Entrena el clustering de productos y muestra grupos + silhouette.

Selecciona k automáticamente (2..5) por mejor silhouette, con la curva del
codo (inercia) como justificación complementaria. Guarda el resultado en
models/kmeans_grupos.pkl/.json.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.grupos import entrenar  # noqa: E402

BASE = Path(__file__).resolve().parent.parent

if __name__ == "__main__":
    m = entrenar(BASE / "data" / "precios_midagri.csv",
                 BASE / "models" / "kmeans_grupos.pkl", k="auto")
    print(json.dumps(m, ensure_ascii=False, indent=2))
