"""Módulo 1 — Predicción: qué cultivos son importantes en zonas con condiciones como las tuyas.

Datos reales peruanos (scripts/descargar_cultivo_peru.py → data/cultivo_peru_distritos.csv):
etiquetas de la Encuesta Nacional Agropecuaria 2019, 2022 y 2024 (INEI) por distrito; altitud y
coordenadas de la capital del distrito; clima normal de WorldClim 2.1.

Problema multi-etiqueta: un distrito puede tener varios cultivos importantes (>= 10% del
área cosechada de cultivos alimenticios y comerciales). El modelo devuelve, para cada
cultivo, la probabilidad de que sea importante en esas condiciones.

Evaluación sin fuga espacial (distritos vecinos se parecen):
  1. Se separan departamentos completos para la prueba (20%), que no se usan para elegir.
  2. Con los demás, validación cruzada agrupada por departamento compara modelos y
     referencias simples (lo más frecuente en la región natural / en todo el país).
  3. Métrica principal: acierto top-3 (el cultivo dominante del distrito está entre los 3
     primeros recomendados); también PR-AUC macro.
Dos modos: "distrito" (todas las variables del lugar) y "manual" (altitud, temperatura,
lluvia, riego y región, que el usuario puede ingresar). Interfaz: entrenar() / predecir() / evaluar().
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.model_selection import GroupKFold, GroupShuffleSplit
from sklearn.multiclass import OneVsRestClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from src.utils import DATA, NOMBRES_CULTIVO

CSV_DISTRITOS = DATA / "cultivo_peru_distritos.csv"
UMBRAL_SHARE = 0.10
MIN_DISTRITOS = 50
REGIONES = ["costa", "sierra", "selva"]
FEATURES = {
    "distrito": ["altitud", "temp_media", "temp_max_calido", "temp_min_frio", "lluvia_anual",
                 "lluvia_mes_seco", "estacionalidad_lluvia", "riego_pct", *REGIONES],
    "manual": ["altitud", "temp_media", "lluvia_anual", "riego_pct", *REGIONES],
}
RANGO_MANUAL = ["altitud", "temp_media", "lluvia_anual"]
NOMBRE_VARIABLE = {"altitud": "altitud", "temp_media": "temperatura media", "lluvia_anual": "lluvia anual"}


def cargar_tabla(csv_path: str | Path = CSV_DISTRITOS) -> pd.DataFrame:
    t = pd.read_csv(csv_path, dtype={"ubigeo": str})
    for r in REGIONES:
        t[r] = (t["region_natural"] == r).astype(float)
    return t


def clases_modelo(t: pd.DataFrame) -> list[str]:
    """Crops that are important (>= UMBRAL_SHARE) in at least MIN_DISTRITOS districts."""
    cols = [c for c in t.columns if c.startswith("share_")]
    pos = (t[cols] >= UMBRAL_SHARE).sum()
    return [c.removeprefix("share_") for c in cols if pos[c] >= MIN_DISTRITOS]


def acierto_top3(proba: np.ndarray, clases: list[str], dominante: np.ndarray) -> float:
    top3 = np.argsort(-proba, axis=1)[:, :3]
    idx = {c: i for i, c in enumerate(clases)}
    return float(np.mean([idx[d] in fila for d, fila in zip(dominante, top3)]))


def _pr_auc(Y: np.ndarray, proba: np.ndarray) -> float:
    vals = [average_precision_score(Y[:, j], proba[:, j]) for j in range(Y.shape[1]) if Y[:, j].any()]
    return float(np.mean(vals))


# ---------- candidates ----------
class _Frecuencia:
    """Reference model: frequency of each crop overall or within the natural region."""

    def __init__(self, por_region: bool):
        self.por_region = por_region

    def fit(self, X: pd.DataFrame, Y: np.ndarray):
        self.global_ = Y.mean(axis=0)
        self.region_ = {r: Y[X[r].to_numpy() == 1].mean(axis=0) if (X[r] == 1).any() else self.global_
                        for r in REGIONES}
        return self

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        if not self.por_region:
            return np.tile(self.global_, (len(X), 1))
        return np.array([self.region_[next(r for r in REGIONES if fila[r] == 1)] for _, fila in X.iterrows()])


class _Bosque:
    def __init__(self, random_state: int):
        self.m = RandomForestClassifier(n_estimators=300, min_samples_leaf=2, random_state=random_state,
                                        n_jobs=-1)

    def fit(self, X, Y):
        self.m.fit(X, Y)
        return self

    def predict_proba(self, X) -> np.ndarray:
        cols = []
        for p, cl in zip(self.m.predict_proba(X), self.m.classes_):
            cols.append(p[:, list(cl).index(1)] if 1 in cl else np.zeros(len(X)))
        return np.column_stack(cols)

    @property
    def feature_importances_(self):
        return self.m.feature_importances_


class _Logistica:
    def __init__(self):
        self.m = OneVsRestClassifier(Pipeline([("sc", StandardScaler()),
                                               ("clf", LogisticRegression(max_iter=3000))]))

    def fit(self, X, Y):
        self.m.fit(X, Y)
        return self

    def predict_proba(self, X) -> np.ndarray:
        return self.m.predict_proba(X)


def candidatos(random_state: int) -> dict:
    """name -> (mode, is_reference, factory)."""
    c = {"frecuencia_global": ("ambos", True, lambda: _Frecuencia(False)),
         "frecuencia_region": ("ambos", True, lambda: _Frecuencia(True))}
    for modo in FEATURES:
        c[f"bosque_{modo}"] = (modo, False, lambda: _Bosque(random_state))
        c[f"logistica_{modo}"] = (modo, False, _Logistica)
    return c


def _X(t: pd.DataFrame, modo: str) -> pd.DataFrame:
    return t[FEATURES["distrito" if modo == "ambos" else modo]]


def _evaluar(modelo, t_tr, t_ev, clases, modo) -> dict:
    Y_tr = (t_tr[[f"share_{c}" for c in clases]].to_numpy() >= UMBRAL_SHARE).astype(int)
    Y_ev = (t_ev[[f"share_{c}" for c in clases]].to_numpy() >= UMBRAL_SHARE).astype(int)
    proba = modelo.fit(_X(t_tr, modo), Y_tr).predict_proba(_X(t_ev, modo))
    con_cultivo = Y_ev.any(axis=1)
    dominante = np.array(clases)[t_ev[[f"share_{c}" for c in clases]].to_numpy().argmax(axis=1)]
    return {"proba": proba, "Y": Y_ev, "mask": con_cultivo, "dominante": dominante}


def _resumir(partes: list[dict], clases) -> dict:
    proba = np.vstack([p["proba"] for p in partes])
    Y = np.vstack([p["Y"] for p in partes])
    mask = np.concatenate([p["mask"] for p in partes])
    dom = np.concatenate([p["dominante"] for p in partes])
    return {"acierto_top3": round(acierto_top3(proba[mask], clases, dom[mask]), 4),
            "pr_auc_macro": round(_pr_auc(Y, proba), 4)}


def entrenar(csv_path: str | Path, destino: str | Path, random_state: int = 42, n_splits: int = 5) -> dict:
    t = cargar_tabla(csv_path)
    clases = clases_modelo(t)
    deps = t["departamento"].to_numpy()
    idx_tr, idx_te = next(GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=random_state)
                          .split(t, groups=deps))
    t_tr, t_te = t.iloc[idx_tr].reset_index(drop=True), t.iloc[idx_te].reset_index(drop=True)
    cand = candidatos(random_state)

    cv, prueba = {}, {}
    gkf = GroupKFold(n_splits=n_splits)
    for nombre, (modo, ref, fabrica) in cand.items():
        partes = [_evaluar(fabrica(), t_tr.iloc[a], t_tr.iloc[b], clases, modo)
                  for a, b in gkf.split(t_tr, groups=t_tr["departamento"])]
        cv[nombre] = {"modo": modo, "referencia": ref, **_resumir(partes, clases)}
        prueba[nombre] = _resumir([_evaluar(fabrica(), t_tr, t_te, clases, modo)], clases)

    elegidos = {modo: max((k for k, v in cv.items() if v["modo"] == modo and not v["referencia"]),
                          key=lambda k: cv[k]["acierto_top3"]) for modo in FEATURES}
    # Deployed models are refitted on all districts; held-out metrics come from the train-only fit.
    Y_all = (t[[f"share_{c}" for c in clases]].to_numpy() >= UMBRAL_SHARE).astype(int)
    finales = {modo: cand[k][2]().fit(_X(t, modo), Y_all) for modo, k in elegidos.items()}
    rangos = {f: [round(float(t[f].min()), 2), round(float(t[f].max()), 2)] for f in RANGO_MANUAL}
    importancia = {}
    if hasattr(finales["distrito"], "feature_importances_"):
        importancia = {f: round(float(v), 4) for f, v in
                       zip(FEATURES["distrito"], finales["distrito"].feature_importances_)}

    metricas = {
        "clases": clases, "modelos": elegidos, "validacion_cruzada": cv, "prueba": prueba,
        "departamentos_prueba": sorted(set(t_te["departamento"])),
        "departamentos_entrenamiento": sorted(set(t_tr["departamento"])),
        "n_distritos": int(len(t)), "n_entrenamiento": int(len(t_tr)), "n_prueba": int(len(t_te)),
        "folds": n_splits, "umbral_share": UMBRAL_SHARE, "min_distritos": MIN_DISTRITOS,
        "positivos_por_clase": {c: int(Y_all[:, j].sum()) for j, c in enumerate(clases)},
        "importancia_variables": importancia, "rangos_manual": rangos,
        "fuente": "INEI ENA 2019, 2022 y 2024 + WorldClim 2.1 + ubigeo-peru-aumentado (ver data/cultivo_peru_fuente.json)",
    }
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"modelos": finales, "clases": clases, "rangos": rangos}, destino)
    with open(destino.with_suffix(".json"), "w", encoding="utf-8") as f:
        json.dump(metricas, f, ensure_ascii=False, indent=2)
    return metricas


def _item(c: str, p: float) -> dict:
    return {"cultivo": c, "nombre": NOMBRES_CULTIVO.get(c, c), "prob": round(float(p), 4)}


PERCENTIL_ATIPICO = 99  # conditions farther from every district than 99% of districts are from their neighbour


def _clima(altitud, temp_media, lluvia_anual) -> np.ndarray:
    return np.column_stack([altitud, temp_media, np.log1p(np.maximum(lluvia_anual, 0))]).astype(float)


@lru_cache(maxsize=2)
def _referencia_manual(csv_path: str):
    """Standardised (altitude, temperature, log rain) of real districts and the distance
    threshold: the PERCENTIL_ATIPICO percentile of each district's nearest-neighbour distance."""
    t = cargar_tabla(csv_path)
    Z = _clima(t["altitud"], t["temp_media"], t["lluvia_anual"])
    mu, sd = Z.mean(axis=0), Z.std(axis=0)
    Zs = (Z - mu) / sd
    d = np.sqrt(((Zs[:, None, :] - Zs[None, :, :]) ** 2).sum(-1))
    np.fill_diagonal(d, np.inf)
    nombres = (t["distrito"] + ", " + t["departamento"]).tolist()
    return mu, sd, Zs, float(np.percentile(d.min(axis=1), PERCENTIL_ATIPICO)), nombres, t


