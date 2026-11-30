# AgroIA Perú — plataforma de software inteligente para apoyar decisiones de pequeños productores agrícolas mediante aprendizaje automático

**Curso:** Software Inteligente — Trabajo Final (Semana 14: avance 50% / Semana 15: 100% + exposición)

## Hilo conductor: el cultivo

1. El usuario ingresa condiciones de su terreno → el sistema **recomienda un cultivo** (Random Forest).
2. Ve el **pronóstico de precio** mayorista de ese cultivo (línea base estacional → SARIMA).
3. Consulta **a qué grupo pertenece** el producto según comportamiento de su precio — riesgo y estacionalidad (K-Means + PCA).
4. Sube una **foto de una hoja** para detectar enfermedades (MobileNetV2, transferencia de aprendizaje).
5. Pega un informe técnico / PDF de MIDAGRI y obtiene su **resumen** (TextRank extractivo).

## Estructura

```
agroia-peru/
├── backend/main.py             # API FastAPI (/api/cultivo, /api/precios, /api/grupos, /api/hojas, /api/resumen, /api/historial)
├── backend/db.py               # Persistencia SQLite stdlib (data/agroia.db, tabla consultas)
├── frontend/                   # Vite + React (router, contexto de flujo, gráficos recharts)
│   └── src/pages/              # Inicio | Cultivo | Precios | Grupos | Hojas | Resumen
├── requirements.txt            # backend + entrenamiento (versiones fijadas; DB sin deps nuevas)
├── src/
│   ├── cultivo.py          # Módulo 1: predicción (RF vs LogReg) — entrenar/predecir/evaluar
│   ├── precios.py          # Módulo 2: series temporales (baseline + SARIMA)
│   ├── grupos.py           # Módulo 4: clustering (K-Means sobre features de series + PCA)
│   ├── hojas.py            # Módulo 3: imágenes (sklearn real; h5 opcional; demo solo fallback)
│   ├── resumen.py          # Módulo 5: resumen (TextRank extractivo + ROUGE-1)
│   └── utils.py
├── scripts/
│   ├── make_demo_data.py   # Genera CSVs demo (cultivo + precios MIDAGRI-like + boletín)
│   ├── train_cultivo.py
│   ├── train_precios.py
│   ├── train_grupos.py
│   ├── train_hojas.py       # clasificador real (PlantVillage vía Hugging Face)
│   └── smoke.py             # 17 pruebas API → docs/evidencia_smoke.json
├── data/                   # CSVs, TXT, boletín + agroia.db (SQLite local, ignorado por git)
├── models/                 # .pkl / .h5 entrenados + metrics.json
└── docs/
    ├── manual-instalacion.md
    ├── manual-usuario.md
    └── informe-tecnico.md
```

Cada módulo expone la misma interfaz: `entrenar()`, `predecir()`, `evaluar()`.

## Inicio rápido

```bash
cd agroia-peru
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 1. Generar precios y boletín (el cultivo real se conserva por manifiesto)
python scripts/make_demo_data.py

# 2. Entrenar módulos tabulares + series + clustering (rápido, sin GPU)
python scripts/train_cultivo.py
python scripts/train_precios.py
python scripts/train_grupos.py

# 3. Verificar coherencia dato → modelo → métricas
python scripts/verificar_coherencia.py   # 18 comprobaciones, debe dar 0 FAIL

# 4. Ejecutar la aplicación (2 terminales)
# Terminal 1 — backend API
uvicorn backend.main:app --reload --port 8000   # http://localhost:8000/docs

# Terminal 2 — frontend React
cd frontend && npm install && npm run dev       # http://localhost:5173

# 4. Verificar todo (backend en :8000): 17 pruebas con métricas reales
./.venv/bin/python scripts/smoke.py  # → docs/evidencia_smoke.json
```

> **Módulo de imágenes:** el entrenamiento de referencia (MobileNetV2) requiere el
> dataset PlantVillage y corre en Google Colab con GPU. La app usa por defecto
> el clasificador sklearn real (`models/hojas_sklearn.pkl`, HGB 0.9263/F1 0.9303 en
> 26 clases (25 de 5 cultivos + rechazo), `modo: sklearn_real`); el heurístico queda solo como
> último recurso etiquetado (sin modelo instalado). Ver `src/hojas.py`.
>
> **Persistencia:** cada `POST` a cultivo/precios/hojas/resumen se registra en
> SQLite (`data/agroia.db`, sin dependencias nuevas). Ver
> `GET /api/historial?limite=20`, `DELETE /api/historial` y `db_ok` en
> `/api/salud`.

## Fuentes de datos (verificadas en el informe final, §4)

| Módulo | Fuente | Estado |
|---|---|---|
| Predicción | Crop Recommendation Dataset (Kaggle, 2,200 filas, origen indio) | Subconjunto real verificado: `data/cultivo_recomendacion.csv` (1,700×8, 17 clases) + `data/cultivo_manifest.json` |
| Series + Clustering | Aumentación temporal declarada: serie **simulada** 2019–2026 (base+tendencia+estacionalidad+shocks+ruido); `data/precios_referencia_boletines.csv` son referencias ilustrativas **no aplicadas** | `data/precios_midagri.csv` (15 productos × 94 obs. = 1410 filas) |
| Aptitud agroclimática | FAO EcoCrop (`OpenCLIM/ecocrop`, 2568 especies) | Subconjunto de 17 cultivos en `data/ecocrop_17.csv`: avisa altitud, lluvia, temperatura y pH fuera de rango |
| Imágenes | PlantVillage vía Hugging Face (`DScomp380/plant_village`), fotos reales | Subset real integrado: 26 clases, 7541 train / 1886 test (licencia CC0-1.0) |
| Resumen | Boletines MIDAGRI / INIA en PDF (documentos públicos) | 3 boletines + gold extractivo verbatim; ROUGE-ext 0.71, cifras 1.00, utilidad 1.00 |
| Historial | Generado por la propia app (SQLite local `data/agroia.db`) | Funcional; el smoke lo verifica y lo vacía (idempotente) |

## Métricas (reales, de `models/*.json` y `docs/evidencia_smoke.json`)

| Módulo | Técnica | Evaluación |
|---|---|---|
| Predicción | Random Forest (200 árboles) vs Regresión Logística | RF accuracy **1.0000** / F1 **1.0000** (LogReg 0.9853/0.9852); 1360 train / 340 test; CV5 0.9994 |
| Series | Baseline estacional ingenua → SARIMA auto-AIC | 15 productos × 94 obs. (1410 filas); SARIMA gana en **14/15**; baseline solo en zanahoria + banda empírica |
| Imágenes | RF sobre HSV+LBP+momentos (scikit-learn, `sklearn_real`) | Accuracy **0.9263** / F1 **0.9303**; cobertura 0.70: **95.2%**; 25 clases cubiertas + rechazo explícito de hojas no cubiertas |
| Clustering | K-Means k=3 auto + semáforo de riesgo por producto | Silhouette **0.4849** (moderada), estabilidad ARI media **0.877** (n=15); acción por producto |
| Resumen | TextRank español (stopwords+MMR, cifras+acción) | ROUGE-ext **0.71** (2/3 idénticas), cobertura cifras **1.00**, utilidad **1.00**; 15→3 frases |
| Persistencia | SQLite stdlib, tabla `consultas` + flujo localStorage | `db_ok: true` en `/api/salud`; historial GET/DELETE en verde (smoke 17/17); 17 endpoints @app |

Detalle completo en `docs/informe-tecnico.md`.
