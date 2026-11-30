"""Build the Peruvian district crop table used by the crop-recommendation module.

Real Peruvian data, no login required (downloads are checked against pinned SHA-256):
  - Labels: INEI, Encuesta Nacional Agropecuaria (ENA), chapter 200 (crops per plot):
    district ubigeo, crop, harvested ha, water source. Three campaigns:
    2019 (INEI microdata, Stata), 2022 and 2024 (Plataforma Nacional de Datos Abiertos, CSV).
  - District coordinates and altitude: jmcastagnetto/ubigeo-peru-aumentado (MIT).
  - Climate normals 1970-2000: WorldClim 2.1 bioclim, 10-minute grid (Fick & Hijmans 2017).

For each district and year: share of harvested area of each target crop among food
and commercial crops (pastures, forage and coca are excluded). The final share is the
mean over the years the district was surveyed (n_anios), which reduces the noise of a
single survey sample. Also: share of irrigated plots, natural region (costa/sierra/selva)
and climate at the district capital.

Output (versioned): data/cultivo_peru_distritos.csv + data/cultivo_peru_fuente.json
Downloads are cached in data/cache/ (not versioned).
Usage: python scripts/descargar_cultivo_peru.py
"""
from __future__ import annotations

import hashlib
import io
import json
import sys
import urllib.request
import zipfile
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"
CACHE = DATA / "cache"

FUENTES = {
    "ena2019": ("https://proyectos.inei.gob.pe/iinei/srienaho/descarga/STATA/701-Modulo1530.zip",
                "409ae70982cccfaad89f811d806e3ec5d4d446665606a54532ebc797d4bc5dd7"),
    "ena2022": ("https://www.datosabiertos.gob.pe/sites/default/files/02_Cap200ab.csv",
                "fa8c36782f44963f33bc10442b2927bca0b759dc65e57771df5999d24a1e6f59"),
    "ena2024": ("https://www.datosabiertos.gob.pe/sites/default/files/ENA_2024.zip",
                "16a49ecb6f06a83825af29bfb0eb9742442d68929dc52f0004e52bacdb641576"),
    "ubigeo": ("https://raw.githubusercontent.com/jmcastagnetto/ubigeo-peru-aumentado/main/ubigeo_distrito.csv",
               "6a2cde8fb82e336285da4d684241450e8a36630e42799652c8d72b596ec252e4"),
    "worldclim": ("https://geodata.ucdavis.edu/climate/worldclim/2_1/base/wc2.1_10m_bio.zip",
                  "00513224583665ec0f2f955a4ec252730c4deb2004cce9e793492a3f26df4dcf"),
}

# WorldClim bioclimatic variable -> column name
BIOCLIM = {"bio1": "temp_media", "bio5": "temp_max_calido", "bio6": "temp_min_frio",
           "bio12": "lluvia_anual", "bio14": "lluvia_mes_seco", "bio15": "estacionalidad_lluvia"}
REGION = {1: "costa", 2: "sierra", 3: "selva"}
COLUMNAS_ENA = ["CCDD", "CCPP", "CCDI", "REGION", "FACTOR", "P204_NOM", "P212", "P217_SUP_ha", "ANIO"]

# Target class -> exact ENA 2019 crop names (food and commercial crops only).
CLASES_ENA = {
    "papa": ["PAPA AMARGA", "PAPA AMARILLA", "PAPA BLANCA", "PAPA COLOR", "PAPA HUAYRO", "PAPA NATIVA"],
    "maiz_amilaceo": ["MAIZ AMILACEO", "MAIZ CHOCLO"],
    "maiz_amarillo_duro": ["MAIZ AMARILLO DURO"],
    "arroz": ["ARROZ CASCARA"],
    "cafe": ["CAFE PERGAMINO"],
    "cacao": ["CACAO"],
    "platano": ["PLATANO"],
    "yuca": ["YUCA"],
    "palta": ["PALTO"],
    "quinua": ["QUINUA"],
    "trigo": ["TRIGO"],
    "cebada": ["CEBADA GRANO"],
    "haba": ["HABA GRANO SECO", "HABA GRANO VERDE"],
    "arveja": ["ARVEJA GRANO SECO", "ARVEJA GRANO VERDE"],
    "olluco": ["OLLUCO"],
    "vid": ["VID"],
    "citricos": ["NARANJO", "MANDARINA", "LIMON ACIDO", "LIMON DULCE", "LIMON MANDARINA"],
    "mango": ["MANGO"],
    "cana_azucar": ["CAÑA DE AZUCAR PARA AZUCAR", "CAÑA DE AZUCAR PARA ALCOHOL",
                    "CAÑA DE AZUCAR PARA CHANCACA", "CAÑA DE AZUCAR PARA ETANOL"],
    "cebolla": ["CEBOLLA", "CEBOLLA CHINA"],
    "papaya": ["PAPAYA"],
    "camote": ["CAMOTE"],
}
NOMBRE_A_CLASE = {n: c for c, nombres in CLASES_ENA.items() for n in nombres}


