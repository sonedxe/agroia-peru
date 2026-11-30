# Manual de instalación — AgroIA Perú

## 1. Requisitos

| Requisito | Detalle |
|---|---|
| SO | Windows 10/11, macOS 12+, o Linux (Ubuntu 20.04+) |
| Python | 3.10, 3.11 o 3.12 (recomendado 3.11) |
| RAM / disco | 4 GB RAM, 2 GB libres (datasets demo + modelos < 50 MB) |
| GPU | **No necesaria** (el módulo de imágenes corre en CPU con ONNX Runtime) |
| Internet | Solo para instalar dependencias (y para reentrenar el módulo de imágenes) |

> ⚠️ El proyecto se desarrolló y verificó con Python 3.14 en macOS. Si usas 3.14 y algún
> paquete falla al compilar, preferí Python 3.11.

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
#    python scripts/descargar_cultivo_peru.py   # INEI ENA 2019/2022/2024 + WorldClim (~240 MB), verifica SHA-256

# 5. Entrenar los modelos (sin GPU). Los .pkl no vienen en el repositorio por
#    seguridad (un pickle puede ejecutar código al cargarse): se generan aquí.
python scripts/train_cultivo.py    # → models/cultivo_peru.pkl + .json (~1 min)
# El modelo de hojas ya viene en models/ (ONNX + .npz). Para reentrenarlo:
# python scripts/train_hojas.py   # baja PlantVillage y PlantDoc, ~10 min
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
  `cultivo_peru.pkl ✅`, `precios_*.json ✅`, `grupos.json ✅`, hojas `mobilenet_onnx ✅`.
- Prueba rápida: en **Cultivo**, acepta los valores por defecto y pulsa
  *Recomendar cultivo* → debe responder un cultivo con su confianza.
- Prueba rápida: en **Resumen → Ejemplo MIDAGRI → Resumir** → debe devolver
  3 frases.

## 4. Módulo de imágenes

El modelo viene en el repositorio y no necesita GPU ni internet:
`models/mobilenetv2_features.onnx` (MobileNetV2 congelada, ONNX) y
`models/hojas_cabeza.npz` (clasificador lineal y detector de fotos atípicas, sin pickle).

Para reentrenarlo (unos 10 minutos, con internet):

```bash
python scripts/preparar_mobilenet.py  # solo si falta el .onnx (requiere el paquete onnx)
python scripts/train_hojas.py         # PlantVillage (entrenamiento) + PlantDoc (prueba de campo)
```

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
data/    cultivo_peru_distritos.csv (real, 1679 distritos) · precios_midagri.csv (real, 22 productos 2010–2026 (hasta octubre)) · boletin_*.txt
models/  cultivo_peru.pkl/.json (el .pkl se genera localmente) · precios_<prod>.json · grupos.json
         mobilenetv2_features.onnx · hojas_cabeza.npz · hojas.json
```
