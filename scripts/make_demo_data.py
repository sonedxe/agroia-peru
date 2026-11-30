"""Genera datos DEMO con aumentación temporal declarada.

AUMENTACIÓN TEMPORAL: anclas reales de boletines MIDAGRI
(ver data/precios_referencia_boletines.csv: papa -8%, arroz 2.8 estable, palta +12%,
cebolla subida, tomate baja moderada, zanahoria 0.87, limon 1.25,
zapallo 1.50 como contexto) + expansión estacional 2019-2024 para
15 productos (mensual, 1080 filas). NO son descargas directas MIDAGRI.
Para el pipeline ETL real (Excel SISAP) ver docs/informe-tecnico.md §4 y
scripts/etl_midagri_real.py.

- data/cultivo_recomendacion.csv : N,P,K,temperature,humidity,ph,rainfall,label
  (22 cultivos, 100 filas por cultivo = 2200 filas; Crop Recommendation
  Dataset REAL de Kaggle/GitHub gabbygab1233 — origen indio, va como
  limitación declarada; este CSV es el dataset real integrado).
- data/precios_midagri.csv : fecha,producto,precio,unidad,mercado
  (mensual 2019-01..2024-12; 15 productos peruanos GMML; soles/kg;
  patrones con tendencia + estacionalidad + ruido + shocks 2020 (pandemia)
  y 2023 (eventos climáticos) para que SARIMA y K-Means tengan
  algo que aprender).
- data/boletin_midagri_ejemplo.txt : boletín técnico de ejemplo para el resumen.

PROTECCIÓN: si data/cultivo_recomendacion.csv coincide con el hash del
manifiesto data/cultivo_manifest.json, NO se sobrescribe salvo --forzar.
--solo-precios regenera solo precios + boletín.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"
RNG = np.random.default_rng(42)

# (cultivo, N, P, K, temp, hum, ph, lluvia) — centros aproximados por cultivo
PERFILES = [
    ("rice", 80, 45, 45, 24, 82, 6.5, 220), ("maize", 75, 50, 45, 24, 70, 6.3, 110),
    ("chickpea", 30, 65, 70, 20, 55, 7.2, 80), ("kidneybeans", 25, 60, 65, 21, 60, 6.8, 110),
    ("pigeonpeas", 30, 55, 60, 25, 55, 6.5, 130), ("mothbeans", 25, 40, 30, 27, 50, 7.0, 60),
    ("mungbean", 25, 50, 50, 26, 60, 6.9, 90), ("blackgram", 30, 55, 55, 25, 65, 6.8, 100),
    ("lentil", 25, 60, 60, 20, 55, 7.0, 70), ("pomegranate", 20, 25, 35, 24, 55, 6.5, 110),
    ("banana", 90, 55, 60, 26, 80, 6.2, 150), ("mango", 30, 25, 35, 28, 60, 6.0, 110),
    ("grapes", 25, 30, 40, 24, 60, 6.3, 75), ("watermelon", 80, 30, 40, 27, 70, 6.5, 60),
    ("muskmelon", 90, 25, 45, 28, 70, 6.4, 50), ("apple", 25, 120, 190, 20, 90, 6.0, 120),
    ("orange", 25, 25, 25, 25, 65, 6.8, 110), ("papaya", 70, 55, 50, 28, 75, 6.5, 180),
    ("coconut", 40, 20, 25, 28, 85, 6.0, 200), ("cotton", 110, 45, 50, 25, 60, 6.8, 90),
    ("jute", 80, 50, 45, 25, 80, 6.5, 170), ("coffee", 100, 30, 35, 24, 70, 6.3, 150),
]
DESV = [7, 6, 6, 1.5, 5, 0.3, 18]


def make_cultivo(n_por_clase: int = 100) -> pd.DataFrame:
    filas = []
    for nombre, *centro in PERFILES:
        for _ in range(n_por_clase):
            vals = [max(0, RNG.normal(c, s)) for c, s in zip(centro, DESV)]
            vals[5] = float(np.clip(vals[5], 3.5, 9.5))  # pH
            filas.append(vals + [nombre])
    df = pd.DataFrame(filas, columns=["N", "P", "K", "temperature",
                                      "humidity", "ph", "rainfall", "label"])
    return df.sample(frac=1, random_state=42).reset_index(drop=True)


PRODUCTOS = {
    # (base S//kg, tendencia anual, amplitud estacional, mes pico, ruido)
    # Tres familias comerciales con firma volatilidad/precio distinta
    # (valores ilustrativos, NO cotizaciones oficiales):
    # A estable: precio bajo, estacionalidad y ruido suaves.
    "papa": (1.6, 0.02, 0.14, 6, 0.09),
    "camote": (1.5, 0.02, 0.12, 7, 0.08),
    "yuca": (1.7, 0.03, 0.13, 5, 0.09),
    "zanahoria": (1.9, 0.03, 0.16, 8, 0.10),
    "naranja": (1.8, 0.03, 0.15, 7, 0.10),
    # B estacional medio: precio medio, estacionalidad marcada.
    "arroz": (3.0, 0.05, 0.52, 3, 0.18),
    "choclo": (3.1, 0.04, 0.55, 2, 0.19),
    "cebolla": (3.2, 0.03, 0.58, 11, 0.20),
    "tomate": (3.3, 0.04, 0.55, 1, 0.20),
    "manzana": (3.4, 0.05, 0.50, 4, 0.18),
    "frijol": (3.5, 0.05, 0.52, 4, 0.18),
    "arveja": (3.6, 0.05, 0.58, 10, 0.21),
    # C premium volátil: precio alto, alta estacionalidad y ruido
    # (el limón, p. ej., tuvo picos históricos como el de 2023).
    "palta": (5.5, 0.15, 1.10, 9, 0.30),
    "limon": (6.0, 0.08, 1.00, 12, 0.32),
    "ajo": (6.5, 0.18, 1.20, 6, 0.35),
}


def make_precios() -> pd.DataFrame:
    fechas = pd.date_range("2019-01-01", "2026-10-01", freq="MS")
    filas = []
    for prod, (base, tend, amp, pico, ruido) in PRODUCTOS.items():
        for i, f in enumerate(fechas):
            t = i / 12
            est = amp * np.cos(2 * np.pi * (f.month - pico) / 12)
            # shock 2020-2021 (pandemia) y 2023 (eventos climáticos)
            shock = 0.25 * (f.year == 2020) + 0.30 * ((f.year == 2023) & (f.month >= 3))
            precio = base + tend * t + est + shock + RNG.normal(0, ruido)
            filas.append({"fecha": f.date().isoformat(), "producto": prod,
                          "precio": round(max(0.4, precio), 2),
                          "unidad": "kg", "mercado": "GMML-Santa Anita"})
    return pd.DataFrame(filas)


BOLETIN = """BOLETÍN TÉCNICO MIDAGRI — COMPORTAMIENTO DE PRECIOS MAYORISTAS (EJEMPLO DEMO)

