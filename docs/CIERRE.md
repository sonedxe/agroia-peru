# Cierre de entrega — AgroIA Perú

> **Registro histórico (rama `main` anterior a la unificación).** Describe el
> estado de la línea que usaba precios simulados y modelos `.pkl`. En la rama
> final `final/v1.0` rigen los datos reales (MIDAGRI SISAP, ENA/INEI, PlantDoc,
> SciELO Perú) y los artefactos JSON/ONNX; las cifras vigentes están en
> `docs/informe-tecnico.md`,
> `docs/evidencia_smoke.json` y `scripts/verificar_coherencia.py`
> (25 PASS / 0 FAIL, smoke 14/14).

Fecha: 2026-11-30. Estado verificado en este repositorio.

## Qué se corrigió

1. **Cultivos (P0).** Se restauró el subconjunto real del Crop Recommendation
   Dataset que originó el modelo: **1,700 filas × 8 columnas, 17 clases**.
   Manifiesto con md5/sha256 y filtro en `data/cultivo_manifest.json`.
   `scripts/make_demo_data.py` ya no confunde un CSV sintético 2200×22 con el
   real: valida el hash del manifiesto. `src/cultivo.py` declara la fuente real.
2. **Coherencia (P0).** `scripts/verificar_coherencia.py` comprueba 18 puntos:
   hash del CSV, filas/clases, clases del `.pkl` vs CSV, métricas reproducidas,
   matriz de hojas, grupos y precios. Resultado actual: **18 PASS / 0 FAIL**.
3. **Precios (P1).** Se etiqueta la serie como **simulada** en UI, API y docs.
   Las 12 referencias de boletines quedan documentadas como ilustrativas y
   **no aplicadas** al generador; el archivo se renombró a
   `precios_referencia_boletines.csv`. La banda se rotula **empírica
   ±1.96·RMSE(test)**, no IC95.
4. **Hojas (P1).** Se distingue accuracy global (0.9263) de cobertura del
   umbral (95.2%); se aclara que el porcentaje es un **puntaje no calibrado**;
   “Otra hoja” se declara como rechazo, no detector universal.
5. **Clustering y resumen (P1).** Se documenta n=15, silhouette 0.4849, ARI
   medio 0.877/mínimo 0.30 y carácter descriptivo. Se aclara que ROUGE es
   implementación propia y que “utilidad” no es validación independiente.
6. **Portabilidad.** El PDF usa `tempfile` (no `/tmp` fijo). El manual ya no
   promete Windows nativo: macOS/Linux verificado, Windows vía WSL2.

## Métricas finales verificadas

| Módulo | Métrica | Valor | Procedencia |
|---|---|---|---|
| Cultivo | accuracy / F1 test | 1.0000 / 1.0000 | `models/rf_cultivo.json`, recalculado |
| Cultivo | CV 5-fold | 0.9994 | JSON, recalculado sobre CSV real |
| Precios | SARIMA vs baseline | 14/15 | JSON, 2 productos recalculados |
| Hojas | accuracy / F1 | 0.9263 / 0.9303 | matriz 26×26 recalculada |
| Hojas | cobertura umbral 0.70 | 95.23% | JSON; **no** es accuracy de aceptadas |
| Clustering | k / silhouette | 3 / 0.4849 | `.pkl` recalculado |
| Clustering | ARI bootstrap | 0.877 medio / 0.301 mínimo | JSON |
| Resumen | ROUGE propio | 0.7076 | JSON; 1 doc recalculado |

## Pruebas ejecutadas

```bash
python scripts/verificar_coherencia.py   # 18 PASS / 0 FAIL
python scripts/smoke.py                  # 17/17 (requiere backend :8000)
cd frontend && npm run build             # OK
```

Prueba E2E manual con navegador (Playwright) sobre la copia del repositorio:
Cultivo → Precios → Grupos → Hojas → Resumen, más entrada inválida
(lluvia 9000): todos los flujos respondieron, 0 errores JS. El botón de ejemplo
de Hojas se probó sin cultivo seleccionado; con un cultivo no cubierto el
módulo se bloquea a propósito.

## Límites que siguen vigentes

- Precios: serie simulada; no son cotizaciones reales ni evidencia de mercado.
- Cultivo: dataset de origen indio; 1.0 en test no es 1.0 en chacra.
- Hojas: laboratorio; 5 cultivos; puntajes no calibrados; “Otra hoja” no es
  detector universal.
- Clustering: 15 productos; descriptivo.
- Resumen: 3 boletines; gold del mismo equipo; ROUGE no estándar.

## Ejecutar desde cero

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python scripts/verificar_coherencia.py
uvicorn backend.main:app --port 8000
# otra terminal
cd frontend && npm install && npm run dev
```

El commit de entrega es **local**; no se ha hecho push a GitHub.
