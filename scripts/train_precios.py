"""Train and compare price models per product (walk-forward) and save configs + metrics."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.precios import entrenar  # noqa: E402
from src.utils import PRODUCTOS_CON_SERIE  # noqa: E402

BASE = Path(__file__).resolve().parent.parent

if __name__ == "__main__":
    todo = {}
    for prod in PRODUCTOS_CON_SERIE:
        m = entrenar(BASE / "data" / "precios_midagri.csv", prod, BASE / "models")
        todo[prod] = m
        print(f"{prod:10s} usa {m['modelo']:12s} | MAE baseline={m['baseline']['mae']:.3f} "
              f"sarima={m['sarima']['mae']:.3f} holt_winters={m['holt_winters']['mae']:.3f}",
              flush=True)
    with open(BASE / "models" / "precios_metricas.json", "w", encoding="utf-8") as f:
        json.dump(todo, f, ensure_ascii=False, indent=2)
