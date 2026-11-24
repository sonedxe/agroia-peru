"""Entrena el módulo de predicción (RF vs LogReg) y guarda modelo + métricas."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.cultivo import entrenar  # noqa: E402

BASE = Path(__file__).resolve().parent.parent

if __name__ == "__main__":
    m = entrenar(BASE / "data" / "cultivo_recomendacion.csv",
                 BASE / "models" / "rf_cultivo.pkl")
    print(json.dumps({k: v for k, v in m.items() if k != "matriz_confusion"},
                     ensure_ascii=False, indent=2))
