# Manual de instalación — AgroIA Perú

## 1. Requisitos

| Requisito | Detalle |
|---|---|
| SO | Windows 10/11, macOS 12+, o Linux (Ubuntu 20.04+) |
| Python | 3.10, 3.11 o 3.12 (recomendado 3.11) |
| RAM / disco | 4 GB RAM, 2 GB libres (datasets demo + modelos < 50 MB) |
| GPU | **No necesaria**, salvo para entrenar el módulo de imágenes (usar Google Colab) |
| Internet | Solo para instalar dependencias y descargar PlantVillage (módulo de imágenes) |

> ⚠️ El proyecto se desarrolló y verificó con Python 3.14 en macOS. Si usas 3.14 y algún
> paquete falla al compilar, preferí Python 3.11 (más compatible con `tensorflow`).

## 2. Instalación paso a paso

```bash
# 1. Clonar / copiar el proyecto
cd agroia-peru

# 2. Crear entorno virtual
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 3. Instalar dependencias (usa --no-cache-dir si tienes poco disco)
pip install -r requirements.txt

# 4. Datos: los datos reales ya vienen en data/. Para volver a descargarlos:
#    python scripts/descargar_precios.py   # MIDAGRI SISAP, ~4 min
#    python scripts/descargar_cultivo.py   # Crop Recommendation, verifica SHA-256

# 5. Entrenar los modelos (sin GPU). Los .pkl no vienen en el repositorio por
#    seguridad (un pickle puede ejecutar código al cargarse): se generan aquí.
python scripts/train_cultivo.py    # → models/rf_cultivo.pkl + .json (segundos)
python scripts/train_hojas.py      # → models/hojas_sklearn.pkl + .json (baja un subset de PlantVillage, ~5 min)
python scripts/train_precios.py    # → models/precios_<producto>.json (varios minutos)
python scripts/train_grupos.py     # → models/grupos.json

# 6. Ejecutar la aplicación
Opción A (recomendada): `bash start.sh` — crea el venv, instala, genera datos,
entrena lo que falte y levanta backend (:8000) y frontend (:5173).

Opción B (dos terminales, entorno activado en ambas)
# Terminal 1 — backend
uvicorn backend.main:app --reload --port 8000
# Terminal 2 — frontend
cd frontend && npm install && npm run dev
```

Abren: frontend `http://localhost:5173` · API y docs Swagger `http://localhost:8000/docs`.

## 3. Verificación de la instalación

- Al abrir la app, la sección **Inicio** muestra el estado de los modelos:
  `rf_cultivo.pkl ✅`, `precios_*.json ✅`, `grupos.json ✅`, `hojas_sklearn.pkl ✅`,
  `mobilenet_hojas.h5 ⏳ pendiente` (esperado en el avance).
- Prueba rápida: en **Cultivo**, acepta los valores por defecto y pulsa
  *Recomendar cultivo* → debe responder un cultivo con su confianza.
- Prueba rápida: en **Resumen → Ejemplo MIDAGRI → Resumir** → debe devolver
  3 frases.

## 4. Módulo de imágenes (entrenamiento en Colab)

La app **funciona sin este modelo** (modo DEMO heurístico, etiquetado).
Para el modelo real:

1. Descarga PlantVillage (Kaggle: `plantvillage-dataset`, ~1 GB) y quédate con
   5 clases (ej.: `Tomato___healthy`, `Tomato___Early_blight`,
   `Potato___Late_blight`, `Corn___Common_rust`, `Grape___Esca`).
2. Organiza en `data/plantvillage/train/<clase>/` y `data/plantvillage/val/<clase>/`
   (80/20).
3. En Google Colab con GPU (Entorno de ejecución → GPU), instala
   `tensorflow` (`requirements.txt` trae la línea comentada), sube `src/hojas.py` y ejecuta:

```python
from src.hojas import entrenar
entrenar("data/plantvillage", "models/mobilenet_hojas.h5",
         img_size=(160, 160), epochs=10)
```

4. Descarga el `.h5` resultante a `models/mobilenet_hojas.h5` y reinicia la app.

## 5. Solución de problemas

| Problema | Causa probable / solución |
|---|---|
| `ModuleNotFoundError: pandas` | Olvidaste activar el venv (`source .venv/bin/activate`) |
| `Modelo no entrenado` en la app | Ejecuta los scripts de `scripts/` en orden |
| `No space left on device` al instalar | Instala con `pip install --no-cache-dir -r requirements.txt` |
| `multi_class` / error en sklearn | Actualiza sklearn: `pip install -U scikit-learn` (el código ya es compatible con ≥1.3) |
| SARIMA no converge (warning) | Es solo un aviso; el modelo igual se guarda. Si persiste, reduce a `order=(1,1,1)` sin estacional |
| Puerto 8000/5173 ocupado | `uvicorn backend.main:app --port 8001` / `npm run dev -- --port 5174` (y ajusta la URL del API en `frontend/src/lib/api.js`) |
| PDF sin texto extraíble | El PDF es escaneado: usa OCR antes (limitación declarada) |

## 6. Estructura de artefactos generados

```
data/    cultivo_recomendacion.csv (real, 2200×8) · precios_midagri.csv (real, 22 productos 2010–2026 (hasta octubre)) · boletin_*.txt
models/  rf_cultivo.pkl/.json · hojas_sklearn.pkl/.json · precios_<prod>.json · grupos.json  (los .pkl se generan localmente)
         mobilenet_hojas.h5 (pendiente, Colab)
```
