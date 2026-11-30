"""Módulo 2 — Series temporales: pronóstico de precio mayorista.

Datos reales: MIDAGRI SISAP (ver scripts/descargar_precios.py).

Se comparan cuatro modelos por producto y se usa el mejor:
  - baseline: ingenuo estacional (mismo mes del año anterior)
  - sarima: SARIMA sobre log(precio), orden elegido por AIC
  - holt_winters: ETS aditivo amortiguado sobre log(precio)
  - sarimax_nino: el mismo SARIMA + la anomalía de temperatura del mar Niño 1+2
    (NOAA, ver scripts/descargar_enso.py) con LAG_ENSO meses de retraso: al pronosticar
    solo usa valores ya publicados en el punto de corte.
  - sarimax_nino_ar: igual, pero con 1 mes de retraso; los meses del índice que aún no
    se conocen se pronostican con un autorregresivo ajustado solo con la historia hasta
    el punto de corte.
En ambos, el valor futuro del índice se limita al rango visto al entrenar (no se
extrapola el efecto de un Niño más fuerte que los conocidos).
La comparación es walk-forward (varios puntos de corte, pronosticando `horizonte`
meses desde cada uno, sin mirar el futuro) en dos ventanas que no se solapan:
  - selección (meses -48 a -30): se elige el modelo con menor MAE;
  - reporte (meses -24 a -6): solo se mide, así la cifra reportada es honesta.

Interfaz: entrenar() / pronosticar() / evaluar(). La configuración elegida se
guarda en JSON (sin pickle): pronosticar() reajusta con toda la historia.
"""
from __future__ import annotations

import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

MODELOS = ("baseline", "sarima", "holt_winters", "sarimax_nino", "sarimax_nino_ar")
# (p,d,q)(P,D,Q,12): d=D=1 fijos; se busca p, q, P, Q por AIC.
GRID = [((p, 1, q), (P, 1, Q, 12))
        for p in (0, 1, 2) for q in (0, 1) for P in (0, 1) for Q in (0, 1)]
HORIZONTE = 6
VENTANA_MESES = 48      # selection + report windows
VENTANA_REPORTE = 24
PASO_ORIGEN = 3
MIN_MESES = 84          # 36 months to choose the SARIMA order + 48 of evaluation
LAG_ENSO = HORIZONTE    # month t uses the El Niño index of t-6: known at every origin
LAG_ENSO_AR = 1         # month t uses the index of t-1 (forecast when not yet known)
AR_LAGS = 3             # autoregressive order of the index forecast
ENSO_CSV = Path(__file__).resolve().parent.parent / "data" / "enso_nino12.csv"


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


def _ajustar_sarima(y_log: pd.Series, order, seasonal_order, exog=None):
    from statsmodels.tsa.statespace.sarimax import SARIMAX
    return SARIMAX(y_log, exog=exog, order=order, seasonal_order=seasonal_order,
                   enforce_stationarity=False, enforce_invertibility=False).fit(disp=False)


def cargar_enso(path: str | Path | None = None) -> pd.Series:
    """Monthly Niño 1+2 anomaly (°C) indexed by month start."""
    d = pd.read_csv(path or ENSO_CSV, parse_dates=["fecha"])
    return d.set_index("fecha")["nino12_anom"].asfreq("MS")


def exog_enso(fechas: pd.DatetimeIndex, indice: pd.Series, lag: int = LAG_ENSO) -> np.ndarray:
    """Index value `lag` months before each date (fails if any value is missing)."""
    valores = indice.reindex(fechas - pd.DateOffset(months=lag))
    if valores.isna().any():
        raise ValueError("Falta el índice El Niño para alguna fecha")
    return valores.to_numpy(dtype=float)


def pronostico_indice(indice: pd.Series, corte: pd.Timestamp, pasos: int) -> np.ndarray:
    """AR(AR_LAGS) forecast of the index for the `pasos` months after `corte`,
    fitted only with values up to `corte`."""
    from statsmodels.tsa.ar_model import AutoReg
    hist = indice.loc[:corte].dropna().to_numpy(dtype=float)
    res = AutoReg(hist, lags=AR_LAGS).fit()
    return np.asarray(res.predict(start=len(hist), end=len(hist) + pasos - 1), dtype=float)


def exog_enso_ar(fechas: pd.DatetimeIndex, indice: pd.Series, ultimo_conocido: pd.Timestamp) -> np.ndarray:
    """Index LAG_ENSO_AR months before each date: observed up to `ultimo_conocido`,
    AR forecast after it (values after the cutoff are never read)."""
    corte = min(pd.Timestamp(ultimo_conocido), indice.dropna().index[-1])
    fuentes = fechas - pd.DateOffset(months=LAG_ENSO_AR)
    conocidas = fuentes <= corte
    out = np.empty(len(fechas))
    if conocidas.any():
        out[conocidas] = exog_enso(fechas[conocidas], indice.loc[:corte], LAG_ENSO_AR)
    if (~conocidas).any():
        pasos = (fuentes.max().year - corte.year) * 12 + fuentes.max().month - corte.month
        fc = pronostico_indice(indice, corte, pasos)
        k = [(f.year - corte.year) * 12 + f.month - corte.month for f in fuentes[~conocidas]]
        out[~conocidas] = fc[np.array(k) - 1]
    return out


