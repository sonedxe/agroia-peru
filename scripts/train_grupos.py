"""Entrena el clustering de productos y muestra grupos + silhouette."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.grupos import entrenar  # noqa: E402

BASE = Path(__file__).resolve().parent.parent

if __name__ == "__main__":
    m = entrenar(BASE / "data" / "precios_midagri.csv",
                 BASE / "models" / "kmeans_grupos.pkl", k=3)
    print(json.dumps(m, ensure_ascii=False, indent=2))
