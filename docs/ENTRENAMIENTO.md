# Auditoría de entrenamiento — AgroIA Perú

> **Registro histórico (rama `main` anterior a la unificación).** Describe los
> modelos `.pkl` de esa línea. En `final/v1.0` el cultivo usa datos de la ENA
> (INEI) con `models/cultivo_peru.json` y las hojas usan MobileNetV2 ONNX con
> `models/hojas.json`; ver `docs/informe-tecnico.md` y `scripts/verificar_coherencia.py`.

Documento de inspección: qué se entrenó, con qué datos, cómo se eligió, cuánto
demoró y dónde falla. Nada de “épocas” donde no hay red neuronal.

## 1. Hojas (imágenes) — el único modelo visual

**Fuente:** PlantVillage real vía Hugging Face `DScomp380/plant_village`
(parquet, 54.3k imágenes, 39 clases, licencia CC0-1.0). No hay dataset peruano
público de enfermedades foliares; se usa PlantVillage y se declara el límite
laboratorio→campo.

**Muestreo:** 300 imágenes por clase cubierta (25 clases) y 150 por clase para
las 14 clases ajenas que forman la clase de rechazo. Total efectivo: **9,427
imágenes** (7,541 train / 1,886 test; split 80/20 estratificado, seed 42).

| Concepto | Valor |
|---|---|
| Clases | 26: 25 cubiertas (5 cultivos) + “Otra hoja (no cubierta)” |
| Features | HSV 8×8×8 (512) + LBP uniforme (59) + momentos RGB (6) = **577** |
| Modelos probados | LogReg, RandomForest (300 árboles), HistGradientBoosting |
| Selección | validación interna 80/20 **del train** (no del test) |
| Ganador | HistGradientBoosting |
| Test reservado | **accuracy 0.9263**, F1 macro **0.9303** |
| Cobertura umbral 0.70 | **95.23%** |
| Duración total | **176.5 s** (≈3 min) en Mac, CPU, sin GPU |
| Épocas | **no aplica**: no es red neuronal. HGB usa 100 iteraciones; RF 300 árboles; LogReg 2,000 iteraciones máx. |

**Progresión real (validación interna):** LogReg **0.8270** → RandomForest
**0.8893** → HGB **0.9139**. Tras reentrenar el ganador con todo el train, test
**0.9263**. La selección NO se hizo con el test; por eso el número es creíble.

**Peores clases (recall):** araña roja en tomate 0.77, esca de uva 0.80, papa
sana 0.81, sarna de manzana 0.85. **Confusiones frecuentes:** esca→podredumbre
negra (9), sarna→“no cubierta” (8), araña roja→“no cubierta” (7), papa
sana→“no cubierta” (6), tizón norte→mancha gris (6).

**Trade-off declarado:** la clase de rechazo baja el accuracy de 0.9413 (sin
rechazo) a 0.9263, pero evita que una hoja de durazno se disfrace de “tomate
septoriosis 100%”. Preferimos 93% honesto a 94% que miente con desconocidos.

**Reproducir:**
```bash
.venv/bin/python scripts/train_hojas.py
```
Escribe `models/hojas_sklearn.pkl`, `models/hojas_sklearn.json` (incluye
`duracion_seg`, matriz 26×26 y `seleccion`).

## 2. Cultivo (tabular) — dataset real, no sintético

**Fuente:** Crop Recommendation Dataset real (Kaggle, 2,200 filas, 22 clases,
origen India). Se descargó el CSV real (md5 `5e743dd4…`) y se **excluyeron 5
clases no cultivadas en Perú** (yute, mothbeans, blackgram, mungbean, gandul):
quedan **17 clases × 100 filas = 1,700**.

| Concepto | Valor |
|---|---|
| Modelo | RandomForest 200 árboles vs LogReg (baseline) |
| Split | 1,360 train / 340 test, estratificado, seed 42 |
| Test | **accuracy 1.0000**, F1 1.0000 (LogReg 0.9853) |
| Validación | 5-fold: **0.9994**; seeds 7 y 123: 1.0000 |
| Épocas | no aplica (no es red neuronal) |
| Duración | segundos (no se mide como hito) |

