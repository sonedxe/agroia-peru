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

# Hilo conductor: cultivos del recomendador (17 clases en inglés) -> productos
# con serie de precios (15 productos peruanos GMML-Santa Anita).
# Todo cultivo del modelo tiene un producto_serie válido (ningún None):
# 22/22 con equivalencias funcionales demo — 4 directos por nombre peruano
# (rice->arroz, maize->choclo, apple->manzana, orange->naranja) + 18
# equivalentes documentados por familia agronómica (criterio abajo).
#
# Criterio de equivalencia (para el informe §4):
#  - directo o nombre peruano: rice->arroz, maize->choclo (maíz amiláceo),
#    apple->manzana, orange->naranja;
#  - legumbre -> legumbre con serie: chickpea y lentil -> arveja;
#    los 5 frijoles -> frijol;
#  - fruta sin serie -> fruta con serie más afín: mango (perenne) -> palta,
#    papaya (tropical) -> limon, uva y granada (templadas) -> manzana,
#    plátano -> naranja (fruta fresca de consumo directo);
#  - hortaliza de fruto bajo riego -> tomate o cebolla: sandía -> tomate,
#    melón -> cebolla (ciclo corto, la más afín con serie);
#  - permanentes tropicales por zona: coco (costa) -> camote,
#    café (selva alta) -> yuca;
#  - fibras sin equivalente (algodón, yute) -> papa, el extensivo con serie.
#  - ajo y zanahoria no reciben ningún cultivo del recomendador de 17 clases;
#    se consultan directo en Precios (siguen en PRODUCTOS_CON_SERIE).
MAPA_CULTIVO_PRODUCTO = {
    "rice": "arroz",
    "maize": "choclo",
    "chickpea": "arveja",
    "kidneybeans": "frijol",
    "pigeonpeas": "frijol",
    "mothbeans": "frijol",
    "mungbean": "frijol",
    "blackgram": "frijol",
    "lentil": "arveja",
    "pomegranate": "manzana",
    "banana": "naranja",
    "mango": "palta",
    "grapes": "manzana",
    "watermelon": "tomate",
    "muskmelon": "cebolla",
    "apple": "manzana",
    "orange": "naranja",
    "papaya": "limon",
    "coconut": "camote",
    "cotton": "papa",
    "jute": "papa",
    # aliases directos de la serie demo (15 productos GMML-Santa Anita)
    "papa": "papa",
    "arroz": "arroz",
    "palta": "palta",
    "cebolla": "cebolla",
    "tomate": "tomate",
    "ajo": "ajo",
    "limon": "limon",
    "zanahoria": "zanahoria",
    "arveja": "arveja",
    "frijol": "frijol",
    "choclo": "choclo",
    "yuca": "yuca",
    "camote": "camote",
    "manzana": "manzana",
    "naranja": "naranja",
}

PRODUCTOS_CON_SERIE = ["papa", "arroz", "palta", "cebolla", "tomate",
                       "ajo", "limon", "zanahoria", "arveja", "frijol",
                       "choclo", "yuca", "camote", "manzana", "naranja"]


# Aptitud para el Perú (el recomendador base es indio con 17 clases).
# DIRECTO: se cultiva en Perú y el precio existe en GMML.
# EQUIVALENTE: no se cultiva (fibra/tropical) -> se muestra el producto GMML
# más afín SOLO como referencia de precio, avisando en UI.
PERU_APTITUD = {
    "rice": ("directo", "Arroz: costa norte y selva."),
    "maize": ("directo", "Maíz/choclo: sierra y costa."),
    "chickpea": ("equivalente", "Garbanzo: poco cultivado en Perú; referencia: arveja."),
    "kidneybeans": ("directo", "Frijol: sierra y costa."),
    "pigeonpeas": ("equivalente", "Gandul: escaso en Perú; referencia: frijol."),
    "mothbeans": ("equivalente", "No se cultiva en Perú; referencia: frijol."),
    "mungbean": ("equivalente", "Frijol mungo: escaso; referencia: frijol."),
    "blackgram": ("equivalente", "No se cultiva en Perú; referencia: frijol."),
    "lentil": ("equivalente", "Lenteja importada mayormente; referencia: arveja."),
    "pomegranate": ("equivalente", "Granada: valles costeros puntuales; referencia: manzana."),
    "banana": ("directo", "Plátano: selva y costa; referencia de precio: naranja."),
    "mango": ("directo", "Mango: Piura y costa; referencia de precio: palta."),
    "grapes": ("directo", "Uva: Ica y costa; referencia de precio: manzana."),
    "watermelon": ("directo", "Sandía: costa; referencia de precio: tomate."),
    "muskmelon": ("directo", "Melón: costa; referencia de precio: cebolla."),
    "apple": ("directo", "Manzana: sierra (Junín)."),
    "orange": ("directo", "Naranja: selva central."),
    "papaya": ("directo", "Papaya: selva; referencia de precio: limón."),
    "coconut": ("equivalente", "Coco: costa norte puntual; referencia: camote."),
    "cotton": ("equivalente", "Algodón: costa en retroceso; referencia: papa."),
    "jute": ("no-apto", "Yute (fibra asiática): NO se cultiva en el Perú. No sembrar por este resultado; consulta a tu técnico y mira papa como referencia de precio extensivo."),
    "coffee": ("directo", "Café: selva alta; referencia de precio: yuca."),
}


