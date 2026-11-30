"""Esqueleto ETL: reemplazar el CSV sintético por datos REALES MIDAGRI-SISAP.

FUENTE REAL: Sistema de Información de Abastecimiento y Precios (SISAP),
MIDAGRI — portal: http://sistemas.midagri.gob.pe/sisap/portal/
(Gran Mercado Mayorista de Lima GMML-Santa Anita, precios mayoristas
diarios/semanales por producto).

Este script NO descarga nada hoy (el CSV actual es sintético con estructura
MIDAGRI, ver scripts/make_demo_data.py). Documenta el reemplazo paso a paso
para que el pipeline sea real:

Pasos:
1. Descargar del portal SISAP el reporte de precios mayoristas del GMML
   (formato Excel; columnas típicas: fecha, producto, variedad/calibre,
   precio mín/máx/promedio, unidad, mercado).
2. Limpieza:
   - normalizar nombres de producto a minúsculas sin tildes
     (papa, arroz, palta, cebolla, tomate, ajo, limon, zanahoria, arveja,
     frijol, choclo, yuca, camote, manzana, naranja);
   - unidad homogénea a S/ por kg (convertir si el reporte viene en
     saco/caja/jaba usando el peso estándar de cada envase);
   - quedarse con precio promedio (o mediana de mín-máx si no hay promedio);
   - filtrar mercado == "GMML-Santa Anita" (o "Lima" según el reporte).
3. Agregación mensual: promedio de las cotizaciones del mes por producto
   -> columnas fecha (YYYY-MM-DD primer día del mes), producto, precio,
   unidad ("kg"), mercado ("GMML-Santa Anita").
4. Cobertura objetivo: mensual 2019-01..2024-12 (72 meses x 15 productos =
   1080 filas), mismo esquema que data/precios_midagri.csv, para no romper
   src/precios.py ni src/grupos.py.
5. Sobrescribir data/precios_midagri.csv y reentrenar:
   python scripts/train_precios.py && python scripts/train_grupos.py
6. Actualizar el campo "fuente" de los JSON de models/ a
   "MIDAGRI-SISAP GMML-Santa Anita <rango de fechas>, procesado <fecha>".

Uso documentado (fuera de alcance v1):
    python scripts/etl_midagri_real.py --entrada descarga_sisap.xlsx
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent

PRODUCTOS_VALIDOS = ["papa", "arroz", "palta", "cebolla", "tomate",
                     "ajo", "limon", "zanahoria", "arveja", "frijol",
                     "choclo", "yuca", "camote", "manzana", "naranja"]

SISAP_URL = "http://sistemas.midagri.gob.pe/sisap/portal/"


def etl(entrada: Path, salida: Path) -> None:
    """Convierte el Excel SISAP descargado al esquema de precios_midagri.csv."""
    try:
        import pandas as pd  # noqa: F401
    except ImportError:
        raise SystemExit("Falta dependencia: pip install pandas openpyxl")
    # Nota (pipeline documentado): leer `entrada`, aplicar la limpieza del paso 2,
    # agregar por mes (paso 3), validar esquema y escribir `salida`.
    raise NotImplementedError(
        "Esqueleto: descarga el Excel de "
        f"{SISAP_URL} y completa los pasos 2-4 del docstring."
    )


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--entrada", type=Path, required=True,
                    help="Excel SISAP descargado del portal")
    ap.add_argument("--salida", type=Path,
                    default=BASE / "data" / "precios_midagri.csv")
    args = ap.parse_args()
    etl(args.entrada, args.salida)


if __name__ == "__main__":
    sys.exit(main())