NODATA = -1e30  # WorldClim float GeoTIFFs use about -3.4e38 for no data (sea cells)


def valor_en(grilla: np.ndarray, lat: float, lon: float, radio: int = 3) -> float:
    """Value of a global lat/lon grid (row 0 = 90°N, col 0 = 180°W) at a point.

    If the cell has no data (e.g. a coastal district capital that falls on a sea
    cell), the nearest valid cell within `radio` cells is used; NaN if none.
    """
    res = 180.0 / grilla.shape[0]
    fila = min(int((90.0 - lat) / res), grilla.shape[0] - 1)
    col = min(int((lon + 180.0) / res), grilla.shape[1] - 1)
    if grilla[fila, col] > NODATA:
        return float(grilla[fila, col])
    f0, f1 = max(fila - radio, 0), min(fila + radio + 1, grilla.shape[0])
    c0, c1 = max(col - radio, 0), min(col + radio + 1, grilla.shape[1])
    ventana = grilla[f0:f1, c0:c1]
    validas = np.argwhere(ventana > NODATA)
    if not len(validas):
        return float("nan")
    d = np.hypot(validas[:, 0] + f0 - fila, validas[:, 1] + c0 - col)
    i, j = validas[np.argmin(d)]
    return float(ventana[i, j])


def normalizar(d: pd.DataFrame, anio: int) -> pd.DataFrame:
    """Harmonise one ENA year to COLUMNAS_ENA (2024 renamed FACTOR to FACTOR_PRODUCTOR)."""
    d = d.rename(columns={"FACTOR_PRODUCTOR": "FACTOR"}).copy()
    d["ANIO"] = anio
    # Codes may come as strings ("01"), ints (1) or floats (1.0 when a value is missing).
    for col in ("CCDD", "CCPP", "CCDI"):
        d[col] = pd.to_numeric(d[col], errors="coerce").astype("Int64")
    d = d.dropna(subset=["CCDD", "CCPP", "CCDI"])
    for col in ("CCDD", "CCPP", "CCDI"):
        d[col] = d[col].astype(int).astype(str).str.zfill(2)
    return d[COLUMNAS_ENA].reset_index(drop=True)


def construir_tabla(ena: pd.DataFrame, ubigeo: pd.DataFrame, muestreador) -> pd.DataFrame:
    """One row per district: features + mean yearly share of each target crop."""
    d = ena.copy()
    if "ANIO" not in d:
        d["ANIO"] = 0
    d["ubigeo"] = d["CCDD"].astype(str).str.zfill(2) + d["CCPP"].astype(str).str.zfill(2) + \
        d["CCDI"].astype(str).str.zfill(2)
    d["ha"] = d["P217_SUP_ha"].fillna(0).astype(float) * d["FACTOR"].astype(float)
    d["clase"] = d["P204_NOM"].map(NOMBRE_A_CLASE)
    d["riego"] = d["P212"].fillna(1).astype(int) != 1

    base = d.groupby("ubigeo").agg(n_parcelas=("ha", "size"), riego_pct=("riego", "mean"),
                                   region_cod=("REGION", lambda s: int(s.mode().iloc[0])))
    obj = d[d["clase"].notna()]
    # Shares per district and year, then the mean over the years the district has target crops.
    area = obj.pivot_table(index=["ubigeo", "ANIO"], columns="clase", values="ha", aggfunc="sum",
                           fill_value=0.0).reindex(columns=list(CLASES_ENA), fill_value=0.0)
    total = area.sum(axis=1)
    area, total = area[total > 0], total[total > 0]
    shares = area.div(total, axis=0).groupby(level="ubigeo").mean().add_prefix("share_")
    resumen = pd.DataFrame({"area_ha_objetivo": total.groupby(level="ubigeo").mean(),
                            "n_anios": total.groupby(level="ubigeo").size()})
    tabla = base.join(shares, how="inner").join(resumen)
    tabla["region_natural"] = tabla.pop("region_cod").map(REGION)

    u = ubigeo.rename(columns={"inei": "ubigeo", "altitude": "altitud", "latitude": "latitud",
                               "longitude": "longitud"})
    u["ubigeo"] = u["ubigeo"].astype(str).str.zfill(6)
    tabla = u[["ubigeo", "departamento", "provincia", "distrito", "latitud", "longitud", "altitud"]] \
        .merge(tabla.reset_index(), on="ubigeo", how="inner")
    tabla = tabla.dropna(subset=["latitud", "longitud", "altitud"])  # a few districts lack coordinates
    clima = pd.DataFrame([{BIOCLIM[k]: v for k, v in muestreador(la, lo).items()}
                          for la, lo in zip(tabla["latitud"], tabla["longitud"])])
    tabla = pd.concat([tabla.reset_index(drop=True), clima], axis=1).dropna(subset=list(BIOCLIM.values()))
    columnas = (["ubigeo", "departamento", "provincia", "distrito", "region_natural", "latitud", "longitud",
                 "altitud"] + list(BIOCLIM.values()) + ["riego_pct", "n_parcelas", "n_anios", "area_ha_objetivo"] +
                [f"share_{c}" for c in CLASES_ENA])
    return tabla[columnas].sort_values("ubigeo").reset_index(drop=True)


