# Informe técnico de desarrollo — AgroIA Perú

*Software inteligente para apoyar las decisiones de pequeños productores agrícolas del Perú.*

**Curso:** Software Inteligente · **Docente:** David Calderón Vilca · **Grupo 4:** Illary Marcelo León
Robles · Jose Luis Chavez Gave · José Luis Limachi Sarmiento · Edson Luis Gutierrez Campos ·
Giovanni Arias Chumpitaz

## 1. Problema y objetivo

**Problema.** El pequeño productor peruano decide qué sembrar, cuándo vender y cómo reaccionar ante
una enfermedad con poca información técnica. Los datos existen (encuestas del INEI, precios del
MIDAGRI, clima, fotos de enfermedades, artículos científicos), pero están dispersos, en formatos
técnicos y sin ninguna interpretación.

**Objetivo.** Desarrollar un software inteligente con interfaz gráfica que integre cinco técnicas de
inteligencia artificial (predicción, series temporales, clasificación de imágenes, clustering y
resumen de texto) en un solo recorrido centrado en el cultivo, entrenado con **datos reales del Perú**
y evaluado sin trampas (los datos de prueba nunca se usan para elegir ni entrenar).

## 2. Descripción de funcionalidades

| # | Pantalla | Qué hace | Entrada | Salida | Técnica de IA |
|---|---|---|---|---|---|
| F1 | **Inicio** | Presenta la app y el recorrido | — | Cifras reales de los modelos, leídas en vivo | — |
| F2 | **Cultivo** | Recomienda qué sembrar | Distrito, o altitud, temperatura, lluvia, riego y región | Los 3 cultivos más probables, lo que se cosecha en el distrito y avisos si los datos son raros | Predicción (Random Forest) |
| F3 | **Precios** | Pronostica el precio mayorista | Producto (22) y meses (3 a 12) | Rango probable al 95%, gráfico, error del modelo y aviso de El Niño | Series temporales |
| F4 | **Grupos** | Mide el riesgo comercial del producto | Hereda el cultivo de F2 | Grupo de riesgo (bajo, medio o alto) y mapa de productos parecidos | Clustering |
| F5 | **Hojas** | Detecta enfermedades de la hoja | Foto JPG, PNG o WEBP | Enfermedad o "sana", confianza, qué hacer, o "no estoy seguro" | Clasificación de imágenes |
| F6 | **Resumen** | Resume un informe largo | Texto, PDF o artículo de ejemplo | Frases clave en orden y su parecido con el resumen de los autores | Resumen de texto |
| F7 | **Registro** | Muestra lo consultado en esta instalación | — (se registra solo al usar los módulos) | Tabla con fecha, módulo, datos ingresados y resultado; botón para borrar | Persistencia SQLite |

**Hilo conductor.** El cultivo recomendado en F2 viaja solo a las demás pantallas: F3 preselecciona
su precio (9 de los 18 cultivos tienen precio mayorista en Lima; para los demás, como quinua o café,
se ofrece la mejor alternativa que sí lo tiene) y F4 muestra su grupo de riesgo. Una barra de pasos guía el recorrido y
marca las pantallas visitadas.

**Comportamiento honesto.** Cada módulo avisa cuando su respuesta no es fiable: datos fuera de lo
que conoce (F2), un fenómeno El Niño más fuerte que los vistos (F3), una foto distinta a las de
entrenamiento o con confianza menor a 70% (F5) y un PDF escaneado sin texto (F6).

## 3. Arquitectura de software inteligente

![Arquitectura de AgroIA Perú](img/arquitectura.png)

La aplicación sigue una arquitectura de **cuatro capas**. Cada capa solo habla con la de al lado, así
que se puede cambiar una sin tocar las otras (por ejemplo, reentrenar un modelo no cambia la pantalla).

### 3.1 Capa de presentación (`frontend/`)

Aplicación web en **React 19** con **Vite**, en español y adaptada a celular.

- **Pantallas** (`src/pages/`): Inicio, Cultivo, Precios, Grupos, Hojas, Resumen y una página de
  error para rutas inexistentes.
- **Contexto del flujo** (`src/flujo.jsx`): guarda el cultivo elegido y lo comparte entre pantallas.
- **Cliente de la API** (`src/lib/api.js`): todas las llamadas al servidor, con un tiempo máximo de
  espera para no dejar la pantalla colgada.
- **Navegación** (`src/App.jsx`, `src/lib/Nav.jsx`): barra de pasos, transiciones y la etiqueta del
  cultivo elegido.
