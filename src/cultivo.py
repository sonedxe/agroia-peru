"""Módulo 1 — Predicción: recomienda cultivo según suelo y clima.

Datos reales: Crop Recommendation dataset (Figshare/Kaggle, CC BY 4.0, origen India),
ver scripts/descargar_cultivo.py. Features: N, P, K, temperature, humidity, ph, rainfall.

Evaluación honesta:
  1. Se separa un 20% de prueba estratificado que no se usa para elegir nada.
  2. Con el 80% restante, validación cruzada estratificada compara regresión
     logística, Random Forest y HistGradientBoosting; se elige el de mayor F1 macro.
  3. Se mide la calibración de la confianza (ECE) con predicciones fuera de pliegue
     del entrenamiento y se usa la versión calibrada (sigmoid) solo si reduce el
     error, porque la app usa umbrales 0.50/0.70. La prueba solo se usa para reportar.
Se guardan los rangos de entrenamiento para avisar cuando una entrada está fuera.
Interfaz: entrenar() / predecir() / evaluar().
"""
from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.model_selection import (StratifiedKFold, cross_val_predict, cross_val_score,
                                     train_test_split)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from src.utils import NOMBRES_CULTIVO

FEATURES = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]
TARGET = "label"
NOMBRE_VARIABLE = {"N": "nitrógeno", "P": "fósforo", "K": "potasio", "temperature": "temperatura",
                   "humidity": "humedad", "ph": "pH", "rainfall": "lluvia"}


def cargar_datos(csv_path: str | Path) -> pd.DataFrame:
    df = pd.read_csv(csv_path)
    faltan = [c for c in FEATURES + [TARGET] if c not in df.columns]
    if faltan:
        raise ValueError(f"Columnas faltantes en {csv_path}: {faltan}")
    return df.dropna(subset=FEATURES + [TARGET]).reset_index(drop=True)


def _candidatos(random_state: int) -> dict:
    return {
        "logistic_regression": Pipeline([("sc", StandardScaler()),
                                         ("clf", LogisticRegression(max_iter=3000))]),
        "random_forest": RandomForestClassifier(n_estimators=300, random_state=random_state, n_jobs=-1),
        "hist_gradient_boosting": HistGradientBoostingClassifier(random_state=random_state),
    }


def ece(y_true, proba: np.ndarray, clases, bins: int = 10) -> float:
    """Expected calibration error of the top-1 confidence."""
    conf = proba.max(axis=1)
    acierto = np.asarray(clases)[proba.argmax(axis=1)] == np.asarray(y_true)
    bordes = np.linspace(0, 1, bins + 1)
    total = 0.0
    for lo, hi in zip(bordes[:-1], bordes[1:]):
        m = (conf > lo) & (conf <= hi)
        if m.any():
            total += m.mean() * abs(acierto[m].mean() - conf[m].mean())
    return float(total)


