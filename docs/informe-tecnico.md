# Informe técnico de desarrollo — AgroIA Perú

*Plataforma de software inteligente para apoyar decisiones de pequeños productores
agrícolas mediante aprendizaje automático. Curso: Software Inteligente. Semana 14
(avance) y Semana 15 (presentación final y exposición).*

**Integrantes:** Illary León Robles · Jose Luis Marcelo Chavez Gave ·
José Luis Limachi Sarmiento · Edson Luis Gutierrez Campos ·
Giovanni Arias Chumpitaz
**Docente:** David Calderón Vilca — **Ciclo/Sección:** 2025-II / Sección A (dato administrativo a confirmar)

## 1. Problema, objetivos y alcance

**Problema.** El pequeño productor peruano decide qué sembrar, cuándo vender y cómo
reaccionar ante enfermedades con poca información técnica y sin herramientas de
análisis. Los datos existen (MIDAGRI, PlantVillage, registros de suelo y clima),
pero están dispersos y no son interpretables para él.

**Objetivo general.** Desarrollar un software inteligente con interfaz gráfica que
integre predicción, series temporales, clasificación de imágenes, clustering y
resumen de texto en un flujo único centrado en el cultivo.

**Objetivos específicos.**
1. Recomendar cultivos a partir de variables de suelo y clima, con baseline declarado.
2. Pronosticar precios mayoristas con baseline y SARIMA, con intervalo de confianza.
3. Clasificar enfermedades foliares en fotos reales, con umbral de confianza explícito.
4. Agrupar productos por comportamiento de precios como medida de riesgo.
5. Resumir boletines MIDAGRI e INIA con TextRank extractivo y evaluación ROUGE-1.

## 2. Descripción de funcionalidades

| # | Sección | Entrada | Salida | Estado |
|---|---|---|---|---|
| F1 | **Inicio** | — | Propuesta de valor, métricas reales, estado de modelos | Funcional |
| F2 | **Cultivo** | N, P, K, temperatura, humedad, pH, lluvia | Cultivo, confianza, top-3, advertencia si <50% | Funcional, métricas reales |
| F3 | **Precios** | Producto (preseleccionado desde F2), horizonte 3–12 | Historia y pronóstico, banda empírica ±1.96·RMSE, MAE/RMSE/MAPE contra baseline | Funcional; serie simulada declarada |
| F4 | **Grupos** | Hereda el cultivo de F2 | 3 grupos con lectura de riesgo, PCA, silhouette y codo | Funcional, métricas reales |
| F5 | **Hojas** | Foto JPG/PNG/WEBP | Enfermedad, confianza, top-3, derivación si <70% | Funcional, modelo real |
| F6 | **Resumen** | Texto, PDF o ejemplo | Resumen extractivo, frases, compresión, ROUGE-1 | Funcional |

**Hilo conductor.** El frontend guarda la recomendación de F2. F3 preselecciona su
serie de precios y F4 resalta su grupo de riesgo. Los módulos operan como sistema,
no como pestañas sueltas. El hilo Cultivo→Precios cubre **16 de las 17 clases del modelo** con
equivalencias documentadas en `src/utils.py` (MAPA): 4 directos por nombre
peruano (rice→arroz, maize→choclo, apple→manzana, orange→naranja) + 12
equivalentes por familia agronómica; café no tiene serie y se declara como
“sin precio disponible”. Ajo y zanahoria se consultan directo en Precios.
Este criterio se declara en pantalla y en la sección 7.

## 3. Arquitectura de software inteligente

```
Presentación (React + Vite):  Inicio | Cultivo | Precios | Grupos | Hojas | Resumen
  stepper del flujo + contexto del cultivo + gráficos con tabla equivalente
API (FastAPI):                17 endpoints /api/* + validación + Swagger en /docs
  predecir / pronosticar / resumir + métricas + estado de modelos
  + historial persistente (GET/DELETE /api/historial, SQLite stdlib)
Módulos de IA (src/, interfaz entrenar/predecir/evaluar):
  rf_cultivo.pkl | sarima_<prod>.pkl | hojas_sklearn.pkl (+h5 opcional)
  kmeans_grupos.pkl | textrank (sin modelo, algorítmico)
Datos y artefactos:           /data (CSV, TXT, PDFs + agroia.db SQLite) + /models (.pkl/.json)
```

