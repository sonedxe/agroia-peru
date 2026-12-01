# AgroIA Perú — plataforma de software inteligente para apoyar decisiones de pequeños productores agrícolas mediante aprendizaje automático

**Curso:** Software Inteligente — Trabajo Final (Semana 14: avance 50% / Semana 15: 100% + exposición)

## Hilo conductor: el cultivo

1. El usuario ingresa condiciones de su terreno → el sistema **recomienda cultivos** según su distrito o sus condiciones (datos reales del Perú: INEI ENA 2019, 2022 y 2024 + WorldClim).
2. Ve el **pronóstico de precio** mayorista de ese cultivo (baseline estacional vs SARIMA vs Holt-Winters vs SARIMAX con El Niño costero, gana el de menor error).
3. Consulta **a qué grupo pertenece** el producto según comportamiento de su precio — riesgo y estacionalidad (K-Means vs jerárquico, k por silhouette, PCA).
4. Sube una **foto de una hoja** para detectar enfermedades (MobileNetV2, transferencia de aprendizaje).
5. Pega un informe técnico, boletín o PDF y obtiene su **resumen** (TextRank extractivo, evaluado con artículos reales).

## Estructura

```
agroia-peru/
├── backend/main.py             # API FastAPI (/api/cultivo, /api/precios, /api/grupos, /api/hojas, /api/resumen)
├── frontend/                   # Vite + React (router, contexto de flujo, gráficos recharts)
│   └── src/pages/              # Inicio | Cultivo | Precios | Grupos | Hojas | Resumen
├── requirements.txt            # backend + entrenamiento (versiones fijadas)
├── src/
│   ├── cultivo.py          # Módulo 1: predicción (cultivos principales por distrito, Random Forest multi-etiqueta)
│   ├── precios.py          # Módulo 2: series temporales (baseline, SARIMA, Holt-Winters, SARIMAX + El Niño)
│   ├── grupos.py           # Módulo 4: clustering (K-Means vs jerárquico sobre medidas de precio + PCA)
│   ├── hojas.py            # Módulo 3: imágenes (MobileNetV2 ONNX + regresión logística, sin pickle)
│   ├── resumen.py          # Módulo 5: resumen (primeras frases / TextRank / TextRank + MMR + ROUGE-1/2/L)
│   └── utils.py
├── scripts/
│   ├── make_demo_data.py   # Escribe el boletín de ejemplo (no toca datos reales)
│   ├── descargar_resumenes.py # Corpus de artículos reales con resumen de autores (SciELO Perú)
│   ├── evaluar_resumen.py  # ROUGE de los 3 métodos y elección del método
│   ├── descargar_cultivo_peru.py # Arma la tabla de distritos (INEI ENA 2019/2022/2024 + WorldClim)
│   ├── descargar_precios.py # Descarga precios reales de MIDAGRI (SISAP)
│   ├── train_cultivo.py
│   ├── train_precios.py
│   ├── train_grupos.py
│   ├── train_hojas.py       # entrena con PlantVillage + PlantDoc (train) y mide en PlantDoc (test)
│   ├── preparar_mobilenet.py # prepara el extractor MobileNetV2 (ONNX, SHA-256 verificado)
│   └── smoke.py             # 14 pruebas API → docs/evidencia_smoke.json
├── data/                   # CSVs, PDFs, imágenes (no versionar datasets grandes)
├── models/                 # métricas .json versionadas; los .pkl se generan localmente (no se versionan)
└── docs/
    ├── manual-instalacion.md
    ├── manual-usuario.md
    ├── deuda-tecnica.md     # problemas conocidos y mejoras pendientes
    ├── informe-tecnico.md
    └── pdf/                 # entregables en PDF: informe técnico, manual de instalación y manual de usuario
```

Cada módulo expone la misma interfaz: `entrenar()`, `predecir()`, `evaluar()`.

## Inicio rápido

```bash
cd agroia-peru
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 1. Datos: los datos reales ya vienen en data/ (precios MIDAGRI y cultivos).
#    Para volver a descargarlos: python scripts/descargar_precios.py
#                                python scripts/descargar_cultivo_peru.py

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
| Predicción | INEI Encuesta Nacional Agropecuaria 2019, 2022 y 2024 + WorldClim 2.1 + ubigeo | **Real (Perú)**: `data/cultivo_peru_distritos.csv`, 1679 distritos |
| Series + Clustering | Precios mayoristas MIDAGRI (SISAP) | **Real**: `data/precios_midagri.csv`, 22 productos, 2010–2026 (hasta octubre) |
| Imágenes | PlantVillage (laboratorio, CC0) + PlantDoc (campo, CC BY 4.0) | **Real**: 11 clases de papa, tomate y maíz; prueba de campo |
| Resumen | 3 revistas de SciELO Perú (CC BY-NC y CC BY 4.0) | **Real**: `data/resumen_corpus.jsonl`, 90 artículos 2024–2026 con resumen de autores |

## Métricas (resumen)

| Módulo | Técnica | Evaluación |
|---|---|---|
| Predicción | Random Forest multi-etiqueta vs logística vs referencias | Acierto top-3 y PR-AUC con validación agrupada por departamento + departamentos de prueba |
| Series | Baseline vs SARIMA (orden por AIC) vs Holt-Winters vs SARIMAX + El Niño (NOAA Niño 1+2, 6 meses de retraso) | MAE, RMSE, MAPE walk-forward + intervalo de confianza; aviso si El Niño está fuera del rango de entrenamiento |
| Imágenes | MobileNetV2 congelada (ONNX) + regresión logística, con fotos de campo | F1 en CV (laboratorio y campo), aciertos en fotos de campo nuevas, regla de confianza + foto atípica |
| Clustering | K-Means vs jerárquico (Ward), k=2..6 por silhouette + PCA | Silhouette, método del codo, interpretación de grupos |
| Resumen | Primeras frases vs TextRank vs TextRank + MMR | ROUGE-1/2/L contra el resumen de los autores (mitad de selección y mitad de reporte) |

Detalle completo en `docs/informe-tecnico.md`.
