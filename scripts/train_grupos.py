"""Train the price-behaviour clustering and print the chosen grouping."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.grupos import entrenar  # noqa: E402
from src.utils import GRUPOS_MODEL  # noqa: E402

BASE = Path(__file__).resolve().parent.parent

if __name__ == "__main__":
    m = entrenar(BASE / "data" / "precios_midagri.csv", GRUPOS_MODEL)
    print(f"usa {m['algoritmo']} con k={m['k']} (silhouette {m['silhouette']})")
    for k, d in m["comparacion"].items():
        print(f"  k={k}: " + "  ".join(f"{a}={s if s is not None else 'descartado (grupo de 1)'}"
                                        for a, s in d.items()))
    for g, prods in m["grupos"].items():
        print(f"  grupo {g}: {', '.join(prods)}")
