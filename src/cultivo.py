"""Módulo 1 — Predicción: recomienda cultivo según suelo y clima.

Features: N, P, K, temperature, humidity, ph, rainfall.
Modelo principal: RandomForest. Baseline: LogisticRegression.
Interfaz: entrenar() / predecir() / evaluar().
"""
from __future__ import annotations

import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

FEATURES = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]
TARGET = "label"

# Procedencia verificable: subconjunto de 1,700 filas y 17 clases del
# Crop Recommendation Dataset (Kaggle, 2,200 filas, 22 clases, origen India).
# Se excluyeron 5 clases sin presencia agrícola relevante en Perú.
# Manifiesto con hashes: data/cultivo_manifest.json
FUENTE_DATOS = ("Crop Recommendation Dataset (Kaggle, origen India); "
                "subconjunto verificado de 1,700 filas y 17 clases "
                "(manifiesto: data/cultivo_manifest.json)")


def cargar_datos(csv_path: str | Path) -> pd.DataFrame:
    df = pd.read_csv(csv_path)
    faltan = [c for c in FEATURES + [TARGET] if c not in df.columns]
    if faltan:
        raise ValueError(f"Columnas faltantes en {csv_path}: {faltan}")
    return df.dropna(subset=FEATURES + [TARGET]).reset_index(drop=True)


def entrenar(csv_path: str | Path, destino: str | Path,
             test_size: float = 0.2, random_state: int = 42) -> dict:
    """Entrena RF vs LogReg, guarda el mejor (RF) y retorna métricas comparadas."""
    df = cargar_datos(csv_path)
    X, y = df[FEATURES], df[TARGET]
    Xtr, Xte, ytr, yte = train_test_split(
        X, y, test_size=test_size, random_state=random_state, stratify=y)

    rf = RandomForestClassifier(n_estimators=200, random_state=random_state, n_jobs=-1)
    lr = Pipeline([("sc", StandardScaler()),
                   ("clf", LogisticRegression(max_iter=2000))])
    rf.fit(Xtr, ytr)
    lr.fit(Xtr, ytr)

    metricas = {}
    for nombre, modelo in {"random_forest": rf, "logistic_regression": lr}.items():
        pred = modelo.predict(Xte)
        metricas[nombre] = {
            "accuracy": round(float(accuracy_score(yte, pred)), 4),
            "f1_macro": round(float(f1_score(yte, pred, average="macro")), 4),
        }
    metricas["clases"] = sorted(y.unique().tolist())
    metricas["fuente"] = FUENTE_DATOS
    metricas["n_train"] = int(len(Xtr))
    metricas["n_test"] = int(len(Xte))
    metricas["matriz_confusion"] = confusion_matrix(
        yte, rf.predict(Xte), labels=metricas["clases"]).tolist()
    metricas["importancia_variables"] = {
        f: round(float(v), 4)
        for f, v in zip(FEATURES, rf.feature_importances_)
    }

    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"modelo": rf, "features": FEATURES,
                 "clases": metricas["clases"]}, destino)
    with open(destino.with_suffix(".json"), "w", encoding="utf-8") as f:
        json.dump(metricas, f, ensure_ascii=False, indent=2)
    return metricas


def _cargar_modelo(modelo_path: str | Path):
    bundle = joblib.load(modelo_path)
    return bundle["modelo"], bundle["features"]


def predecir(valores: dict, modelo_path: str | Path) -> dict:
    """valores: dict con las 7 features. Retorna cultivo, probabilidades top-3 y advertencia."""
    modelo, features = _cargar_modelo(modelo_path)
    try:
        fila = [[float(valores[f]) for f in features]]
    except KeyError as e:
        raise ValueError(f"Falta la variable de entrada: {e}") from e
    proba = modelo.predict_proba(fila)[0]
    clases = list(modelo.classes_)
    orden = sorted(zip(clases, proba), key=lambda t: t[1], reverse=True)
    top, p_top = orden[0][0], float(orden[0][1])
    return {
        "cultivo": top,
        "confianza": round(p_top, 4),
        "top3": [{"cultivo": c, "prob": round(float(p), 4)} for c, p in orden[:3]],
        "advertencia": ("Confianza baja (<0.50): úselo como orientación y "
                        "consulte a un técnico." if p_top < 0.50 else ""),
    }


def evaluar(csv_path: str | Path, modelo_path: str | Path) -> dict:
    df = cargar_datos(csv_path)
    modelo, _ = _cargar_modelo(modelo_path)
    pred = modelo.predict(df[FEATURES])
    return {
        "accuracy": round(float(accuracy_score(df[TARGET], pred)), 4),
        "f1_macro": round(float(f1_score(df[TARGET], pred, average="macro")), 4),
    }