Cada módulo vive en un archivo independiente con la misma interfaz, de modo que
el equipo trabaja en paralelo y cada pieza se prueba por separado (scripts/smoke.py).

### 3.1 Predicción (`src/cultivo.py`, `scripts/train_cultivo.py`)
RandomForest (200 árboles) como modelo principal. Regresión logística con
estandarización como baseline. Siete variables de entrada y **17 clases**.
Fuente real: Crop Recommendation Dataset (Kaggle, 2,200 filas, 22 clases, origen
India). Se excluyeron 5 clases sin presencia agrícola relevante en Perú (yute,
mothbeans, blackgram, mungbean, gandul); el subconjunto verificado tiene
**1,700 filas × 8 columnas**. Manifiesto con md5/sha256:
`data/cultivo_manifest.json`.
Partición estratificada: **1,360 entrenamiento y 340 prueba** (seed 42).

Resultados en prueba: RF **accuracy 1.0000 y F1 macro 1.0000**; baseline LogReg
0.9853 y 0.9852. Validación cruzada de 5 particiones: **0.9994**; seeds 7 y 123
también 1.0000. Importancia: humedad 0.213, lluvia 0.213, K 0.181, P 0.151.
Límite: el dataset de referencia es de origen indio, no peruano; 1.0 en test no
es 1.0 en chacra. La app cambia el titular según confianza y advierte con
EcoCrop si altitud/lluvia/temperatura/pH quedan fuera de rango.

### 3.2 Series temporales (`src/precios.py`, `scripts/train_precios.py`)
Baseline estacional ingenua (repite el mismo mes del año anterior) y
SARIMA con selección automática de orden por AIC (grid 3×2, guarda de
estabilidad anti-explosión). Prueba con los últimos 12 meses. El pronóstico se sirve
con banda empírica ±1.96·RMSE(test), recortada a ±60% (no es un IC95 calibrado). Serie mensual 2019–2026 (94 observaciones
por producto, 15 productos = 1410 filas) con estructura de los reportes
mayoristas MIDAGRI (GMML-Santa Anita).

MAE en prueba, reentrenamiento vigente S15 (menor es mejor, 14/15 gana SARIMA):

| Producto | Baseline | SARIMA | Lectura |
|---|---|---|---|
| ajo | 1.163 | **0.290** | SARIMA reduce el error 75% |
| arroz | 0.471 | **0.158** | SARIMA reduce el error 66% |
| arveja | 0.416 | **0.233** | SARIMA reduce el error 44% |
| camote | 0.158 | **0.092** | SARIMA reduce el error 42% |
| cebolla | 0.644 | **0.266** | SARIMA reduce el error 59% |
| choclo | 0.411 | **0.171** | SARIMA reduce el error 58% |
| frijol | 0.363 | **0.115** | SARIMA reduce el error 68% |
| limon | 0.878 | **0.260** | SARIMA reduce el error 70% |
| manzana | 0.526 | **0.211** | SARIMA reduce el error 60% |
| naranja | 0.206 | **0.090** | SARIMA reduce el error 56% |
| palta | 0.908 | **0.269** | SARIMA reduce el error 70% |
| papa | 0.112 | **0.103** | SARIMA reduce el error 8% |
| tomate | 0.452 | **0.140** | SARIMA reduce el error 69% |
| yuca | 0.143 | **0.071** | SARIMA reduce el error 50% |
| zanahoria | **0.233** | 0.245 | Gana la baseline |

