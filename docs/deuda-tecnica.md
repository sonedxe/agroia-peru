# Deuda técnica — AgroIA Perú

Registro de problemas conocidos y mejoras pendientes. Cada ítem dice dónde está,
qué impacto tiene y qué se sugiere. Se actualiza al cerrar cada parte.

**Prioridad:** Alta = afecta la entrega o la confianza en los resultados ·
Media = se nota en la demo o en la exposición · Baja = calidad interna.

## Pendientes

| ID | Prioridad | Área | Problema | Sugerencia | Origen |
|---|---|---|---|---|---|
| DT-08 | Media | Precios | El pronóstico no considera eventos externos. El limón tuvo sus picos en los Niños costeros de 2017 y 2023 (S/ 10.33 en sep-2023). | SARIMAX con el índice ICEN (ENFEN) con rezago de 3–6 meses; usarlo solo donde mejore en walk-forward. | Conversación, parte 1 |
| DT-10 | Media | Datos | El portal SISAP solo responde por HTTP, sin cifrado ni verificación de integridad. | Mantener el CSV versionado; si MIDAGRI habilita HTTPS, cambiar la URL. | Revisión, parte 1 |
| DT-14 | Baja | Grupos | Con 22 productos, los grupos dependen de qué productos se incluyan; sumar productos puede moverlos. | Reportar la estabilidad de los grupos (p. ej. remuestreo) si se amplía el catálogo. | Parte 2 |
| DT-22 | Baja | Hojas | Hojas cubre papa, tomate y maíz; de los 16 cultivos del recomendador coinciden papa y maíz (PlantVillage no tiene enfermedades de quinua, café, cacao, arroz, etc.). | Declararlo; sumar clases si aparecen datasets abiertos de esos cultivos. | Parte 4 |
| DT-23 | Baja | Hojas | PlantDoc no tiene papa sana ni maíz sano, y sus etiquetas son de imágenes de internet (pueden tener ruido); PlantVillage tiene 152 fotos de papa sana frente a 200 en las demás clases. | Sumar fotos de campo propias de hojas sanas y revisar etiquetas dudosas. | Parte 4 |
| DT-25 | Baja | Cultivo | Las etiquetas combinan tres campañas de la ENA (2019, 2022 y 2024; la de 2023 no está en datos abiertos y el portal de microdatos no permite descarga automática). 399 de 1679 distritos aparecen en un solo año. | Sumar la ENA 2023 si se publica, o el CENAGRO 2012 (censo completo) para los distritos con un solo año. | Parte 3 (Perú) |
| DT-26 | Baja | Cultivo | No se usan variables de suelo: no hay análisis públicos por parcela y SoilGrids (ISRIC) devolvía errores al descargar nitrógeno, carbono y arcilla. | Reintentar SoilGrids con caché y comparar el modelo con y sin suelo. | Parte 3 (Perú) |
| DT-27 | Baja | Cultivo | WorldClim pide citar (Fick & Hijmans 2017) y su uso se entiende académico/no comercial; la licencia exacta no está verificada. | Mantener la cita en el informe; para uso comercial, revisar licencia o usar otra fuente de clima. | Parte 3 (Perú) |
| DT-28 | Baja | Frontend | Las tipografías (Fraunces, Inter) se cargan desde Google Fonts: sin internet la app pierde el estilo y la prueba E2E falló una vez por la red (`ERR_ADDRESS_UNREACHABLE`). | Servir las fuentes desde `frontend/public` (licencia OFL) en lugar del CDN. | Parte 3 (Perú) |
| DT-29 | Media | Resumen | TextRank y TextRank + MMR empataron en la mitad de selección y quedó TextRank; en la demo aparecen dos frases casi iguales, justo lo que MMR evita, y en la mitad de reporte MMR sale algo mejor. | Fijar de antemano una regla de desempate (p. ej. preferir MMR si la diferencia es menor a 0.005) y reevaluar con un corpus nuevo. | Parte 5 |
| DT-30 | Baja | Resumen | El corpus de evaluación son 40 artículos de una sola revista (Scientia Agropecuaria, 2015–2017); no hay boletines de MIDAGRI con resumen de referencia. | Sumar otras revistas de SciELO Perú y boletines con resumen escrito por técnicos. | Parte 5 |
| DT-31 | Baja | Resumen | El HTML de SciELO trae palabras cortadas con guion dentro del renglón ("correspon-diente"), que se cuentan como dos palabras. | Unir guiones entre minúsculas cuando la palabra unida existe en el resto del texto. | Parte 5 |
| DT-32 | Media | Hojas | En fotos de campo nuevas el modelo acierta 49% y, aun con confianza alta, ~57%: ningún umbral supera ~60% (está sobreconfiado). La prueba de campo tiene solo 80 fotos. Además, una foto de laboratorio de rancha bajó a 66% de confianza (antes la daba como segura). | Ajuste fino de la red con aumento de datos (fondos, luz), calibrar probabilidades (escalado de temperatura) y juntar fotos de campo peruanas propias. | Deuda técnica |
| DT-24 | Baja | Proceso | Al separar los artefactos binarios (modelos) en un commit previo al código, la revisión automática no los ve y puede concluir que faltan (pasó en la parte 4: revisión escalada por un falso positivo verificado). | Incluir los artefactos en el mismo tramo revisado cuando el tamaño lo permita, o citarlos en el motivo de la revisión. | Parte 4 |

