import { useLocation, useNavigate, useResolvedPath, Link as RLink } from "react-router-dom";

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

export function VLink({ to, children, ...rest }) {
  const navigate = useNavigate();
  const loc = useLocation();
  const href = typeof to === "string" ? to : to.pathname;
  return (
    <RLink
      to={to}
      {...rest}
      onClick={(e) => {
        if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button !== 0) return;
        e.preventDefault();
        transicionar(navigate, to, loc.pathname);
        rest.onClick?.(e);
      }}
    >
      {children}
    </RLink>
  );
}

export function VNavLink({ to, children, className, ...rest }) {
  const loc = useLocation();
  const path = useResolvedPath(to);
  const activa = loc.pathname === path.pathname || (path.pathname === "/" && loc.pathname === "/");
  const cls = typeof className === "function" ? className({ isActive: activa }) : className;
  return <VLink to={to} className={cls} {...rest}>{children}</VLink>;
}

export { ORDEN };