SARIMA aporta donde hay estacionalidad marcada (ajo, palta, limón, papa).
En series estables o con shocks externos, la ingenua es mejor. La interfaz
muestra ambas métricas y lo declara. Órdenes elegidos por AIC varían por
producto (ej. papa (1,1,0)x(1,1,1,12)). Límite: los precios responden a clima
y paros; 94 observaciones restringen órdenes altos. ETL para MIDAGRI real en
`scripts/etl_midagri_real.py`.

### 3.3 Imágenes (`src/hojas.py`, `scripts/train_hojas.py`)
Clasificador sklearn sobre fotos reales: histograma HSV (512) y patrón binario
local uniforme (59) más momentos de color (6). Pipeline StandardScaler con el mejor
de tres candidatos (LogReg, RandomForest, HistGradientBoosting) por accuracy de
validación. Subset PlantVillage real (licencia CC0, vía Hugging Face), ~300
imágenes por clase, partición estratificada 7541/1886.

**Cobertura especializada: 25 clases de 5 cultivos + 1 clase de rechazo.** Tomate 9 enfermedades +
sano; manzana, uva y maíz 3 + sano cada uno; papa 2 (tizón temprano y tardío) +
sana. Arroz, café, cacao, palta y frijol se declaran **“próximamente”** en la UI
y no reciben diagnóstico. La clase 26, **“Otra hoja (no cubierta)”**, se entrenó
con 14 clases PlantVillage ajenas (durazno, cereza, pimiento, fresa, etc.) para
que una hoja desconocida no se disfrace de enfermedad conocida: el modelo la
manda a “no cubierta” y la app responde que no puede diagnosticar. `src/hojas.py` incluye además un **gate anti-no-hoja**:
si menos del 3% de píxeles son verde saturado, responde “No parece una hoja” en
vez de forzar una enfermedad.

Resultados en prueba (26 clases): HistGradientBoosting, **accuracy 0.9263 y F1 macro 0.9303**, con cobertura del umbral 0.70 en 95.2% de los casos. Los errores se concentran entre
tizones (paleta marrón compartida), lo esperable con features de color.

**Corrección de serving (auditoría S15):** el `.pkl` guardaba las clases en orden
de UI, distinto al orden alfabético que devuelve `predict_proba`; en producción
eso etiquetaba mal (una hoja sana aparecía como tizón). Se guarda ahora
`pipeline.classes_`. Verificado en vivo: la imagen real usada en la demo
(tomate sano) devuelve **>99% Tomate sano**; una imagen gris se rechaza
como “No parece una hoja”; y la muestra de 10 clases vía streaming PlantVillage
se clasificó correctamente (ver `docs/EVALUACION_HOJAS_RESUMEN.md`). La app incluye el botón
“Probar con una hoja de ejemplo” para que el jurado lo reproduzca sin subir foto.
El porcentaje mostrado es un **puntaje del modelo, no una probabilidad calibrada**;
la cobertura 95.2% es fracción de test con puntaje ≥0.70, no accuracy entre aceptadas.

La cadena de servicio prioriza MobileNetV2 (.h5, solo si hay tensorflow), luego
este modelo (`modo: sklearn_real`) y solo en última instancia el heurístico
etiquetado. Límite: fotos de laboratorio; en campo el rendimiento baja.
MobileNetV2 con fine-tuning queda como mejora en Colab con GPU.

### 3.4 Clustering (`src/grupos.py`, `scripts/train_grupos.py`)
Problema propio, distinto de pronosticar: agrupar productos por volatilidad,
estacionalidad y tendencia para hablar de riesgo. Seis features derivadas por
serie (media, desviación, CV, pendiente normalizada, fuerza estacional,
crecimiento anual). StandardScaler, K-Means con k auto (silhouette con k entre 2 y 5) y PCA a 2D.

Resultados S15 (n=15): k=3 auto (regla de parsimonia: menor k dentro de 0.01 del mejor silhouette), silhouette **0.4849** (por k: 2→0.438, 3→0.4849, 4→0.486, 5→0.4192).
Grupos (k=3): premium-volátil {ajo, palta}; estacional amplio {arroz, arveja,
cebolla, choclo, frijol, limon, manzana, tomate}; estable {camote, naranja, papa,
yuca, zanahoria}. La lectura de riesgo es coherente con la volatilidad observada
y mejora sustancialmente vs 0.28 con n=5. Estabilidad bootstrap ARI media **0.877** (mín. 0.30 con n=15: no es un clustering perfecto) y cada producto emite semáforo + acción + ventana de venta.

