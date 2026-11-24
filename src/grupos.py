"""Módulo 4 — Clustering: agrupa PRODUCTOS por comportamiento de precios.

Problema propio (distinto de pronosticar): ¿qué productos se comportan parecido
en volatilidad, estacionalidad y tendencia? Sirve para hablar de riesgo.
Features derivadas de cada serie mensual:
  media, desviación, cv (volatilidad), pendiente de tendencia normalizada,
  fuerza estacional, crecimiento anual medio.
Técnica: StandardScaler + K-Means, PCA a 2D para visualizar.
Interfaz: entrenar() / predecir() / evaluar().
"""
from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler


def features_de_serie(serie: pd.Series) -> dict:
    y = np.asarray(serie.values, dtype=float)
    x = np.arange(len(y))
    pendiente = float(np.polyfit(x, y, 1)[0]) if len(y) > 1 else 0.0
    media = float(np.mean(y))
    desv = float(np.std(y))
    # Fuerza estacional: dispersión de las medias mensuales / dispersión global
    idx = pd.DatetimeIndex(serie.index)
    medias_mes = [y[idx.month == m].mean() for m in range(1, 13)
                  if (idx.month == m).any()]
    fuerza_est = float(np.std(medias_mes) / (desv + 1e-9))
    # Crecimiento anual medio (retorno log aprox.)
    if len(y) >= 13:
        crec = float(np.mean([(y[i] - y[i - 12]) / max(y[i - 12], 1e-9)
                              for i in range(12, len(y))]) * 100)
    else:
        crec = 0.0
    return {"media": media, "desv": desv,
            "cv_volatilidad": float(desv / (abs(media) + 1e-9)),
            "pendiente_norm": float(pendiente / (abs(media) + 1e-9) * 100),
            "fuerza_estacional": fuerza_est,
            "crec_anual_pct": crec}


def tabla_features(csv_path: str | Path) -> pd.DataFrame:
    df = pd.read_csv(csv_path, parse_dates=["fecha"])
    filas = []
    for prod, g in df.groupby("producto"):
        g = g.sort_values("fecha").set_index("fecha")["precio"].asfreq("MS")
        g = g.interpolate(limit_direction="both")
        f = features_de_serie(g)
        f["producto"] = prod
        filas.append(f)
    return pd.DataFrame(filas).set_index("producto")


FEATURE_COLS = ["media", "desv", "cv_volatilidad", "pendiente_norm",
                "fuerza_estacional", "crec_anual_pct"]


def entrenar(csv_path: str | Path, destino: str | Path,
             k: int = 3, random_state: int = 42) -> dict:
    tabla = tabla_features(csv_path)
    X = tabla[FEATURE_COLS].values
    scaler = StandardScaler()
    Xs = scaler.fit_transform(X)
    km = KMeans(n_clusters=min(k, len(tabla)), n_init=10, random_state=random_state)
    labels = km.fit_predict(Xs)
    pca = PCA(n_components=2, random_state=random_state)
    pts = pca.fit_transform(Xs)

    sil = float(silhouette_score(Xs, labels)) if len(set(labels)) > 1 else 0.0
    # Curva del codo k=1..min(6,n)
    codo = {}
    for kk in range(1, min(6, len(tabla)) + 1):
        m = KMeans(n_clusters=kk, n_init=10, random_state=random_state).fit(Xs)
        codo[str(kk)] = round(float(m.inertia_), 2)

    grupos = {}
    for prod, lab in zip(tabla.index.tolist(), labels.tolist()):
        grupos.setdefault(int(lab), []).append(prod)

    metricas = {"k": int(min(k, len(tabla))), "silhouette": round(sil, 4),
                "codo_inercia": codo, "grupos": grupos,
                "productos": tabla.index.tolist(),
                "pca": {p: [round(float(a), 3), round(float(b), 3)]
                        for p, (a, b) in zip(tabla.index.tolist(), pts)}}

    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"scaler": scaler, "kmeans": km, "pca": pca,
                 "feature_cols": FEATURE_COLS, "tabla": tabla}, destino)
    with open(destino.with_suffix(".json"), "w", encoding="utf-8") as f:
        json.dump(metricas, f, ensure_ascii=False, indent=2)
    return metricas


def predecir(fila_features: dict, modelo_path: str | Path) -> dict:
    bundle = joblib.load(modelo_path)
    X = np.array([[fila_features[c] for c in bundle["feature_cols"]]], dtype=float)
    Xs = bundle["scaler"].transform(X)
    lab = int(bundle["kmeans"].predict(Xs)[0])
    p2 = bundle["pca"].transform(Xs)[0]
    return {"grupo": lab, "pca": [round(float(p2[0]), 3), round(float(p2[1]), 3)]}


def evaluar(modelo_path: str | Path) -> dict:
    bundle = joblib.load(modelo_path)
    Xs = bundle["scaler"].transform(bundle["tabla"][bundle["feature_cols"]].values)
    labels = bundle["kmeans"].labels_
    return {"silhouette": round(float(silhouette_score(Xs, labels)), 4)
            if len(set(labels)) > 1 else 0.0,
            "inercia": round(float(bundle["kmeans"].inertia_), 2)}


INTERPRETACION = """
Guía de lectura de los grupos (se redacta con los datos reales tras entrenar):
- Grupo de **precio estable**: CV bajo y fuerza estacional baja → menor riesgo comercial.
- Grupo **estacional**: fuerza estacional alta → conviene programar la venta fuera del pico de oferta.
- Grupo **volátil / al alza**: CV alto o pendiente positiva fuerte → mayor riesgo y mayor oportunidad; exige seguimiento mensual.
"""