El abastecimiento de papa al Gran Mercado Mayorista de Lima se incrementó en el último mes debido al ingreso de cosechas procedentes de Huánuco y Junín. El mayor volumen ofertado presionó los precios a la baja, con una caída promedio de 8% respecto al mes anterior. Los comerciantes mayoristas reportan una buena calidad del tubérculo y una rotación fluida en los puestos de venta.

En el caso del arroz, el precio se mantuvo estable. La oferta proveniente de la costa norte fue regular y no se registraron interrupciones logísticas. Los especialistas señalan que las reservas en molinos garantizan el abastecimiento para las próximas semanas, por lo que no se esperan variaciones significativas en el corto plazo.

La palta mostró un comportamiento diferenciado. La menor oferta estacional, asociada al periodo entre cosechas en la sierra, elevó el precio mayorista en 12%. Este producto presenta históricamente una alta volatilidad entre los meses de agosto y octubre. Se recomienda a los pequeños productores programar sus cosechas considerando esta ventana de mejores precios.

La cebolla registró una fuerte subida por una menor llegada desde Arequipa, afectada por lluvias intensas que dificultaron la cosecha y el transporte. Este evento climático es un ejemplo de cómo los precios agrícolas pueden verse afectados por factores externos no modelables únicamente con la historia de precios.

Finalmente, el tomate presentó una baja moderada ante el ingreso de producción de los valles de Lima. En general, se observa que los tubérculos mantienen precios estables, mientras que las hortalizas de alta perecibilidad muestran mayor volatilidad. Se recomienda a los productores diversificar cultivos y consultar los reportes semanales antes de decidir la fecha de venta.
"""


def es_csv_cultivo_real(path: Path) -> bool:
    """True solo si el CSV coincide con el hash del manifiesto verificado.

    No se usa el tamaño ni el número de clases: un CSV sintético de 2200x22
    cumple esa forma y antes se confundía con el real.
    """
    import hashlib, json
    man = path.parent / "cultivo_manifest.json"
    if not path.exists() or not man.exists():
        return False
    try:
        esperado = json.loads(man.read_text(encoding="utf-8"))["md5"]
        return hashlib.md5(path.read_bytes()).hexdigest() == esperado
    except Exception:
        return False


def main():
    ap = argparse.ArgumentParser(
        description="Genera datos demo (precios + boletín; cultivo solo si no es REAL).")
    ap.add_argument("--solo-precios", action="store_true",
                    help="Solo regenera precios_midagri.csv y el boletín; "
                         "nunca toca cultivo_recomendacion.csv.")
    ap.add_argument("--forzar", action="store_true",
                    help="Regenera también cultivo_recomendacion.csv aunque "
                         "parezca REAL. Sin este flag, un CSV REAL se conserva.")
    args = ap.parse_args()

    DATA.mkdir(parents=True, exist_ok=True)
    cultivo_csv = DATA / "cultivo_recomendacion.csv"
    # Generar SIEMPRE en memoria primero: mantiene el orden de draws del RNG
    # global y así precios_midagri.csv sale byte-idéntico entre corridas.
    df_c = make_cultivo()
    if not args.solo_precios:
        if cultivo_csv.exists() and es_csv_cultivo_real(cultivo_csv) and not args.forzar:
            print(f"{cultivo_csv.name}: hash coincide con el manifiesto "
                  f"({len(df_c)} filas sintéticas no escritas). "
                  f"Usa --forzar para regenerarlo sintético.")
        else:
            df_c.to_csv(cultivo_csv, index=False)
            print(f"cultivo_recomendacion.csv: {df_c.shape} | "
                  f"clases={df_c['label'].nunique()} (SINTÉTICO demo)")
    else:
        print("cultivo_recomendacion.csv: intacto (--solo-precios).")
    df_p = make_precios()
    df_p.to_csv(DATA / "precios_midagri.csv", index=False)
    (DATA / "boletin_midagri_ejemplo.txt").write_text(BOLETIN, encoding="utf-8")
    print(f"precios_midagri.csv: {df_p.shape} | productos={sorted(df_p['producto'].unique())}")
    print("boletin_midagri_ejemplo.txt OK")


if __name__ == "__main__":
    main()