def aptitud_peru(cultivo: str) -> dict:
    """Nivel de aplicabilidad en Perú para una etiqueta del modelo."""
    nivel, nota = PERU_APTITUD.get(cultivo.lower().strip(),
                                   ("equivalente", "Referencia de precio."))
    return {"nivel": nivel, "nota": nota}


# Rangos ecológicos FAO EcoCrop (data/ecocrop_17.csv): temperatura, lluvia,
# altitud y pH. Se usan como AVISO agronómico, no como modelo entrenado.
_ECO = None


def _ecocrop():
    global _ECO
    if _ECO is None:
        import csv
        ruta = DATA / "ecocrop_17.csv"
        with open(ruta, encoding="utf-8") as f:
            _ECO = {r["label"]: r for r in csv.DictReader(f)}
    return _ECO


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def aptitud_climatica(cultivo: str, valores: dict) -> dict:
    """Avisos con rangos FAO EcoCrop: altitud, lluvia, temperatura y pH."""
    r = _ecocrop().get((cultivo or "").lower().strip())
    if not r:
        return {}
    temp = _num(valores.get("temperature"))
    lluvia = _num(valores.get("rainfall"))
    ph = _num(valores.get("ph"))
    alt = _num(valores.get("altitud"))
    riego = bool(valores.get("riego"))
    avisos = []
    bloqueante = False
    altmax = _num(r.get("altmax"))
    if alt is not None and altmax and alt > altmax:
        bloqueante = True
        avisos.append(
            f"Altitud {alt:.0f} msnm: por encima del máximo habitual de "
            f"{r['cientifico']} ({altmax:.0f} msnm). El resultado pierde validez.")
    rmin, rmax = _num(r.get("rmin")), _num(r.get("rmax"))
    if lluvia is not None and rmin is not None and lluvia < rmin:
        avisos.append(
            f"Lluvia {lluvia:.0f} mm: por debajo del mínimo de "
            f"{r['cientifico']} ({rmin:.0f} mm)."
            + ("" if riego else " Necesitarías riego; no lo marcaste."))
    elif lluvia is not None and rmax is not None and lluvia > rmax:
        avisos.append(
            f"Lluvia {lluvia:.0f} mm: por encima del máximo de "
            f"{r['cientifico']} ({rmax:.0f} mm); riesgo de hongos y lavado.")
    tmin, tmax = _num(r.get("tmin")), _num(r.get("tmax"))
    if temp is not None and tmin is not None and tmin <= temp <= tmax:
        pass
    elif temp is not None:
        bloqueante = True
        avisos.append(
            f"Temperatura {temp:.0f} °C fuera del rango absoluto de "
            f"{r['cientifico']} ({tmin:.0f}–{tmax:.0f} °C).")
    phmin, phmax = _num(r.get("phmin")), _num(r.get("phmax"))
    if ph is not None and phmin is not None and phmax is not None and not (phmin <= ph <= phmax):
        avisos.append(
            f"pH {ph:.1f} fuera del rango de {r['cientifico']} "
            f"({phmin:.1f}–{phmax:.1f}).")
    return {
        "cientifico": r["cientifico"],
        "altitud_max": altmax,
        "lluvia_min": rmin, "lluvia_max": rmax,
        "temp_min": tmin, "temp_max": tmax,
        "fuente": "FAO EcoCrop (rangos ecológicos)",
        "avisos": avisos,
        "apto": len(avisos) == 0,
        "bloqueante": bloqueante,
    }


def cultivo_a_producto(cultivo: str) -> str | None:
    """Traduce la etiqueta del recomendador al producto de la serie de precios."""
    return MAPA_CULTIVO_PRODUCTO.get(cultivo.lower().strip())


# Etiquetas en español para mostrar en la UI (la etiqueta del modelo va en inglés).
ETIQUETAS_ES = {
    "rice": "Arroz",
    "maize": "Maíz",
    "chickpea": "Garbanzo",
    "kidneybeans": "Frijol",
    "pigeonpeas": "Frijol gandul",
    "mothbeans": "Frijol",
    "mungbean": "Frijol mungo",
    "blackgram": "Frijol negro",
    "lentil": "Lenteja",
    "pomegranate": "Granada",
    "banana": "Plátano",
    "mango": "Mango",
    "grapes": "Uva",
    "watermelon": "Sandía",
    "muskmelon": "Melón",
    "apple": "Manzana",
    "orange": "Naranja",
    "papaya": "Papaya",
    "coconut": "Coco",
    "cotton": "Algodón",
    "jute": "Yute",
    "coffee": "Café",
    # productos (ya están en español; solo capitalizan en la UI si se usa)
    "papa": "Papa",
    "arroz": "Arroz",
    "palta": "Palta",
    "cebolla": "Cebolla",
    "tomate": "Tomate",
    "ajo": "Ajo",
    "limon": "Limón",
    "zanahoria": "Zanahoria",
    "arveja": "Arveja",
    "frijol": "Frijol",
    "choclo": "Choclo",
    "yuca": "Yuca",
    "camote": "Camote",
    "manzana": "Manzana",
    "naranja": "Naranja",
}


def etiqueta_es(nombre: str) -> str:
    """Nombre en español para la UI; si no hay traducción, devuelve el original."""
    return ETIQUETAS_ES.get((nombre or "").lower().strip(), nombre)
