"""Módulo 3 — Imágenes: clasifica enfermedades en hojas (fotos reales).

Cobertura especializada (25 clases de 5 cultivos, PlantVillage):
  tomate 9 enfermedades + sana, manzana 3 + sana, uva 3 + sana,
  maíz 3 + sana, papa 2 + sana. El resto de cultivos se declara
  "próximamente": no se inventa diagnóstico para lo que no se entrenó.

Cadena de modelos (prioridad explícita):
  1. `models/mobilenet_hojas.h5` (MobileNetV2, solo si tensorflow es importable)
  2. `models/hojas_sklearn.pkl` (sklearn sobre HSV+LBP entrenado con subset
     PlantVillage real — scripts/train_hojas.py). ES EL MODELO PRINCIPAL LOCAL.
  3. Heurístico etiquetado (solo si no hay ningún modelo instalado).

Umbral de confianza: 0.70 — por debajo se responde
"no estoy seguro, consulta a un técnico".
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

# Español UI -> etiqueta PlantVillage real.
CLASES_HF = {
    # Papa (2 enfermedades principales + sana)
    "Papa tizon temprano": "Potato___Early_blight",
    "Papa tizon tardio": "Potato___Late_blight",
    "Papa sana": "Potato___healthy",
    # Maíz (3 + sana)
    "Maiz roya comun": "Corn___Common_rust",
    "Maiz tizon norte": "Corn___Northern_Leaf_Blight",
    "Maiz mancha gris": "Corn___Cercospora_leaf_spot Gray_leaf_spot",
    "Maiz sano": "Corn___healthy",
    # Manzana (3 + sana)
    "Manzana sarna": "Apple___Apple_scab",
    "Manzana podredumbre negra": "Apple___Black_rot",
    "Manzana roya cedar": "Apple___Cedar_apple_rust",
    "Manzana sana": "Apple___healthy",
    # Uva (3 + sana)
    "Uva podredumbre negra": "Grape___Black_rot",
    "Uva esca": "Grape___Esca_(Black_Measles)",
    "Uva tizon de hoja": "Grape___Leaf_blight_(Isariopsis_Leaf_Spot)",
    "Uva sana": "Grape___healthy",
    # Tomate (9 + sana)
    "Tomate mancha bacteriana": "Tomato___Bacterial_spot",
    "Tomate tizon temprano": "Tomato___Early_blight",
    "Tomate tizon tardio": "Tomato___Late_blight",
    "Tomate moho de hoja": "Tomato___Leaf_Mold",
    "Tomate septoriosis": "Tomato___Septoria_leaf_spot",
    "Tomate arana roja": "Tomato___Spider_mites Two-spotted_spider_mite",
    "Tomate mancha diana": "Tomato___Target_Spot",
    "Tomate virus amarillo": "Tomato___Tomato_Yellow_Leaf_Curl_Virus",
    "Tomate mosaico": "Tomato___Tomato_mosaic_virus",
    "Tomate sano": "Tomato___healthy",
}

# Cobertura declarada para la UI y el informe (no se inventa lo que falta).
COBERTURA = [
    {"cultivo": "Tomate", "enfermedades": 9, "estado": "completo (PlantVillage)"},
    {"cultivo": "Manzana", "enfermedades": 3, "estado": "completo (PlantVillage)"},
    {"cultivo": "Uva", "enfermedades": 3, "estado": "completo (PlantVillage)"},
    {"cultivo": "Maíz", "enfermedades": 3, "estado": "completo (PlantVillage)"},
    {"cultivo": "Papa", "enfermedades": 2, "estado": "limitado a tizones (PlantVillage)"},
    {"cultivo": "Arroz, café, cacao, palta, frijol", "enfermedades": 0, "estado": "próximamente"},
    {"cultivo": "Otra hoja o enfermedad no listada", "enfermedades": 0, "estado": "se detecta como 'no cubierta' y NO se diagnostica"},
]

# Etiquetas PlantVillage que NO cubrimos: se entrenan como una sola clase
# "Otra hoja (no cubierta)" para que el modelo no las disfrace de una
# enfermedad conocida. Es honestidad, no precisión: esas hojas no se diagnostican.
CLASES_OTRAS = [
    "Background_without_leaves",
    "Cherry___Powdery_mildew", "Cherry___healthy",
    "Peach___Bacterial_spot", "Peach___healthy",
    "Pepper,_bell___Bacterial_spot", "Pepper,_bell___healthy",
    "Strawberry___Leaf_scorch", "Strawberry___healthy",
    "Blueberry___healthy", "Raspberry___healthy",
    "Soybean___healthy", "Squash___Powdery_mildew",
    "Orange___Haunglongbing_(Citrus_greening)",
]
OTRA = "Otra hoja (no cubierta)"

CLASES = list(CLASES_HF.keys()) + [OTRA]
UMBRAL_CONFIANZA = 0.70
MODELO_H5 = Path(__file__).resolve().parent.parent / "models" / "mobilenet_hojas.h5"
MODELO_SK = Path(__file__).resolve().parent.parent / "models" / "hojas_sklearn.pkl"

_tf_model = None
_sk_model = None


def extraer_features(imagen: Image.Image, lado: int = 128) -> np.ndarray:
    """HSV hist 8x8x8 + LBP uniforme + momentos RGB. Compartida train/inferencia."""
    from skimage.feature import local_binary_pattern
    img = imagen.convert("RGB").resize((lado, lado))
    arr = np.asarray(img)
    hsv = np.asarray(img.convert("HSV"))
    hist, _ = np.histogramdd(
        hsv.reshape(-1, 3), bins=(8, 8, 8),
        range=((0, 255), (0, 255), (0, 255)))
    hist = hist.ravel() / max(hist.sum(), 1e-9)
    gris = np.asarray(img.convert("L"))
    lbp = local_binary_pattern(gris, P=8, R=1, method="uniform")
    lbp_hist, _ = np.histogram(lbp.ravel(), bins=59, range=(0, 59))
    lbp_hist = lbp_hist / max(lbp_hist.sum(), 1e-9)
    momentos = np.concatenate([arr[:, :, c].mean().reshape(1) / 255.0
                               for c in range(3)] +
                              [arr[:, :, c].std().reshape(1) / 255.0
                               for c in range(3)])
    return np.concatenate([hist, lbp_hist, momentos]).astype(np.float64)


def _tf_disponible() -> bool:
    try:
        import tensorflow  # noqa: F401
        return True
    except ImportError:
        return False


def hay_modelo_real() -> bool:
    return (MODELO_H5.exists() and _tf_disponible()) or MODELO_SK.exists()


def modo_activo() -> str:
    if MODELO_H5.exists() and _tf_disponible():
        return "modelo_mobilenetv2"
    if MODELO_SK.exists():
        return "sklearn_real"
    return "demo_heuristico"


def _cargar_tf():
    global _tf_model
    if _tf_model is None:
        import tensorflow as tf
        _tf_model = tf.keras.models.load_model(str(MODELO_H5))
    return _tf_model


def _cargar_sk():
    global _sk_model
    if _sk_model is None:
        import joblib
        _sk_model = joblib.load(MODELO_SK)
    return _sk_model


def _preprocesar_tf(imagen: Image.Image, tamaño=(224, 224)) -> np.ndarray:
    img = imagen.convert("RGB").resize(tamaño)
    arr = np.asarray(img, dtype=np.float32) / 255.0
    return np.expand_dims(arr, 0)


def _demo_heuristica(imagen: Image.Image) -> dict:
    """Fallback sin modelo: proporción de verde/amarronado. SOLO último recurso."""
    arr = np.asarray(imagen.convert("RGB").resize((128, 128)), dtype=float)
    r, g, b = arr[:, :, 0].mean(), arr[:, :, 1].mean(), arr[:, :, 2].mean()
    verdor = g / (r + b + 1e-9)
    if verdor > 0.62:
        return {"clase": "Tomate sano", "confianza": 0.55}
    if r > g and r > 110:
        return {"clase": "Tomate tizon temprano", "confianza": 0.52}
    if b > 90 and g < 120:
        return {"clase": "Papa tizon tardio", "confianza": 0.51}
    return {"clase": "Maiz roya comun", "confianza": 0.50}


def _con_top3(clases: list[str], proba: list[float], modo: str) -> dict:
    i = int(np.argmax(proba))
    conf = float(proba[i])
    top = sorted([{"clase": c, "prob": round(float(p), 4)}
                  for c, p in zip(clases, proba)],
                 key=lambda d: d["prob"], reverse=True)[:3]
    margen = conf - (top[1]["prob"] if len(top) > 1 else 0.0)
    # Dos motivos para no diagnosticar: poca confianza o empate entre clases.
    if conf < UMBRAL_CONFIANZA:
        motivo = ("Confianza baja: la foto no se parece lo suficiente a ninguna "
                  "de las enfermedades conocidas. No doy diagnóstico.")
        es_ok = False
    elif margen < 0.10:
        motivo = (f"No puedo distinguir con seguridad entre {clases[i]} y "
                  f"{top[1]['clase']}. Toma otra foto o consulta a un técnico.")
        es_ok = False
    else:
        motivo = ""
        es_ok = True
    return {"clase": clases[i], "confianza": round(conf, 4),
            "es_confiable": bool(es_ok), "modo": modo, "top3": top,
            "margen": round(margen, 4),
            "advertencia": motivo}


def _parece_hoja(imagen: Image.Image) -> bool:
    """Gate simple: una hoja debe tener suficiente verde saturado."""
    arr = np.asarray(imagen.convert("RGB").resize((128, 128)), dtype=float)
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    verde = (g > r * 1.08) & (g > b * 1.08) & (g > 40)
    return float(verde.mean()) >= 0.03


def predecir(imagen: Image.Image) -> dict:
    """Retorna clase, confianza, es_confiable, modo y top3."""
    if not _parece_hoja(imagen):
        return {"clase": "No es una hoja", "confianza": 0.0,
                "es_confiable": False, "modo": modo_activo(), "top3": [],
                "advertencia": ("La foto no parece una hoja: se ve poco verde. "
                                "Toma una foto de una sola hoja con luz natural.")}
    if MODELO_H5.exists() and _tf_disponible():
        modelo = _cargar_tf()
        proba = list(map(float, modelo.predict(
            _preprocesar_tf(imagen), verbose=0)[0]))
        return _con_top3(CLASES, proba, "modelo_mobilenetv2")
    if MODELO_SK.exists():
        bundle = _cargar_sk()
        clases = [str(c) for c in bundle["clases"]]
        proba = list(map(float, bundle["pipeline"].predict_proba(
            extraer_features(imagen).reshape(1, -1))[0]))
        return _con_top3(clases, proba, "sklearn_real")
    d = _demo_heuristica(imagen)
    return {"clase": d["clase"], "confianza": d["confianza"],
            "es_confiable": False, "modo": "demo_heuristico",
            "advertencia": ("No hay modelo de hojas instalado "
                            "(models/hojas_sklearn.pkl). No es un diagnóstico.")}


def entrenar(data_dir: str | Path, destino: str | Path = str(MODELO_H5),
             img_size=(160, 160), epochs: int = 10,
             batch: int = 32) -> dict:
    """Entrena MobileNetV2 (requiere tensorflow + PlantVillage subset en Colab).

    Estructura: data_dir/train/<clase>/*.jpg , data_dir/val/<clase>/*.jpg
    """
    import tensorflow as tf
    from tensorflow.keras import layers, models

    train_ds = tf.keras.utils.image_dataset_from_directory(
        f"{data_dir}/train", image_size=img_size, batch_size=batch)
    val_ds = tf.keras.utils.image_dataset_from_directory(
        f"{data_dir}/val", image_size=img_size, batch_size=batch)
    base = tf.keras.applications.MobileNetV2(
        input_shape=img_size + (3,), include_top=False, weights="imagenet")
    base.trainable = False
    model = models.Sequential([
        tf.keras.layers.Rescaling(1. / 127.5, offset=-1, input_shape=img_size + (3,)),
        base,
        layers.GlobalAveragePooling2D(),
        layers.Dropout(0.2),
        layers.Dense(len(train_ds.class_names), activation="softmax"),
    ])
    model.compile(optimizer="adam", loss="sparse_categorical_crossentropy",
                  metrics=["accuracy"])
    model.fit(train_ds, validation_data=val_ds, epochs=epochs)
    base.trainable = True
    for layer in base.layers[:-30]:
        layer.trainable = False
    model.compile(optimizer=tf.keras.optimizers.Adam(1e-5),
                  loss="sparse_categorical_crossentropy", metrics=["accuracy"])
    hist = model.fit(train_ds, validation_data=val_ds, epochs=max(2, epochs // 2))
    Path(destino).parent.mkdir(parents=True, exist_ok=True)
    model.save(destino)
    return {"val_accuracy": round(float(hist.history["val_accuracy"][-1]), 4),
            "clases": train_ds.class_names,
            "nota": "Evaluar matriz de confusión en test antes del informe final."}


def evaluar(y_true, y_pred) -> dict:
    from sklearn.metrics import accuracy_score, confusion_matrix
    return {"accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
            "matriz_confusion": confusion_matrix(y_true, y_pred).tolist()}