- **Gráficos** con Recharts: cada gráfico tiene una tabla equivalente para quien no puede leerlo.
- **Funciona sin internet**: las tipografías se sirven desde la propia app; una prueba verifica que no
  haya pedidos a servidores externos.

### 3.2 Capa de servicio (`backend/main.py`)

API REST en **FastAPI** con **19 endpoints** bajo `/api/` (uno por acción: predecir, pronosticar,
agrupar, clasificar, resumir, métricas, estado e historial). Valida cada entrada con Pydantic (por ejemplo, un
ubigeo de 6 dígitos o un rango de meses), limita el tamaño de los archivos subidos (8 MB por foto,
15 MB por PDF), procesa las imágenes en un hilo aparte para no bloquear al resto, y devuelve errores
en lenguaje claro, sin detalles técnicos internos. La documentación interactiva queda en `/docs`.
El **registro de actividad** persiste cada consulta en SQLite local (`backend/db.py`, tabla `consultas`
en `data/agroia.db`, ignorada por git): `GET /api/historial` lista las últimas consultas y
`DELETE /api/historial` las borra; `/api/salud` expone `db_ok` y `total_consultas`. La página
**Registro** (cabecera y pie de la app) lo muestra en lenguaje simple, sin enviar nada fuera del equipo.

### 3.3 Capa de datos y modelos (`data/`, `models/`, `scripts/`)

- **Datos reales** versionados con su fuente, fecha de descarga y huella SHA-256 (sección 6).
- **Modelos entrenados** en formatos de datos (JSON, NPZ y ONNX). No se versionan archivos *pickle*,
  porque abrir uno puede ejecutar código; el único que se usa se genera en la propia máquina.
- **Scripts reproducibles**: `scripts/descargar_*.py` bajan cada fuente y verifican su integridad;
  `scripts/train_*.py` reentrenan cada modelo.

### 3.4 Capa de inteligencia artificial (`src/`)

Cinco módulos independientes, cada uno con la misma interfaz (entrenar, predecir y evaluar). Todos
comparan varios modelos y una **referencia simple**, eligen con datos de validación y reportan con
datos que el modelo nunca vio.

#### 3.4.1 Predicción (`src/cultivo.py`, `scripts/train_cultivo.py`)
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

#### 3.4.2 Series temporales (`src/precios.py`, `scripts/train_precios.py`)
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

#### 3.4.3 Clasificación de imágenes (`src/hojas.py`, `scripts/train_hojas.py`)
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

#### 3.4.4 Clustering (`src/grupos.py`, `scripts/train_grupos.py`)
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
(antes: K-Means k=3 fijo, 0.29). Comparación: k=2: K-Means 0.355, Ward 0.355 · k=3: K-Means 0.4242, Ward 0.4283 · k=4 a 6: descartados con ambos algoritmos, porque dejan algún grupo de un solo producto.

| Riesgo | Productos | Lectura |
|---|---|---|
| Riesgo bajo | arroz, frijol, garbanzo, lenteja, maiz, manzana, platano, yuca | cambio mensual 7.6%, temporada 17.6%, saltos 2.7% |
| Riesgo medio | melon, naranja, palta, papaya, sandia, uva | cambio mensual 15.5%, temporada 67.8%, saltos 23.7% |
| Riesgo alto | ajo, camote, cebolla, limon, mango, papa, tomate, zanahoria | cambio mensual 23.3%, temporada 29.1%, saltos 40.8% |

Lectura agronómica: granos y menestras (almacenables) son los más estables; las
frutas se mueven mucho pero en su mayor parte por temporada (se puede planificar);
hortalizas perecibles y limón tienen saltos bruscos frecuentes. Límite: con 22
productos los grupos dependen de qué productos se incluyan.

#### 3.4.5 Resumen de texto (`src/resumen.py`, `scripts/evaluar_resumen.py`)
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

## 4. Población que puede usar el software

| Tipo de población | Quiénes | Para qué lo usan | Módulos |
|---|---|---|---|
| **Ciudadanos** | Pequeños y medianos productores agrícolas | Decidir qué sembrar, cuándo y a qué precio vender, detectar a tiempo una enfermedad | Todos |
| **Empresas** | Cooperativas, asociaciones de productores, acopiadores y comerciantes mayoristas | Planificar compras y ventas según el pronóstico y el riesgo de precio de cada producto | Precios, Grupos |
| **Instituciones** | Agencias agrarias, INIA, SENASA, ONG de desarrollo rural, universidades e institutos | Asistencia técnica en campo, primera alerta de enfermedades, resumen de boletines y artículos, enseñanza de agronomía e IA | Hojas, Resumen, Cultivo |
| **Gobierno** | MIDAGRI, gobiernos regionales y municipalidades | Orientar la siembra por zona, anticipar alzas de precio (incluido El Niño) y difundir información técnica en lenguaje simple | Cultivo, Precios, Grupos |

