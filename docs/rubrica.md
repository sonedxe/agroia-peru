# Mapa rúbrica → evidencia — AgroIA Perú

Cada viñeta del enunciado con su prueba verificable. La evidencia ejecutable se
genera con `scripts/smoke.py` → `docs/evidencia_smoke.json` (17/17 en verde,
cada prueba con métricas resumidas reales, no solo status 200).

## 3. Diseño de software (interfaz + 5 componentes)

| Rúbrica | Evidencia | Dónde verificar |
|---|---|---|
| Interfaz gráfica | Frontend React (6 rutas) + API FastAPI con Swagger | http://localhost:5173 · http://localhost:8000/docs |
| Predicción, problema real | RF 1.0000 / F1 1.0000 vs LogReg 0.9853/0.9852; CV5 0.9994; `smoke: cultivo.predecir` (tolerante a ampliación del mapa) + `cultivo.metricas` | `src/cultivo.py`, `models/rf_cultivo.json` |
| Series temporales, problema real | SARIMA vs baseline por producto (14/15 gana SARIMA; baseline solo zanahoria) + banda empírica; `smoke: precios.*` (15 productos verificados) | `src/precios.py`, `models/sarima_*.json`, `models/precios_metricas.json` |
| Clasificación de imágenes, problema real | HGB 0.9263 / F1 0.9303 en 26 clases (25 de 5 cultivos + rechazo 'no cubierta'), cobertura umbral 0.70 = 95.2%; `smoke: hojas.*` (`modo: sklearn_real`) + `hojas.predecir` con imagen real vía API | `src/hojas.py`, `scripts/train_hojas.py`, `models/hojas_sklearn.json` |
| Clustering, problema real | K-Means k=3, silhouette 0.4849 (ARI 0.877) + acción por producto; `smoke: grupos` | `src/grupos.py`, `models/kmeans_grupos.json` |
| Resumen de texto | TextRank español (ROUGE-ext 0.71, cobertura cifras 1.00, utilidad 1.00 en 3 docs); `smoke: resumen.*` | `src/resumen.py` + `scripts/evaluar_resumen.py` |
| Persistencia (producto real) | SQLite stdlib (`data/agroia.db`, tabla `consultas`); `smoke: historial.*` (GET con módulos cultivo/precios/resumen, DELETE, vacío) + `salud.db_ok` | `backend/db.py`, `backend/main.py` (`/api/historial`, `/api/salud`) |
| Persistencia UI (flujo) | Cultivo en curso sobrevive a recargas/navegación vía localStorage (`frontend/src/flujo.jsx`); 17 endpoints @app verificados en smoke 17/17 | `frontend/src/flujo.jsx`, `docs/evidencia_smoke.json` |

## 4. Entregables

| Rúbrica | Evidencia |
|---|---|
| Manual de instalación | `docs/manual-instalacion.md` (+ `start.sh`, `requirements.txt` fijado; 0 dependencias nuevas: sqlite3 es stdlib) |
| Manual de usuario | `docs/manual-usuario.md` (recorrido en 5 pasos + limitaciones) |
| Funcionalidades | Informe §2 + `docs/evidencia_smoke.json` (17 pruebas con métricas) |
| Arquitectura y componentes | Informe §3 (§3.1–§3.5 por componente) + `PRODUCT.md` |
| Población usuaria | Informe §5 |
| Ventajas | Informe §6 |
| Base de datos y reproducibilidad | Informe §4 (datos), §10 (comandos reales); `backend/db.py`; `scripts/smoke.py` con espera de backend y resumen de verdes/rojos |

## Notas de honestidad para el evaluador

- Datos: cultivo real Kaggle (2,200 originales; subconjunto verificado 1,700/17 con manifiesto, origen indio declarado);
  precios con aumentación temporal declarada (valores de referencia de los boletines en
  `data/precios_referencia_boletines.csv` (no aplicado) + simulación 2019–2026, 15 productos × 94 obs.),
  declarados en UI (`fuente_datos`) e informe §4. Imágenes: fotos reales
  (PlantVillage CC0).
- SARIMA supera a la baseline en 14 de 15 productos de la **serie simulada**;
  solo zanahoria favorece a la baseline. No es evidencia de mercado real.
- Conexión Cultivo→Precios cubre 16 de 17 clases con equivalencias demo:
  4 directos por nombre (rice→arroz, maize→choclo, apple→manzana,
  orange→naranja) + 12 equivalentes documentados en `src/utils.py` (MAPA).
  Café no tiene serie y se declara; ajo/zanahoria solo por consulta directa.
- `cultivo.predecir` devuelve `producto_equivalente` y `producto_serie`;
  café devuelve `producto_serie = null` (sin serie, declarado).
- Resumen extractivo usable: ROUGE-ext 0.71 (2/3 idénticas), cobertura de cifras 1.00, utilidad 1.00; cada resumen trae cifras y recomendación.
- El historial SQLite es local al equipo (`data/agroia.db`, ignorado por git);
  el smoke lo vacía al final (pruebas `historial.delete` + `historial.vacio`),
  así que `total_consultas` vuelve a 0 tras la evidencia.
