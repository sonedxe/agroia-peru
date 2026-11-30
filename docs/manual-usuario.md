# Manual de usuario — AgroIA Perú

## 1. ¿Qué es AgroIA Perú?

Plataforma de software inteligente que apoya al pequeño productor en 5 decisiones
conectadas por un hilo conductor —**el cultivo**—: qué sembrar, a qué precio vender,
qué riesgo tiene ese producto, si sus hojas están enfermas y qué dicen los boletines
técnicos. No requiere conocimientos técnicos: todo se usa con formularios, botones
y gráficos.

## 2. Recorrido recomendado (5 minutos)

### Paso 1 — Cultivo: ¿qué siembro? 🌾
1. Ve a la sección **Cultivo** (menú lateral).
2. Ingresa los 7 valores de tu terreno: N, P, K, temperatura, humedad, pH y lluvia.
   Si no tienes análisis de suelo, usa los valores de ejemplo y ajústalos.
   Si sabes la **altitud de tu chacra** y si tienes **riego**, ingrésalos: la app
   te avisa si el cultivo recomendado no corresponde a tu piso o si le falta agua
   (rangos de FAO EcoCrop).
3. Pulsa **Recomendar cultivo**.
4. Lee el resultado: cultivo recomendado + confianza + top-3 alternativas.
   - Si la confianza es **menor a 50%**, la app te avisa que lo tomes como
     orientación y consultes a un técnico.
5. El cultivo queda guardado (“Cultivo en curso” en el menú) y las secciones de
   Precios y Grupos lo reutilizan automáticamente.

### Paso 2 — Precios: ¿a cuánto lo venderé? 📈
1. Ve a **Precios**. Si tu cultivo tiene serie (papa, arroz, palta, cebolla,
   tomate), ya viene preseleccionado; si no, la app te lo indica y puedes
   explorar con otro producto.
2. Elige cuántos meses pronosticar (3–12).
3. Interpreta el gráfico: línea de historia + línea de pronóstico y la tabla con
   el **intervalo de confianza 95%** (el precio real suele caer dentro de esa banda).
4. En *Métricas* compara SARIMA vs. la línea base: si la baseline gana en ese
   producto, el informe lo declara (la herramienta no oculta sus límites).

### Paso 3 — Grupos: ¿qué riesgo tiene mi producto? 🗂️
1. Ve a **Grupos**: verás 3 grupos con su etiqueta de riesgo.
   - **Estable** (ej. arroz): volatilidad baja → menor riesgo comercial.
   - **Estacional** (ej. papa, cebolla, tomate): conviene vender fuera del pico de oferta.
   - **Volátil** (ej. palta): más riesgo y más oportunidad; vigilar cada mes.
2. Si vienes del Paso 1, la app marca **en qué grupo cae tu cultivo**.
3. El gráfico de puntos muestra qué productos se comportan parecido.

### Paso 4 — Hojas: ¿mi planta está enferma? 🍃
1. Ve a **Hojas** y sube una foto nítida de **una sola hoja** (JPG/PNG, con luz natural).
2. Lee el resultado: enfermedad probable + confianza + top-3 alternativas.
   El modelo activo es `sklearn_real` (color + textura, entrenado con fotos
   reales de PlantVillage) y distingue **25 clases de 5 cultivos + rechazo de no cubiertas**: tomate
   (9 enfermedades + sano), manzana, uva y maíz (3 + sano cada uno) y papa
   (tizón temprano y tardío + sana). Arroz, café, cacao, palta y frijol
   aparecen como **“próximamente”**: no se inventa diagnóstico para ellos.
3. **Regla de oro:** si la confianza es menor a 70%, la app responde
   *“no estoy seguro, consulta a un técnico”*. El 95.2% de los casos de
   prueba supera ese umbral: un resultado bajo no significa
   planta sana, significa duda. Nunca apliques agroquímicos solo
   con este resultado.
4. **Limitación de laboratorio vs. campo:** el modelo se entrenó con fotos de
   laboratorio (fondo liso, hoja centrada, accuracy 0.9263 en ese entorno).
   Con fotos de campo (fondo, sombras, varias hojas) el acierto baja; los
   errores típicos son entre los dos tizones (2 casos) y roya↔tizón temprano
   (1 caso). Úsalo como orientación y confirma siempre con un técnico.

### Paso 5 — Resumen: ¿qué dice el boletín? 📝
1. Ve a **Resumen** y elige: pegar texto, subir PDF o usar el ejemplo MIDAGRI.
2. Elige el nº de frases (2–8) y pulsa **Resumir**.
3. Obtienes el resumen + las frases seleccionadas + la tasa de compresión.
4. Para evaluarlo (docentes): pega un resumen humano en *Evaluación ROUGE-1* y
   obtén la puntuación F1.

## 3. Consejos para una buena experiencia

- Recorre las secciones **en orden**: el valor está en la conexión entre ellas.
- Los precios son **referenciales** (mercado mayorista de Lima); tu precio en
  chacra difiere por flete e intermediación.
- Toma capturas de cada resultado: te servirán para el informe y la exposición.
- Si algo falla, revisa el *Manual de instalación*, sección 5.

## 4. Limitaciones que debes conocer

1. Las fotos de entrenamiento son de **laboratorio**: con fotos de campo el
   acierto puede bajar.
2. El recomendador se entrenó con datos de **origen indio**, no peruano.
3. Los precios pueden alterarse por **eventos externos** (clima, paros, plagas).
4. El resumen es **extractivo**: recorta frases, no redacta conclusiones nuevas.
