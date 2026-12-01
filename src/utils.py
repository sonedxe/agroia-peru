"""Utilidades compartidas: rutas, carga de modelos, validación."""
from __future__ import annotations

from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"
MODELS = BASE / "models"

CULTIVO_MODEL = MODELS / "cultivo_peru.pkl"
PRECIOS_RESUMEN = MODELS / "precios_metricas.json"
GRUPOS_MODEL = MODELS / "grupos.json"
HOJAS_MODEL = MODELS / "mobilenet_hojas.h5"

# Hilo conductor: cultivos del recomendador (clases de la ENA 2019) -> producto con
# serie de precios reales (MIDAGRI SISAP). Los que no tienen precio mayorista en Lima
# se ofrecen igual y la app sugiere el mejor cultivo que sí tiene precio.
MAPA_CULTIVO_PRODUCTO = {
    "papa": "papa",
    "maiz_amarillo_duro": "maiz",
    "arroz": "arroz",
    "platano": "platano",
    "palta": "palta",
    "yuca": "yuca",
    "vid": "uva",
    "citricos": "naranja",
    "mango": "mango",
    "cebolla": "cebolla",
    "camote": "camote",
    "papaya": "papaya",
}

# Display names (Spanish) for the crop classes built from ENA 2019.
NOMBRES_CULTIVO = {
    "papa": "papa", "maiz_amilaceo": "maíz amiláceo", "maiz_amarillo_duro": "maíz amarillo duro",
    "arroz": "arroz", "cafe": "café", "cacao": "cacao", "platano": "plátano", "yuca": "yuca",
    "palta": "palta", "quinua": "quinua", "trigo": "trigo", "cebada": "cebada", "haba": "haba",
    "arveja": "arveja", "olluco": "olluco", "vid": "vid (uva)", "citricos": "cítricos",
    "mango": "mango", "cana_azucar": "caña de azúcar", "cebolla": "cebolla", "papaya": "papaya",
    "camote": "camote",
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
