"""Módulo 4 — Clustering: agrupa PRODUCTOS por comportamiento de su precio.

Problema propio (distinto de pronosticar): ¿qué productos se comportan parecido
en riesgo? Datos reales: precios mensuales MIDAGRI SISAP (data/precios_midagri.csv).

Medidas por producto, todas independientes del nivel de precio (un producto caro
y uno barato con el mismo comportamiento quedan juntos):
  - volatilidad_mensual: desviación de los cambios mes a mes (log), en %.
  - fuerza_estacional: STL sobre log(precio); 0 = sin temporada, 1 = todo es temporada.
  - tendencia_anual_pct: crecimiento anual medio de la tendencia log-lineal, en %.
  - saltos_pct: % de meses con un cambio de ±20% o más (shocks tipo El Niño).

Técnica: StandardScaler; se comparan K-Means y jerárquico (Ward) para k=2..6 y se
usa la combinación con mayor silhouette. PCA a 2D solo para el mapa.
Todo se guarda en JSON (sin pickle). Interfaz: entrenar() / predecir() / evaluar().
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import AgglomerativeClustering, KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

FEATURE_COLS = ["volatilidad_mensual", "fuerza_estacional", "tendencia_anual_pct", "saltos_pct"]
K_CANDIDATOS = range(2, 7)
ALGORITMOS = ("kmeans", "jerarquico")
UMBRAL_SALTO = np.log(1.2)
MIN_MESES = 24  # STL con period=12 necesita al menos dos ciclos
TOLERANCIA_SIL = 0.01  # empate técnico: se prefiere el k más chico (parsimonia)


def features_de_serie(serie: pd.Series) -> dict:
    from statsmodels.tsa.seasonal import STL

    valores = np.asarray(serie.values, dtype=float)
    if len(valores) < MIN_MESES:
        raise ValueError(f"Se requieren al menos {MIN_MESES} meses de precios")
    if not np.all(np.isfinite(valores)) or np.any(valores <= 0):
        raise ValueError("Los precios deben ser positivos y numéricos")
    y = np.log(valores)
    r = np.diff(y)
    stl = STL(pd.Series(y, index=serie.index), period=12, robust=True).fit()
    var_resto = np.var(stl.resid)
    fuerza = max(0.0, 1.0 - var_resto / (np.var(stl.seasonal + stl.resid) + 1e-12))
    pendiente_anual = np.polyfit(np.arange(len(y)) / 12.0, y, 1)[0]
    return {"volatilidad_mensual": float(np.std(r) * 100),
            "fuerza_estacional": float(fuerza),
            "tendencia_anual_pct": float((np.exp(pendiente_anual) - 1) * 100),
            "saltos_pct": float(np.mean(np.abs(r) > UMBRAL_SALTO) * 100)}


def tabla_features(csv_path: str | Path) -> pd.DataFrame:
    df = pd.read_csv(csv_path, parse_dates=["fecha"])
    filas = []
    for prod, g in df.groupby("producto"):
        g = g.sort_values("fecha").set_index("fecha")["precio"].asfreq("MS")
        try:
            f = features_de_serie(g.interpolate(limit_direction="both"))
        except ValueError as e:
            raise ValueError(f"{prod}: {e}") from e
        f["producto"] = prod
        filas.append(f)
    return pd.DataFrame(filas).set_index("producto")[FEATURE_COLS]


def _agrupar(algoritmo: str, k: int, Xs: np.ndarray, random_state: int) -> np.ndarray:
    if algoritmo == "kmeans":
        return KMeans(n_clusters=k, n_init=10, random_state=random_state).fit_predict(Xs)
    return AgglomerativeClustering(n_clusters=k, linkage="ward").fit_predict(Xs)


def seleccionar(Xs: np.ndarray, random_state: int = 42) -> dict:
    """Compara algoritmos y k por silhouette.

    Se descartan soluciones con algún grupo de un solo producto (un caso atípico no
    es un comportamiento compartido; su silhouette se reporta como None) y, entre las
    que quedan a TOLERANCIA_SIL del mejor silhouette, se elige el k más chico.
    """
    comparacion, candidatos = {}, []
    for k in K_CANDIDATOS:
        if k >= len(Xs):
            break
        comparacion[str(k)] = {}
        for alg in ALGORITMOS:
            labels = _agrupar(alg, k, Xs, random_state)
            if np.bincount(labels).min() < 2:
                comparacion[str(k)][alg] = None
                continue
            sil = float(silhouette_score(Xs, labels))
            comparacion[str(k)][alg] = round(sil, 4)
            candidatos.append((sil, k, alg, labels))
    if not candidatos:
        raise ValueError("Ninguna agrupación sin grupos de un solo producto")
    mejor = max(c[0] for c in candidatos)
    sil, k, alg, labels = min((c for c in candidatos if c[0] >= mejor - TOLERANCIA_SIL),
                              key=lambda c: (c[1], -c[0]))
    return {"silhouette": sil, "k": k, "algoritmo": alg, "labels": labels,
            "comparacion": comparacion}


def entrenar(csv_path: str | Path, destino: str | Path, random_state: int = 42) -> dict:
    tabla = tabla_features(csv_path)
    scaler = StandardScaler().fit(tabla.values)
    Xs = scaler.transform(tabla.values)
    n = len(tabla)

    sel = seleccionar(Xs, random_state)
    sil, algoritmo, k, labels = sel["silhouette"], sel["algoritmo"], sel["k"], sel["labels"]
    comparacion = sel["comparacion"]

    # Renumber groups 0..k-1 by order of first appearance (stable ids).
    mapa = {old: new for new, old in enumerate(dict.fromkeys(labels.tolist()))}
    labels = np.array([mapa[x] for x in labels])
    centroides = [Xs[labels == g].mean(axis=0).tolist() for g in range(k)]

    codo = {str(kk): round(float(KMeans(n_clusters=kk, n_init=10, random_state=random_state)
                                 .fit(Xs).inertia_), 2)
            for kk in range(1, min(6, n) + 1)}
    pca = PCA(n_components=2, random_state=random_state).fit(Xs)
    pts = pca.transform(Xs)
    productos = tabla.index.tolist()
    grupos: dict[str, list[str]] = {}
    for prod, lab in zip(productos, labels.tolist()):
        grupos.setdefault(str(lab), []).append(prod)

    metricas = {
        "algoritmo": algoritmo, "k": int(k), "silhouette": round(sil, 4),
        "comparacion": comparacion, "codo_inercia": codo, "grupos": grupos,
        "productos": productos, "features": FEATURE_COLS,
        "pca": {p: [round(float(a), 3), round(float(b), 3)] for p, (a, b) in zip(productos, pts)},
        "pca_varianza_explicada": [round(float(v), 3) for v in pca.explained_variance_ratio_],
        "tabla": {p: {c: round(float(tabla.loc[p, c]), 4) for c in FEATURE_COLS} for p in productos},
        "modelo": {"scaler_media": scaler.mean_.tolist(), "scaler_escala": scaler.scale_.tolist(),
                   "centroides": centroides, "pca_componentes": pca.components_.tolist(),
                   "pca_media": pca.mean_.tolist()},
    }
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(metricas, ensure_ascii=False, indent=2), encoding="utf-8")
    return metricas


def predecir(fila_features: dict, modelo_path: str | Path) -> dict:
    """Asigna un producto (sus medidas) al grupo con centroide más cercano."""
    m = json.loads(Path(modelo_path).read_text(encoding="utf-8"))
    mod = m["modelo"]
    x = np.array([fila_features[c] for c in m["features"]], dtype=float)
    xs = (x - np.array(mod["scaler_media"])) / np.array(mod["scaler_escala"])
    dist = np.linalg.norm(np.array(mod["centroides"]) - xs, axis=1)
    p2 = (xs - np.array(mod["pca_media"])) @ np.array(mod["pca_componentes"]).T
    return {"grupo": int(np.argmin(dist)), "pca": [round(float(p2[0]), 3), round(float(p2[1]), 3)]}


def evaluar(modelo_path: str | Path) -> dict:
    m = json.loads(Path(modelo_path).read_text(encoding="utf-8"))
    mod = m["modelo"]
    X = np.array([[m["tabla"][p][c] for c in m["features"]] for p in m["productos"]])
    Xs = (X - np.array(mod["scaler_media"])) / np.array(mod["scaler_escala"])
    grupo_de = {p: int(g) for g, ps in m["grupos"].items() for p in ps}
    labels = [grupo_de[p] for p in m["productos"]]
    return {"silhouette": round(float(silhouette_score(Xs, labels)), 4), "k": m["k"],
            "algoritmo": m["algoritmo"]}


INTERPRETACION = """
Guía de lectura de los grupos:
- **Riesgo bajo**: el precio cambia poco de un mes a otro y casi no tiene saltos bruscos.
- **Riesgo medio**: se mueve más; si la temporada pesa, conviene programar la venta fuera del pico de oferta.
- **Riesgo alto**: cambios mensuales grandes y saltos frecuentes (eventos como El Niño); exige seguimiento.
"""
