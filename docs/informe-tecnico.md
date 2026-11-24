# Informe técnico de desarrollo — AgroIA Perú

*Plataforma de software inteligente para apoyar decisiones de pequeños productores
agrícolas mediante aprendizaje automático. Curso: Software Inteligente. Semana 14
(avance) y Semana 15 (presentación final y exposición).*

**Integrantes:** Illary León Robles · Jose Luis Marcelo Chavez Gave ·
José Luis Limachi Sarmiento · Edson Luis Gutierrez Campos ·
Giovanni Arias Chumpitaz
**Docente:** David Calderón Vilca — **Ciclo/Sección:** [___]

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
| F3 | **Precios** | Producto (preseleccionado desde F2), horizonte 3–12 | Historia y pronóstico, IC95%, MAE/RMSE/MAPE contra baseline | Funcional, métricas reales |
| F4 | **Grupos** | Hereda el cultivo de F2 | 3 grupos con lectura de riesgo, PCA, silhouette y codo | Funcional, métricas reales |
| F5 | **Hojas** | Foto JPG/PNG/WEBP | Enfermedad, confianza, top-3, derivación si <70% | Funcional, modelo real |
| F6 | **Resumen** | Texto, PDF o ejemplo | Resumen extractivo, frases, compresión, ROUGE-1 | Funcional |

**Hilo conductor.** El frontend guarda la recomendación de F2. F3 preselecciona su
serie de precios y F4 resalta su grupo de riesgo. Los módulos operan como sistema,
no como pestañas sueltas. Cuando un cultivo no tiene serie en la demo (solo arroz
conecta de forma directa entre los 22), la interfaz lo indica y ofrece los 5
productos disponibles. Este límite se declara en pantalla y en la sección 7.

## 3. Arquitectura de software inteligente

```
Presentación (React + Vite):  Inicio | Cultivo | Precios | Grupos | Hojas | Resumen
  stepper del flujo + contexto del cultivo + gráficos con tabla equivalente
API (FastAPI):                13 endpoints /api/* + validación + Swagger en /docs
  predecir / pronosticar / resumir + métricas + estado de modelos
Módulos de IA (src/, interfaz entrenar/predecir/evaluar):
  rf_cultivo.pkl | sarima_<prod>.pkl | hojas_sklearn.pkl (+h5 opcional)
  kmeans_grupos.pkl | textrank (sin modelo, algorítmico)
Datos y artefactos:           /data (CSV, TXT, PDFs) + /models (.pkl/.json)
```

Cada módulo vive en un archivo independiente con la misma interfaz, de modo que
el equipo trabaja en paralelo y cada pieza se prueba por separado (scripts/smoke.py).

### 3.1 Predicción (`src/cultivo.py`, `scripts/train_cultivo.py`)
RandomForest (200 árboles) como modelo principal. Regresión logística con
estandarización como baseline. Siete variables de entrada y 22 clases de cultivo.
Partición estratificada: 1760 entrenamiento y 440 prueba (seed 42).

Resultados en prueba: RF **accuracy 0.8705 y F1 macro 0.8682**; baseline 0.8682 y
0.8669. El bosque supera a la baseline por un margen estrecho en estos datos.
Importancia de variables: lluvia 0.192, N 0.166, K 0.158, P 0.146, temperatura
0.132, humedad 0.125, pH 0.080. El orden coincide con el criterio agronómico
(agua y macronutrientes dominan). Límite: el dataset de referencia es de origen
indio, no peruano. La app advierte cuando la confianza cae bajo 0.50.

### 3.2 Series temporales (`src/precios.py`, `scripts/train_precios.py`)
Baseline estacional ingenua (repite el mismo mes del año anterior) y
SARIMA(1,1,1)x(1,1,1,12). Prueba con los últimos 12 meses. El pronóstico se sirve
con intervalo de confianza al 95%. Serie mensual 2019–2024 (72 observaciones) con
estructura de los reportes mayoristas MIDAGRI.

MAE en prueba (menor es mejor):