def entrenar(csv_path: str | Path, destino: str | Path, test_size: float = 0.2,
             random_state: int = 42, n_splits: int = 5) -> dict:
    df = cargar_datos(csv_path)
    X, y = df[FEATURES], df[TARGET]
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=test_size,
                                          random_state=random_state, stratify=y)
    cv = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=random_state)
    candidatos = _candidatos(random_state)

    metricas: dict = {"validacion_cruzada": {"n": int(len(Xtr)), "folds": n_splits, "modelos": {}}}
    ajustados = {}
    for nombre, modelo in candidatos.items():
        s = cross_val_score(modelo, Xtr, ytr, cv=cv, scoring="f1_macro", n_jobs=-1)
        metricas["validacion_cruzada"]["modelos"][nombre] = {
            "f1_media": round(float(s.mean()), 4), "f1_std": round(float(s.std()), 4)}
        ajustados[nombre] = clone(modelo).fit(Xtr, ytr)
        pred = ajustados[nombre].predict(Xte)
        metricas[nombre] = {"accuracy": round(float(accuracy_score(yte, pred)), 4),
                            "f1_macro": round(float(f1_score(yte, pred, average="macro")), 4)}
    elegido = max(metricas["validacion_cruzada"]["modelos"],
                  key=lambda k: metricas["validacion_cruzada"]["modelos"][k]["f1_media"])

    # Calibration decision on out-of-fold training predictions (test stays untouched).
    clases_cv = sorted(ytr.unique().tolist())
    cal_interno = StratifiedKFold(n_splits=3, shuffle=True, random_state=random_state)
    oof_sin = cross_val_predict(clone(candidatos[elegido]), Xtr, ytr, cv=cv,
                                method="predict_proba", n_jobs=-1)
    oof_con = cross_val_predict(CalibratedClassifierCV(clone(candidatos[elegido]), method="sigmoid",
                                                       cv=cal_interno),
                                Xtr, ytr, cv=cv, method="predict_proba", n_jobs=-1)
    ece_cv_sin = ece(ytr, oof_sin, clases_cv)
    ece_cv_con = ece(ytr, oof_con, clases_cv)
    usa_cal = ece_cv_con < ece_cv_sin
    final = (CalibratedClassifierCV(clone(candidatos[elegido]), method="sigmoid", cv=cal_interno)
             .fit(Xtr, ytr) if usa_cal else ajustados[elegido])
    ece_prueba = ece(yte, final.predict_proba(Xte), final.classes_)

    clases = sorted(y.unique().tolist())
    imp = permutation_importance(final, Xte, yte, scoring="f1_macro", n_repeats=5,
                                 random_state=random_state, n_jobs=-1)
    metricas.update({
        "modelo": elegido,
        "calibracion": {"ece_cv_sin_calibrar": round(ece_cv_sin, 4),
                        "ece_cv_calibrado": round(ece_cv_con, 4),
                        "usa_calibracion": bool(usa_cal), "metodo": "sigmoid",
                        "ece_prueba": round(ece_prueba, 4)},
        "clases": clases,
        "n_train": int(len(Xtr)), "n_test": int(len(Xte)),
        "matriz_confusion": confusion_matrix(yte, final.predict(Xte), labels=clases).tolist(),
        "importancia_variables": {f: round(float(v), 4) for f, v in zip(FEATURES, imp.importances_mean)},
        "rangos": {f: [round(float(X[f].min()), 2), round(float(X[f].max()), 2)] for f in FEATURES},
    })

    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"modelo": final, "features": FEATURES, "clases": clases,
                 "rangos": metricas["rangos"]}, destino)
    with open(destino.with_suffix(".json"), "w", encoding="utf-8") as f:
        json.dump(metricas, f, ensure_ascii=False, indent=2)
    return metricas


def _cargar_modelo(modelo_path: str | Path):
    bundle = joblib.load(modelo_path)
    return bundle["modelo"], bundle["features"], bundle.get("rangos", {})


def _item(c: str, p: float) -> dict:
    return {"cultivo": c, "nombre": NOMBRES_CULTIVO.get(c, c), "prob": round(float(p), 4)}


def predecir(valores: dict, modelo_path: str | Path) -> dict:
    """valores: dict con las 7 features. Retorna cultivo, top-3, ranking y advertencias."""
    modelo, features, rangos = _cargar_modelo(modelo_path)
    try:
        fila = pd.DataFrame([[float(valores[f]) for f in features]], columns=features)
    except KeyError as e:
        raise ValueError(f"Falta la variable de entrada: {e}") from e
    proba = modelo.predict_proba(fila)[0]
    orden = sorted(zip(modelo.classes_, proba), key=lambda t: t[1], reverse=True)
    top, p_top = str(orden[0][0]), float(orden[0][1])
    fuera = [{"variable": f, "valor": float(valores[f]), "min": rangos[f][0], "max": rangos[f][1]}
             for f in features if f in rangos and not rangos[f][0] <= float(valores[f]) <= rangos[f][1]]
    avisos = []
    if p_top < 0.50:
        avisos.append("Confianza baja (<0.50): úselo como orientación y consulte a un técnico.")
    if fuera:
        nombres = ", ".join(NOMBRE_VARIABLE[f["variable"]] for f in fuera)
        avisos.append(f"Valores fuera del rango de los datos de entrenamiento ({nombres}): "
                      "el modelo está extrapolando; tómelo con cautela.")
    return {
        "cultivo": top,
        "nombre": NOMBRES_CULTIVO.get(top, top),
        "confianza": round(p_top, 4),
        "top3": [_item(str(c), p) for c, p in orden[:3]],
        "ranking": [_item(str(c), p) for c, p in orden],
        "fuera_de_rango": fuera,
        "advertencia": " ".join(avisos),
    }


def evaluar(csv_path: str | Path, modelo_path: str | Path) -> dict:
    df = cargar_datos(csv_path)
    modelo, _, _ = _cargar_modelo(modelo_path)
    pred = modelo.predict(df[FEATURES])
    return {
        "accuracy": round(float(accuracy_score(df[TARGET], pred)), 4),
        "f1_macro": round(float(f1_score(df[TARGET], pred, average="macro")), 4),
    }