def parecido_a_distritos(valores: dict, csv_path: str | Path = CSV_DISTRITOS) -> dict:
    """Nearest real district to manual conditions and whether they are unlike all of them."""
    mu, sd, Zs, umbral, nombres, t = _referencia_manual(str(csv_path))
    z = (_clima([valores["altitud"]], [valores["temp_media"]], [valores["lluvia_anual"]]) - mu) / sd
    dist = np.sqrt(((Zs - z) ** 2).sum(axis=1))
    i = int(dist.argmin())
    f = t.iloc[i]
    return {"atipica": bool(dist[i] > umbral), "distancia": round(float(dist[i]), 3), "umbral": round(umbral, 3),
            "mas_parecido": {"nombre": nombres[i], "altitud": round(float(f["altitud"])),
                             "temp_media": round(float(f["temp_media"]), 1), "lluvia_anual": round(float(f["lluvia_anual"]))}}


def predecir(entrada: dict, modelo_path: str | Path, csv_path: str | Path = CSV_DISTRITOS) -> dict:
    """entrada: {"ubigeo"} (modo distrito) o {altitud, temp_media, lluvia_anual, riego, region_natural}."""
    b = joblib.load(modelo_path)
    clases, extra = b["clases"], {}
    fuera, parecido = [], None
    if entrada.get("ubigeo"):
        modo = "distrito"
        t = cargar_tabla(csv_path)
        fila = t[t["ubigeo"] == str(entrada["ubigeo"])]
        if fila.empty:
            raise ValueError(f"Distrito no encontrado: {entrada['ubigeo']}")
        f = fila.iloc[0]
        X = fila[FEATURES["distrito"]]
        shares = {c.removeprefix("share_"): float(f[c]) for c in t.columns if c.startswith("share_")}
        extra = {"distrito": {k: (f[k] if isinstance(f[k], str) else round(float(f[k]), 2))
                              for k in ("ubigeo", "departamento", "provincia", "distrito", "region_natural",
                                        "altitud", "temp_media", "lluvia_anual", "riego_pct", "n_anios")},
                 "observado": [{"cultivo": c, "nombre": NOMBRES_CULTIVO.get(c, c), "share": round(s, 3)}
                               for c, s in sorted(shares.items(), key=lambda x: -x[1]) if s >= UMBRAL_SHARE]}
    else:
        modo = "manual"
        try:
            valores = {k: float(entrada[k]) for k in RANGO_MANUAL}
            region = entrada["region_natural"]
        except KeyError as e:
            raise ValueError(f"Falta la variable de entrada: {e}") from e
        if region not in REGIONES:
            raise ValueError(f"Región natural inválida: {region}")
        X = pd.DataFrame([{**valores, "riego_pct": 1.0 if entrada.get("riego") else 0.0,
                           **{r: float(r == region) for r in REGIONES}}])[FEATURES["manual"]]
        fuera = [{"variable": k, "valor": v, "min": b["rangos"][k][0], "max": b["rangos"][k][1]}
                 for k, v in valores.items() if not b["rangos"][k][0] <= v <= b["rangos"][k][1]]
        parecido = parecido_a_distritos(valores, csv_path)
    proba = b["modelos"][modo].predict_proba(X)[0]
    orden = sorted(zip(clases, proba), key=lambda x: -x[1])
    top, p_top = orden[0]
    avisos = []
    if p_top < 0.50:
        avisos.append("Ningún cultivo tiene probabilidad alta en estas condiciones: tómalo como orientación.")
    if fuera:
        nombres = ", ".join(NOMBRE_VARIABLE[f["variable"]] for f in fuera)
        avisos.append(f"Valores fuera del rango de los distritos de entrenamiento ({nombres}): "
                      "el modelo está extrapolando; tómalo con cautela.")
    elif parecido and parecido["atipica"]:
        m = parecido["mas_parecido"]
        avisos.append("Estas condiciones no se parecen a ningún distrito del Perú (el más parecido es "
                      f"{m['nombre']}: {m['altitud']} m, {m['temp_media']} °C, {m['lluvia_anual']} mm). "
                      "Revisa los datos: la recomendación no es fiable.")
    return {"modo": modo, "cultivo": top, "nombre": NOMBRES_CULTIVO.get(top, top),
            "confianza": round(float(p_top), 4), "top3": [_item(c, p) for c, p in orden[:3]],
            "ranking": [_item(c, p) for c, p in orden], "fuera_de_rango": fuera,
            "atipica": bool(parecido and parecido["atipica"]),
            "advertencia": " ".join(avisos), **extra}


def evaluar(modelo_path: str | Path) -> dict:
    return json.loads(Path(modelo_path).with_suffix(".json").read_text(encoding="utf-8"))["prueba"]


def listar_distritos(csv_path: str | Path = CSV_DISTRITOS) -> list[dict]:
    t = pd.read_csv(csv_path, dtype={"ubigeo": str})
    return t[["ubigeo", "departamento", "provincia", "distrito"]].sort_values(
        ["departamento", "provincia", "distrito"]).to_dict(orient="records")
