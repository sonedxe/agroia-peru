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
| F2 | **Cultivo** | Distrito, o altitud + temperatura + lluvia + riego + región | Top-3 de cultivos principales con probabilidad, lo cosechado en el distrito (ENA) y avisos | Funcional, métricas reales |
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
  cultivo_peru.pkl (local) | precios_<prod>.json | mobilenetv2_features.onnx + hojas_cabeza.npz
  grupos.json | textrank (sin modelo, algorítmico)
Datos y artefactos:           /data (CSV reales, TXT, PDFs) + /models (.json/.onnx/.npz; .pkl local)
```

Cada módulo vive en un archivo independiente con la misma interfaz, de modo que
el equipo trabaja en paralelo y cada pieza se prueba por separado (scripts/smoke.py).

### 3.1 Predicción (`src/cultivo.py`, `scripts/train_cultivo.py`)
**Problema:** ¿qué cultivos son importantes en zonas del Perú con condiciones como las
mías? **Datos reales peruanos** (`scripts/descargar_cultivo_peru.py`, descargas con
SHA-256 verificado, sin login):
- **Etiquetas:** INEI, Encuesta Nacional Agropecuaria (ENA) **2019, 2022 y 2024**,
  capítulo de cultivos (393 029 registros parcela–cultivo en total). Por distrito y año
  se calcula la participación de cada cultivo en el área cosechada (expandida con el
  factor de la encuesta) entre cultivos alimenticios y comerciales; pastos, forrajes y
  coca no cuentan. La participación final es el **promedio de los años** en que el
  distrito fue encuestado (764 distritos aparecen en los tres años). Un cultivo es
  «principal» si ocupa al menos 10% del área. (La ENA 2023 no está publicada en datos
  abiertos.)
- **Variables:** altitud y coordenadas de la capital del distrito (ubigeo-peru-aumentado,
  MIT) y clima normal 1970–2000 de WorldClim 2.1 (temperatura media, máxima, mínima,
  lluvia anual, lluvia del mes seco, estacionalidad), más el porcentaje de parcelas con
  riego (ENA) y la región natural.
Resultado: **1679 distritos** de los 25 departamentos y **18 cultivos** con al menos
50 distritos (papa, maíz amiláceo, maíz amarillo duro, arroz, café, cacao, plátano, yuca, palta, quinua, trigo, cebada, haba, arveja, vid (uva), cítricos, mango, caña de azúcar).

**Modelo:** multi-etiqueta (un distrito puede tener varios cultivos principales); para
cada cultivo da la probabilidad de ser principal en esas condiciones. Dos modos: por
**distrito** (todas las variables del lugar) y por **condiciones a mano** (altitud,
temperatura media, lluvia anual, riego y región, que un productor conoce).

**Evaluación sin fuga espacial:** distritos vecinos se parecen, así que departamentos
completos (AMAZONAS, HUANCAVELICA, JUNIN, MADRE DE DIOS, TUMBES; 295 distritos) se reservan para la prueba y el
modelo se elige con validación cruzada agrupada por departamento sobre los demás.
Métrica principal: **acierto top-3** (el cultivo dominante del distrito está entre los 3
recomendados); también PR-AUC macro.

| Modelo | Acierto top-3 validación | Acierto top-3 prueba | PR-AUC prueba |
|---|---|---|---|
| Random Forest · por distrito (usado) | 75% | 88% | 0.4779 |
| Regresión logística · por distrito | 74% | 82% | 0.4206 |
| Random Forest · condiciones a mano (usado) | 73% | 89% | 0.4653 |
| Regresión logística · condiciones a mano | 72% | 82% | 0.4153 |
| Referencia: lo más común en la región natural | 60% | 71% | 0.2642 |
| Referencia: lo más común en todo el Perú | 52% | 63% | 0.1404 |

**Lectura:** Random Forest supera con claridad a las referencias (en departamentos nunca
vistos, 88% contra 71% de «lo más común en la región»). El modo a mano rinde
igual que el completo. Variables que más pesan: altitud (0.20), temp_media (0.13), temp_min_frio (0.13), temp_max_calido (0.11); la altitud
domina, coherente con la agricultura andina. Ejemplos: Puno → papa y quinua; Ica → vid;
Chiclayo → arroz; Huancayo → papa, haba y cebada.

**Condiciones que no existen:** en el modo manual, además de avisar si un valor sale del rango
de entrenamiento, se mide la distancia (altitud, temperatura y log de la lluvia, estandarizadas)
al distrito real más parecido. Si es mayor que el percentil 99 de la distancia de cada distrito a
su vecino más cercano, la app avisa que las condiciones no se parecen a ningún distrito del Perú,
nombra el más parecido y no muestra porcentajes (p. ej. costa a 4000 m con 25 °C y 0 mm).

**Límites:** las etiquetas dicen qué se cultiva (influido por mercado, tradición y
riego), no el óptimo agronómico. La ENA es una muestra representativa por departamento,
no por distrito; promediar tres campañas reduce ese ruido. No hay análisis de suelo público por parcela (N, P, K); SoilGrids estuvo
inestable y no se usa. Cebolla, camote y olluco quedan fuera por aparecer en menos de
50 distritos.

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
4. *SARIMAX + El Niño costero*: el mismo SARIMA más la anomalía de temperatura del mar
   Niño 1+2, la región frente a la costa peruana (NOAA CPC, 1982–2026-10, datos públicos;
   `scripts/descargar_enso.py`), con **6 meses de retraso**: el precio del mes *t* usa
   la anomalía de *t*−6, que ya está publicada en cada punto de corte, así que el modelo
   no mira el futuro.

**Evaluación walk-forward en dos ventanas que no se solapan:** desde cada punto de
corte se pronostican 6 meses sin ver el futuro. La **ventana de selección** (7 cortes
entre 2022-11 y 2024-10) elige el modelo con menor MAE; la **ventana de reporte**
(7 cortes entre 2024-11 y 2026-10) solo mide. Así la cifra reportada no es
optimista. El orden SARIMA se elige con datos anteriores a ambas ventanas. Modelos
usados: 8 SARIMA, 10 Holt-Winters, 4 SARIMAX + El Niño, 0 baseline. Los intervalos al 95% se calculan en
escala logarítmica (también el de la baseline, a partir de su error en log), por lo
que son proporcionales al precio y nunca dan valores negativos. La configuración se
guarda en `models/precios_<producto>.json` (sin pickle).

MAE en la ventana de reporte (S/ por kg, menor es mejor):

| Producto | Baseline | SARIMA | Holt-Winters | SARIMAX + El Niño | Usado | MAPE usado |
|---|---|---|---|---|---|---|
| papa | 0.535 | 0.460 | 0.592 | 0.460 | sarima | 19.17% |
| cebolla | 0.458 | 0.399 | 0.402 | 0.406 | holt_winters | 27.64% |
| tomate | 0.590 | 0.528 | 0.738 | 0.532 | sarima | 20.24% |
| zanahoria | 0.448 | 0.264 | 0.289 | 0.265 | sarima | 23.72% |
| ajo | 2.963 | 1.336 | 1.325 | 1.330 | holt_winters | 24.36% |
| yuca | 0.829 | 0.445 | 0.410 | 0.435 | holt_winters | 17.84% |
| camote | 0.661 | 0.565 | 0.684 | 0.571 | holt_winters | 56.65% |
| limon | 0.573 | 0.332 | 0.445 | 0.336 | holt_winters | 27.21% |
| arroz | 0.447 | 0.237 | 0.203 | 0.235 | holt_winters | 8.32% |
| maiz | 0.144 | 0.113 | 0.104 | 0.106 | holt_winters | 6.47% |
| frijol | 1.645 | 0.748 | 0.734 | 0.743 | sarimax_nino | 10.65% |
| garbanzo | 0.477 | 0.177 | 0.159 | 0.177 | holt_winters | 2.51% |
| lenteja | 0.431 | 0.333 | 0.300 | 0.349 | holt_winters | 4.85% |
| palta | 1.389 | 0.357 | 0.488 | 0.360 | sarima | 7.78% |
| mango | 1.944 | 0.409 | 0.588 | 0.372 | sarimax_nino | 11.66% |
| manzana | 0.328 | 0.238 | 0.292 | 0.237 | sarima | 8.6% |
| naranja | 0.385 | 0.151 | 0.166 | 0.155 | sarima | 10.65% |
| papaya | 0.491 | 0.370 | 0.361 | 0.362 | holt_winters | 16.71% |
| platano | 0.262 | 0.231 | 0.216 | 0.234 | sarimax_nino | 11.56% |
| sandia | 0.177 | 0.070 | 0.066 | 0.066 | sarima | 7.11% |
| melon | 0.343 | 0.172 | 0.239 | 0.173 | sarimax_nino | 12.73% |
| uva | 0.879 | 0.378 | 0.495 | 0.387 | sarima | 12.2% |

Lectura: en la ventana de reporte la mediana del MAPE baja de 24% (baseline) a
11.9% con el modelo elegido (antes de sumar El Niño: 12.4%). **El Niño ayuda poco y
solo en algunos productos:** la regla lo eligió en frijol, mango, platano, melon; en la ventana
de reporte la mejora clara es el mango (MAPE 12.95% → 11.66%), mientras que en melón y
plátano empeora un poco. En el limón, cuyos picos coinciden con los Niños costeros de 2017
y 2023, el índice con 6 meses de retraso **no** mejora el pronóstico: esos eventos se
desarrollaron en pocos meses y el retraso necesario para no mirar el futuro se los come.
**Límite y aviso de extrapolación:** en 2026 la anomalía llega a +5.3 °C, por encima de todo
lo visto al entrenar (+3.3 °C). El valor futuro del índice se limita a ese rango (no se
extrapola el efecto de un Niño más fuerte que los conocidos), la API devuelve
`enso.fuera_de_rango` y la pantalla lo advierte. Con el límite, el mango a abril de 2027 sale
S/ 5.35 (sin límite salía S/ 6.23; sin El Niño, S/ 4.19).

**Experimento descartado:** se probó un quinto candidato con el índice de 1 mes antes y los
meses aún no conocidos pronosticados con un autorregresivo AR(3) ajustado solo con la
historia hasta cada corte (commit `67512ce`). La regla lo eligió en 6 productos, pero en la
ventana de reporte la mediana del MAPE quedó igual (11.9%) y el promedio empeoró (tomate
20.2% → 24.4%): sumar candidatos sin ganancia real solo agrega ruido a la elección, así que
se descartó. Tampoco se puede entrenar desde 1997 para incluir el Niño 1997–98: el SISAP no
tiene precios anteriores a 2010. Otros límites: paros y plagas no se anticipan. El portal SISAP
solo responde por HTTP (sin cifrado); por eso el CSV descargado se versiona con su SHA-256
y la app no lo vuelve a descargar al arrancar.

### 3.3 Imágenes (`src/hojas.py`, `scripts/train_hojas.py`)
**Problema:** detectar a tiempo enfermedades de hoja en papa, tomate y maíz a
partir de una foto. **11 clases**, cada cultivo con su clase sana: papa (sana, tizón
temprano, tizón tardío o rancha), tomate (sano, tizón temprano, tizón tardío,
septoriosis) y maíz (sana, roya común, tizón foliar, mancha gris).

**Datos reales:** PlantVillage (Hugging Face `DScomp380/plant_village`, CC0; fotos de
laboratorio), con 200 fotos por clase (papa sana tiene 152); y **PlantDoc** (GitHub,
CC BY 4.0; 1011 fotos de campo de 9 de las 11 clases, sin papa sana ni maíz sano). De
PlantDoc se respeta su partición oficial: la parte de entrenamiento (931 fotos) puede
usarse para entrenar y elegir; la parte de prueba (80 fotos) **nunca** se usa para entrenar
ni elegir, solo para reportar.

**Modelo — transferencia de aprendizaje:** MobileNetV2 preentrenada en ImageNet
(exportación ONNX de timm, Apache-2.0, preparada con `scripts/preparar_mobilenet.py`)
se usa congelada para convertir cada foto en 1280 características; encima, una
regresión logística decide la clase. Se compara con las medidas de color y textura
del enfoque anterior, y con la misma red entrenada **también con fotos de campo**.
Cada candidato tiene dos validaciones cruzadas: F1 de laboratorio (sobre PlantVillage)
y F1 de campo (sobre la parte de entrenamiento de PlantDoc). **Regla fija:** entre los
modelos con F1 de laboratorio ≥ 0.85, el de mejor F1 de campo.

| Modelo | F1 val. cruzada lab | F1 val. cruzada campo | F1 laboratorio | Aciertos campo (prueba) |
|---|---|---|---|---|
| MobileNetV2 + regresión logística, con fotos de campo (usado) | 0.921 | 0.5766 | 0.9162 | 0.4875 |
| MobileNetV2 + regresión logística, solo laboratorio | 0.9338 | 0.276 | 0.9345 | 0.2875 |
| Color y textura + regresión logística | 0.8881 | 0.098 | 0.9155 | 0.15 |
| Color y textura + Random Forest (referencia) | 0.9194 | 0.1056 | 0.9265 | 0.1125 |

**Lectura:** en laboratorio todos superan 0.88, pero en campo el enfoque de color y
textura apenas supera el azar (9% con 11 clases). Es el **cambio de dominio**: una hoja
sobre fondo liso no se parece a una foto con tierra, sombras y otras hojas. Sumar fotos
de campo al entrenamiento sube el acierto en fotos de campo nuevas de
29% a **49%** y baja poco el laboratorio
(F1 0.9345 → 0.9162). La prueba de campo tiene solo 80 fotos, así que
la cifra es aproximada (la validación cruzada de campo, con 931 fotos, da
0.5766 de F1).

**Regla de confianza:** un resultado se da como diagnóstico probable solo si la
confianza es ≥ 0.70 **y** la foto no es atípica (distancia de sus características al
centroide de clase más cercano menor al percentil 95 del entrenamiento). En
laboratorio pasan la regla el 91% de las fotos, con 96% de aciertos; en
fotos de campo nuevas pasan el 70%, con **57%** de aciertos (antes: 17%
de las fotos, con 36%). Ningún umbral de confianza lleva el acierto en campo
por encima de ~60%: el modelo sigue sobreconfiado fuera del laboratorio. Por eso la
pantalla muestra esa cifra junto a cada resultado y pide confirmar con un técnico
antes de aplicar productos.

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

### 3.5 Resumen (`src/resumen.py`, `scripts/evaluar_resumen.py`)
**Problema:** quedarse con lo esencial de un informe técnico, boletín o artículo largo.
Resumen **extractivo**: elige frases que ya están escritas, no inventa texto.

**Datos reales para evaluar:** 90 artículos recientes (2024–2026) de tres revistas de
SciELO Perú, 30 por revista: *Scientia Agropecuaria* (Universidad Nacional de Trujillo, CC BY-NC),
*Ecología Aplicada* (Universidad Nacional Agraria La Molina, CC BY-NC 4.0) y la *Revista de
Investigaciones Altoandinas* (Universidad Nacional del Altiplano, CC BY 4.0), descargados con
`scripts/descargar_resumenes.py`. Se resume el cuerpo del artículo (de la Introducción a las
Referencias) y se compara contra el **resumen escrito por los autores**, que no forma parte del
texto resumido. Cada resumen tiene tantas frases como el de los autores (3 a 8).

**Mejoras:** separador de frases que une los renglones de un PDF, las palabras cortadas con
guion (también dentro del renglón, si la palabra unida existe en el texto) y respeta
abreviaturas y números; tokenización en español (sin tildes ni palabras vacías); descarte de
frases que son ruido (listas de citas, tablas, mayoría de números o más de 60 palabras); y
**MMR** con un umbral de redundancia para no repetir frases.

**Evaluación:** los artículos se dividen de forma fija (por hash del identificador) en una
mitad para elegir el método (49) y otra solo para reportar (41). Regla fija: el mejor
promedio de ROUGE-1/2/L en la mitad de selección; ante un empate (diferencia menor a 0.005)
se prefiere TextRank + MMR, que no repite frases. Esa regla se fijó **antes** de ampliar el
corpus. ROUGE-1, ROUGE-2 y ROUGE-L (F1) se implementaron a mano, sobre palabras de contenido.
Resultados en la mitad de reporte:

| Método | ROUGE-1 | ROUGE-2 | ROUGE-L |
|---|---|---|---|
| Primeras frases del texto | 0.1767 | 0.0554 | 0.1045 |
| TextRank | 0.3142 | 0.1292 | 0.19 |
| TextRank + MMR (usado) | 0.3294 | 0.1363 | 0.1936 |

**Lectura:** las primeras frases rinden muy mal: en un artículo científico la introducción
cuenta el contexto, mientras que el resumen de los autores cuenta qué se hizo y qué se
encontró. TextRank y TextRank + MMR casi duplican ese puntaje. En la mitad de selección MMR
ganó sin necesitar el desempate (promedio 0.214 contra 0.207), y en la de reporte
también sale mejor. Con el primer corpus (40 artículos de una sola revista, 2015–2017) ambos
métodos habían empatado; el corpus ampliado lo resolvió.

**Límites:** solo extractivo (las frases pueden empezar con conectores sin contexto); no hay
boletines de MIDAGRI con resumen de referencia; los PDF escaneados requieren OCR.

## 4. Datos: verificación y licencias

| Módulo | Fuente real | Acceso y formato | Licencia y uso | Estado |
|---|---|---|---|---|
| Predicción | INEI ENA 2019 (Stata), 2022 y 2024 (CSV, datos abiertos) + ubigeo-peru-aumentado + WorldClim 2.1 | Stata + CSV + GeoTIFF; tabla de 1679 distritos con `scripts/descargar_cultivo_peru.py` (SHA-256) | Datos abiertos INEI; MIT; WorldClim: «libre para uso académico y otros usos no comerciales; la redistribución o el uso comercial no se permiten sin permiso previo» (worldclim.org/about.html), con cita Fick & Hijmans (2017). El raster no se versiona: solo se guardan 7 valores climáticos por distrito, para este uso académico | **Real (Perú)** |
| Series y clustering | Precios mayoristas MIDAGRI, SISAP v2 | Consulta web (HTML), descarga con `scripts/descargar_precios.py` | Datos públicos del Estado | **Real**: 22 productos, 2010–2026 (hasta octubre) |
| Imágenes | PlantVillage (Hugging Face) + PlantDoc (GitHub) | Imágenes; entrenamiento 11 clases + prueba de campo | CC0-1.0 / CC BY 4.0 | **Real**: laboratorio y campo |
| Precios (El Niño) | NOAA CPC, índice Niño 1+2 mensual (OISST v2) | Texto; `scripts/descargar_enso.py` (SHA-256 en `data/enso_fuente.json`) | Datos públicos de NOAA (gobierno de EE. UU.) | **Real** |
| Resumen | Scientia Agropecuaria, Ecología Aplicada y Rev. de Investigaciones Altoandinas (SciELO Perú) | API ArticleMeta + HTML; 90 artículos 2024–2026 con resumen de autores (`scripts/descargar_resumenes.py`) | CC BY-NC y CC BY 4.0 (uso académico con atribución) | **Real** |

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

Fotos de laboratorio contra fotos de campo. Recomendador basado en lo que se cultiva por distrito (ENA 2019, 2022 y 2024), no en análisis de suelo.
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
python scripts/train_hojas.py       # laboratorio F1 0.9162, campo 49% (§3.3)
./.venv/bin/python scripts/smoke.py # 13/13 endpoints en verde
```

Evidencia generada: `docs/evidencia_smoke.json` (salida del smoke) y los
`models/*.json` con cada métrica. El mapa rúbrica-evidencia está en
`docs/rubrica.md`.