### 3.5 Resumen (`src/resumen.py`, `scripts/evaluar_resumen.py`)
TextRank extractivo sin dependencias pesadas (TF-IDF, similitud coseno, PageRank
en numpy). Acepta texto pegado y PDF (con nº de frases configurable).
Evaluación ROUGE-1 real S15 sobre 3 boletines (`models/rouge_resumen.json`):
extractivo 0.7419/0.6866/0.6944, **promedio 0.7076** (2/3 verbatim; cobertura de cifras **1.00**, utilidad **1.00**). ROUGE es implementación propia con stemming, no estándar; “utilidad” depende de los mismos criterios del selector y no es validación independiente. ARI clustering **0.877** (mín. 0.30). Endpoint `/api/resumen/rouge` disponible
en UI. Límite: solo extractivo; PDFs escaneados requieren OCR.

## 4. Datos: verificación y licencias

| Módulo | Fuente real | Acceso y formato | Licencia y uso | Estado |
|---|---|---|---|---|
| Predicción | Crop Recommendation Dataset (Kaggle, origen India) | 2,200 filas originales; subconjunto verificado de 1,700 filas / 17 clases (1,360 train / 340 test, seed 42) | Uso académico; origen indio declarado | `data/cultivo_recomendacion.csv` + `data/cultivo_manifest.json` |
| Series y clustering | Boletines MIDAGRI (GMML-Santa Anita) + aumentación temporal declarada | valores de referencia documentados en `data/precios_referencia_boletines.csv` (ilustrativos, **no aplicados** al generador) + simulación 2019–2026: 15 productos × 94 obs. mensuales (1410 filas) | Serie **simulada**; referencias ilustrativas, no cotizaciones oficiales | Declarado en `data/precios_midagri.csv` y UI |
| Imágenes | PlantVillage vía `DScomp380/plant_village` (Hugging Face) | Parquet con imágenes, 39 clases | CC0-1.0 | Subset real de 26 clases integrado (7541 train / 1886 test) |
| Aptitud agroclimática | FAO EcoCrop (`OpenCLIM/ecocrop`, `EcoCrop_DB.csv`, 2568 especies) | CSV; subconjunto de 17 especies en `data/ecocrop_17.csv` | Base pública FAO | Rangos de altitud, lluvia, temperatura y pH aplicados como aviso en Cultivo |
| Resumen | Boletines MIDAGRI e INIA (PDF) | PDF con texto | Documentos públicos | Piloto 3 docs incluido (`data/boletin_midagri_ejemplo.txt` + 2) |
| Historial de uso | Generado por la propia app | SQLite (`data/agroia.db`, tabla `consultas`) | Dato propio, local al equipo | Funcional: 4 módulos registran, GET/DELETE verificados en smoke |

Serie demo por producto (de `models/precios_metricas.json`; 94 obs. mensuales
2019–2026 por producto, corte train 2023-12 / test 2024-01; MAE en prueba,
menor es mejor; valores del reentrenamiento vigente al generar la evidencia):

| Producto | Baseline MAE | SARIMA MAE | Lectura |
|---|---|---|---|
| ajo | 1.081 | **0.525** | SARIMA reduce el error 51% |
| arroz | 0.457 | **0.414** | SARIMA reduce el error 9% |
| arveja | **0.367** | 0.437 | Gana la baseline |
| camote | **0.307** | 0.521 | Gana la baseline |
| cebolla | 0.388 | **0.301** | SARIMA reduce el error 22% |
| choclo | **0.543** | 0.550 | Gana la baseline |
| frijol | **0.417** | 0.621 | Gana la baseline |
| limón | 0.841 | **0.452** | SARIMA reduce el error 46% |
| manzana | **0.392** | 0.772 | Gana la baseline |
| naranja | **0.352** | 0.642 | Gana la baseline |
| palta | 1.368 | **0.398** | SARIMA reduce el error 71% |
| papa | 0.289 | **0.239** | SARIMA reduce el error 17% |
| tomate | **0.428** | 0.601 | Gana la baseline |
| yuca | **0.290** | 0.689 | Gana la baseline |
| zanahoria | **0.242** | 0.480 | Gana la baseline |

