"""Utilidades compartidas: rutas, carga de modelos, validación."""
from __future__ import annotations

from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"
MODELS = BASE / "models"

CULTIVO_MODEL = MODELS / "rf_cultivo.pkl"
PRECIOS_RESUMEN = MODELS / "precios_metricas.json"
GRUPOS_MODEL = MODELS / "kmeans_grupos.pkl"
HOJAS_MODEL = MODELS / "mobilenet_hojas.h5"

# Hilo conductor: cultivos del recomendador -> productos con serie de precios.
# Solo 5 productos tienen serie; el resto muestra mensaje de "sin serie disponible".
MAPA_CULTIVO_PRODUCTO = {
    "rice": "arroz",
    "maize": "maiz",          # sin serie demo -> la app lo indica y sugiere papa/arroz
    "chickpea": "arveja",
    "kidneybeans": "frijol",
    "pigeonpeas": "frijol",
    "mothbeans": "frijol",
    "mungbean": "frijol",
    "blackgram": "frijol",
    "lentil": "lenteja",
    "pomegranate": "granada",
    "banana": "platano",
    "mango": "mango",
    "grapes": "uva",
    "watermelon": "sandia",
    "muskmelon": "melon",
    "apple": "manzana",
    "orange": "naranja",
    "papaya": "papaya",
    "coconut": "coco",
    "cotton": "algodon",
    "jute": "yute",
    "coffee": "cafe",
    # aliases directos de la serie demo
    "papa": "papa",
    "arroz": "arroz",
    "palta": "palta",
    "cebolla": "cebolla",
    "tomate": "tomate",
}

PRODUCTOS_CON_SERIE = ["papa", "arroz", "palta", "cebolla", "tomate"]


def cultivo_a_producto(cultivo: str) -> str | None:
    """Traduce la etiqueta del recomendador al producto de la serie de precios."""
    return MAPA_CULTIVO_PRODUCTO.get(cultivo.lower().strip())