def _bajar(nombre: str) -> bytes:
    url, sha = FUENTES[nombre]
    destino = CACHE / Path(url).name
    if destino.exists() and hashlib.sha256(destino.read_bytes()).hexdigest() == sha:
        return destino.read_bytes()
    req = urllib.request.Request(url, headers={"User-Agent": "agroia-peru-academic/1.0"})
    with urllib.request.urlopen(req, timeout=300) as r:
        contenido = r.read()
    if hashlib.sha256(contenido).hexdigest() != sha:
        raise ValueError(f"SHA-256 inesperado para {nombre} ({url})")
    CACHE.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(contenido)
    return contenido


def muestreador_worldclim(zip_bytes: bytes):
    from PIL import Image
    grillas = {}
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
        for bio in BIOCLIM:
            with z.open(f"wc2.1_10m_bio_{bio[3:]}.tif") as f:
                grillas[bio] = np.array(Image.open(io.BytesIO(f.read())), dtype=np.float32)
    return lambda lat, lon: {b: round(valor_en(g, lat, lon), 2) for b, g in grillas.items()}


_LEER = ["CCDD", "CCPP", "CCDI", "REGION", "P204_NOM", "P212", "P217_SUP_ha"]


def leer_ena_2019(zip_bytes: bytes) -> pd.DataFrame:
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
        nombre = next(n for n in z.namelist() if n.endswith("02_Cap200ab.dta"))
        with z.open(nombre) as f:
            d = pd.read_stata(io.BytesIO(f.read()), convert_categoricals=False, columns=_LEER + ["FACTOR"])
    return normalizar(d, 2019)


def leer_ena_2022(csv_bytes: bytes) -> pd.DataFrame:
    d = pd.read_csv(io.BytesIO(csv_bytes), encoding="latin-1", usecols=_LEER + ["FACTOR"], low_memory=False)
    return normalizar(d, 2022)


def leer_ena_2024(zip_bytes: bytes) -> pd.DataFrame:
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
        nombre = next(n for n in z.namelist() if n.endswith("03_CAP200AB.csv"))
        with z.open(nombre) as f:
            d = pd.read_csv(f, usecols=_LEER + ["FACTOR_PRODUCTOR"], low_memory=False)
    return normalizar(d, 2024)


LECTORES = {"ena2019": leer_ena_2019, "ena2022": leer_ena_2022, "ena2024": leer_ena_2024}


def main(argv: list[str] | None = None) -> int:
    try:
        ena = pd.concat([leer(_bajar(nombre)) for nombre, leer in LECTORES.items()], ignore_index=True)
        ubigeo = pd.read_csv(io.BytesIO(_bajar("ubigeo")), dtype={"inei": str})
        muestreador = muestreador_worldclim(_bajar("worldclim"))
    except (OSError, ValueError) as e:
        print(f"ERROR: {e}; no se escribe nada", file=sys.stderr)
        return 1
    tabla = construir_tabla(ena, ubigeo, muestreador)
    tabla.to_csv(DATA / "cultivo_peru_distritos.csv", index=False, float_format="%.4f")
    sin_clase = (ena[~ena["P204_NOM"].isin(NOMBRE_A_CLASE)]
                 .assign(ha=lambda x: x["P217_SUP_ha"].fillna(0) * x["FACTOR"])
                 .groupby("P204_NOM")["ha"].sum().sort_values(ascending=False).head(10))
    meta = {"descargado": date.today().isoformat(), "n_distritos": int(len(tabla)),
            "fuentes": {
                "etiquetas": "INEI, Encuesta Nacional Agropecuaria 2019, 2022 y 2024 (capítulo 200)",
                "coordenadas": "jmcastagnetto/ubigeo-peru-aumentado (MIT): capital de cada distrito",
                "clima": "WorldClim 2.1 bioclim 10' (1970-2000), Fick & Hijmans 2017"},
            "urls": {k: v[0] for k, v in FUENTES.items()},
            "sha256": {k: v[1] for k, v in FUENTES.items()},
            "clases": CLASES_ENA,
            "excluidos_mayor_area": {k: round(float(v)) for k, v in sin_clase.items()},
            "anios": sorted(int(a) for a in ena["ANIO"].unique()),
            "registros_por_anio": {int(a): int(n) for a, n in ena["ANIO"].value_counts().sort_index().items()},
            "nota": ("share_<cultivo> = promedio, sobre los años en que el distrito fue encuestado (n_anios), "
                     "de la proporción del área cosechada (expandida con el factor de la encuesta) entre "
                     "cultivos alimenticios y comerciales; pastos, forrajes y coca no cuentan.")}
    (DATA / "cultivo_peru_fuente.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2),
                                                  encoding="utf-8")
    print(f"OK data/cultivo_peru_distritos.csv: {len(tabla)} distritos")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
