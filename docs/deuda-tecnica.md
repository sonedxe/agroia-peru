# Deuda técnica — AgroIA Perú

Registro de problemas conocidos y mejoras pendientes. Cada ítem dice dónde está,
qué impacto tiene y qué se sugiere. Se actualiza al cerrar cada parte.

**Prioridad:** Alta = afecta la entrega o la confianza en los resultados ·
Media = se nota en la demo o en la exposición · Baja = calidad interna.

## Pendientes

| ID | Prioridad | Área | Problema | Sugerencia | Origen |
|---|---|---|---|---|---|
| DT-01 | Alta | Modelos | `models/rf_cultivo.pkl` y `models/hojas_sklearn.pkl` siguen versionados como *pickle*, que puede ejecutar código al cargarse. | Reemplazar por formatos sin ejecución de código (JSON/skops) o entrenarlos en la instalación. Se aborda en las partes 3 y 4. | Análisis inicial |
| DT-02 | Alta | Cultivo | Con los valores por defecto, el recomendador sugiere "jute", que no tiene precio en Lima, y el flujo Cultivo→Precios se corta en la demo. | Entrenar con el dataset real (parte 3) y ajustar los valores por defecto del formulario. | Prueba E2E, parte 1 |
| DT-03 | Alta | Entrega | `docs/evidencia_smoke.json` es la evidencia del avance anterior (5 productos sintéticos). | Regenerarlo con `scripts/smoke.py` al cerrar todas las partes. | Parte 1 |
| DT-04 | Media | UI · Grupos | En el mapa de productos, las etiquetas de **arroz** y **garbanzo** (y de **maíz** y **manzana**) se superponen porque los puntos están casi en el mismo lugar. | Desplazar etiquetas que choquen o mostrarlas al pasar el cursor. | Prueba E2E, parte 2 |
| DT-05 | Media | UI · Grupos | "Riesgo alto" usa un verde oliva; el color no comunica riesgo y se confunde con "Riesgo bajo" (verde oscuro). | Paleta semántica (p. ej. verde / ámbar / rojo terroso) con contraste accesible. | Prueba E2E, parte 2 |
| DT-06 | Media | UI · Precios | En el gráfico queda un hueco entre el último precio real y el primer mes pronosticado. | Unir la línea de pronóstico con el último punto real. | Prueba E2E, parte 1 |
| DT-07 | Media | Precios | En papa gana la regla simple (mismo mes del año anterior): el gráfico cae de S/ 3.8 (oct) a S/ 1.9 (nov) y puede parecer un error. | Explicarlo en la interfaz cuando el modelo usado es la regla simple. | Prueba E2E, parte 1 |
| DT-08 | Media | Precios | El pronóstico no considera eventos externos. El limón tuvo sus picos en los Niños costeros de 2017 y 2023 (S/ 10.33 en sep-2023). | SARIMAX con el índice ICEN (ENFEN) con rezago de 3–6 meses; usarlo solo donde mejore en walk-forward. | Conversación, parte 1 |
| DT-09 | Media | Precios | El modelo se elige en la misma ventana donde se mide el error, así que la cifra es levemente optimista. | Separar una ventana final solo para reportar, distinta de la de selección. | Parte 1 |
| DT-10 | Media | Datos | El portal SISAP solo responde por HTTP, sin cifrado ni verificación de integridad. | Mantener el CSV versionado; si MIDAGRI habilita HTTPS, cambiar la URL. | Revisión, parte 1 |
| DT-11 | Baja | Datos | `scripts/make_demo_data.py` ya no reproduce el `data/cultivo_recomendacion.csv` versionado con las versiones actuales de las librerías. | Desaparece al usar el dataset real de cultivo (parte 3). | Parte 1 |
| DT-12 | Baja | Frontend | Advertencias de `oxlint` previas: imports sin usar (`ChartLine` en Precios, `Layers` en Grupos), `setState` dentro de efectos (Precios) y un componente creado durante el render (Grupos). | Limpiar imports y mover la lógica fuera de los efectos y del render. | Parte 1 y 2 |
| DT-13 | Baja | Tests | La prueba E2E con navegador (Playwright) vive fuera del repo y las pruebas de endpoints llaman a las funciones directamente porque no está `httpx` para `TestClient`. | Versionar la prueba E2E en `tests/e2e/` y sumar `httpx` como dependencia de desarrollo. | Partes 1 y 2 |
| DT-14 | Baja | Grupos | Con 22 productos, los grupos dependen de qué productos se incluyan; sumar productos puede moverlos. | Reportar la estabilidad de los grupos (p. ej. remuestreo) si se amplía el catálogo. | Parte 2 |
| DT-15 | Baja | UI | El pie de página dice "avance Semana 14". | Actualizarlo para la entrega final (Semana 15). | Parte 2 |

## Resueltos

| ID | Problema | Resolución |
|---|---|---|
| — | Pronóstico desde un mes ya pasado (datos hasta 2025-12). | Descarga hasta el último mes completo; commit `4fd3582`. |
| — | Rango de la regla simple llegaba a "S/ 0.01". | Banda multiplicativa en escala log; commit `4fd3582`. |
| — | `make_demo_data.py` podía pisar los precios reales con datos sintéticos. | Ya no genera precios; commit `39900bf`. |
| — | Mapeo `chickpea` → "arveja". | Corregido a "garbanzo"; commit `39900bf`. |