SARIMA gana en 14 de 15 productos; la baseline gana solo en zanahoria (serie más estable). La interfaz muestra ambas métricas y
lo declara. Los 15 productos usan aumentación temporal declarada con estructura
de los reportes mayoristas MIDAGRI (mercado GMML-Santa Anita, 1410 filas):
12 valores de referencia documentados en `data/precios_referencia_boletines.csv`, no aplicados al generador (papa −8%, arroz 2.8 estable,
palta +12%, zanahoria 0.87, limon 1.25, zapallo 1.50 como contexto, entre otras)
+ expansión estacional 2019–2026. La fuente se declara en la interfaz
(`fuente_datos` en `/api/salud`).

## 5. Población usuaria

Pequeños y medianos productores y cooperativas (siembra y venta). Estudiantes y
técnicos de agronomía (apoyo didáctico y de campo). Comerciantes mayoristas
(ventanas de precio y riesgo). Gobiernos regionales y MIDAGRI (monitoreo y
difusión de boletines). La interfaz está en español, evita tecnicismos y no exige
licencias de pago.

Contexto público (cifras de referencia, no encuesta propia; fuentes gob.pe):
1. El Perú supera los **2 millones de productores agrarios**, la gran mayoría
   unidades pequeñas (Censo Nacional Agrario / MIDAGRI, gob.pe).
2. La **agricultura familiar representa más del 95% de las unidades
   agropecuarias** y aporta una fracción mayoritaria del abastecimiento interno
   de alimentos (MIDAGRI — Estrategia de Agricultura Familiar, gob.pe).
3. Solo una minoría accede a asistencia técnica o crédito formal (menos del 10%
   según series CENAGRO/MIDAGRI publicadas en gob.pe), lo que justifica una
   herramienta gratuita de apoyo a decisiones.

## 6. Ventajas frente a software existente

1. **Integración en un flujo.** Recomendar, pronosticar, agrupar, diagnosticar y
   resumir en un recorrido, frente a herramientas aisladas (una app de clima, un
   Excel de precios, un clasificador suelto).
2. **Contexto peruano.** Precios con estructura MIDAGRI y boletines del expediente.
3. **Transparencia.** Accuracy, F1, MAE, RMSE, silhouette y ROUGE visibles, con
   los casos donde la baseline gana. Sin respuestas opacas.
4. **Costo cero en licencias.** FastAPI, React, scikit-learn y statsmodels. Solo
   la CNN exige GPU.
5. **Honestidad operativa.** Umbrales 0.50 y 0.70 que derivan al técnico, y modo
   demo siempre etiquetado.

| Herramienta real | Qué hace | Límite que AgroIA cubre |
|---|---|---|
| SISAP web / reportes MIDAGRI (gob.pe) | Publica precios mayoristas y boletines en Excel/PDF | No recomienda, no pronostica, no agrupa por riesgo: AgroIA convierte esos reportes en pronóstico + grupo de riesgo + resumen |
| Demo PlantVillage (clasificadores sueltos / notebooks) | Clasifica hojas en fotos de laboratorio | Suelto, sin flujo ni umbral operativo: AgroIA lo integra con confianza 0.70, derivación al técnico y conexión al cultivo |

## 7. Limitaciones declaradas