| Producto | Baseline | SARIMA | Lectura |
|---|---|---|---|
| papa | 0.381 | **0.312** | SARIMA reduce el error 18% |
| palta | 1.323 | **0.759** | SARIMA reduce el error 43% |
| arroz | **0.215** | 0.452 | Serie estable: gana la baseline |
| cebolla | **0.457** | 0.624 | Shocks de 2023: gana la baseline |
| tomate | **0.455** | 0.653 | Alta volatilidad: gana la baseline |

SARIMA aporta donde hay estacionalidad marcada. En series estables o con shocks
externos, la ingenua es mejor. La interfaz muestra ambas métricas y lo declara.
Mejora prevista: selección de orden por AIC y regresores externos. Límite: los
precios responden a clima y paros; 72 observaciones restringen órdenes altos.

### 3.3 Imágenes (`src/hojas.py`, `scripts/train_hojas.py`)
Clasificador sklearn sobre fotos reales: histograma HSV (512) y patrón binario
local uniforme (59) más momentos de color (6). Pipeline StandardScaler con el mejor
de tres candidatos (LogReg, RandomForest, HistGradientBoosting) por accuracy de
validación. Subset PlantVillage real (licencia CC0, vía Hugging Face), 300
imágenes por clase, partición estratificada 1200/300.

Clases (español en UI y etiqueta real): Tomate sano (Tomato___healthy), Tomate
tizón temprano (Tomato___Early_blight), Papa tizón tardío (Potato___Late_blight),
Maíz roya común (Corn___Common_rust), Uva podredumbre negra (Grape___Black_rot).
Nota: PlantVillage no incluye mildiu de uva, por lo que se adoptó podredumbre
negra y se declara aquí.

Resultados en prueba: RandomForest, **accuracy 0.99 y F1 macro 0.99**, con
cobertura del umbral 0.70 en 81% de los casos. Los errores se concentran entre
tizones (paleta marrón compartida), lo esperable con features de color. La cadena
de servicio prioriza MobileNetV2 (.h5, solo si hay tensorflow), luego este modelo
(`modo: sklearn_real`) y solo en última instancia el demo heurístico etiquetado.
Límite: fotos de laboratorio; en campo el rendimiento baja. MobileNetV2 con
fine-tuning queda como mejora en Colab con GPU.

### 3.4 Clustering (`src/grupos.py`, `scripts/train_grupos.py`)
Problema propio, distinto de pronosticar: agrupar productos por volatilidad,
estacionalidad y tendencia para hablar de riesgo. Seis features derivadas por
serie (media, desviación, CV, pendiente normalizada, fuerza estacional,
crecimiento anual). StandardScaler, K-Means con k=3 y PCA a 2D.

Resultados: silhouette **0.28** (separación moderada con n=5) y codo en k=3
(inercia 30.0, 15.7, 3.9, 1.0, 0.0). Grupos: arroz estable; papa, cebolla y
tomate estacionales; palta volátil de media alta. La lectura de riesgo es
coherente con la volatilidad observada. Límite: con 15 a 20 productos MIDAGRI
los grupos serán más robustos (cronograma S15).

### 3.5 Resumen (`src/resumen.py`)
TextRank extractivo sin dependencias pesadas (TF-IDF, similitud coseno, PageRank
en numpy). Acepta texto pegado y PDF. Mejora opcional: mT5 multilingüe.
En el boletín de ejemplo (16 frases), el sistema produce 3 (compresión 0.19).
La evaluación formal con ROUGE-1 sobre 3 a 5 boletines y revisión manual queda en
cronograma S15, con el endpoint `/api/resumen/rouge` ya disponible. Límite: solo
extractivo; PDFs escaneados requieren OCR.

## 4. Datos: verificación y licencias

