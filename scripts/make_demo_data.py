"""Writes the sample MIDAGRI bulletin used by the summary module.

Real data is NOT generated here (running this script never overwrites it):
- prices: scripts/descargar_precios.py  -> data/precios_midagri.csv (MIDAGRI SISAP)
- crops:  scripts/descargar_cultivo.py  -> data/cultivo_recomendacion.csv (Crop Recommendation)
Output: data/boletin_midagri_ejemplo.txt
"""
from __future__ import annotations

from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"

BOLETIN = """BOLETÍN TÉCNICO MIDAGRI — COMPORTAMIENTO DE PRECIOS MAYORISTAS (EJEMPLO DEMO)

El abastecimiento de papa al Gran Mercado Mayorista de Lima se incrementó en el último mes debido al ingreso de cosechas procedentes de Huánuco y Junín. El mayor volumen ofertado presionó los precios a la baja, con una caída promedio de 8% respecto al mes anterior. Los comerciantes mayoristas reportan una buena calidad del tubérculo y una rotación fluida en los puestos de venta.

En el caso del arroz, el precio se mantuvo estable. La oferta proveniente de la costa norte fue regular y no se registraron interrupciones logísticas. Los especialistas señalan que las reservas en molinos garantizan el abastecimiento para las próximas semanas, por lo que no se esperan variaciones significativas en el corto plazo.

La palta mostró un comportamiento diferenciado. La menor oferta estacional, asociada al periodo entre cosechas en la sierra, elevó el precio mayorista en 12%. Este producto presenta históricamente una alta volatilidad entre los meses de agosto y octubre. Se recomienda a los pequeños productores programar sus cosechas considerando esta ventana de mejores precios.

La cebolla registró una fuerte subida por una menor llegada desde Arequipa, afectada por lluvias intensas que dificultaron la cosecha y el transporte. Este evento climático es un ejemplo de cómo los precios agrícolas pueden verse afectados por factores externos no modelables únicamente con la historia de precios.

Finalmente, el tomate presentó una baja moderada ante el ingreso de producción de los valles de Lima. En general, se observa que los tubérculos mantienen precios estables, mientras que las hortalizas de alta perecibilidad muestran mayor volatilidad. Se recomienda a los productores diversificar cultivos y consultar los reportes semanales antes de decidir la fecha de venta.
"""


def main():
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "boletin_midagri_ejemplo.txt").write_text(BOLETIN, encoding="utf-8")
    print("boletin_midagri_ejemplo.txt OK")


if __name__ == "__main__":
    main()
