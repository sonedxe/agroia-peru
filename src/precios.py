"""Módulo 2 — Series temporales: pronóstico de precio mayorista.

Estrategia: línea base estacional ingenua (último mismo mes) -> SARIMA.
Interfaz: entrenar() / pronosticar() / evaluar().
"""
from __future__ import annotations

import json
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

# Caché de pronósticos: reajustar SARIMA en cada request tarda 4-10 s y la UI
# parece colgada al cambiar producto. Se cachea por (ruta, pasos, mtime).
_CACHE: dict[tuple, dict] = {}


def _cache_get(clave):
    return _CACHE.get(clave)


def _cache_set(clave, valor):
    if len(_CACHE) > 64:
        _CACHE.clear()
    _CACHE[clave] = valor


def cargar_serie(csv_path: str | Path, producto: str, freq: str = "MS") -> pd.Series:
    df = pd.read_csv(csv_path, parse_dates=["fecha"])
    d = df[df["producto"].str.lower() == producto.lower()].copy()
    if d.empty:
        raise ValueError(f"Sin datos para producto '{producto}'")
    d = d.sort_values("fecha").set_index("fecha")["precio"]
    serie = d.asfreq(freq).interpolate(limit_direction="both")
    return serie


def baseline_estacional(train: pd.Series, pasos: int, periodo: int = 12) -> np.ndarray:
    """Pronóstico ingenuo: repite el valor de hace `periodo` observaciones."""
    hist = list(train.values)
    out = []
    for h in range(pasos):
        out.append(hist[len(hist) - periodo + h] if len(hist) - periodo + h >= 0
                   else hist[-1])
        hist.append(out[-1])
    return np.array(out, dtype=float)


ORDENES_CANDIDATAS = [(1, 1, 1), (0, 1, 1), (1, 1, 0)]
ESTACIONALES_CANDIDATAS = [(1, 1, 1, 12), (0, 1, 1, 12)]


def entrenar(csv_path: str | Path, producto: str, destino_dir: str | Path,
             order=(1, 1, 1), seasonal_order=(1, 1, 1, 12),
             test_meses: int = 12, auto_orden: bool = True) -> dict:
    """Entrena SARIMA, lo compara con la baseline y guarda modelo + métricas.

    Si `auto_orden` es True, prueba un grid pequeño de órdenes y elige la de
    menor AIC sobre el tramo train; los órdenes recibidos por parámetro se
    usan como fallback si todo el grid falla. Firma compatible con la
    versión anterior. Los órdenes elegidos se guardan en el JSON y el .pkl.
    """
    from statsmodels.tsa.statespace.sarimax import SARIMAX

    serie = cargar_serie(csv_path, producto)
    if len(serie) < 24:
        raise ValueError("Se requieren al menos 24 meses de historia")
    train, test = serie.iloc[:-test_meses], serie.iloc[-test_meses:]

    base = baseline_estacional(train, len(test))

    candidatos = []
    if auto_orden:
        candidatos = [(o, s) for o in ORDENES_CANDIDATAS
                      for s in ESTACIONALES_CANDIDATAS]
    candidatos.append((tuple(order), tuple(seasonal_order)))

    mejor, mejor_aic, intentos = None, float("inf"), []
    escala = float(np.max(np.abs(train.values)))
    for o, s in candidatos:
        try:
            ajuste = SARIMAX(train, order=o, seasonal_order=s,
                             enforce_stationarity=False,
                             enforce_invertibility=False).fit(disp=False)
            # Guarda de estabilidad (solo con train): descarta candidatos
            # cuyo pronóstico multi-paso explote respecto a la escala
            # observada (raíces explosivas por no-convergencia del MLE).
            fc_check = np.asarray(ajuste.get_forecast(steps=12).predicted_mean)
            estable = (bool(np.all(np.isfinite(fc_check)))
                       and float(np.max(np.abs(fc_check))) <= 5 * escala)
            intentos.append({"order": list(o), "seasonal_order": list(s),
                             "aic": round(float(ajuste.aic), 2),
                             "estable": estable})
            if not estable:
                continue
            if float(ajuste.aic) < mejor_aic:
                mejor_aic = float(ajuste.aic)
                mejor = (tuple(o), tuple(s))
        except Exception:
            continue
    if mejor is None:
        # Ningún candidato estable: fallback al mejor AIC aunque sea inestable.
        estables = [i for i in intentos if i.get("aic") == min(
            (j["aic"] for j in intentos), default=float("inf"))]
        if estables:
            i = estables[0]
            mejor = (tuple(i["order"]), tuple(i["seasonal_order"]))
            mejor_aic = float(i["aic"])
    if mejor is None:
        raise RuntimeError(f"SARIMA no convergió para '{producto}'")
    order, seasonal_order = mejor

    res = SARIMAX(train, order=order, seasonal_order=seasonal_order,
                  enforce_stationarity=False, enforce_invertibility=False).fit(
        disp=False)
    fc = res.get_forecast(steps=len(test))
    sarima = np.asarray(fc.predicted_mean)

    def m(y, p):
        y, p = np.asarray(y, float), np.asarray(p, float)
        return {"mae": round(float(np.mean(np.abs(y - p))), 4),
                "rmse": round(float(np.sqrt(np.mean((y - p) ** 2))), 4),
                "mape": round(float(np.mean(np.abs((y - p) / np.maximum(y, 1e-9))) * 100), 2)}

    metricas = {"producto": producto,
                "baseline": m(test, base),
                "sarima": m(test, sarima),
                "n_obs": int(len(serie)),
                "order": list(order),
                "seasonal_order": list(seasonal_order),
                "aic": round(float(mejor_aic), 2),
                "ordenes_probadas": intentos,
                "fuente": ("sintético ampliado estructura MIDAGRI GMML-Santa Anita, "
                           "15 productos 2019-2024, para pipeline real ver "
                           "docs/informe-tecnico.md §4"),
                "train_fin": str(train.index[-1].date()),
                "test_inicio": str(test.index[0].date())}

    destino_dir = Path(destino_dir)
    destino_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump({"producto": producto, "serie": serie,
                 "order": order, "seasonal_order": seasonal_order,
                 "rmse_test": metricas["sarima"]["rmse"]},
                destino_dir / f"sarima_{producto}.pkl")
    with open(destino_dir / f"sarima_{producto}.json", "w", encoding="utf-8") as f:
        json.dump(metricas, f, ensure_ascii=False, indent=2)
    return metricas