| Módulo | Fuente real | Acceso y formato | Licencia y uso | Estado |
|---|---|---|---|---|
| Predicción | Crop Recommendation Dataset (Kaggle) | CSV, 2200 filas | Uso académico; origen indio, se declara | Estructura replicada en demo |
| Series y clustering | Precios mayoristas MIDAGRI (gob.pe) | Excel y PDF descargables | Datos públicos del Estado | Estructura 2019–2024 replicada |
| Imágenes | PlantVillage vía `DScomp380/plant_village` (Hugging Face) | Parquet con imágenes, 39 clases | CC0-1.0 | Subset real de 5 clases integrado |
| Resumen | Boletines MIDAGRI e INIA (PDF) | PDF con texto | Documentos públicos | Ejemplo incluido |

Verificación pendiente antes del informe final: años disponibles y formato tabular
de MIDAGRI (plan B: BCRP o Kaggle). Los datos demo son sintéticos y se presentan
como tales en la interfaz (`fuente_datos` en `/api/salud`).

## 5. Población usuaria

Pequeños y medianos productores y cooperativas (siembra y venta). Estudiantes y
técnicos de agronomía (apoyo didáctico y de campo). Comerciantes mayoristas
(ventanas de precio y riesgo). Gobiernos regionales y MIDAGRI (monitoreo y
difusión de boletines). La interfaz está en español, evita tecnicismos y no exige
licencias de pago.

## 6. Ventajas frente a software existente

1. **Integración en un flujo.** Recomendar, pronosticar, agrupar, diagnosticar y
   resumir en un recorrido, frente a herramientas aisladas (una app de clima, un
   Excel de precios, un clasificador suelto).
2. **Contexto peruano.** Precios con estructura MIDAGRI y boletines nacionales.
3. **Transparencia.** Accuracy, F1, MAE, RMSE, silhouette y ROUGE visibles, con
   los casos donde la baseline gana. Sin respuestas opacas.
4. **Costo cero en licencias.** FastAPI, React, scikit-learn y statsmodels. Solo
   la CNN exige GPU.
5. **Honestidad operativa.** Umbrales 0.50 y 0.70 que derivan al técnico, y modo
   demo siempre etiquetado.

## 7. Limitaciones declaradas

Fotos de laboratorio contra fotos de campo. Dataset de cultivos de origen indio.
Precios sensibles a eventos externos. Resumen solo extractivo. Conexión
Cultivo→Precios completa solo para cultivos con serie en la demo. Clustering con
n=5 hasta incorporar más productos MIDAGRI.

## 8. Cronograma y reparto (5 integrantes)

| Plazo | Hito | Responsable |
|---|---|---|
| S14 | F2, F3, F4, F6 con métricas; F5 con modelo real sklearn; docs base | Equipo |
| S14+2d | Descarga MIDAGRI real (1–2 productos) y ROUGE en 3–5 boletines | B, D |
| S14+5d | `mobilenet_hojas.h5` en Colab con matriz de confusión | C |
| S15-3d | Reentrenamiento con datos reales y auto-SARIMA por AIC | A, B |
| S15-1d | PDF de manuales e informe, capturas, ensayo de exposición | E |

A: predicción y clustering. B: series. C: imágenes. D: resumen e integración.
E: manuales, informe y pruebas.

## 9. Riesgos y mitigación

MIDAGRI difícil de procesar: empezar con 1–2 productos (plan B: BCRP o Kaggle).
CNN lenta de entrenar: subset de 5 clases y Colab con GPU, con sklearn real
mientras tanto. Integración tardía: API con contratos desde el inicio (aplicado).
Resumen neuronal pesado: TextRank como base y mT5 opcional.

## 10. Reproducción y evidencia

```bash
bash start.sh
# o paso a paso:
python scripts/make_demo_data.py
python scripts/train_cultivo.py     # RF 0.8705 / F1 0.8682
python scripts/train_precios.py     # tabla de §3.2
python scripts/train_grupos.py      # silhouette 0.28
python scripts/train_hojas.py       # RF 0.99 / F1 0.99 (5 clases reales)
./.venv/bin/python scripts/smoke.py # 13/13 endpoints en verde
```

Evidencia generada: `docs/evidencia_smoke.json` (salida del smoke) y los
`models/*.json` con cada métrica. El mapa rúbrica-evidencia está en
`docs/rubrica.md`.
