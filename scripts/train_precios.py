"""Entrena SARIMA por producto y guarda modelo + métricas comparadas con baseline."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.precios import entrenar  # noqa: E402
from src.utils import PRODUCTOS_CON_SERIE  # noqa: E402

BASE = Path(__file__).resolve().parent.parent

if __name__ == "__main__":
    todo: dict = {}
    for prod in PRODUCTOS_CON_SERIE:
        m = entrenar(BASE / "data" / "precios_midagri.csv", prod,
                     BASE / "models")
        todo[prod] = m
        print(f"{prod}: orden={m.get('order')} est={m.get('seasonal_order')} "
              f"AIC={m.get('aic')} | baseline MAE={m['baseline']['mae']} | "
              f"sarima MAE={m['sarima']['mae']} RMSE={m['sarima']['rmse']}")
    with open(BASE / "models" / "precios_metricas.json", "w", encoding="utf-8") as f:
        json.dump(todo, f, ensure_ascii=False, indent=2)
