# DESIGN.md — AgroIA Perú (frontend)

## Mundo visual
Campo andino sobrio y confiable: verde profundo `#1b4332` (confianza/tierra fértil),
crema `#faf8f3` (papel de boletín), acento tierra `#9c6644` (pronóstico/alerta).
Sin gradientes, sin púrpura/azul. Tipografía del sistema, jerarquía por peso y
tamaño, no por color. Bordes suaves (8–12px), una sola sombra mental: tarjetas
planas con borde `#e3e0d8`.

## Tokens
`--verde-900 #1b4332` · `--verde-700 #2d6a4f` · `--verde-500 #40916c` ·
`--verde-100 #d8f3dc` · `--tierra #9c6644` · `--crema #faf8f3` ·
`--tinta #212529` · `--gris #6c757d` · `--borde #e3e0d8`.
Estados: ok `#edf7ef/#b7dfc0`, aviso `#fff8e6/#ecd27a`, error `#fdecea/#f5a9a3`.
Nunca solo color: cada estado lleva icono/texto.

## Patrones
- **Stepper del flujo** 1 Cultivo → 2 Precios → 3 Grupos → 4 Hojas → 5 Resumen,
  con `aria-current="step"`; el chip lateral muestra el cultivo en curso.
- **Field**: label visible + ayuda persistente (rangos) + error tras blur/submit;
  foco a primer error; resultados AJAX con `role="status"`.
- **Métricas**: tríada KPI (valor grande + etiqueta pequeña) + nota de lectura.
- **Gráficos recharts** siempre con tabla de datos equivalente debajo.
- **Badges**: `modelo real` (verde) vs `demo` (amarillo). Nada demo se presenta
  como diagnóstico.
- **Vistas**: carga (skeleton), vacía (qué hacer), error (qué pasó + cómo seguir),
  404. Contraste AA, objetivos ≥48px, una columna en móvil.
