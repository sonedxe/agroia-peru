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
2. Pronosticar precios mayoristas comparando baseline, SARIMA y Holt-Winters, con intervalo de confianza.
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
  rf_cultivo.pkl (local) | precios_<prod>.json | mobilenetv2_features.onnx + hojas_cabeza.npz
  grupos.json | textrank (sin modelo, algorítmico)
Datos y artefactos:           /data (CSV reales, TXT, PDFs) + /models (.json/.onnx/.npz; .pkl local)
```

Cada módulo vive en un archivo independiente con la misma interfaz, de modo que
el equipo trabaja en paralelo y cada pieza se prueba por separado (scripts/smoke.py).

### 3.1 Predicción (`src/cultivo.py`, `scripts/train_cultivo.py`)
**Datos reales:** Crop Recommendation dataset (Figshare, CC BY 4.0; mismo archivo
que el dataset de Kaggle), 2200 filas, 22 cultivos con 100 casos cada uno y siete
variables (N, P, K, temperatura, humedad, pH, lluvia). Se descarga con
`scripts/descargar_cultivo.py`, que verifica el SHA-256 del archivo.

**Evaluación:** se separa un 20% de prueba estratificado (440 casos) que no se usa
para elegir nada. Con el 80% restante (1760 casos), validación cruzada estratificada
de 5 pliegues compara tres modelos y se elige el de mayor F1 macro.

| Modelo | F1 validación cruzada | Accuracy prueba | F1 prueba |
|---|---|---|---|
| Regresión logística | 0.9678 ± 0.0068 | 0.9727 | 0.9725 |
| Random Forest (usado) | 0.9937 ± 0.0056 | 0.9932 | 0.9932 |
| HistGradientBoosting | 0.9921 ± 0.0042 | 0.9886 | 0.9887 |

**Calibración:** la app usa umbrales de confianza (0.50 y 0.70), así que se mide el
error de calibración (ECE) con predicciones fuera de pliegue del entrenamiento:
0.046 sin calibrar y 0.0538 con calibración sigmoid; como calibrar no mejora, se usa el modelo sin calibrar.
La prueba no interviene en la decisión: solo se reporta su ECE (0.0398).
**Importancia por permutación (F1):** humidity 0.3091, N 0.1995, rainfall 0.1783, K 0.1595, P 0.1114, ph 0.0087, temperature 0.0059.

**Entradas fuera de rango:** se guardan los rangos de entrenamiento y la app avisa
cuando un valor está fuera (por ejemplo, la lluvia del dataset va de 20 a 300 mm:
no es lluvia anual). Límite: el dataset es de India, no peruano; la cifra de
acierto es alta porque el dataset es muy separable, no por una ventaja del modelo.

### 3.2 Series temporales (`src/precios.py`, `scripts/train_precios.py`)
**Datos reales:** precio promedio mensual mayorista (S/ por kg) de 22 productos,
enero 2010 – octubre 2026 (se descarta el mes en curso por estar incompleto), descargados del SISAP de MIDAGRI con
`scripts/descargar_precios.py` (GMML, Mercado de Productores de Santa Anita y
Mercado Mayorista N°2 de Frutas). Cada producto usa una variedad representativa
(p. ej. Papa Amarilla, Palta Fuerte); todas las variedades quedan en
`data/precios_sisap_variedades.csv` y la fecha de descarga en
`data/precios_midagri_fuente.json`. Tomate está disponible desde 2014-08.

**Modelos comparados por producto:**
1. *Baseline* ingenua estacional (mismo mes del año anterior).
2. *SARIMA* sobre log(precio); orden (p,1,q)(P,1,Q,12) elegido por AIC con datos
   anteriores a la ventana de evaluación.
3. *Holt-Winters* (ETS aditivo con tendencia amortiguada) sobre log(precio).

**Evaluación walk-forward:** 11 puntos de corte cada 3 meses entre 2023-11 y
2026-05; desde cada uno se pronostican 6 meses sin ver el futuro. La app usa el
modelo con menor MAE en cada producto (12 SARIMA, 9 Holt-Winters,
1 baseline). Los intervalos al 95% se calculan en escala
logarítmica (también el de la baseline, a partir de su error walk-forward en log),
por lo que son proporcionales al precio y nunca dan valores negativos. La configuración se guarda
en `models/precios_<producto>.json` (sin pickle).

MAE walk-forward (S/ por kg, menor es mejor):

| Producto | Baseline | SARIMA | Holt-Winters | Usado | MAPE usado |
|---|---|---|---|---|---|
| papa | 0.524 | 0.540 | 0.739 | baseline | 21.01% |
| cebolla | 0.695 | 0.535 | 0.519 | holt_winters | 37.43% |
| tomate | 0.664 | 0.488 | 0.781 | sarima | 20.84% |
| zanahoria | 0.410 | 0.237 | 0.322 | sarima | 27.16% |
| ajo | 3.734 | 1.769 | 1.730 | holt_winters | 23.89% |
| yuca | 0.803 | 0.369 | 0.363 | holt_winters | 19.54% |
| camote | 0.783 | 0.606 | 0.704 | sarima | 50.19% |
| limon | 1.026 | 0.551 | 0.555 | sarima | 35.66% |
| arroz | 0.347 | 0.189 | 0.156 | holt_winters | 6.17% |
| maiz | 0.134 | 0.105 | 0.102 | holt_winters | 6.26% |
| frijol | 1.706 | 0.733 | 0.745 | sarima | 9.59% |
| garbanzo | 0.384 | 0.187 | 0.151 | holt_winters | 2.3% |
| lenteja | 0.801 | 0.390 | 0.296 | holt_winters | 4.6% |
| palta | 1.448 | 0.451 | 0.550 | sarima | 9.72% |
| mango | 1.872 | 0.659 | 0.856 | sarima | 19.55% |
| manzana | 0.319 | 0.233 | 0.290 | sarima | 8.2% |
| naranja | 0.301 | 0.126 | 0.156 | sarima | 9.84% |
| papaya | 0.471 | 0.312 | 0.308 | holt_winters | 16.37% |
| platano | 0.277 | 0.250 | 0.240 | holt_winters | 13.15% |
| sandia | 0.242 | 0.069 | 0.085 | sarima | 7.03% |
| melon | 0.426 | 0.190 | 0.247 | sarima | 14.76% |
| uva | 0.820 | 0.432 | 0.614 | sarima | 13.23% |

Lectura: la mediana del MAPE baja de 27% (baseline) a 14% con el modelo elegido.
Sesgo a declarar: el modelo se elige con la misma ventana en la que se reporta
el error, así que la cifra es levemente optimista. Límite: los precios responden
a clima (El Niño), paros y plagas, que la historia sola no anticipa. El portal
SISAP solo responde por HTTP (sin cifrado); por eso el CSV descargado se versiona
en el repositorio y la app no lo vuelve a descargar al arrancar.

### 3.3 Imágenes (`src/hojas.py`, `scripts/train_hojas.py`)
**Problema:** detectar a tiempo enfermedades de hoja en papa, tomate y maíz a
partir de una foto. **11 clases**, cada cultivo con su clase sana: papa (sana, tizón
temprano, tizón tardío o rancha), tomate (sano, tizón temprano, tizón tardío,
septoriosis) y maíz (sana, roya común, tizón foliar, mancha gris).

**Datos reales:** PlantVillage (Hugging Face `DScomp380/plant_village`, CC0; fotos de
laboratorio) para entrenar, con 200 fotos por clase (papa sana tiene 152); y
**PlantDoc** (GitHub, CC BY 4.0; 1011 fotos de campo de 9 de las 11 clases, sin
papa sana ni maíz sano) solo para medir el rendimiento fuera del laboratorio.

**Modelo — transferencia de aprendizaje:** MobileNetV2 preentrenada en ImageNet
(exportación ONNX de timm, Apache-2.0, preparada con `scripts/preparar_mobilenet.py`)
se usa congelada para convertir cada foto en 1280 características; encima, una
regresión logística decide la clase. Se compara con las medidas de color y textura
del enfoque anterior. El modelo se elige por F1 en validación cruzada sobre el
entrenamiento; las pruebas de laboratorio (431 fotos) y de campo solo se reportan.

| Modelo | F1 validación cruzada | F1 laboratorio | Aciertos en campo |
|---|---|---|---|
| MobileNetV2 + regresión logística (usado) | 0.9338 | 0.9345 | 0.3106 |
| Color y textura + regresión logística | 0.8881 | 0.9155 | 0.1187 |
| Color y textura + Random Forest (referencia) | 0.9194 | 0.9265 | 0.1227 |

**Lectura:** en laboratorio todos superan 0.88, pero en campo el enfoque de color y
textura cae a ~12% (con 11 clases, el azar da 9%) y la transferencia de aprendizaje
llega a 31%. Es el **cambio de dominio**: el modelo aprende fotos de una hoja
sobre fondo liso y en campo hay tierra, sombras y otras hojas.

**Regla de confianza:** en campo el 78% de las fotos superaba el 70% de confianza
pero solo acertaba el 32% de esas: el modelo estaba seguro y equivocado. Por eso
un resultado es confiable solo si la confianza es ≥ 0.70 **y** la foto no es atípica
(distancia de sus características al centroide de clase más cercano menor al
percentil 95 del entrenamiento). Con esta regla, en laboratorio se dan como
confiables el 90% de las fotos (96% de aciertos) y en campo solo el 17%.
La regla hace honesto al modelo, no más preciso.

**Sin pickle:** la cabeza lineal y el detector de fotos atípicas se guardan en
`models/hojas_cabeza.npz` y el extractor en `models/mobilenetv2_features.onnx`
(formatos de datos, versionados): la app funciona sin internet ni reentrenar.

### 3.4 Clustering (`src/grupos.py`, `scripts/train_grupos.py`)
Problema propio, distinto de pronosticar: agrupar productos por **comportamiento
de su precio** para hablar de riesgo comercial. Datos reales: los 22 productos
de MIDAGRI SISAP (2010–2026).

**Cuatro medidas por producto, independientes del nivel de precio** (un producto
caro y uno barato con el mismo comportamiento quedan juntos):
volatilidad mensual (desviación de los cambios mes a mes en log), fuerza estacional
(descomposición STL sobre log del precio), tendencia anual (%) y frecuencia de
saltos (% de meses con cambios de ±20% o más). StandardScaler y PCA a 2D para el mapa.

**Selección del modelo:** se comparan K-Means y jerárquico (Ward) para k=2..6 por
silhouette. Se descartan soluciones con algún grupo de un solo producto (un caso
atípico no es un comportamiento compartido) y, ante un empate técnico (≤0.01), se
prefiere el k más chico. Resultado: **jerárquico (Ward), k=3, silhouette 0.4283**
(antes: K-Means k=3 fijo, 0.29). Comparación: k=2: K-Means 0.355, Ward 0.355 · k=3: K-Means 0.4242, Ward 0.4283 · k=4: K-Means —, Ward — · k=5: K-Means —, Ward — · k=6: K-Means —, Ward —.

| Riesgo | Productos | Lectura |
|---|---|---|
| Riesgo bajo | arroz, frijol, garbanzo, lenteja, maiz, manzana, platano, yuca | cambio mensual 7.6%, temporada 17.6%, saltos 2.7% |
| Riesgo medio | melon, naranja, palta, papaya, sandia, uva | cambio mensual 15.5%, temporada 67.8%, saltos 23.7% |
| Riesgo alto | ajo, camote, cebolla, limon, mango, papa, tomate, zanahoria | cambio mensual 23.3%, temporada 29.1%, saltos 40.8% |

Lectura agronómica: granos y menestras (almacenables) son los más estables; las
frutas se mueven mucho pero en su mayor parte por temporada (se puede planificar);
hortalizas perecibles y limón tienen saltos bruscos frecuentes. Límite: con 22
productos los grupos dependen de qué productos se incluyan.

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
| Predicción | Crop Recommendation dataset (Figshare/Kaggle, ICFA) | CSV, 2200 filas, descarga con `scripts/descargar_cultivo.py` (SHA-256 verificado) | CC BY 4.0; origen India, se declara | **Real** |
| Series y clustering | Precios mayoristas MIDAGRI, SISAP v2 | Consulta web (HTML), descarga con `scripts/descargar_precios.py` | Datos públicos del Estado | **Real**: 22 productos, 2010–2026 (hasta octubre) |
| Imágenes | PlantVillage (Hugging Face) + PlantDoc (GitHub) | Imágenes; entrenamiento 11 clases + prueba de campo | CC0-1.0 / CC BY 4.0 | **Real**: laboratorio y campo |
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
Cultivo→Precios solo para los 14 cultivos con precio mayorista en Lima. Grupos
de riesgo calculados sobre 22 productos.

## 8. Cronograma y reparto (5 integrantes)

| Plazo | Hito | Responsable |
|---|---|---|
| S14 | F2, F3, F4, F6 con métricas; F5 con modelo real sklearn; docs base | Equipo |
| S14+2d | Descarga MIDAGRI real (22 productos) **(hecho)** y ROUGE en 3–5 boletines | B, D |
| S14+5d | Transferencia de aprendizaje (MobileNetV2 ONNX) con prueba de campo **(hecho)** | C |
| S15-3d | Reentrenamiento con datos reales y SARIMA por AIC **(hecho)** | A, B |
| S15-1d | PDF de manuales e informe, capturas, ensayo de exposición | E |

A: predicción y clustering. B: series. C: imágenes. D: resumen e integración.
E: manuales, informe y pruebas.

## 9. Riesgos y mitigación

MIDAGRI difícil de procesar: resuelto con el portal SISAP (22 productos).
CNN lenta de entrenar: resuelto con MobileNetV2 congelada en ONNX (CPU) y una
cabeza lineal; el riesgo que queda es el cambio de dominio laboratorio→campo. Integración tardía: API con contratos desde el inicio (aplicado).
Resumen neuronal pesado: TextRank como base y mT5 opcional.

## 10. Reproducción y evidencia

```bash
bash start.sh
# o paso a paso:
python scripts/train_cultivo.py     # Random Forest, F1 prueba 0.9932 (§3.1)
python scripts/train_precios.py     # tabla de §3.2
python scripts/train_grupos.py      # silhouette 0.4283 (§3.4)
python scripts/train_hojas.py       # RF 0.99 / F1 0.99 (5 clases reales, §3.3)
./.venv/bin/python scripts/smoke.py # 13/13 endpoints en verde
```

Evidencia generada: `docs/evidencia_smoke.json` (salida del smoke) y los
`models/*.json` con cada métrica. El mapa rúbrica-evidencia está en
`docs/rubrica.md`.
