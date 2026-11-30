"""Train the Peruvian crop-recommendation models (district and manual modes) and save metrics."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.cultivo import CSV_DISTRITOS, entrenar  # noqa: E402
from src.utils import CULTIVO_MODEL  # noqa: E402

if __name__ == "__main__":
    m = entrenar(CSV_DISTRITOS, CULTIVO_MODEL)
    print(json.dumps({k: m[k] for k in ("clases", "modelos", "departamentos_prueba")}, ensure_ascii=False))
    for k, v in m["validacion_cruzada"].items():
        print(f"{k:20s} CV top-3={v['acierto_top3']:.3f}  prueba top-3={m['prueba'][k]['acierto_top3']:.3f}")
