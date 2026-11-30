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
2. Elige cómo describir tu zona:
   - **Elegir mi distrito** (departamento → provincia → distrito): la app usa la
     altitud, el clima y el riego del distrito. Viene preseleccionado Puno.
   - **Ingresar condiciones a mano**: altitud, temperatura media, lluvia anual,
     región natural y si tu parcela tiene riego.
3. Pulsa **Ver mi recomendación**.
4. Lee el resultado: los 3 cultivos más probables como principales en zonas como la
   tuya y, en modo distrito, **lo que se cosecha ahí** según las ENA 2019, 2022 y 2024 (INEI).
   - Si la confianza es **menor a 50%**, la app te avisa que lo tomes como
     orientación y consultes a un técnico.
   - Si algún valor está **fuera del rango** de los datos de entrenamiento, la app
     te avisa que el modelo está extrapolando.
   - Si el cultivo recomendado no tiene precio en Lima, la app te ofrece el mejor
     cultivo que sí lo tiene para seguir con Precios y Grupos.
5. El cultivo queda guardado (“Cultivo en curso” en el menú) y las secciones de
   Precios y Grupos lo reutilizan automáticamente.

### Paso 2 — Precios: ¿a cuánto lo venderé? 📈
1. Ve a **Precios**. Si tu cultivo tiene serie (papa, arroz, palta, cebolla,
   tomate), ya viene preseleccionado; si no, la app te lo indica y puedes
   explorar con otro producto.
2. Elige cuántos meses pronosticar (3–12).
3. Interpreta el gráfico: línea de historia + línea de pronóstico y la tabla con
   el **intervalo de confianza 95%** (el precio real suele caer dentro de esa banda).
4. En *Métricas* compara los cuatro métodos (regla simple, SARIMA, Holt-Winters y
   SARIMAX con El Niño costero): la app usa el que menos se equivocó en ese producto
   y lo marca como "usado".
5. Si aparece el aviso **"El Niño fuera de lo conocido"**, la temperatura del mar está
   más alta que en todos los años de entrenamiento: toma ese pronóstico con más cautela.

### Paso 3 — Grupos: ¿qué riesgo tiene mi producto? 🗂️
1. Ve a **Grupos**: verás 3 grupos con su etiqueta de riesgo (calculados con precios reales).
   - **Riesgo bajo** (ej. arroz, menestras): el precio cambia poco de un mes a otro.
   - **Riesgo medio** (ej. palta, uva, naranja): se mueve bastante, pero sobre todo por
     temporada; conviene vender fuera del pico de oferta.
   - **Riesgo alto** (ej. limón, cebolla, papa): saltos bruscos frecuentes; vigilar cada semana.
2. Si vienes del Paso 1, la app marca **en qué grupo cae tu cultivo**.
3. El gráfico de puntos muestra qué productos se comportan parecido.

### Paso 4 — Hojas: ¿mi planta está enferma? 🍃
1. Ve a **Hojas** y sube una foto nítida de **una sola hoja** de papa, tomate o maíz
   (JPG/PNG, con luz natural).
2. Lee el resultado: enfermedad probable (o "sana") + confianza + otras posibilidades.
3. **Regla de oro:** el resultado solo se da como confiable si la confianza es de 70%
   o más **y** la foto se parece a las de entrenamiento. Si no, la app responde
   *“no estoy seguro, consulta a un técnico”*. Nunca apliques agroquímicos solo
   con este resultado.
4. El modelo aprendió con fotos de laboratorio y de campo, pero con fotos de campo
   nuevas acierta mucho menos (alrededor de 5 de cada 10): es una alerta temprana, no un diagnóstico.

### Paso 5 — Resumen: ¿qué dice el informe? 📝
1. Ve a **Resumen** y elige: pegar texto, subir PDF o **usar un artículo real de ejemplo**
   (un artículo de una revista peruana de SciELO, con su cita y enlace al original).
2. Elige cuántas frases quieres (2 a 8) y pulsa **Resumir**.
3. Obtienes las frases más importantes, en el orden del texto, y cuánto se conservó.
4. Con el ejemplo, pulsa **Comparar con el resumen de los autores** para ver ROUGE-1,
   ROUGE-2 y ROUGE-L. También puedes calcular ROUGE con tu propio resumen.

## 3. Consejos para una buena experiencia

- Recorre las secciones **en orden**: el valor está en la conexión entre ellas.
- Los precios son **referenciales** (mercado mayorista de Lima); tu precio en
  chacra difiere por flete e intermediación.
- Toma capturas de cada resultado: te servirán para el informe y la exposición.
- Si algo falla, revisa el *Manual de instalación*, sección 5.

## 4. Limitaciones que debes conocer

1. En fotos de **campo** el clasificador de hojas acierta bastante menos que en
   laboratorio: confirma siempre con un técnico.
2. El recomendador aprende de **lo que se cultiva en cada distrito** (ENA 2019, 2022 y 2024), no de
   un análisis de suelo: dice qué se da en zonas como la tuya, no el óptimo agronómico.
3. Los precios pueden alterarse por **eventos externos** (clima, paros, plagas).
4. El resumen es **extractivo**: recorta frases, no redacta conclusiones nuevas.
