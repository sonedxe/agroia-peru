"""Verificación de coherencia dato → modelo → métricas → documentación.

Falla (exit 1) si el CSV no coincide con su manifiesto, si el modelo no
corresponde a las clases del CSV o si las métricas publicadas no se
reproducen desde los artefactos.

Uso:  .venv/bin/python scripts/verificar_coherencia.py
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

OK = []
FAIL = []


def check(nombre: str, cond: bool, detalle: str = "") -> None:
    (OK if cond else FAIL).append(nombre)
    print(("PASS " if cond else "FAIL ") + nombre + ((" · " + detalle) if detalle else ""))


def main() -> int:
    man = json.loads((BASE / "data" / "cultivo_manifest.json").read_text(encoding="utf-8"))
    csv = BASE / "data" / "cultivo_recomendacion.csv"
    raw = csv.read_bytes()
    check("manifiesto: md5 del CSV", hashlib.md5(raw).hexdigest() == man["md5"])
    df = pd.read_csv(csv)
    check("manifiesto: filas", len(df) == man["filas"], f"{len(df)}")
    check("manifiesto: clases", sorted(df.label.unique().tolist()) == man["clases"])

    bundle = joblib.load(BASE / "models" / "rf_cultivo.pkl")
    met = json.loads((BASE / "models" / "rf_cultivo.json").read_text(encoding="utf-8"))
    check("modelo: clases == CSV", sorted(bundle["clases"]) == sorted(df.label.unique()))
    check("modelo: features", bundle["features"] == ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"])
    check("métricas: clases == modelo", met["clases"] == sorted(bundle["clases"]))
    check("métricas: n_train+n_test == filas", met["n_train"] + met["n_test"] == len(df))
    check("métricas: md5 declarado", met.get("data_md5") == man["md5"])

    Xtr, Xte, ytr, yte = train_test_split(
        df[bundle["features"]], df["label"], test_size=0.2,
        random_state=42, stratify=df["label"])
    pred = bundle["modelo"].predict(Xte)
    acc = round(float(accuracy_score(yte, pred)), 4)
    check("métricas: accuracy test reproducible", abs(acc - met["random_forest"]["accuracy"]) < 1e-9, f"{acc}")
    full = round(float((bundle["modelo"].predict(df[bundle["features"]]) == df["label"]).mean()), 4)
    check("modelo: accuracy sobre todo el CSV", full == 1.0, f"{full}")

    # Imágenes
    hb = joblib.load(BASE / "models" / "hojas_sklearn.pkl")
    hm = json.loads((BASE / "models" / "hojas_sklearn.json").read_text(encoding="utf-8"))
    check("hojas: clases pkl == JSON", [str(c) for c in hb["clases"]] == hm["clases"])
    C = np.array(hm["matriz_confusion"])
    check("hojas: matriz cuadrada", C.shape == (len(hm["clases"]), len(hm["clases"])))
    if C.size:
        acc_h = round(float(np.trace(C) / C.sum()), 4)
        check("hojas: accuracy = traza/total", abs(acc_h - hm["accuracy"]) <= 5e-4, f"{acc_h}")

    # Clustering
    kb = joblib.load(BASE / "models" / "kmeans_grupos.pkl")
    km = json.loads((BASE / "models" / "kmeans_grupos.json").read_text(encoding="utf-8"))
    check("grupos: k coincide", int(kb["kmeans"].n_clusters) == int(km["k"]))
    check("grupos: productos completos",
          sorted(sum(km["grupos"].values(), [])) == sorted(kb["tabla"].index.tolist()))

    # Precios
    pm = json.loads((BASE / "models" / "precios_metricas.json").read_text(encoding="utf-8"))
    check("precios: 15 productos", len(pm) == 15)
    check("precios: métricas MAE", all("mae" in v["sarima"] and "mae" in v["baseline"]
                                       for v in pm.values()))
    ganadores = sum(1 for v in pm.values() if v["sarima"]["mae"] < v["baseline"]["mae"])
    check("precios: ganadores declarados", ganadores == 14, f"{ganadores}/15")

    print(f"\n{len(OK)} PASS · {len(FAIL)} FAIL")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
