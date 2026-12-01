# Manual de usuario — AgroIA Perú

AgroIA Perú ayuda al productor a tomar cinco decisiones, en este orden: **qué sembrar**, **a qué
precio vender**, **qué riesgo tiene ese producto**, **si su planta está enferma** y **qué dice un
informe técnico**. Todo se usa con botones y formularios; no hace falta saber de computación.

Para abrir la app, sigue el *Manual de instalación* y entra a **http://localhost:5173**.

## 1. Cómo moverse en la app

![Barra superior](img/manual-usuario/04-barra-cultivo.jpg)

- La **barra superior** tiene los cinco pasos más el enlace **Registro**. Puedes ir a cualquiera haciendo clic; los pasos que ya
  visitaste aparecen marcados.
- A la derecha aparece **el cultivo que elegiste** (aquí, *papa · 99%*). Ese cultivo viaja solo a
  Precios y Grupos, así no tienes que elegirlo otra vez.
- Al final de cada pantalla, el botón **"Ir a …"** te lleva al paso siguiente.

![Página de inicio](img/manual-usuario/01-inicio.jpg)

En la página de inicio, pulsa **Empezar con mi terreno**. Las tres cifras muestran qué tan
bien funcionan los modelos con datos que no vieron al aprender.

## 2. Paso 1 — Cultivo: ¿qué me conviene sembrar?

![Formulario de Cultivo](img/manual-usuario/02-cultivo-formulario.jpg)

1. Elige cómo describir tu zona:
   - **Elegir mi distrito** (recomendado): escoge departamento, provincia y distrito.
   - **Ingresar condiciones a mano**: altitud, temperatura media, lluvia al año, región natural
     y si tu parcela tiene riego.
2. Pulsa **Ver mi recomendación**.

![Resultado de Cultivo](img/manual-usuario/03-cultivo-resultado.jpg)

**Cómo leer el resultado:**

- **Te conviene sembrar …**: el cultivo más probable en zonas como la tuya.
- **Las tres cifras**: los tres cultivos más probables y su probabilidad.
- **Lo que se cosecha en tu distrito**: lo que realmente siembran ahí, según la Encuesta Nacional
  Agropecuaria del INEI.
- Si ves **"No fiable"** o un aviso amarillo, tus datos están fuera de lo que el modelo conoce (por
  ejemplo, una altitud imposible para la costa). Revisa los datos o consulta a un técnico.

Sigue con **Ver a cuánto se vende**.

## 3. Paso 2 — Precios: ¿a cuánto voy a vender?

![Pronóstico de precios](img/manual-usuario/05-precios-respuesta.jpg)

1. El producto ya viene elegido según tu cultivo. Puedes cambiarlo en **Producto** (hay 22).
2. Mueve **¿Cuántos meses adelante?** (de 3 a 12).

**Cómo leer el resultado:**

- **Entre S/ … y S/ …**: el rango donde probablemente estará el precio por kilo ese mes, en los
  mercados mayoristas de Lima.
- **Precio más probable** y **Proyectado a …**: el valor central del primer y del último mes.
- **Error promedio**: cuánto se equivocó el modelo, en promedio, al probarlo con meses pasados.
  Más bajo es mejor.
- Si aparece **"El Niño fuera de lo conocido"**, el mar está más caliente que en todos los años
  de entrenamiento: toma ese pronóstico con más cautela.

![Gráfico de precios](img/manual-usuario/06-precios-grafico.jpg)

En el gráfico, la **línea verde** son los precios reales, la **línea punteada** es el pronóstico
y la **franja** es el rango probable. Pasa el mouse sobre la línea para ver cada mes.

## 4. Paso 3 — Grupos: ¿qué tan riesgoso es mi producto?

![Grupo de tu cultivo](img/manual-usuario/07-grupos-tu-cultivo.jpg)

La app agrupa los 22 productos según cómo se mueve su precio y te dice en qué grupo cae el tuyo:

