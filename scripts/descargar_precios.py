"""Download real monthly wholesale prices from MIDAGRI's SISAP portal.

Source: Sistema de Abastecimiento y Precios (SISAP v2), MIDAGRI.
  http://sistemas.midagri.gob.pe/sisap/portal2/mayorista/
The portal has no documented API; this script reproduces the form request the
web page sends (POST .../resumenes/filtrar) and parses the returned HTML table.

Each product is reported per variety (e.g. "Papa Amarilla", "Papa Blanca").
For each product we keep ONE variety: the preferred one if given, otherwise the
one with the most months reported. All varieties are also saved to a raw CSV.

Outputs:
  data/precios_midagri.csv            fecha,producto,precio,unidad,mercado,variedad
  data/precios_sisap_variedades.csv   fecha,producto,variedad,precio,mercado
  data/precios_midagri_fuente.json    download metadata (date, source, choices)

The current month is dropped because its average is still incomplete.

Usage: python scripts/descargar_precios.py [--desde 2010] [--hasta <current year>]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
import urllib.parse
import urllib.request
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"
URL = "http://sistemas.midagri.gob.pe/sisap/portal2/mayorista/resumenes/filtrar"

GMML = ("15011501", "GMML (Lima)")
FRUTAS = ("15011502", "Mercado Mayorista N°2 de Frutas (Lima)")
SANTA_ANITA = ("15013704", "Mercado de Productores Santa Anita (Lima)")

# app product name -> (market, SISAP product code, preferred variety or None)
PRODUCTOS: dict[str, tuple[tuple[str, str], str, str | None]] = {
    # Peruvian staples
    "papa": (GMML, "0104", None),
    "cebolla": (GMML, "0212", None),
    "tomate": (GMML, "0228", None),
    "zanahoria": (GMML, "0230", None),
    "ajo": (GMML, "0204", None),
    "yuca": (GMML, "0105", None),
    "camote": (GMML, "0101", None),
    "limon": (GMML, "0611", None),
    # Overlap with the crop-recommendation classes
    "arroz": (SANTA_ANITA, "0401", "Arroz Superior"),
    "maiz": (SANTA_ANITA, "0404", "Maiz Amarillo Duro"),
    "frijol": (SANTA_ANITA, "0501", "Frijol Canario"),
    "garbanzo": (SANTA_ANITA, "0502", None),
    "lenteja": (SANTA_ANITA, "0504", None),
    "palta": (FRUTAS, "0626", "Palta Fuerte"),
    "mango": (FRUTAS, "0615", None),
    "manzana": (FRUTAS, "0617", "Manzana Delicia"),
    "naranja": (FRUTAS, "0622", "Naranja Valencia"),
    "papaya": (FRUTAS, "0627", None),
    "platano": (FRUTAS, "0629", "Platano Seda ( Selva)"),
    "sandia": (FRUTAS, "0633", None),
    "melon": (FRUTAS, "0619", None),
    "uva": (FRUTAS, "0637", None),
}

MESES = {"ENE": 1, "FEB": 2, "MAR": 3, "ABR": 4, "MAY": 5, "JUN": 6,
         "JUL": 7, "AGO": 8, "SEP": 9, "SET": 9, "OCT": 10, "NOV": 11, "DIC": 12}


class _TablaParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.filas: list[tuple[str, list[str]]] = []  # (row class, cells)
        self._fila: list[str] | None = None
        self._clase = ""
        self._celda: list[str] | None = None

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self._fila, self._clase = [], dict(attrs).get("class", "") or ""
        elif tag == "td" and self._fila is not None:
            self._celda = []

    def handle_endtag(self, tag):
        if tag == "td" and self._celda is not None and self._fila is not None:
            self._fila.append("".join(self._celda).strip())
            self._celda = None
        elif tag == "tr" and self._fila is not None:
            self.filas.append((self._clase, self._fila))
            self._fila = None

    def handle_data(self, data):
        if self._celda is not None:
            self._celda.append(data)


def _numero(txt: str) -> float:
    txt = txt.replace(",", "").strip()
    try:
        return float(txt)
    except ValueError:
        return np.nan


def _mes(txt: str) -> pd.Timestamp | None:
    try:
        m, y = txt.strip().upper().split("-")
        return pd.Timestamp(year=int(y), month=MESES[m], day=1)
    except (ValueError, KeyError):
        return None


def parsear_tabla(html: str) -> pd.DataFrame:
    """Parse a SISAP monthly table into a DataFrame (index=month, columns=varieties)."""
    p = _TablaParser()
    p.feed(html)
    encabezados = [c for clase, c in p.filas if "encabezado" in clase]
    contenido = [c for clase, c in p.filas if "contenido" in clase]
    if not encabezados or not contenido:
        return pd.DataFrame()
    variedades = encabezados[0][1:]
    registros = {}
    for celdas in contenido:
        fecha = _mes(celdas[0])
        if fecha is not None:
            registros[fecha] = [_numero(v) for v in celdas[1:len(variedades) + 1]]
    df = pd.DataFrame.from_dict(registros, orient="index", columns=variedades)
    return df.sort_index()


def elegir_variedad(df: pd.DataFrame, preferida: str | None = None) -> str:
    """Preferred variety if present, otherwise the one with most months reported."""
    if preferida and preferida in df.columns:
        return preferida
    return str(df.notna().sum().idxmax())


def quitar_mes_en_curso(df: pd.DataFrame, hoy: pd.Timestamp | None = None) -> pd.DataFrame:
    """Drop the current month (partial average) and anything after it."""
    if df.empty:
        return df
    hoy = pd.Timestamp(date.today()) if hoy is None else hoy
    return df[df.index < pd.Timestamp(year=hoy.year, month=hoy.month, day=1)]


def consultar(mercado: str, codigo: str, desde: int, hasta: int, timeout: int = 120) -> str:
    campos = [("mercado", mercado), ("variables[]", "precio_prom"), ("periodicidad", "mensual"),
              ("productos[]", codigo), ("productosHidden", codigo),
              ("__ajax_carga_final", "consulta")]
    campos += [("anios[]", str(y)) for y in range(desde, hasta + 1)]
    campos += [("meses[]", f"{m:02d}") for m in range(1, 13)]
    req = urllib.request.Request(URL, data=urllib.parse.urlencode(campos).encode(),
                                 headers={"User-Agent": "agroia-peru-academic/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", errors="replace")


def descargar(desde: int, hasta: int, pausa: float = 1.0) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    elegidos, crudos, elecciones = [], [], {}
    for producto, ((mercado, nombre_mercado), codigo, preferida) in PRODUCTOS.items():
        for intento in range(3):
            try:
                tabla = quitar_mes_en_curso(parsear_tabla(consultar(mercado, codigo, desde, hasta)))
                break
            except OSError as e:
                print(f"  {producto}: intento {intento + 1} falló ({e})", file=sys.stderr)
                time.sleep(5)
        else:
            print(f"!! {producto}: sin respuesta, se omite", file=sys.stderr)
            continue
        if tabla.empty:
            print(f"!! {producto}: tabla vacía, se omite", file=sys.stderr)
            continue
        variedad = elegir_variedad(tabla, preferida)
        cobertura = int(tabla[variedad].notna().sum())
        elecciones[producto] = {"variedad": variedad, "meses_con_dato": cobertura,
                                "hasta": tabla.index.max().strftime("%Y-%m"),
                                "meses_total": len(tabla), "mercado": nombre_mercado,
                                "codigo_sisap": codigo}
        print(f"{producto:10s} -> {variedad} ({cobertura}/{len(tabla)} meses)")
        largo = tabla.reset_index(names="fecha").melt("fecha", var_name="variedad", value_name="precio")
        largo["producto"], largo["mercado"] = producto, nombre_mercado
        crudos.append(largo.dropna(subset=["precio"]))
        s = tabla[variedad].dropna()
        elegidos.append(pd.DataFrame({"fecha": s.index, "producto": producto, "precio": s.values,
                                      "unidad": "kg", "mercado": nombre_mercado,
                                      "variedad": variedad}))
        time.sleep(pausa)
    meta = {"fuente": "MIDAGRI - SISAP v2 (precios mayoristas, promedio mensual)",
            "url": URL, "descargado": date.today().isoformat(),
            "periodo": f"{desde}-01 a {max(e['hasta'] for e in elecciones.values()) if elecciones else '-'}",
            "unidad": "S/ por kg",
            "productos": elecciones}
    vacio = pd.DataFrame()
    return (pd.concat(elegidos) if elegidos else vacio,
            pd.concat(crudos) if crudos else vacio, meta)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--desde", type=int, default=2010)
    ap.add_argument("--hasta", type=int, default=date.today().year)
    a = ap.parse_args(argv)
    elegidos, crudos, meta = descargar(a.desde, a.hasta)
    faltan = sorted(set(PRODUCTOS) - set(meta["productos"]))
    if faltan:
        print(f"ERROR: faltan productos {faltan}; no se sobrescribe data/precios_midagri.csv",
              file=sys.stderr)
        return 1
    elegidos.to_csv(DATA / "precios_midagri.csv", index=False, date_format="%Y-%m-%d")
    # SISAP only serves plain HTTP: record the hash of the versioned CSV so any later
    # change to it is detectable (a test checks it).
    meta["sha256_csv"] = hashlib.sha256((DATA / "precios_midagri.csv").read_bytes()).hexdigest()
    crudos[["fecha", "producto", "variedad", "precio", "mercado"]].to_csv(
        DATA / "precios_sisap_variedades.csv", index=False, date_format="%Y-%m-%d")
    (DATA / "precios_midagri_fuente.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2))
    print(f"{elegidos['producto'].nunique()} productos, {len(elegidos)} filas -> data/precios_midagri.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
