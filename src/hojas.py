"""Módulo 3 — Imágenes: detecta enfermedades en hojas de papa, tomate y maíz.

Transferencia de aprendizaje: MobileNetV2 preentrenada en ImageNet (ONNX, congelada)
convierte cada foto en 1280 características; una cabeza lineal (regresión logística)
decide la clase. La cabeza se guarda como arreglos .npz (sin pickle), así el modelo
completo se versiona y funciona sin internet.

Datos: PlantVillage (laboratorio, CC0) para entrenar; PlantDoc (fotos de campo,
CC BY 4.0) solo para medir cómo rinde fuera del laboratorio.
Un resultado es confiable solo si la confianza es >= 0.70 Y la foto no es atípica:
una foto es atípica si sus características quedan lejos de todas las clases de
entrenamiento (distancia al centroide más cercano mayor al percentil 95 de las
fotos de entrenamiento). Así el modelo no responde "seguro" ante fotos de campo
muy distintas a las de laboratorio.
Interfaz: predecir() / evaluar(); el entrenamiento está en scripts/train_hojas.py.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

MODELS = Path(__file__).resolve().parent.parent / "models"
MODELO_ONNX = MODELS / "mobilenetv2_features.onnx"
CABEZA = MODELS / "hojas_cabeza.npz"
METRICAS = MODELS / "hojas.json"

# Clase (español, UI) -> etiqueta de PlantVillage.
CLASES_PLANTVILLAGE = {
    "Papa sana": "Potato___healthy",
    "Papa tizón temprano": "Potato___Early_blight",
    "Papa tizón tardío (rancha)": "Potato___Late_blight",
    "Tomate sano": "Tomato___healthy",
    "Tomate tizón temprano": "Tomato___Early_blight",
    "Tomate tizón tardío": "Tomato___Late_blight",
    "Tomate septoriosis": "Tomato___Septoria_leaf_spot",
    "Maíz sana": "Corn___healthy",
    "Maíz roya común": "Corn___Common_rust",
    "Maíz tizón foliar": "Corn___Northern_Leaf_Blight",
    "Maíz mancha gris": "Corn___Cercospora_leaf_spot Gray_leaf_spot",
}
CLASES = list(CLASES_PLANTVILLAGE)
# Carpeta de PlantDoc (fotos de campo) -> clase. No hay papa sana ni maíz sano en PlantDoc.
CLASES_PLANTDOC = {
    "Potato leaf early blight": "Papa tizón temprano",
    "Potato leaf late blight": "Papa tizón tardío (rancha)",
    "Tomato leaf": "Tomate sano",
    "Tomato Early blight leaf": "Tomate tizón temprano",
    "Tomato leaf late blight": "Tomate tizón tardío",
    "Tomato Septoria leaf spot": "Tomate septoriosis",
    "Corn rust leaf": "Maíz roya común",
    "Corn leaf blight": "Maíz tizón foliar",
    "Corn Gray leaf spot": "Maíz mancha gris",
}
UMBRAL_CONFIANZA = 0.70
MEDIA = (0.485, 0.456, 0.406)
DESV = (0.229, 0.224, 0.225)

_sesion = None
_cabeza = None


def preprocesar(imagen: Image.Image, lado: int = 224, crop_pct: float = 0.875) -> np.ndarray:
    """timm/ImageNet: lado corto a 256 (bicúbico), recorte central 224, normalizar, NCHW."""
    img = imagen.convert("RGB")
    escala = (lado / crop_pct) / min(img.size)
    img = img.resize((max(lado, round(img.width * escala)), max(lado, round(img.height * escala))),
                     Image.BICUBIC)
    izq, arr = (img.width - lado) // 2, (img.height - lado) // 2
    img = img.crop((izq, arr, izq + lado, arr + lado))
    x = (np.asarray(img, dtype=np.float32) / 255.0 - np.array(MEDIA, np.float32)) / np.array(DESV, np.float32)
    return x.transpose(2, 0, 1)[None, ...]


def _session():
    global _sesion
    if _sesion is None:
        import onnxruntime as ort
        _sesion = ort.InferenceSession(str(MODELO_ONNX), providers=["CPUExecutionProvider"])
    return _sesion


def embeddings(imagenes: list[Image.Image], lote: int = 32) -> np.ndarray:
    """1280 características por imagen (MobileNetV2 congelada)."""
    sesion = _session()
    salida = []
    for i in range(0, len(imagenes), lote):
        x = np.concatenate([preprocesar(im) for im in imagenes[i:i + lote]])
        salida.append(sesion.run(None, {"x": x})[0])
    return np.concatenate(salida)


def guardar_cabeza(ruta: Path, W, b, media, escala, centroides, umbral_distancia) -> None:
    np.savez(ruta, W=np.asarray(W, float), b=np.asarray(b, float),
             media=np.asarray(media, float), escala=np.asarray(escala, float),
             centroides=np.asarray(centroides, float), umbral_distancia=np.asarray(umbral_distancia, float))


def cargar_cabeza(ruta: Path) -> dict:
    with np.load(ruta, allow_pickle=False) as z:
        return {k: z[k] for k in z.files}


def distancia_minima(X: np.ndarray, cab: dict) -> np.ndarray:
    """Distance (standardized space) from each row to the nearest class centroid."""
    Xs = (X - cab["media"]) / cab["escala"]
    return np.min(np.linalg.norm(Xs[:, None, :] - cab["centroides"][None, :, :], axis=2), axis=1)


def es_atipica(distancias: np.ndarray, cab: dict) -> np.ndarray:
    return distancias > float(cab["umbral_distancia"])


def regla_confiable(confianza: float, atipica: bool) -> bool:
    return bool(confianza >= UMBRAL_CONFIANZA and not atipica)


def proba_lineal(X: np.ndarray, cab: dict) -> np.ndarray:
    """Softmax de una regresión logística multinomial sobre X estandarizado."""
    z = ((X - cab["media"]) / cab["escala"]) @ cab["W"].T + cab["b"]
    z -= z.max(axis=1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)


def hay_modelo_real() -> bool:
    return MODELO_ONNX.exists() and CABEZA.exists()


def modo_activo() -> str:
    return "mobilenet_onnx" if hay_modelo_real() else "sin_modelo"


def _info_entrenamiento() -> tuple[list[str], str]:
    """Classes and feature type ("emb" = MobileNet, "hand" = colour/texture) of the saved head."""
    if METRICAS.exists():
        m = json.loads(METRICAS.read_text(encoding="utf-8"))
        return m.get("clases", CLASES), m.get("features", "emb")
    return CLASES, "emb"


def predecir(imagen: Image.Image) -> dict:
    """Retorna clase, confianza, es_confiable, modo, top3 y advertencia."""
    global _cabeza
    if not hay_modelo_real():
        return {"clase": None, "confianza": 0.0, "es_confiable": False, "modo": "sin_modelo",
                "top3": [], "advertencia": ("No hay modelo de hojas en este equipo: ejecuta "
                                            "scripts/train_hojas.py. No es un diagnóstico.")}
    if _cabeza is None:
        _cabeza = cargar_cabeza(CABEZA)
    clases, feat = _info_entrenamiento()
    X = embeddings([imagen]) if feat == "emb" else extraer_features(imagen)[None, :]
    proba = proba_lineal(X, _cabeza)[0]
    atipica = bool(es_atipica(distancia_minima(X, _cabeza), _cabeza)[0])
    i = int(np.argmax(proba))
    conf = float(proba[i])
    es_ok = regla_confiable(conf, atipica)
    top = sorted(({"clase": c, "prob": round(float(p), 4)} for c, p in zip(clases, proba)),
                 key=lambda d: d["prob"], reverse=True)[:3]
    if atipica:
        aviso = ("La foto es muy distinta a las fotos de entrenamiento (laboratorio): el "
                 "resultado es poco fiable. Consulta a un técnico agrícola.")
    elif not es_ok:
        aviso = "Confianza bajo el umbral 0.70: no estoy seguro, consulta a un técnico agrícola."
    else:
        aviso = ""
    return {"clase": clases[i], "confianza": round(conf, 4), "es_confiable": es_ok,
            "foto_atipica": atipica, "modo": "mobilenet_onnx", "top3": top, "advertencia": aviso}


def evaluar(y_true, y_pred) -> dict:
    from sklearn.metrics import accuracy_score, confusion_matrix
    return {"accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
            "matriz_confusion": confusion_matrix(y_true, y_pred).tolist()}


def extraer_features(imagen: Image.Image, lado: int = 128) -> np.ndarray:
    """Medidas hechas a mano (HSV + LBP + momentos de color): solo para comparar."""
    from skimage.feature import local_binary_pattern
    img = imagen.convert("RGB").resize((lado, lado))
    arr = np.asarray(img)
    hsv = np.asarray(img.convert("HSV"))
    hist, _ = np.histogramdd(hsv.reshape(-1, 3), bins=(8, 8, 8),
                             range=((0, 255), (0, 255), (0, 255)))
    hist = hist.ravel() / max(hist.sum(), 1e-9)
    gris = np.asarray(img.convert("L"))
    lbp = local_binary_pattern(gris, P=8, R=1, method="uniform")
    lbp_hist, _ = np.histogram(lbp.ravel(), bins=59, range=(0, 59))
    lbp_hist = lbp_hist / max(lbp_hist.sum(), 1e-9)
    momentos = np.concatenate([arr[:, :, c].mean().reshape(1) / 255.0 for c in range(3)] +
                              [arr[:, :, c].std().reshape(1) / 255.0 for c in range(3)])
    return np.concatenate([hist, lbp_hist, momentos]).astype(np.float64)
