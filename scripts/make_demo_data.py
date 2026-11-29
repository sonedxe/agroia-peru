"""Genera datos DEMO sintéticos con la estructura de las fuentes reales.

- data/cultivo_recomendacion.csv : N,P,K,temperature,humidity,ph,rainfall,label
  (22 cultivos, ~100 filas por cultivo; rangos inspirados en el Crop
  Recommendation Dataset de Kaggle — origen indio, va como limitación).
Prices are NOT generated here: they are real data downloaded from MIDAGRI
SISAP with scripts/descargar_precios.py (data/precios_midagri.csv).
- data/boletin_midagri_ejemplo.txt : boletín técnico de ejemplo para el resumen.
"""
from __future__ import annotations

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


BOLETIN = """BOLETÍN TÉCNICO MIDAGRI — COMPORTAMIENTO DE PRECIOS MAYORISTAS (EJEMPLO DEMO)

El abastecimiento de papa al Gran Mercado Mayorista de Lima se incrementó en el último mes debido al ingreso de cosechas procedentes de Huánuco y Junín. El mayor volumen ofertado presionó los precios a la baja, con una caída promedio de 8% respecto al mes anterior. Los comerciantes mayoristas reportan una buena calidad del tubérculo y una rotación fluida en los puestos de venta.

En el caso del arroz, el precio se mantuvo estable. La oferta proveniente de la costa norte fue regular y no se registraron interrupciones logísticas. Los especialistas señalan que las reservas en molinos garantizan el abastecimiento para las próximas semanas, por lo que no se esperan variaciones significativas en el corto plazo.

La palta mostró un comportamiento diferenciado. La menor oferta estacional, asociada al periodo entre cosechas en la sierra, elevó el precio mayorista en 12%. Este producto presenta históricamente una alta volatilidad entre los meses de agosto y octubre. Se recomienda a los pequeños productores programar sus cosechas considerando esta ventana de mejores precios.

La cebolla registró una fuerte subida por una menor llegada desde Arequipa, afectada por lluvias intensas que dificultaron la cosecha y el transporte. Este evento climático es un ejemplo de cómo los precios agrícolas pueden verse afectados por factores externos no modelables únicamente con la historia de precios.

Finalmente, el tomate presentó una baja moderada ante el ingreso de producción de los valles de Lima. En general, se observa que los tubérculos mantienen precios estables, mientras que las hortalizas de alta perecibilidad muestran mayor volatilidad. Se recomienda a los productores diversificar cultivos y consultar los reportes semanales antes de decidir la fecha de venta.
"""


def main():
    DATA.mkdir(parents=True, exist_ok=True)
    df_c = make_cultivo()
    df_c.to_csv(DATA / "cultivo_recomendacion.csv", index=False)
    (DATA / "boletin_midagri_ejemplo.txt").write_text(BOLETIN, encoding="utf-8")
    print(f"cultivo_recomendacion.csv: {df_c.shape} | clases={df_c['label'].nunique()}")
    print("boletin_midagri_ejemplo.txt OK")


if __name__ == "__main__":
    main()
