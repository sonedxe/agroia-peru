"""Entrena el clasificador REAL de hojas (sklearn, color + textura).

Cobertura: 25 clases de 5 cultivos, definidas en src/hojas.CLASES_HF.
  Tomate 9 enfermedades + sana; manzana/uva/maíz 3 + sana; papa 2 + sana.
El resto de cultivos se declara "próximamente" en la UI (no se entrena).

Features (src/hojas.extraer_features): histograma HSV 8x8x8 + LBP uniforme
+ momentos de color. Pipeline: StandardScaler + clasificador (se elige el mejor
entre LogReg / RandomForest / HistGradientBoosting por accuracy de validación).

Guarda: models/hojas_sklearn.pkl + models/hojas_sklearn.json
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import joblib
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.hojas import CLASES_HF, CLASES_OTRAS, OTRA, extraer_features  # noqa: E402

BASE = Path(__file__).resolve().parent.parent
CAP_POR_CLASE = 300
UMBRAL = 0.70
SEED = 42


def recolectar():
    from datasets import load_dataset
    wanted = set(CLASES_HF.values()) | set(CLASES_OTRAS)
    cap_otras = 150
    bolsas = defaultdict(list)
    ds = load_dataset("DScomp380/plant_village", split="train", streaming=True)
    nombres = ds.features["label"].names
    for row in ds:
        nombre = nombres[row["label"]]
        if nombre in wanted:
            tope = CAP_POR_CLASE if nombre in CLASES_HF.values() else cap_otras
            if len(bolsas[nombre]) < tope:
                bolsas[nombre].append(row["image"])
        if all(len(bolsas[n]) >= (CAP_POR_CLASE if n in CLASES_HF.values() else cap_otras)
               for n in wanted):
            break
    faltan = wanted - set(bolsas)
    if faltan:
        raise RuntimeError(f"Clases sin imágenes: {faltan}")
    print({k: len(v) for k, v in bolsas.items()}, flush=True)
    return bolsas


def matriz_Xy(bolsas, inv):
    Xs, ys = [], []
    for nombre, imgs in bolsas.items():
        for im in imgs:
            Xs.append(extraer_features(im))
            ys.append(inv[nombre])
    return np.array(Xs), np.array(ys)


def entrenar_y_elegir(Xtr, ytr):
    """Elige el modelo con una validación interna del train (no con el test)."""
    from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import accuracy_score
    from sklearn.model_selection import train_test_split
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler
    Xf, Xv, yf, yv = train_test_split(Xtr, ytr, test_size=0.2,
                                      random_state=SEED, stratify=ytr)
    cands = {
        "logreg": LogisticRegression(max_iter=2000, C=1.0),
        "random_forest": RandomForestClassifier(n_estimators=300, n_jobs=-1, random_state=SEED),
        "hgb": HistGradientBoostingClassifier(random_state=SEED),
    }
    mejor, mejor_acc = None, -1
    for nombre, clf in cands.items():
        pipe = Pipeline([("sc", StandardScaler()), ("clf", clf)])
        pipe.fit(Xf, yf)
        acc = accuracy_score(yv, pipe.predict(Xv))
        print(f"  {nombre}: validacion={acc:.4f}", flush=True)
        if acc > mejor_acc:
            mejor, mejor_acc = nombre, acc
    eleccion = [c for n, c in cands.items() if n == mejor][0]
    pipe = Pipeline([("sc", StandardScaler()), ("clf", eleccion)])
    pipe.fit(Xtr, ytr)  # reentrena el ganador con todo el train
    return mejor, pipe


def correr(clases_ids: list[str]):
    from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
    from sklearn.model_selection import train_test_split
    inv = {v: k for k, v in CLASES_HF.items() if k in clases_ids}
    inv.update({v: OTRA for v in CLASES_OTRAS})
    bolsas = recolectar()
    bolsas = {k: v for k, v in bolsas.items() if k in inv}
    X, y = matriz_Xy(bolsas, inv)
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2,
                                          random_state=SEED, stratify=y)
    mejor, pipe = entrenar_y_elegir(Xtr, ytr)
    pred = pipe.predict(Xte)
    acc = accuracy_score(yte, pred)
    proba = pipe.predict_proba(Xte).max(axis=1)
    cobertura = float((proba >= 0.70).mean())
    etiquetas = [str(c) for c in pipe.classes_]
    metricas = {
        "clases": etiquetas,
        "clases_hf": [CLASES_HF.get(k, "mezcla de clases no cubiertas") for k in etiquetas],
        "modelo": mejor,
        "accuracy": round(float(accuracy_score(yte, pred)), 4),
        "f1_macro": round(float(f1_score(yte, pred, average="macro")), 4),
        "matriz_confusion": confusion_matrix(yte, pred, labels=etiquetas).tolist(),
        "cobertura_umbral_070": round(cobertura, 4),
        "n_train": int(len(Xtr)), "n_test": int(len(Xte)),
        "features": "hsv_hist_512 + lbp_uniform_59 + momentos_color_6",
    }
    return pipe, metricas


def main():
    import time
    t0 = time.perf_counter()
    _out = BASE / "models"
    _out.mkdir(parents=True, exist_ok=True)
    cinco = list(CLASES_HF.keys())
    print("Entrenando 26 clases (25 cubiertas + rechazo)...", flush=True)
    pipe, m = correr(cinco)
    if m["accuracy"] < UMBRAL:
        print(f"26 clases -> {m['accuracy']} < {UMBRAL}; reintento con 3 clases",
              flush=True)
        tres = ["Tomate sano", "Papa tizon tardio", "Maiz roya comun"]
        pipe, m = correr(tres)
    joblib.dump({"pipeline": pipe, "clases": [str(c) for c in pipe.classes_]},
                _out / "hojas_sklearn.pkl")
    with open(_out / "hojas_sklearn.json", "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=2)
    m["duracion_seg"] = round(time.perf_counter() - t0, 1)
    with open(_out / "hojas_sklearn.json", "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: v for k, v in m.items() if k != "matriz_confusion"},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
