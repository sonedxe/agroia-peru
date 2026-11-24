# DESIGN.md — AgroIA Perú (frontend, v2)

## Mundo visual
Campo andino editorial y confiable: verde profundo `#122b21/#1b4332`, crema
`#faf8f2` (papel de boletín), tierra `#8a5a33` solo para pronóstico y avisos.
Sin gradientes, sin emoji-iconos, sin púrpura/azul. La voz la pone la
tipografía; la prueba, los datos a la vista.

## Tipografía (roles)
- **Display** `Fraunces 560/640`: héroe y títulos de sección. Máx 3.4rem,
  `letter-spacing -0.02em`, `text-wrap: balance`. Solo Google Fonts con
  `display=swap`; Georgia como relevo métrico.
- **UI** `Inter 400/500/600/700`: formularios, tablas, navegación.
- **Cuerpo** 16px/1.65, medida máx 68ch, `text-wrap: pretty`.
- **Meta** 0.75–0.83rem en `--gris-verde` (nunca gris neutro).
- **Dato** tabular-nums siempre (tablas, KPI, tooltips).

## Iconos y estados
Lucide de trazo único (19px nav, 30px secciones, 22px estados). Patrón `Estado`
(ok/aviso/error): icono dibujado más superficie tintada con borde completo,
título y acción de recuperación. Nada comunica solo con color.

## Patrones
- **Stepper conectado** 1→5 con `aria-current="step"`; navegación con View
  Transitions direccionales (avanzar entra por derecha, retroceder por izquierda;
  `prefers-reduced-motion` lo apaga; sin soporte hay navegación normal).
- **Héroe editorial**: titular Fraunces con cita en itálica verde, sin eyebrow.
- **Banda de datos**: cifras con frase de contexto separadas por reglas, no
  tarjetas-número.
- **Trayecto numerado** para la secuencia (la numeración es información).
- **Gráficos** siempre con tabla equivalente y tooltip oscuro propio.
- **Vistas**: skeleton por pulsación, vacía con instrucción, error con causa y
  reintento, 404 con ruta de vuelta, foco visible de 3px, `::selection` y
  scrollbar del sistema.