**Estrategia por falta de dataset peruano:** se usa el dataset indio como base
agronómica, se restringe a cultivos con presencia en Perú y se añade validación
**FAO EcoCrop** post-hoc (altitud, lluvia, temperatura, pH) que avisa cuando la
recomendación no corresponde al piso del productor. No se inventó un dataset
peruano.

## 3. Precios (series) — aumentación declarada

No existe una descarga SISAP limpia en el tiempo disponible; se construyó una
serie mensual **2019–2026 (94 observaciones × 15 productos = 1,410 filas)** con
estructura MIDAGRI, 12 valores de referencia de los boletines del expediente
(ilustrativos, no cotizaciones oficiales) y shocks 2020/2023.

| Concepto | Valor |
|---|---|
| Modelo | SARIMA con selección de orden por AIC (grid 3×2) + guarda de estabilidad |
| Test | últimos 12 meses |
| Resultado | SARIMA gana **14/15**; baseline solo zanahoria |
| Épocas | no aplica |

## 4. Resumen — sin entrenamiento

TextRank extractivo (TF-IDF + PageRank + MMR), sin parámetros aprendidos.
Evaluación ROUGE-1 contra gold extractivo verbatim en 3 boletines:
**0.7076**, cobertura de cifras **1.00**, utilidad **1.00**.

## 5. Clustering (K-Means) — no es un modelo predictivo

**Pregunta:** ¿qué productos se comportan parecido en precio y cuál es su riesgo
de venta? **No** se entrena con imágenes ni con cultivos: se entrena con **15
series de precio**, una por producto (2019–2026, 94 meses).

**Features por producto (6, las que entran a K-Means):** media, desviación, CV,
pendiente normalizada, fuerza estacional y crecimiento anual.

**Proceso:** StandardScaler → K-Means probando k=2..5 → silhouette elige el
mejor; regla de parsimonia: el **menor k dentro de 0.01 del mejor** para no crear
grupos de 2 productos. Resultado: **k=3**, silhouette **0.4849** (2→0.438,
3→0.4849, 4→0.486, 5→0.4192). PCA a 2D solo para el mapa.

**Grupos:** premium-volátil {ajo, palta}; estacional amplio {arroz, arveja,
cebolla, choclo, frijol, limón, manzana, tomate}; estable {camote, naranja,
papa, yuca, zanahoria}.

**Estabilidad:** ARI contra 50 remuestreos bootstrap: media **0.877**, mínimo
0.30. Con 15 productos, algunos remuestreos cambian grupos: es un clustering
**descriptivo**, no una verdad.

**Riesgo por producto (regla, no clustering):** score = 0.5·CV + 0.3·|peor
caída| + 0.2·P(caída mensual >10%). Semáforo: <12 bajo, <22 medio, ≥22 alto.
Además se reporta la mejor/peor ventana histórica y las fechas de la peor caída.
Ejemplo: palta → riesgo alto, mejor ventana oct, evita mar, cayó 38.9% entre
2023-08 y 2024-03. **No es una probabilidad calibrada**: es una regla
transparente y auditable.

**Reproducir:** `.venv/bin/python scripts/train_grupos.py` (segundos).

## 6. Límites que el jurado debe conocer

1. Imágenes: laboratorio (fondo liso). En campo baja; no se midió en campo.
2. Cultivo: dataset indio; 1.00 en test no es 1.00 en chacra peruana.
3. Precios: serie aumentada, no cotizaciones oficiales.
4. Hojas: 5 cultivos, no arroz/café/cacao/palta/frijol; esos se declaran
   “próximamente” y el módulo se bloquea.
5. Enfermedad desconocida puede parecerse a una conocida; el rechazo y el
   margen lo reducen, no lo eliminan. Por eso nunca se ordena aplicar
   agroquímicos.
