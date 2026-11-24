# Spec de acabado v1 — AgroIA Perú ( Semana 14 → 100% rúbrica + acabado vendible)

## 1. Contexto (Elephant)
Proyecto universitario (Software Inteligente) que debe cumplir la rúbrica al 100%:
interfaz gráfica + 5 componentes IA con problema real + manuales + informe (4 puntos)
+ código completo. Estado: FastAPI + React funcionales; 4/5 modelos reales con métricas;
imágenes en demo heurístico (riesgo principal). Frontend básico, sin sistema de diseño.

## 2. Decisiones (trade-offs aprobados por el usuario)
- D1. Stack: FastAPI + Vite React (usuario rechazó Streamlit). `app.py` se elimina.
- D2. Imágenes: modelo sklearn real (color + textura) entrenado sobre subset
  PlantVillage real (5 clases) como modelo principal local; MobileNetV2 queda como
  mejora S15 en Colab. Justificación: sin GPU ni TF compatible (Python 3.14), un
  clasificador real con métricas reales cumple la rúbrica mejor que un demo.
- D3. Datos demo sintéticos declarados como tales; informe cita fuentes reales y
  plan de reemplazo. No se fingen datos reales.
- D4. Frontend: rediseño Operate (precisión) + landing Inicio Persuade sobria
  (acorde a productor/docente, no marketing agresivo).
- D5. Sin auth/pagos/multiusuario: fuera del enunciado; se deja hooks preparados.

## 3. Alcance del acabado
1. `scripts/train_hojas.py` + `models/hojas_sklearn.{pkl,json}` + cadena de
   fallback en `src/hojas.py` (h5 → sklearn → demo) + endpoint que reporta
   `modo` y métricas + badge en UI.
2. Rediseño frontend con DESIGN.md: tokens, stepper 1–5, Field accesible,
   skeletons, empty/error/404, tablas + gráficos con texto alternativo,
   `lang="es"`, foco visible, responsive.
3. Informe reescrito (academic-humanizer: auditoría → reescritura, números intactos).
4. `docs/rubrica.md`: mapeo ítem de rúbrica → evidencia (archivo/endpoint/métrica).
5. `start.sh` + verificación (build, API, capturas de las 6 páginas, detect).

## 4. Criterios de aceptación
- [ ] Las 6 páginas cargan sin errores con backend caído (estado degradado claro).
- [ ] Cultivo→Precios→Grupos conectado con el mismo cultivo de prueba.
- [ ] Hojas responde `modo: sklearn_real` con accuracy y matriz en UI/docs.
- [ ] Lighthouse/manual: labels en todos los inputs, foco visible, contraste AA.
- [ ] `npm run build` y suite de smoke API en verde.
- [ ] Rúbrica: cada viñeta tiene fila en `docs/rubrica.md` con evidencia verificable.

## 5. Riesgos abiertos (para Goldfish)
- R1. ¿sklearn con features artesanales rinde aceptable (>0.70) en 5 clases reales?
  Plan B: reducir a 3 clases bien separables y declararlo.
- R2. Descarga del dataset HF puede ser lenta (parquet 10K–100K). Mitigación:
  streaming + cap de N imágenes por clase.
- R3. Tiempo: priorizar Rúbrica > pulido. Si algo se recorta, es delight, no evidencia.