def pronosticar(modelo_path: str | Path, pasos: int = 6) -> dict:
    """Reajusta SARIMA con toda la historia y pronostica `pasos` meses.

    Intervalo empírico honesto: ±1.96 × RMSE del tramo de prueba (out-of-sample),
    recortado a ±60% del pronóstico y piso S/ 0.40. El IC analítico de
    statsmodels explota con 60 obs (varianza divergente) y da bandas de
    millones: cobertura 1.00 trivial e inútil. El empírico es calibrado y
    estrecho; su cobertura real se mide en el smoke/evaluación.
    """
    from statsmodels.tsa.statespace.sarimax import SARIMAX

    modelo_path = Path(modelo_path)
    clave = (str(modelo_path), int(pasos), modelo_path.stat().st_mtime)
    if (hit := _cache_get(clave)) is not None:
        return hit

    bundle = joblib.load(modelo_path)
    serie = bundle["serie"]
    res = SARIMAX(serie, order=tuple(bundle["order"]),
                  seasonal_order=tuple(bundle["seasonal_order"]),
                  enforce_stationarity=False,
                  enforce_invertibility=False).fit(disp=False)
    fc = res.get_forecast(steps=pasos)
    media = np.asarray(fc.predicted_mean, dtype=float)
    rmse = float(bundle.get("rmse_test", 0.5))
    hw = 1.96 * rmse
    inf = np.maximum(media - hw, 0.40)
    sup = media + np.minimum(hw, 0.60 * np.maximum(np.abs(media), 1e-9))
    inf = np.minimum(inf, media)
    ultima = serie.index[-1]
    fechas = pd.date_range(ultima + pd.offsets.MonthBegin(1), periods=pasos, freq="MS")
    salida = {
        "producto": bundle["producto"],
        "fechas": [d.strftime("%Y-%m") for d in fechas],
        "pronostico": [round(float(v), 2) for v in media],
        "ic_inf": [round(float(v), 2) for v in inf],
        "ic_sup": [round(float(v), 2) for v in sup],
        "historia_fechas": [d.strftime("%Y-%m") for d in serie.index[-24:]],
        "historia": [round(float(v), 2) for v in serie.values[-24:]],
    }
    _cache_set(clave, salida)
    return salida


def evaluar(y_true, y_pred) -> dict:
    y_true, y_pred = np.asarray(y_true, float), np.asarray(y_pred, float)
    return {"mae": round(float(np.mean(np.abs(y_true - y_pred))), 4),
            "rmse": round(float(np.sqrt(np.mean((y_true - y_pred) ** 2))), 4)}
