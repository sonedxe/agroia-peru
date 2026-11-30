"""Utilidades compartidas: rutas, carga de modelos, validación."""
from __future__ import annotations

from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"
MODELS = BASE / "models"

CULTIVO_MODEL = MODELS / "rf_cultivo.pkl"
PRECIOS_RESUMEN = MODELS / "precios_metricas.json"
GRUPOS_MODEL = MODELS / "grupos.json"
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

# Display names (Spanish) for the crop-recommendation classes.
NOMBRES_CULTIVO = {
    "rice": "arroz", "maize": "maíz", "chickpea": "garbanzo", "kidneybeans": "frijol rojo",
    "pigeonpeas": "frijol de palo (gandul)", "mothbeans": "frijol moth", "mungbean": "frijol mungo",
    "blackgram": "frijol negro (urad)", "lentil": "lenteja", "pomegranate": "granada",
    "banana": "plátano", "mango": "mango", "grapes": "uva", "watermelon": "sandía",
    "muskmelon": "melón", "apple": "manzana", "orange": "naranja", "papaya": "papaya",
    "coconut": "coco", "cotton": "algodón", "jute": "yute", "coffee": "café",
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


UMBRAL_ALTERNATIVA = 0.10  # below this, the alternative is "the closest", not "suitable"


def mejor_alternativa_con_precio(ranking: list[dict]) -> dict | None:
    """First crop in the model's ranking whose product has a price series.

    `ranking` is the full list of {"cultivo", "prob"} sorted by probability.
    `adecuada` is False when the model gives it less than UMBRAL_ALTERNATIVA.
    """
    for item in ranking:
        prod = cultivo_a_producto(item["cultivo"])
        if prod in PRODUCTOS_CON_SERIE:
            return {"cultivo": item["cultivo"], "producto": prod, "prob": item["prob"],
                    "nombre": NOMBRES_CULTIVO.get(item["cultivo"], item["cultivo"]),
                    "adecuada": item["prob"] >= UMBRAL_ALTERNATIVA}
    return None
