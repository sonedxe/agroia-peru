"""Entrena el módulo de predicción (RF vs LogReg) y guarda modelo + métricas."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.cultivo import FUENTE_DATOS, entrenar  # noqa: E402

BASE = Path(__file__).resolve().parent.parent

if __name__ == "__main__":
    m = entrenar(BASE / "data" / "cultivo_recomendacion.csv",
                 BASE / "models" / "rf_cultivo.pkl")
    # entrenar() ya incluye m["fuente"]; se imprime para dejar constancia.
    assert m.get("fuente") == FUENTE_DATOS, m.get("fuente")
    print(json.dumps({k: v for k, v in m.items() if k != "matriz_confusion"},
                     ensure_ascii=False, indent=2))
