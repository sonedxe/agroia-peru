# Deuda técnica — AgroIA Perú

Registro de problemas conocidos y mejoras pendientes. Cada ítem dice dónde está,
qué impacto tiene y qué se sugiere. Se actualiza al cerrar cada parte.

**Prioridad:** Alta = afecta la entrega o la confianza en los resultados ·
Media = se nota en la demo o en la exposición · Baja = calidad interna.

## Pendientes

| ID | Prioridad | Área | Problema | Sugerencia | Origen |
|---|---|---|---|---|---|
| DT-04 | Media | UI · Grupos | En el mapa de productos, las etiquetas de **arroz** y **garbanzo** (y de **maíz** y **manzana**) se superponen porque los puntos están casi en el mismo lugar. | Desplazar etiquetas que choquen o mostrarlas al pasar el cursor. | Prueba E2E, parte 2 |
| DT-05 | Media | UI · Grupos | "Riesgo alto" usa un verde oliva; el color no comunica riesgo y se confunde con "Riesgo bajo" (verde oscuro). | Paleta semántica (p. ej. verde / ámbar / rojo terroso) con contraste accesible. | Prueba E2E, parte 2 |
| DT-06 | Media | UI · Precios | En el gráfico queda un hueco entre el último precio real y el primer mes pronosticado. | Unir la línea de pronóstico con el último punto real. | Prueba E2E, parte 1 |
| DT-07 | Media | Precios | En papa gana la regla simple (mismo mes del año anterior): el gráfico cae de S/ 3.8 (oct) a S/ 1.9 (nov) y puede parecer un error. | Explicarlo en la interfaz cuando el modelo usado es la regla simple. | Prueba E2E, parte 1 |
| DT-08 | Media | Precios | El pronóstico no considera eventos externos. El limón tuvo sus picos en los Niños costeros de 2017 y 2023 (S/ 10.33 en sep-2023). | SARIMAX con el índice ICEN (ENFEN) con rezago de 3–6 meses; usarlo solo donde mejore en walk-forward. | Conversación, parte 1 |
| DT-09 | Media | Precios | El modelo se elige en la misma ventana donde se mide el error, así que la cifra es levemente optimista. | Separar una ventana final solo para reportar, distinta de la de selección. | Parte 1 |
| DT-10 | Media | Datos | El portal SISAP solo responde por HTTP, sin cifrado ni verificación de integridad. | Mantener el CSV versionado; si MIDAGRI habilita HTTPS, cambiar la URL. | Revisión, parte 1 |
| DT-12 | Baja | Frontend | Advertencias de `oxlint`: imports sin usar (`ChartLine` en Precios, `Layers` en Grupos, `TriangleAlert` en Cultivo, `ArrowRight` y `Leaf` en Hojas, `href` en Nav), `setState` dentro de efectos (Precios), un componente creado durante el render (Grupos) y archivos que exportan funciones junto a componentes (`flujo.jsx`, `Nav.jsx`). | Limpiar imports y mover la lógica fuera de los efectos y del render. | Parte 1 y 2 |
| DT-13 | Baja | Tests | La prueba E2E con navegador (Playwright) vive fuera del repo y las pruebas de endpoints llaman a las funciones directamente porque no está `httpx` para `TestClient`. | Versionar la prueba E2E en `tests/e2e/` y sumar `httpx` como dependencia de desarrollo. | Partes 1 y 2 |
| DT-14 | Baja | Grupos | Con 22 productos, los grupos dependen de qué productos se incluyan; sumar productos puede moverlos. | Reportar la estabilidad de los grupos (p. ej. remuestreo) si se amplía el catálogo. | Parte 2 |
| DT-15 | Baja | UI | El pie de página dice "avance Semana 14". | Actualizarlo para la entrega final (Semana 15). | Parte 2 |
| DT-21 | Media | Hojas | En fotos de campo (PlantDoc) el modelo acierta 31% (laboratorio: F1 0.93). La regla de foto atípica evita la falsa seguridad, pero un 17% de fotos de campo igual se da como confiable y solo acierta 36% (p. ej. una foto de rancha con fondo blanco salió "tizón temprano 94%"). | Entrenar con fotos de campo (una parte de PlantDoc o fotos propias), aumento de datos (fondos, luz) o ajuste fino de la red. | Parte 4 |
| DT-22 | Media | Hojas | Hojas cubre papa, tomate y maíz; de los 22 cultivos del recomendador solo maíz coincide (PlantVillage no tiene arroz, plátano, mango, café, etc.). | Declararlo como límite; opcional: sumar uva y manzana (tienen sana + enfermedades + fotos de campo). | Parte 4 |
| DT-23 | Baja | Hojas | PlantDoc no tiene papa sana ni maíz sano, y sus etiquetas son de imágenes de internet (pueden tener ruido); PlantVillage tiene 152 fotos de papa sana frente a 200 en las demás clases. | Sumar fotos de campo propias de hojas sanas y revisar etiquetas dudosas. | Parte 4 |
| DT-24 | Baja | Proceso | Al separar los artefactos binarios (modelos) en un commit previo al código, la revisión automática no los ve y puede concluir que faltan (pasó en la parte 4: revisión escalada por un falso positivo verificado). | Incluir los artefactos en el mismo tramo revisado cuando el tamaño lo permita, o citarlos en el motivo de la revisión. | Parte 4 |
| DT-19 | Media | Cultivo | El recomendador solo conoce los 22 cultivos del dataset de India: nunca sugiere papa, quinua, cebolla, palta ni otros cultivos peruanos clave. | Buscar datos agronómicos peruanos (INIA, MIDAGRI) o declararlo como límite principal en el informe y la exposición. | Parte 3 |
| DT-20 | Baja | Cultivo | Con valores fuera de rango la tarjeta sigue mostrando el porcentaje (p. ej. 98%), aunque el texto aclara que no es fiable. | Atenuar o esconder el porcentaje cuando hay valores fuera de rango. | Parte 3 |

