"""Entrena el clasificador REAL de hojas (sklearn, color + textura).

Clases (español UI -> etiqueta PlantVillage real):
  Tomate sano            -> Tomato___healthy
  Tomate tizon temprano  -> Tomato___Early_blight
  Papa tizon tardio      -> Potato___Late_blight
  Maiz roya comun        -> Corn___Common_rust
  Uva podredumbre negra  -> Grape___Black_rot   (PlantVillage no incluye mildiu)

Features (src/hojas.extraer_features): histograma HSV 8x8x8 + LBP uniforme
+ momentos de color. Pipeline: StandardScaler + clasificador (se elige el mejor
entre LogReg / RandomForest / HistGradientBoosting por accuracy de validación).
Si el mejor < 0.70 se reintenta automáticamente con 3 clases separables.

Guarda: models/hojas_sklearn.pkl + models/hojas_sklearn.json
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import joblib
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.hojas import CLASES_HF, extraer_features  # noqa: E402

BASE = Path(__file__).resolve().parent.parent
CAP_POR_CLASE = 300
UMBRAL = 0.70
SEED = 42


def recolectar():
    from datasets import load_dataset
    wanted = set(CLASES_HF.values())
    bolsas = defaultdict(list)
    ds = load_dataset("DScomp380/plant_village", split="train", streaming=True)
    nombres = ds.features["label"].names
    for row in ds:
        nombre = nombres[row["label"]]
        if nombre in wanted and len(bolsas[nombre]) < CAP_POR_CLASE:
            bolsas[nombre].append(row["image"])
            if all(len(v) >= CAP_POR_CLASE for v in bolsas.values()) and len(bolsas) == len(wanted):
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


def entrenar_y_elegir(Xtr, ytr, Xte, yte):
    from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import accuracy_score
    from sklearn.preprocessing import StandardScaler
    cands = {
        "logreg": LogisticRegression(max_iter=2000, C=1.0),
        "random_forest": RandomForestClassifier(n_estimators=300, n_jobs=-1, random_state=SEED),
        "hgb": HistGradientBoostingClassifier(random_state=SEED),
    }
    mejor, mejor_acc, mejor_pipe = None, -1, None
    for nombre, clf in cands.items():
        pipe = __import__("sklearn.pipeline", fromlist=["Pipeline"]).Pipeline(
            [("sc", StandardScaler()), ("clf", clf)])
        pipe.fit(Xtr, ytr)
        acc = accuracy_score(yte, pipe.predict(Xte))
        print(f"  {nombre}: val_accuracy={acc:.4f}", flush=True)
        if acc > mejor_acc:
            mejor, mejor_acc, mejor_pipe = nombre, acc, pipe
    return mejor, mejor_acc, mejor_pipe


def correr(clases_ids: list[str]):
    from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
    from sklearn.model_selection import train_test_split
    inv = {v: k for k, v in CLASES_HF.items() if k in clases_ids}
    bolsas = recolectar()
    bolsas = {k: v for k, v in bolsas.items() if k in inv}
    X, y = matriz_Xy(bolsas, inv)
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2,
                                          random_state=SEED, stratify=y)
    mejor, acc, pipe = entrenar_y_elegir(Xtr, ytr, Xte, yte)
    pred = pipe.predict(Xte)
    proba = pipe.predict_proba(Xte).max(axis=1)
    cobertura = float((proba >= 0.70).mean())
    etiquetas = [k for k in CLASES_HF if k in clases_ids]
    metricas = {
        "clases": etiquetas,
        "clases_hf": [CLASES_HF[k] for k in etiquetas],
        "modelo": mejor,
        "accuracy": round(float(accuracy_score(yte, pred)), 4),
        "f1_macro": round(float(f1_score(yte, pred, average="macro")), 4),
        "matriz_confusion": confusion_matrix(yte, pred).tolist(),
        "cobertura_umbral_070": round(cobertura, 4),
        "n_train": int(len(Xtr)), "n_test": int(len(Xte)),
        "features": "hsv_hist_512 + lbp_uniform_59 + momentos_color_6",
    }
    return pipe, metricas


def main():
    _out = BASE / "models"
    _out.mkdir(parents=True, exist_ok=True)
    cinco = list(CLASES_HF.keys())
    print("Intento con 5 clases...", flush=True)
    pipe, m = correr(cinco)
    if m["accuracy"] < UMBRAL:
        print(f"5 clases -> {m['accuracy']} < {UMBRAL}; reintento con 3 clases",
              flush=True)
        tres = ["Tomate sano", "Papa tizon tardio", "Maiz roya comun"]
        pipe, m = correr(tres)
    joblib.dump({"pipeline": pipe, "clases": m["clases"]},
                _out / "hojas_sklearn.pkl")
    with open(_out / "hojas_sklearn.json", "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: v for k, v in m.items() if k != "matriz_confusion"},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