La interfaz está en español, evita tecnicismos, funciona en computadoras y celulares, no exige
licencias de pago y, una vez instalada, no necesita internet, algo clave en zonas rurales.

## 5. Ventajas frente a otros softwares existentes

Se comparó AgroIA Perú con herramientas reales que resuelven una parte del mismo problema: el portal
de precios **SISAP** del MIDAGRI ([Agraria.pe](https://www.agraria.pe/index.php/noticias/minagri-lanza-sistema-para-reconocer-venta-8650)),
**FrutiData** de Agromercado ([El Peruano](https://elperuano.pe/noticia/308719-frutidata-consulta-los-precios-agricolas-en-chacra-mercados-mayoristas-y-de-exportacion)),
y las apps de diagnóstico **Plantix** ([FAO](https://agritechobservatory.review.fao.org/es/plantix-crop-doctor),
[GSMA](https://www.gsma.com/solutions-and-impact/connectivity-for-good/mobile-for-development/programme/agritech/detecting-and-managing-crop-pests-and-diseases-with-ai-insights-from-plantix/))
y **PlantVillage Nuru** ([CGIAR](https://www.cgiar.org/news-events/news/ai-for-diagnosing-potato-diseases-will-benefit-millions-of-rural-farmers)).
La tabla resume lo que ofrece cada una según su información pública.

| Función | AgroIA Perú | SISAP (MIDAGRI) | FrutiData | Plantix | PlantVillage Nuru |
|---|---|---|---|---|---|
| Recomendación de cultivo por distrito peruano | Sí | No | No | No | No |
| Precios mayoristas reales del Perú | Sí (22 productos, 2010–2026) | Sí (diarios, más productos) | Sí (chacra, mayorista y exportación) | No | No |
| **Pronóstico** de precios | Sí, con rango y El Niño | No | No | No | No |
| Riesgo de precio por producto | Sí | No | No | No | No |
| Diagnóstico de enfermedades por foto | Sí (11 casos de papa, tomate y maíz) | No | No | Sí (cientos de problemas, decenas de cultivos) | Sí (yuca, papa y otros) |
| Resumen de informes técnicos | Sí | No | No | No | No |
| Muestra qué tan bien funciona | Sí (métricas visibles en cada pantalla) | — | — | — | — |
| Funciona sin internet | Sí (instalada) | No | No | Parcial | Sí |
| Costo | Gratuito, código abierto | Gratuito | Gratuito | Gratuito | Gratuito |

**Ventajas principales:**

1. **Todo en un solo recorrido.** Las otras herramientas resuelven una sola parte: precios (SISAP,
   FrutiData) o diagnóstico (Plantix, Nuru). AgroIA Perú conecta qué sembrar, a qué precio vender,
   qué riesgo tiene y qué le pasa a la planta, con el mismo cultivo de principio a fin.
2. **Mira hacia adelante.** SISAP y FrutiData muestran precios pasados y actuales; AgroIA Perú
   pronostica hasta 12 meses, con un rango probable y considerando El Niño costero.
3. **Hecho para el Perú.** Usa encuestas del INEI de 1679 distritos, precios de los mercados de Lima,
   el índice de El Niño frente a la costa peruana y artículos de revistas peruanas. Plantix y Nuru
   están pensadas sobre todo para India y África.
4. **Transparente.** Cada pantalla muestra su error real, medido con datos que el modelo no vio, y
   la comparación con una regla simple. Cuando no está seguro, lo dice y deriva a un técnico.
5. **Sin internet y sin costo.** Funciona en zonas rurales sin conexión y no requiere licencias.

**Desventajas honestas.** Plantix y Nuru reconocen muchos más cultivos y problemas y vienen como app
de celular lista para instalar; AgroIA Perú cubre 11 casos y en fotos de campo acierta alrededor de la
mitad de las veces. SISAP publica precios diarios de más productos y mercados. AgroIA Perú es un
prototipo académico que requiere instalación.

## 6. Datos: fuentes y licencias

| Módulo | Fuente real | Acceso y formato | Licencia y uso | Estado |
|---|---|---|---|---|
| Predicción | INEI ENA 2019 (Stata), 2022 y 2024 (CSV, datos abiertos) + ubigeo-peru-aumentado + WorldClim 2.1 | Stata + CSV + GeoTIFF; tabla de 1679 distritos con `scripts/descargar_cultivo_peru.py` (SHA-256) | Datos abiertos INEI; MIT; WorldClim: «libre para uso académico y otros usos no comerciales; la redistribución o el uso comercial no se permiten sin permiso previo» (worldclim.org/about.html), con cita Fick & Hijmans (2017). El raster no se versiona: solo se guardan 7 valores climáticos por distrito, para este uso académico | **Real (Perú)** |
| Series y clustering | Precios mayoristas MIDAGRI, SISAP v2 | Consulta web (HTML), descarga con `scripts/descargar_precios.py` | Datos públicos del Estado | **Real**: 22 productos, 2010–2026 (hasta octubre) |
| Imágenes | PlantVillage (Hugging Face) + PlantDoc (GitHub) | Imágenes; entrenamiento 11 clases + prueba de campo | CC0-1.0 / CC BY 4.0 | **Real**: laboratorio y campo |
| Precios (El Niño) | NOAA CPC, índice Niño 1+2 mensual (OISST v2) | Texto; `scripts/descargar_enso.py` (SHA-256 en `data/enso_fuente.json`) | Datos públicos de NOAA (gobierno de EE. UU.) | **Real** |
| Resumen | Scientia Agropecuaria, Ecología Aplicada y Rev. de Investigaciones Altoandinas (SciELO Perú) | API ArticleMeta + HTML; 90 artículos 2024–2026 con resumen de autores (`scripts/descargar_resumenes.py`) | CC BY-NC y CC BY 4.0 (uso académico con atribución) | **Real** |

## 7. Verificación

- **113 pruebas unitarias** de los cinco módulos, la API y los scripts de datos (`tests/`).
- **Coherencia dato → modelo → métricas**: 25 comprobaciones sobre fuentes, modelos y cifras
  publicadas (`scripts/verificar_coherencia.py`: 25 PASS / 0 FAIL).
- **Prueba de humo** de la API: 14 de 14 comprobaciones en verde (`scripts/smoke.py`, evidencia en
  `docs/evidencia_smoke.json`).
- **Prueba de punta a punta**: 51 comprobaciones con la app levantada y un navegador automatizado,
  incluidos celular, errores esperados y que no haya pedidos a internet (`tests/e2e/`).
- **Sesión exploratoria** sobre toda la app con casos límite (archivos inválidos, PDF escaneados,
  condiciones imposibles); los problemas encontrados se corrigieron y quedaron como pruebas.
- **Instalación en limpio**: el manual de instalación se siguió paso a paso en un clon nuevo.

## 8. Limitaciones y trabajo futuro

1. **Hojas en campo:** acierta alrededor de 49% con fotos reales y sigue sobreconfiado. Futuro: más
   fotos de campo (por ejemplo, conjuntos abiertos de papa con rancha), calibrar la confianza y
   ajustar la red completa.
2. **Recomendador:** dice qué se cultiva en zonas parecidas, no el óptimo agronómico; no hay datos de
   suelo públicos por parcela.
3. **Precios:** son mayoristas de Lima; El Niño con 6 meses de retraso no anticipa los Niños
   costeros que crecen en pocos meses (por ejemplo, los picos del limón).
4. **Resumen:** solo extractivo; los PDF escaneados necesitan OCR.
5. El detalle de cada límite pendiente está en `docs/deuda-tecnica.md`.

## 9. Reproducción

```bash
bash start.sh                          # instala, genera el modelo que falta y levanta la app
python scripts/train_cultivo.py        # acierto top-3 en departamentos no vistos: 88% (§3.4.1)
python scripts/train_precios.py        # tabla de §3.4.2
python scripts/train_grupos.py         # Ward, k=3, silhouette 0.4283 (§3.4.4)
python scripts/train_hojas.py          # laboratorio F1 0.92, campo 49% (§3.4.3)
python scripts/evaluar_resumen.py      # ROUGE de los tres métodos (§3.4.5)
python scripts/verificar_coherencia.py # 25 PASS: fuentes, modelos y cifras (§7)
python scripts/smoke.py                # 14/14 comprobaciones en verde
```

Cada métrica queda en `models/*.json`. El mapa entre la rúbrica y la evidencia está en
`docs/rubrica.md`; la instalación, en `docs/manual-instalacion.md`, y el uso, en
`docs/manual-usuario.md`.