## Resueltos

| ID | Problema | Resolución |
|---|---|---|
| DT-01 | `rf_cultivo.pkl` y `hojas_sklearn.pkl` versionados como *pickle* (pueden ejecutar código al cargarse). | Ya no se versionan: se entrenan localmente (`start.sh` lo hace si faltan) y una prueba impide volver a commitearlos; commit `934a6da`. |
| DT-02 | Con los valores por defecto el recomendador sugería "jute" (sin precio en Lima) y el flujo se cortaba. | La API devuelve `alternativa`: el mejor cultivo del ranking que sí tiene precio; Cultivo, Precios y Grupos la siguen. Probado con clics en el navegador; commit `5ae572f`. |
| DT-03 | `docs/evidencia_smoke.json` solo guardaba códigos HTTP: no demostraba con qué datos ni modelos se probó. | El smoke ahora registra fecha, fuente de datos y cifras clave de cada modelo (bloque `hechos`). |
| DT-18 | La prueba del flujo de Cultivo se saltaba en instalaciones nuevas (sin modelo entrenado). | Ahora entrena un modelo temporal si falta, así siempre corre. |
| DT-17 | Una instalación nueva necesitaba internet para entrenar el modelo de hojas (no se versionaba por ser pickle). | El modelo de hojas se guarda sin pickle (`mobilenetv2_features.onnx` + `hojas_cabeza.npz`) y viene versionado: funciona sin internet. |
| DT-11 | `make_demo_data.py` generaba un CSV de cultivo sintético no reproducible (y podía pisar el real). | El CSV es el dataset real (descarga con SHA-256 verificado) y el script solo escribe el boletín; una prueba lo protege. |
| DT-16 | Nombres de cultivo en inglés en la interfaz. | La API devuelve `nombre` en español y la interfaz lo usa (también las variables en la sección técnica). |
| — | Pronóstico desde un mes ya pasado (datos hasta 2025-12). | Descarga hasta el último mes completo; commit `4fd3582`. |
| — | Rango de la regla simple llegaba a "S/ 0.01". | Banda multiplicativa en escala log; commit `4fd3582`. |
| — | `make_demo_data.py` podía pisar los precios reales con datos sintéticos. | Ya no genera precios; commit `39900bf`. |
| — | Mapeo `chickpea` → "arveja". | Corregido a "garbanzo"; commit `39900bf`. |
