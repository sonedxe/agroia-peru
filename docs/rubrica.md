# Mapa rúbrica → evidencia — AgroIA Perú

Cada viñeta del enunciado con su prueba verificable. La evidencia ejecutable se
genera con `scripts/smoke.py` → `docs/evidencia_smoke.json` (14/14 en verde) y
`scripts/verificar_coherencia.py` (25 PASS / 0 FAIL).

## 3. Diseño de software (interfaz + 5 componentes)

| Rúbrica | Evidencia | Dónde verificar |
|---|---|---|
| Interfaz gráfica | Frontend React (6 rutas) + API FastAPI con Swagger | http://localhost:5173 · http://localhost:8000/docs |
| Predicción, problema real | Datos reales del Perú (INEI ENA 2019, 2022 y 2024 + WorldClim, 1679 distritos); Random Forest multi-etiqueta, validación agrupada por departamento, acierto top-3 en departamentos no vistos 88% vs 71% de la referencia; `smoke: cultivo.predecir` | `src/cultivo.py`, `models/cultivo_peru.json` |
| Series temporales, problema real | Precios reales MIDAGRI; baseline vs SARIMA vs Holt-Winters vs SARIMAX con El Niño costero (NOAA, sin mirar el futuro), walk-forward + IC95% + aviso de extrapolación; `smoke: precios.*` | `src/precios.py`, `models/precios_*.json` |
| Clasificación de imágenes, problema real | Transferencia de aprendizaje (MobileNetV2 ONNX) en 11 clases de papa, tomate y maíz; entrenada con fotos de laboratorio y de campo; laboratorio F1 0.9162, fotos de campo nuevas (prueba de PlantDoc) 0.4875 (antes 0.3106); regla de confianza + foto atípica; `smoke: hojas.*`, `modo: mobilenet_onnx` | `src/hojas.py`, `scripts/train_hojas.py`, `models/hojas.json` |
| Clustering, problema real | 22 productos reales; K-Means vs jerárquico, k por silhouette (0.4283), codo; `smoke: grupos` | `src/grupos.py`, `models/grupos.json` |
| Resumen de texto | Primeras frases vs TextRank vs TextRank + MMR contra el resumen de autores de 90 artículos reales de 3 revistas (SciELO Perú); ROUGE-1/2/L, mitad de selección y mitad de reporte; `smoke: resumen.*` | `src/resumen.py`, `scripts/evaluar_resumen.py`, `models/resumen.json` |
| Persistencia (producto real) | SQLite stdlib (`data/agroia.db`, tabla `consultas`), integrado de la rama `main`: `/api/historial` (GET/DELETE), página "Registro de actividad" y registro automático de cada consulta; `salud.db_ok` | `backend/db.py`, `backend/main.py` |

## 4. Entregables

| Rúbrica | Evidencia |
|---|---|
| Manual de instalación | `docs/manual-instalacion.md` (+ `start.sh`, `requirements.txt` fijado) |
| Manual de usuario | `docs/manual-usuario.md` (recorrido en 5 pasos + limitaciones) |
| Funcionalidades | Informe §2 + `docs/evidencia_smoke.json` |
| Arquitectura y componentes | Informe §3 (§3.1–§3.5 por componente) + `PRODUCT.md` |
| Población usuaria | Informe §5 |
| Ventajas | Informe §6 |
| Código fuente completo | `backend/`, `frontend/src/`, `src/`, `scripts/` (sin `app.py` legacy) |
| Base de datos y reproducibilidad | `backend/db.py`; `scripts/verificar_coherencia.py` (25 PASS sobre fuentes y modelos); `scripts/smoke.py` (14/14) e informe §4 y §10 |

## Notas de honestidad para el evaluador

- Datos tabulares y de precios: reales — INEI ENA 2019/2022/2024 + WorldClim
  (1679 distritos) y MIDAGRI SISAP 2010-01..2026-10 —, declarados en UI
  (`fuente_datos`) e informe §4. Imágenes: PlantVillage (laboratorio) y PlantDoc
  (campo), con licencias citadas.
- El recomendador **no usa composición de suelo**: no hay análisis público de N,
  P, K por parcela y SoilGrids falló al descargar. Cada distrito trae altitud,
  clima, riego, región natural y lo que realmente se cosecha (ENA), pero **no**
  lleva N/P/K/pH asignados por detrás. El enunciado oficial no exige suelo
  (pide "predicción de un problema real"); se documenta como limitación y
  trabajo futuro (DT-26, informe §3.4.1 y §8). El ingreso manual de suelo de la
  rama anterior se descartó porque venía de un dataset indio.
- Precios: reales (MIDAGRI SISAP). El modelo se elige por producto con walk-forward; la UI muestra los tres errores.
- Conexión Cultivo→Precios directa solo para cultivos con serie (arroz entre los
  22); el resto recibe mensaje explícito. Plan S15 en informe §8.
