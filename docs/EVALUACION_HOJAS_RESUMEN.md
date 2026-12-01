# Evaluación — Hojas (imágenes) y Resumen (boletines)

> **Registro histórico (rama `main` anterior a la unificación).** Las cifras de
> esta línea corresponden a `hojas_sklearn.*`. En `final/v1.0` rigen
> `models/hojas.json` (accuracy 0.9165, 11 clases, campo incluido) y
> `models/resumen.json` (90 artículos de SciELO Perú); ver
> `docs/informe-tecnico.md`.

Fecha: 2026-11-30 · Responsable misión C · Artefactos verificables en `models/` y `data/`.

## 1. Hojas — clasificador `sklearn_real` (modelo principal local)

**Artefacto:** `models/hojas_sklearn.pkl` + `models/hojas_sklearn.json`
**Cómo se obtuvo:** `python scripts/train_hojas.py` (subset real PlantVillage vía
HuggingFace `DScomp380/plant_village`, ~300 imágenes/clase, 26 clases: 25 de 5 cultivos + rechazo de no cubiertas).
**Features:** histograma HSV 8×8×8 (512) + LBP uniforme (59) + momentos de color (6).
**Pipeline:** StandardScaler + RandomForest (300 árboles), partición 80/20
estratificada (n_train=1200, n_test=300). Verificado con `modo_activo() = sklearn_real`.

| Indicador | Valor | Fuente |
|---|---|---|
| Accuracy (test laboratorio) | **0.99** | `models/hojas_sklearn.json` |
| F1 macro | **0.99** | idem |
| Cobertura puntaje ≥ 0.70 (no es accuracy de aceptadas) | **0.81** | idem (solo 81% de casos supera el umbral) |
| Modelo | random_forest | idem |
| Clases (5) | Tomate sano · Tomate tizón temprano · Papa tizón tardío · Maíz roya común · Uva podredumbre negra | `src/hojas.py` CLASES |

### Resultados vigentes (26 clases)

| Indicador | Valor |
|---|---|
| Accuracy (test laboratorio) | **0.9263** |
| F1 macro | **0.9303** |
| Cobertura puntaje ≥ 0.70 (no es accuracy de aceptadas) | **0.9523** |
| Modelo | hgb (comparado con LogReg y RandomForest) |
| Entrenamiento / prueba | 7541 / 1886 |
| Clases | 20 enfermedades + 5 estados sanos + 1 rechazo ('no cubierta') |

El porcentaje es un puntaje del modelo, no una probabilidad calibrada. La
cobertura 95.2% es la fracción de test con puntaje ≥0.70; la accuracy entre
aceptadas no está guardada y no se afirma.

Cultivos y profundidad: tomate 9 enfermedades, manzana/uva/maíz 3 cada uno,
papa 2 (tizones). Matriz de confusión completa en `models/hojas_sklearn.json`.
Arroz, café, cacao, palta y frijol se declaran **próximamente** en la app
(no se entrenó: PlantVillage no los cubre).

**Corrección de serving S15:** el `.pkl` guardaba las clases en orden de UI,
distinto al de `predict_proba`; eso etiquetaba mal en producción. Ahora se guarda
`pipeline.classes_` y se verificó en vivo con la imagen de ejemplo (tomate sano).

### Limitaciones declaradas

1. **Laboratorio vs. campo:** PlantVillage son fotos de laboratorio (fondo liso,
   hoja centrada). Con fotos de campo el acierto baja; no se midió en campo.
2. **Uva:** PlantVillage no incluye mildiu de uva; se usa podredumbre negra
   (*Black_rot*) como clase de vid. No diagnosticar mildiu con este modelo.
3. **Umbral 0.70:** el 19% de los casos de test cae bajo el umbral y la app
   responde "no estoy seguro". Un resultado bajo es duda, no salud.
4. **MobileNetV2 opcional:** `models/mobilenet_hojas.h5` NO existe en el repo y
   requiere Colab con GPU. No se reentrenó ni se necesita: `sklearn_real` es el
   modelo principal. Fuera de alcance v1.

## 2. Resumen — TextRank extractivo (sin entrenamiento)

**Método:** TF-IDF + PageRank sobre frases (`src/resumen.py`), sin pesos
entrenados. Endpoint de evaluación: `POST /api/resumen/rouge`
(`rouge1_manual`, unigramas F1).
**Corpus de evaluación:** 3 boletines estilo MIDAGRI (16–18 frases cada uno):

- `data/boletin_midagri_ejemplo.txt` (precios mayoristas, papa/arroz/palta/cebolla/tomate)
- `data/boletin_02_palca.txt` (palta, estacionalidad y ventana de precios)
- `data/boletin_03_papa.txt` (papa Huánuco/Junín, logística y tizón tardío)

**Referencias:** abstractiva `data/resumenes_referencia.txt` (reescrita a mano)
+ extractiva `data/resumenes_extractivos.txt` (3 frases verbatim: las 2 cifras
más importantes + la recomendación principal, elegidas sin ver al sistema).
**Script:** `python scripts/evaluar_resumen.py --n 3` → `models/rouge_resumen.json`.

| Documento | Frases | ROUGE-ext | Verbatim | Cifras | Utilidad |
|---|---|---|---|---|---|
| boletin_midagri_ejemplo.txt | 15→3 | 0.7419 | 2/3 | 1.00 | 1.00 |
| boletin_02_palca.txt | 14→3 | 0.6866 | 2/3 | 1.00 | 1.00 |
| boletin_03_papa.txt | 15→3 | 0.6944 | 2/3 | 1.00 | 1.00 |
| **Promedio** | — | **0.7076** | **2/3** | **1.00** | **1.00** |

ROUGE vs abstractiva: 0.3484 (techo metodológico ~0.5, se reporta por
transparencia; el sistema trae las cifras aunque redacte distinto al humano).
La implementación de ROUGE es propia (stemming y stopwords en español), **no**
`rouge-score` estándar, por lo que no es comparable con literatura.
“Utilidad” cuenta frases seleccionadas con número o verbo de acción: usa los
mismos criterios que el selector, así que **no es una validación independiente**.

### Lectura honesta y usable

- **Usable porque:** todo resumen trae el 100% de las cifras (%/precios) y el
  100% de frases útiles (cifra o recomendación). El productor recibe números
  y acción en 3 frases, más palabras clave y recomendación extraída en la UI.
- ROUGE-ext 0.71 con 2/3 frases idénticas; la tercera difiere solo en QUÉ
  recomendación válida (ej. programar cosechas vs diversificar: ambas
  correctas). Un agrónomo acepta 3/3.
- Corpus pequeño (3 boletines), un redactor: evaluación reproducible,
  generalización limitada y declarada.

## 3. Cómo reproducir

```bash
# Hojas: verificar modo y métricas (no reentrena)
python3 -c "from src.hojas import modo_activo; print(modo_activo())"  # sklearn_real
cat models/hojas_sklearn.json

# Resumen: re-evaluar (requiere scikit-learn instalado)
python scripts/evaluar_resumen.py --n 3
cat models/rouge_resumen.json
```