- **Riesgo bajo** (arroz, menestras…): el precio cambia poco; es seguro planificar la venta.
- **Riesgo medio** (palta, uva…): se mueve bastante, pero sobre todo por temporada; conviene
  vender fuera del pico de oferta.
- **Riesgo alto** (papa, cebolla, limón…): saltos bruscos frecuentes; conviene vender por partes y
  revisar el precio cada semana.

![Mapa de productos](img/manual-usuario/08-grupos-mapa.jpg)

En el mapa, los productos que están cerca se comportan parecido. El color es su grupo de riesgo.

## 5. Paso 4 — Hojas: ¿qué le pasa a mi planta?

1. Toma una foto clara de **una sola hoja** de papa, tomate o maíz, con luz natural.
2. Pulsa **Elegir foto** y selecciónala (JPG, PNG o WEBP, máximo 8 MB).

![Resultado de Hojas](img/manual-usuario/09-hojas-resultado.jpg)

**Cómo leer el resultado:** el nombre es la enfermedad más probable (o "sana"), con su
**confianza**. Debajo, qué hacer y otras posibilidades.

![Foto que la app no diagnostica](img/manual-usuario/10-hojas-no-seguro.jpg)

Si la confianza es menor a 70% o la foto es muy distinta a las que conoce, la app **no da
diagnóstico** y te pide consultar a un técnico.

> **Importante:** con fotos de campo la app acierta alrededor de la mitad de las veces. Úsala
> como alerta temprana y **nunca apliques productos solo por este resultado**.

## 6. Paso 5 — Resumen: ¿qué dice el informe?

![Entrada de Resumen](img/manual-usuario/11-resumen-entrada.jpg)

1. Elige una opción:
   - **Pegar texto**: copia un informe o boletín y pégalo en el cuadro.
   - **Subir PDF**: un PDF con texto (no sirve uno escaneado como imagen).
   - **Usar un artículo real de ejemplo**: carga un artículo agrícola peruano, para probar.
2. Elige **¿Cuántas frases quieres?** (de 2 a 8) y pulsa **Resumir**.

![Resultado de Resumen](img/manual-usuario/12-resumen-resultado.jpg)

**Cómo leer el resultado:** son las frases más importantes del texto, en su orden original. La app
**no inventa nada**: solo elige frases que ya están escritas. Con el ejemplo, el botón **Comparar
con el resumen de los autores** muestra cuánto se parece al resumen que escribieron ellos (de 0 a
1; más es mejor).

Al terminar, **Empezar de nuevo** borra el cultivo elegido y vuelve al Paso 1.

## 7. Registro de actividad

En la cabecera (enlace **Registro**) y en el pie de cada pantalla está el **Registro de actividad**:
lo que se consultó en esta instalación, en lenguaje simple. Sirve para trazabilidad; no se envía a
ningún servidor externo.

- **Recargar** vuelve a leer el registro del servidor.
- **Borrar historial** elimina todas las consultas guardadas en este equipo.
- Cada fila muestra cuándo se consultó, qué módulo se usó, los datos ingresados y el resultado.

## 8. Preguntas frecuentes

| Pregunta | Respuesta |
|---|---|
| ¿Los precios son los que me pagarán en mi chacra? | No. Son precios mayoristas de Lima; en chacra suelen ser menores por flete e intermediarios. |
| ¿La recomendación de cultivo considera mi suelo? | No. Se basa en lo que se siembra en zonas con tu altitud, clima y riego. Para el suelo, haz un análisis. |
| ¿Puedo confiar en el diagnóstico de la hoja? | Es una alerta, no un diagnóstico. Confirma siempre con un técnico o tu agencia agraria. |
| La app dice "No hay conexión con el servidor" | El servidor no está encendido: revisa el *Manual de instalación*, sección 6. |
| ¿Necesito internet? | No. Una vez instalada, la app funciona sin internet. |
