"""Train and compare price models per product (walk-forward) and save configs + metrics."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.precios import entrenar  # noqa: E402
from src.utils import PRODUCTOS_CON_SERIE  # noqa: E402

BASE = Path(__file__).resolve().parent.parent

if __name__ == "__main__":
    todo, fallidos = {}, []
    for prod in PRODUCTOS_CON_SERIE:
        try:
            m = entrenar(BASE / "data" / "precios_midagri.csv", prod, BASE / "models")
        except Exception as e:  # noqa: BLE001 - one product must not stop the rest
            fallidos.append(prod)
            print(f"{prod:10s} ERROR: {e}", file=sys.stderr, flush=True)
            continue
        todo[prod] = m
        maes = " ".join(f"{k}={m[k]['mae']:.3f}" if m[k] else f"{k}=falló"
                        for k in ("baseline", "sarima", "holt_winters"))
        print(f"{prod:10s} usa {m['modelo']:12s} | MAE {maes}", flush=True)
    with open(BASE / "models" / "precios_metricas.json", "w", encoding="utf-8") as f:
        json.dump(todo, f, ensure_ascii=False, indent=2)
    if fallidos:
        print(f"Productos sin modelo: {fallidos}", file=sys.stderr)
        sys.exit(1)
