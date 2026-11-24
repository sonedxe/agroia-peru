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


def entrenar(csv_path: str | Path, producto: str, destino_dir: str | Path,
             order=(1, 1, 1), seasonal_order=(1, 1, 1, 12),
             test_meses: int = 12) -> dict:
    """Entrena SARIMA, lo compara con la baseline y guarda modelo + métricas."""
    from statsmodels.tsa.statespace.sarimax import SARIMAX

    serie = cargar_serie(csv_path, producto)
    if len(serie) < 24:
        raise ValueError("Se requieren al menos 24 meses de historia")
    train, test = serie.iloc[:-test_meses], serie.iloc[-test_meses:]

    base = baseline_estacional(train, len(test))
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
                "train_fin": str(train.index[-1].date()),
                "test_inicio": str(test.index[0].date())}

    destino_dir = Path(destino_dir)
    destino_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump({"producto": producto, "serie": serie,
                 "order": order, "seasonal_order": seasonal_order},
                destino_dir / f"sarima_{producto}.pkl")
    with open(destino_dir / f"sarima_{producto}.json", "w", encoding="utf-8") as f:
        json.dump(metricas, f, ensure_ascii=False, indent=2)
    return metricas


def pronosticar(modelo_path: str | Path, pasos: int = 6) -> dict:
    """Reajusta SARIMA con toda la historia y pronostica `pasos` meses con IC95%."""
    from statsmodels.tsa.statespace.sarimax import SARIMAX

    bundle = joblib.load(modelo_path)
    serie = bundle["serie"]
    res = SARIMAX(serie, order=bundle["order"],
                  seasonal_order=bundle["seasonal_order"],
                  enforce_stationarity=False,
                  enforce_invertibility=False).fit(disp=False)
    fc = res.get_forecast(steps=pasos)
    media = np.asarray(fc.predicted_mean)
    ic = np.asarray(fc.conf_int(alpha=0.05))
    ultima = serie.index[-1]
    fechas = pd.date_range(ultima + pd.offsets.MonthBegin(1), periods=pasos, freq="MS")
    return {
        "producto": bundle["producto"],
        "fechas": [d.strftime("%Y-%m") for d in fechas],
        "pronostico": [round(float(v), 2) for v in media],
        "ic_inf": [round(float(v), 2) for v in ic[:, 0]],
        "ic_sup": [round(float(v), 2) for v in ic[:, 1]],
        "historia_fechas": [d.strftime("%Y-%m") for d in serie.index[-24:]],
        "historia": [round(float(v), 2) for v in serie.values[-24:]],
    }


def evaluar(y_true, y_pred) -> dict:
    y_true, y_pred = np.asarray(y_true, float), np.asarray(y_pred, float)
    return {"mae": round(float(np.mean(np.abs(y_true - y_pred))), 4),
            "rmse": round(float(np.sqrt(np.mean((y_true - y_pred) ** 2))), 4)}
