# Prueba de punta a punta (E2E)

Maneja la aplicación como un usuario, con un navegador real sin ventana: recorre
Cultivo → Precios → Grupos, prueba avisos (valores fuera de rango, fotos de campo)
y revisa que todas las pantallas carguen sin errores de consola ni de la API.

```bash
# 1. Levantar la app (dos terminales): backend en :8000 y frontend en :5173
# 2. Correr la prueba
cd tests/e2e
npm install
npm run e2e          # imprime PASS/FAIL por comprobación; sale con error si alguna falla
```

Variables opcionales: `WEB` (URL del frontend), `CHROMIUM` (ruta del navegador
Chromium/Chrome/Brave instalado) y `OUT` (carpeta de capturas).

## Fotos de ejemplo (`fixtures/`)

- `plantvillage_papa_rancha.jpg`: PlantVillage (dataset `DScomp380/plant_village`
  en Hugging Face), licencia CC0 1.0.
- `plantdoc_papa_rancha.jpg`: PlantDoc (Singh et al., 2020,
  https://github.com/pratikkayal/PlantDoc-Dataset), licencia CC BY 4.0,
  archivo `test/Potato leaf late blight/LateBlight04.jpg`.
- `plantdoc_papa_atipica.jpg`: PlantDoc, misma licencia, archivo
  `test/Potato leaf late blight/potato-late-blight.jpg` (foto que el modelo marca como atípica).

Las dos fotos de PlantDoc son de su parte *test*, que nunca se usa para entrenar.
- `pdf_sin_texto.pdf`: una página en blanco, sin capa de texto (como un PDF escaneado); generado para la prueba.
- `no_es_imagen.jpg`: un archivo de texto con extensión .jpg; generado para la prueba.
