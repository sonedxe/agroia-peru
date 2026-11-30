# AgroIA Perú — plataforma de software inteligente para apoyar decisiones de pequeños productores agrícolas mediante aprendizaje automático

**Curso:** Software Inteligente — Trabajo Final (Semana 14: avance 50% / Semana 15: 100% + exposición)

## Hilo conductor: el cultivo

1. El usuario ingresa condiciones de su terreno → el sistema **recomienda un cultivo** (Random Forest elegido por validación cruzada entre 3 modelos).
2. Ve el **pronóstico de precio** mayorista de ese cultivo (baseline estacional vs SARIMA vs Holt-Winters, gana el de menor error).
3. Consulta **a qué grupo pertenece** el producto según comportamiento de su precio — riesgo y estacionalidad (K-Means vs jerárquico, k por silhouette, PCA).
4. Sube una **foto de una hoja** para detectar enfermedades (MobileNetV2, transferencia de aprendizaje).
5. Pega un informe técnico / PDF de MIDAGRI y obtiene su **resumen** (TextRank extractivo).

## Estructura

```
agroia-peru/
├── backend/main.py             # API FastAPI (/api/cultivo, /api/precios, /api/grupos, /api/hojas, /api/resumen)
├── frontend/                   # Vite + React (router, contexto de flujo, gráficos recharts)
│   └── src/pages/              # Inicio | Cultivo | Precios | Grupos | Hojas | Resumen
├── requirements.txt            # backend + entrenamiento (versiones fijadas)
├── src/
│   ├── cultivo.py          # Módulo 1: predicción (LogReg vs RF vs HistGB) — entrenar/predecir/evaluar
│   ├── precios.py          # Módulo 2: series temporales (baseline, SARIMA, Holt-Winters)
│   ├── grupos.py           # Módulo 4: clustering (K-Means vs jerárquico sobre medidas de precio + PCA)
│   ├── hojas.py            # Módulo 3: imágenes (MobileNetV2 ONNX + regresión logística, sin pickle)
│   ├── resumen.py          # Módulo 5: resumen (TextRank extractivo + ROUGE-1)
│   └── utils.py
├── scripts/
│   ├── make_demo_data.py   # Escribe el boletín de ejemplo (no toca datos reales)
│   ├── descargar_cultivo.py # Descarga el Crop Recommendation dataset (SHA-256 verificado)
│   ├── descargar_precios.py # Descarga precios reales de MIDAGRI (SISAP)
│   ├── train_cultivo.py
│   ├── train_precios.py
│   ├── train_grupos.py
│   ├── train_hojas.py       # entrena con PlantVillage y mide en campo con PlantDoc
│   ├── preparar_mobilenet.py # prepara el extractor MobileNetV2 (ONNX, SHA-256 verificado)
│   └── smoke.py             # 13 pruebas API → docs/evidencia_smoke.json
├── data/                   # CSVs, PDFs, imágenes (no versionar datasets grandes)
├── models/                 # métricas .json versionadas; los .pkl se generan localmente (no se versionan)
└── docs/
    ├── manual-instalacion.md
    ├── manual-usuario.md
    ├── deuda-tecnica.md     # problemas conocidos y mejoras pendientes
    └── informe-tecnico.md
```

Cada módulo expone la misma interfaz: `entrenar()`, `predecir()`, `evaluar()`.

## Inicio rápido

```bash
cd agroia-peru
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 1. Datos: los datos reales ya vienen en data/ (precios MIDAGRI y cultivos).
#    Para volver a descargarlos: python scripts/descargar_precios.py
#                                python scripts/descargar_cultivo.py

# 2. Entrenar módulos tabulares + series + clustering (rápido, sin GPU)
python scripts/train_cultivo.py
python scripts/train_precios.py
python scripts/train_grupos.py

# 3. Ejecutar la aplicación (2 terminales)
# Terminal 1 — backend API
uvicorn backend.main:app --reload --port 8000   # http://localhost:8000/docs

# Terminal 2 — frontend React
cd frontend && npm install && npm run dev       # http://localhost:5173
```

> **Módulo de imágenes:** el modelo ya viene en el repositorio (`models/mobilenetv2_features.onnx`
> + `models/hojas_cabeza.npz`, sin pickle) y funciona sin internet ni GPU. Para reentrenarlo:
> `python scripts/train_hojas.py` (descarga PlantVillage y PlantDoc).

## Fuentes de datos (verificar antes de comprometer en el informe final)

| Módulo | Fuente | Estado |
|---|---|---|
| Predicción | Crop Recommendation dataset (Figshare/Kaggle, CC BY 4.0, origen India — va como limitación) | **Real**: `data/cultivo_recomendacion.csv`, 2200 filas |
| Series + Clustering | Precios mayoristas MIDAGRI (SISAP) | **Real**: `data/precios_midagri.csv`, 22 productos, 2010–2026 (hasta octubre) |
| Imágenes | PlantVillage (laboratorio, CC0) + PlantDoc (campo, CC BY 4.0) | **Real**: 11 clases de papa, tomate y maíz; prueba de campo |
| Resumen | Boletines MIDAGRI / INIA en PDF | Ejemplo en `data/boletin_midagri_ejemplo.txt` |

## Métricas (resumen)

| Módulo | Técnica | Evaluación |
|---|---|---|
| Predicción | LogReg vs Random Forest vs HistGB (validación cruzada) | F1 en CV y en prueba aparte, calibración (ECE), importancia por permutación |
| Series | Baseline vs SARIMA (orden por AIC) vs Holt-Winters | MAE, RMSE, MAPE walk-forward + intervalo de confianza |
| Imágenes | MobileNetV2 congelada (ONNX) + regresión logística | F1 en CV y laboratorio, aciertos en campo, regla de confianza + foto atípica |
| Clustering | K-Means vs jerárquico (Ward), k=2..6 por silhouette + PCA | Silhouette, método del codo, interpretación de grupos |
| Resumen | TextRank extractivo (+ mT5 opcional) | ROUGE-1 en 3–5 documentos + revisión manual |

Detalle completo en `docs/informe-tecnico.md`.