## Resueltos

| ID | Problema | Resolución |
|---|---|---|
| DT-21 | En fotos de campo el modelo acertaba 31% y la regla de confianza daba como confiables fotos con 36% de aciertos. | Se entrena también con la parte *train* de PlantDoc y se elige con validación cruzada de campo (piso de laboratorio F1 ≥ 0.85); en fotos de campo nuevas (parte *test*, nunca usada) acierta 49% y las respuestas probables aciertan 57%. Sigue sobreconfiado en campo (ver DT-32): la pantalla muestra esa cifra y pide confirmar con un técnico. |
| DT-19 | El recomendador usaba un dataset de India (22 cultivos sin papa, quinua ni palta). | Rehecho con datos reales del Perú: INEI ENA 2019 + WorldClim, 1076 distritos, 16 cultivos peruanos; elegir distrito o ingresar condiciones. |
| DT-04 | Etiquetas del mapa de Grupos superpuestas (arroz/garbanzo, maíz/manzana). | Las etiquetas de puntos casi superpuestos se dibujan debajo del punto. |
| DT-05 | "Riesgo alto" en verde oliva, sin semántica de riesgo. | Paleta verde / ámbar / rojo terroso asignada por etiqueta (no por posición). |
| DT-06 | Hueco en el gráfico de Precios entre el último precio real y el pronóstico. | La línea de pronóstico arranca en el último precio observado. |
| DT-07 | La caída del pronóstico cuando gana la regla simple podía parecer un error. | La pantalla lo explica cuando el modelo usado es la regla simple (hoy ningún producto la usa). |
| DT-09 | En Precios el modelo se elegía en la misma ventana donde se medía el error (cifra optimista). | Dos ventanas sin solape: selección (2022-11 a 2024-10) y reporte (2024-11 a 2026-10); la UI y el informe muestran el error de reporte. |
| DT-12 | 14 advertencias de oxlint (imports sin usar, componente creado en render, setState en efectos, exports mixtos). | 0 advertencias: helpers a `lib/transicion.js` y `flujoContexto.js`, estado derivado en Precios. |
| DT-13 | La prueba E2E vivía fuera del repo. | Versionada en `tests/e2e/` (con fotos de ejemplo con atribución y README); sale con error si alguna comprobación falla. |
| DT-15 | El pie de página decía "avance Semana 14". | Dice "trabajo final". |
| DT-20 | Con valores fuera de rango se mostraba el porcentaje de confianza. | Se muestra "No fiable". |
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
