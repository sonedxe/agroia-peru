// Navegación con View Transitions direccionales (mismo documento).
// forward: el contenido entra desde la derecha; backward: desde la izquierda.
// Sin soporte: navegación normal (mejora progresiva).
const ORDEN = ["", "cultivo", "precios", "grupos", "hojas", "resumen"];

function direccion(desde, hacia) {
  const a = ORDEN.indexOf(desde.replace(/^\//, ""));
  const b = ORDEN.indexOf(hacia.replace(/^\//, ""));
  return b >= a ? "forward" : "backward";
}

export function transicionar(navigate, to, actual) {
  const tipo = direccion(actual, typeof to === "string" ? to : to.pathname);
  if (document.startViewTransition) {
    document.startViewTransition({ update: () => navigate(to), types: [tipo] });
  } else {
    navigate(to);
  }
}

export { ORDEN };
