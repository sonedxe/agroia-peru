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

# Hilo conductor: cultivos del recomendador -> productos con serie de precios
# reales (MIDAGRI SISAP, ver scripts/descargar_precios.py). Los cultivos sin
# equivalente en el mercado mayorista de Lima muestran "sin serie disponible".
MAPA_CULTIVO_PRODUCTO = {
    "rice": "arroz",
    "maize": "maiz",
    "chickpea": "garbanzo",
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
}

PRODUCTOS_CON_SERIE = [
    "papa", "cebolla", "tomate", "zanahoria", "ajo", "yuca", "camote", "limon",
    "arroz", "maiz", "frijol", "garbanzo", "lenteja", "palta", "mango", "manzana",
    "naranja", "papaya", "platano", "sandia", "melon", "uva",
]
MAPA_CULTIVO_PRODUCTO.update({p: p for p in PRODUCTOS_CON_SERIE})


def cultivo_a_producto(cultivo: str) -> str | None:
    """Traduce la etiqueta del recomendador al producto de la serie de precios."""
    return MAPA_CULTIVO_PRODUCTO.get(cultivo.lower().strip())