def limitar(x: np.ndarray, referencia: np.ndarray) -> np.ndarray:
    """Clip future exogenous values to the range seen in training."""
    return np.clip(x, float(np.min(referencia)), float(np.max(referencia)))


def _exog_futuro(modelo: str, train: pd.Series, futuras: pd.DatetimeIndex, indice: pd.Series):
    """(training exog, raw future exog) for the El Niño models."""
    if modelo == "sarimax_nino":
        return exog_enso(train.index, indice), exog_enso(futuras, indice)
    return (exog_enso(train.index, indice, LAG_ENSO_AR),
            exog_enso_ar(futuras, indice, train.index[-1]))


def elegir_orden(y_log: pd.Series, grid=GRID) -> tuple[tuple, tuple]:
    """Orden SARIMA con menor AIC dentro de `grid`."""
    mejor = None
    for order, sorder in grid:
        try:
            aic = _ajustar_sarima(y_log, order, sorder).aic
        except Exception:  # noqa: BLE001 - some orders do not converge
            continue
        if np.isfinite(aic) and (mejor is None or aic < mejor[0]):
            mejor = (aic, order, sorder)
    if mejor is None:
        raise RuntimeError("Ningún orden SARIMA convergió")
    return tuple(mejor[1]), tuple(mejor[2])


