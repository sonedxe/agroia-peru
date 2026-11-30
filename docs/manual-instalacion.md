# Manual de instalación — AgroIA Perú

## 1. Requisitos

| Requisito | Detalle |
|---|---|
| SO | **macOS 12+ o Linux** (verificado). Windows nativo **no verificado**; usar WSL2. |
| Python | 3.11 recomendado, 3.14 verificado (desarrollo y smoke 17/17 en macOS) |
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
source .venv/bin/activate        # Windows/WSL2: .venv\Scripts\activate

# 3. Instalar dependencias (usa --no-cache-dir si tienes poco disco)
pip install -r requirements.txt

# 4. Generar datos (aumentación temporal declarada, ver informe §4)
python scripts/make_demo_data.py

# 5. Entrenar módulos rápidos (sin GPU, ~1–2 minutos en total)
python scripts/train_cultivo.py    # → models/rf_cultivo.pkl + .json
python scripts/train_precios.py    # → models/sarima_<producto>.pkl + .json
python scripts/train_grupos.py     # → models/kmeans_grupos.pkl + .json

# 6. Ejecutar la aplicación
Opción A (recomendada): `bash start.sh` — crea el venv, instala, genera datos,
entrena lo que falte y levanta backend (:8000) y frontend (:5173).
En máquina limpia, `start.sh` ejecuta `train_hojas.py` una sola vez
(descarga ~1500 imágenes PlantVillage, ~3 min) o reutiliza
`models/hojas_sklearn.pkl` si ya está incluido en el repo.

Opción B (dos terminales, entorno activado en ambas)
# Terminal 1 — backend
uvicorn backend.main:app --reload --port 8000
# Terminal 2 — frontend
cd frontend && npm install && npm run dev
```

Abren: frontend `http://localhost:5173` · API y docs Swagger `http://localhost:8000/docs`.

## 3. Verificación de la instalación

```bash
python scripts/verificar_coherencia.py   # 18 PASS / 0 FAIL
```


- Al abrir la app, la sección **Inicio** muestra el estado de los modelos:
  `rf_cultivo.pkl ✅`, `sarima_*.pkl ✅`, `kmeans_grupos.pkl ✅`,
  hojas en modo `sklearn_real` ✅ (modelo real incluido en `models/`).
  Solo `mobilenet_hojas.h5` queda ⏳ pendiente/opcional (requiere Colab con GPU).
- Prueba rápida: en **Cultivo**, acepta los valores por defecto y pulsa
  *Recomendar cultivo* → debe responder un cultivo con su confianza.
- Prueba rápida: en **Resumen → Ejemplo MIDAGRI → Resumir** → debe devolver
  3 frases.

## 4. Módulo de imágenes (modelo sklearn_real YA incluido)

El modelo principal de hojas **ya viene entrenado** en el repositorio:
`models/hojas_sklearn.pkl` + `models/hojas_sklearn.json`
(clasificador RandomForest sobre HSV 512 + LBP 59 + momentos, entrenado con
subset real de PlantVillage: 26 clases × ~300 imágenes, partición 80/20,
accuracy 0.9263 en test de laboratorio, cobertura ≥0.70 de 0.952).
La app arranca en modo `sklearn_real` sin necesidad de entrenar nada.

`scripts/train_hojas.py` es **opcional**: solo se usa para reentrenar o
regenerar ese modelo (descarga el subset de HuggingFace `DScomp380/plant_village`,
~1500 imágenes, sin GPU, unos minutos):

```bash
python scripts/train_hojas.py
# → regenera models/hojas_sklearn.pkl + .json
```

Solo MobileNetV2 (`models/mobilenet_hojas.h5`) sigue siendo opcional y requiere
GPU (Google Colab). Si existe el `.h5` y `tensorflow` está instalado, tiene
prioridad sobre el modelo sklearn; en caso contrario se usa `sklearn_real`.
El modo DEMO heurístico solo aparece si se borran ambos archivos de `models/`.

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
data/    cultivo_recomendacion.csv (1700×8, 17 clases) + cultivo_manifest.json · precios_midagri.csv (1410 filas) · precios_referencia_boletines.csv (12 referencias, no aplicadas) · boletin_*.txt (3 boletines)
models/  rf_cultivo.pkl/.json · sarima_<prod>.pkl/.json · kmeans_grupos.pkl/.json
         hojas_sklearn.pkl/.json (modelo real incluido) · rouge_resumen.json (evaluación TextRank)
         mobilenet_hojas.h5 (opcional, solo Colab con GPU)
```