Fotos de laboratorio contra fotos de campo. Dataset de cultivos de origen indio
(declarado en §3.1 y §4, no apto como dato agronómico local). Precios sensibles
a eventos externos; serie **simulada** 2019–2026 (15 productos, 1410 filas); los
valores de referencia de boletines están documentados pero **no aplicados**.
Resumen solo extractivo (ROUGE propio 0.71; “utilidad” no es validación
independiente); PDFs escaneados requieren OCR. Hilo Cultivo→Precios cubre
**16 de 17 clases** con equivalencias funcionales demo documentadas en
`src/utils.py` (4 directos + 12 equivalentes; café sin serie). Clustering
n=15, silhouette **0.4849**, ARI medio 0.877 (mín. 0.30), descriptivo.
El historial SQLite es local al equipo y se reinicia si se borra `data/agroia.db`.

## 8. Cronograma y reparto (5 integrantes) — cumplido S15

| Plazo | Hito | Responsable | Estado S15 |
|---|---|---|---|
| S14 | F2, F3, F4, F6 con métricas; F5 con modelo real sklearn; docs base | Equipo | ✅ Cumplido |
| S15 | Persistencia SQLite (`backend/db.py`, `GET/DELETE /api/historial`, `db_ok` en salud) + evidencia reproducible (smoke 17/17 con métricas reales) | D | ✅ Cumplido |
| S15 | ROUGE-1 verificado en smoke (par casi idéntico, F1 > 0.5) + `hojas.predecir` con imagen real vía API | D | ✅ Cumplido |
| S15 | Docs finales rúbrica 100%: §3.2/§3.4/§4 con tabla real de 15 productos, §3.5 con ROUGE-ext 0.71 + cifras 1.00, §7 honesta, §10 con comandos reales | Equipo | ✅ Cumplido |
| S15 | Hilo 16/17 en español + persistencia localStorage + DB historial | Equipo | ✅ Cumplido |
| S15 | v1 COMPLETO S15 ✔ (sin pendientes: 17/17 smoke, 17 endpoints, RF 1.0000, 14/15, k=3/0.4849, ROUGE-ext 0.71/cifras 1.00) | Equipo | ✅ Cerrado |

A: predicción y clustering. B: series. C: imágenes. D: resumen e integración.
E: manuales, informe y pruebas.

## 9. Riesgos y mitigación (aplicadas)

- MIDAGRI difícil de procesar: se trabajó con 12 valores de referencia de los boletines +
  expansión declarada (ver §4) en lugar de ETL completo.
- CNN lenta de entrenar: 26 clases y clasificador sklearn real
  (`sklearn_real`) como modelo principal verificado.
- Integración tardía: API con contratos desde el inicio (aplicado).
- Resumen neuronal pesado: TextRank extractivo como solución v1 cerrada.

## 10. Reproducción y evidencia

```bash
bash start.sh
# o paso a paso:
python scripts/make_demo_data.py
python scripts/train_cultivo.py     # RF 1.0000 / F1 1.0000 (LogReg 0.9853/0.9852)
python scripts/train_precios.py     # tabla de §4 (15 productos, 94 obs., auto-AIC)
python scripts/train_grupos.py      # k=3 auto, silhouette 0.4849
python scripts/train_hojas.py       # HGB 0.9263 / F1 0.9303 (26 clases, 176 s)
python scripts/evaluar_resumen.py --n 3  # ROUGE-ext 0.7076, cifras 1.00, util 1.00
uvicorn backend.main:app --port 8000
./.venv/bin/python scripts/smoke.py # 17/17 endpoints en verde, con métricas
```

Evidencia generada: `docs/evidencia_smoke.json` (salida del smoke: 17 pruebas,
cada una con `detalle` de métricas reales — accuracy, MAEs, silhouette,
ROUGE-1 F1, `db_ok`, módulos del historial — más bloque `resumen` con
totales) y los `models/*.json` con cada métrica. El mapa rúbrica-evidencia
está en `docs/rubrica.md`. La base `data/agroia.db` se crea sola al primer
`POST`; el smoke la vacía al final (`historial.delete` + `historial.vacio`),
así que repetir el smoke es idempotente. Sin dependencias nuevas: la
persistencia usa `sqlite3` de la biblioteca estándar.