def _predecir(modelo: str, train: pd.Series, pasos: int, config: dict,
              alpha: float = 0.05) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Media e intervalo (inf, sup) en escala original de precio."""
    if modelo == "baseline":
        media = baseline_estacional(train, pasos)
        # Intervalo empírico multiplicativo: el error walk-forward en escala log
        # da una banda proporcional al precio (nunca negativa ni recortada en 0).
        factor = np.exp(1.96 * float(config.get("rmse_log_baseline", 0.0)))
        return media, media / factor, media * factor
    y_log = np.log(train)
    if modelo == "sarima":
        fc = _ajustar_sarima(y_log, tuple(config["order"]),
                             tuple(config["seasonal_order"])).get_forecast(steps=pasos)
        media, ic = np.asarray(fc.predicted_mean), np.asarray(fc.conf_int(alpha=alpha))
        return np.exp(media), np.exp(ic[:, 0]), np.exp(ic[:, 1])
    if modelo in ("sarimax_nino", "sarimax_nino_ar"):
        futuras = pd.date_range(train.index[-1] + pd.offsets.MonthBegin(1), periods=pasos, freq="MS")
        x_tr, x_fut = _exog_futuro(modelo, train, futuras, cargar_enso())
        res = _ajustar_sarima(y_log, tuple(config["order"]), tuple(config["seasonal_order"]),
                              exog=x_tr.reshape(-1, 1))
        fc = res.get_forecast(steps=pasos, exog=limitar(x_fut, x_tr).reshape(-1, 1))
        media, ic = np.asarray(fc.predicted_mean), np.asarray(fc.conf_int(alpha=alpha))
        return np.exp(media), np.exp(ic[:, 0]), np.exp(ic[:, 1])
    if modelo == "holt_winters":
        from statsmodels.tsa.exponential_smoothing.ets import ETSModel
        res = ETSModel(y_log, error="add", trend="add", damped_trend=True,
                       seasonal="add", seasonal_periods=12).fit(disp=False)
        sf = res.get_prediction(start=len(y_log), end=len(y_log) + pasos - 1).summary_frame(alpha=alpha)
        return (np.exp(sf["mean"].to_numpy()), np.exp(sf["pi_lower"].to_numpy()),
                np.exp(sf["pi_upper"].to_numpy()))
    raise ValueError(f"Modelo desconocido: {modelo}")


def evaluar(y_true, y_pred) -> dict:
    y_true, y_pred = np.asarray(y_true, float), np.asarray(y_pred, float)
    return {"mae": round(float(np.mean(np.abs(y_true - y_pred))), 4),
            "rmse": round(float(np.sqrt(np.mean((y_true - y_pred) ** 2))), 4),
            "mape": round(float(np.mean(np.abs((y_true - y_pred) / np.maximum(y_true, 1e-9))) * 100), 2)}


def walk_forward(serie: pd.Series, config: dict, origenes: list[int],
                 horizonte: int = HORIZONTE) -> tuple[dict, float]:
    """Errores agregados por modelo sobre los orígenes dados.

    Un modelo que falla en algún origen queda descartado (métricas None) en vez de
    abortar el entrenamiento del producto.
    """
    reales, preds = [], {m: [] for m in MODELOS}
    fallidos: set[str] = set()
    for o in origenes:
        train, test = serie.iloc[:o], serie.iloc[o:o + horizonte]
        reales.extend(test.values)
        for m in MODELOS:
            if m in fallidos:
                continue
            try:
                preds[m].extend(_predecir(m, train, len(test), config)[0])
            except Exception:  # noqa: BLE001 - statsmodels raises varied errors
                fallidos.add(m)
    metricas = {m: None if m in fallidos else evaluar(reales, preds[m]) for m in MODELOS}
    log_err = np.log(np.asarray(reales, float)) - np.log(np.asarray(preds["baseline"], float))
    return metricas, float(np.sqrt(np.mean(log_err ** 2)))


def ventanas(n: int, horizonte: int = HORIZONTE, paso: int = PASO_ORIGEN) -> tuple[list[int], list[int]]:
    """Selection and report origins; selection targets end before the report window starts."""
    inicio_reporte = n - VENTANA_REPORTE
    reporte = list(range(inicio_reporte, n - horizonte + 1, paso))
    seleccion = list(range(n - VENTANA_MESES, inicio_reporte - horizonte + 1, paso))
    return seleccion, reporte


def entrenar(csv_path: str | Path, producto: str, destino_dir: str | Path,
             grid=GRID, horizonte: int = HORIZONTE) -> dict:
    """Elige orden SARIMA, compara 3 modelos con walk-forward y guarda la configuración."""
    serie = cargar_serie(csv_path, producto)
    if len(serie) < MIN_MESES:
        raise ValueError(f"Se requieren al menos {MIN_MESES} meses de historia")
    n = len(serie)
    seleccion, reporte = ventanas(n, horizonte)
    # El orden se elige solo con datos anteriores a ambas ventanas de evaluación.
    order, sorder = elegir_orden(np.log(serie.iloc[:seleccion[0]]), grid)
    config = {"order": list(order), "seasonal_order": list(sorder)}
    met_sel, rmse_log_baseline = walk_forward(serie, config, seleccion, horizonte)
    met_rep, _ = walk_forward(serie, config, reporte, horizonte)
    config["rmse_log_baseline"] = round(rmse_log_baseline, 6)
    validos = [m for m in MODELOS if met_sel[m] is not None and met_rep[m] is not None]
    elegido = min(validos, key=lambda m: met_sel[m]["mae"])
    fecha = lambda i: str(serie.index[i].date())  # noqa: E731

    metricas = {"producto": producto, "modelo": elegido, **met_rep,
                "seleccion": met_sel,
                "evaluacion": {"tipo": "walk-forward", "horizonte": horizonte,
                               "origenes": len(reporte), "desde": fecha(reporte[0]),
                               "hasta": fecha(n - 1),
                               "seleccion": {"origenes": len(seleccion), "desde": fecha(seleccion[0]),
                                             "hasta": fecha(seleccion[-1] + horizonte - 1)},
                               "reporte": {"origenes": len(reporte), "desde": fecha(reporte[0]),
                                           "hasta": fecha(n - 1)}},
                "config": config,
                "n_obs": int(n),
                "serie_inicio": fecha(0),
                "train_fin": fecha(seleccion[0] - 1),
                "test_inicio": fecha(reporte[0])}
    destino_dir = Path(destino_dir)
    destino_dir.mkdir(parents=True, exist_ok=True)
    with open(destino_dir / f"precios_{producto}.json", "w", encoding="utf-8") as f:
        json.dump(metricas, f, ensure_ascii=False, indent=2)
    return metricas


def pronosticar(config_path: str | Path, csv_path: str | Path, pasos: int = 6) -> dict:
    """Reajusta el modelo elegido con toda la historia y pronostica con IC95%."""
    cfg = json.loads(Path(config_path).read_text(encoding="utf-8"))
    serie = cargar_serie(csv_path, cfg["producto"])
    media, inf, sup = _predecir(cfg["modelo"], serie, pasos, cfg["config"])
    fechas = pd.date_range(serie.index[-1] + pd.offsets.MonthBegin(1), periods=pasos, freq="MS")
    enso = None
    if cfg["modelo"] in ("sarimax_nino", "sarimax_nino_ar"):
        x_train, x_fut = _exog_futuro(cfg["modelo"], serie, fechas, cargar_enso())
        tope = float(np.abs(x_train).max())
        # Index beyond anything seen in training: its effect is capped (see limitar).
        enso = {"anomalia": [round(float(v), 2) for v in x_fut],
                "lag_meses": LAG_ENSO if cfg["modelo"] == "sarimax_nino" else LAG_ENSO_AR,
                "max_entrenamiento": round(tope, 2), "fuera_de_rango": bool(np.abs(x_fut).max() > tope),
                "limitado": True}
    return {
        "producto": cfg["producto"],
        "modelo": cfg["modelo"],
        "fechas": [d.strftime("%Y-%m") for d in fechas],
        "pronostico": [round(float(v), 2) for v in media],
        "ic_inf": [round(float(v), 2) for v in inf],
        "ic_sup": [round(float(v), 2) for v in sup],
        "historia_fechas": [d.strftime("%Y-%m") for d in serie.index[-24:]],
        "historia": [round(float(v), 2) for v in serie.values[-24:]],
        "enso": enso,
    }
