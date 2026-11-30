"""Módulo 4 — Clustering: herramienta REAL de riesgo comercial por producto.

Problema real: ¿vendo ya, espero o fracciono? Agrupa PRODUCTOS por
volatilidad, estacionalidad y tendencia, y emite por producto:
semáforo de riesgo + peor caída histórica + ventana de venta + acción.
Features por serie mensual: media, desviación, cv, pendiente normalizada,
fuerza estacional, crecimiento anual, drawdown máximo, VaR5 de retornos,
probabilidad de caída mensual >10%.
Técnica: StandardScaler + K-Means (k auto por silhouette) + PCA 2D.
Interfaz: entrenar() / predecir() / evaluar() / riesgo_producto()."""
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
    idx = pd.DatetimeIndex(serie.index)
    medias_mes = [y[idx.month == m].mean() for m in range(1, 13)
                  if (idx.month == m).any()]
    fuerza_est = float(np.std(medias_mes) / (desv + 1e-9))
    if len(y) >= 13:
        crec = float(np.mean([(y[i] - y[i - 12]) / max(y[i - 12], 1e-9)
                              for i in range(12, len(y))]) * 100)
    else:
        crec = 0.0
    # --- riesgo real ---
    # drawdown máximo: peor caída desde un pico
    pico = y[0]
    dd_max = 0.0
    dd_pico_fecha = idx[0]
    dd_valle_fecha = idx[0]
    pico_fecha = idx[0]
    for i, v in enumerate(y):
        if v > pico:
            pico = v
            pico_fecha = idx[i]
        caida = (v - pico) / max(pico, 1e-9)
        if caida < dd_max:
            dd_max = caida
            dd_pico_fecha = pico_fecha
            dd_valle_fecha = idx[i]
    # retornos mensuales
    ret = np.diff(y) / np.maximum(y[:-1], 1e-9)
    var5 = float(np.percentile(ret, 5)) if len(ret) else 0.0
    p_caida10 = float((ret < -0.10).mean()) if len(ret) else 0.0
    # mejor / peor mes estacional
    mes_top, mes_bot = None, None
    if len(medias_mes) == 12:
        mes_top = int(np.argmax(medias_mes)) + 1
        mes_bot = int(np.argmin(medias_mes)) + 1
    return {"media": media, "desv": desv,
            "cv_volatilidad": float(desv / (abs(media) + 1e-9)),
            "pendiente_norm": float(pendiente / (abs(media) + 1e-9) * 100),
            "fuerza_estacional": fuerza_est,
            "crec_anual_pct": crec,
            "drawdown_max_pct": round(float(dd_max * 100), 2),
            "var5_mensual_pct": round(float(var5 * 100), 2),
            "p_caida10": round(float(p_caida10), 3),
            "mes_precio_max": mes_top, "mes_precio_min": mes_bot,
            "dd_pico": str(dd_pico_fecha.date()), "dd_valle": str(dd_valle_fecha.date())}


def accion_riesgo(f: dict) -> dict:
    """Regla de decisión usable: semáforo + acción + ventana."""
    cv = float(f.get("cv_volatilidad", 0.0) or 0.0)
    dd = abs(float(f.get("drawdown_max_pct", 0.0) or 0.0))
    p10 = float(f.get("p_caida10", 0.0) or 0.0)
    score = cv * 100 * 0.5 + dd * 0.3 + p10 * 100 * 0.2
    if score < 12:
        nivel, acc = "RIESGO BAJO", "VENDER con normalidad; programa según flujo de caja."
    elif score < 22:
        nivel, acc = "RIESGO MEDIO", "FRACCIONAR la venta en 2-3 partes; evita el pico de oferta."
    else:
        nivel, acc = "RIESGO ALTO", "VENDER por partes cada semana y revisa precio; no concentres en un mes."
    MESES = ["", "ene", "feb", "mar", "abr", "may", "jun",
             "jul", "ago", "set", "oct", "nov", "dic"]
    ventana = ""
    try:
        mx = int(f.get("mes_precio_max") or 0)
        mn = int(f.get("mes_precio_min") or 0)
    except (TypeError, ValueError):
        mx = mn = 0
    if 1 <= mx <= 12 and 1 <= mn <= 12:
        ventana = (f"Mejor ventana histórica: {MESES[mx]}; "
                   f"evita {MESES[mn]} (pico de oferta).")
    return {"nivel": nivel, "score": round(float(score), 1),
            "accion": acc, "ventana": ventana,
            "peor_caida_pct": round(dd, 2),
            "peor_caida_desde": str(f.get("dd_pico", "")),
            "peor_caida_hasta": str(f.get("dd_valle", "")),
            "prob_caida10": round(p10, 3)}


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
             k: int | str | None = 3, random_state: int = 42) -> dict:
    """Entrena K-Means sobre la tabla de features.

    `k`: entero fijo, o "auto"/None para elegir entre k entre 2 y 5 el de mayor
    silhouette (con la inercia del codo como justificación complementaria).
    Soporta cualquier n de productos (n=15 tras la ampliación del CSV).
    """
    tabla = tabla_features(csv_path)
    X = tabla[FEATURE_COLS].values
    scaler = StandardScaler()
    Xs = scaler.fit_transform(X)

    # Silhouette para k entre 2 y min(5, n): base de la selección automática.
    n = len(tabla)
    sil_por_k: dict[str, float] = {}
    for kk in range(2, min(5, n) + 1):
        lab_kk = KMeans(n_clusters=kk, n_init=10,
                        random_state=random_state).fit_predict(Xs)
        if len(set(lab_kk.tolist())) > 1:
            sil_por_k[str(kk)] = round(float(silhouette_score(Xs, lab_kk)), 4)

    auto = k is None or (isinstance(k, str) and k.lower() == "auto")
    if auto:
        if not sil_por_k:
            raise ValueError("No se pudo calcular silhouette para ningún k")
        mejor = max(sil_por_k.values())
        # Regla de parsimonia: el menor k dentro de 0.01 del mejor silhouette.
        # Evita grupos de 2 productos que solo ajustan ruido.
        k = min(int(kk) for kk, v in sil_por_k.items() if v >= mejor - 0.01)
    k = int(min(int(k), n))
    km = KMeans(n_clusters=k, n_init=10, random_state=random_state)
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

    # Estabilidad: ARI contra 50 remuestreos bootstrap de los productos.
    from sklearn.metrics import adjusted_rand_score
    rng = np.random.default_rng(random_state)
    aris = []
    for t in range(50):
        idx = rng.integers(0, len(Xs), len(Xs))
        lab_b = KMeans(n_clusters=k, n_init=10, random_state=t).fit_predict(Xs[idx])
        aris.append(float(adjusted_rand_score(labels[idx], lab_b)))
    metricas = {"k": k, "k_seleccion": "auto" if auto else "fijo",
                "silhouette": round(sil, 4),
                "silhouette_por_k": sil_por_k,
                "estabilidad_ari_bootstrap50": round(float(np.mean(aris)), 4),
                "estabilidad_ari_min": round(float(np.min(aris)), 4),
                "codo_inercia": codo, "grupos": grupos,
                "n_productos": n,
                "fuente": ("sintético ampliado estructura MIDAGRI GMML-Santa Anita, "
                           "15 productos 2019-2024, para pipeline real ver "
                           "docs/informe-tecnico.md §4"),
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
