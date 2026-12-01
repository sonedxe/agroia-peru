import { useLocation, useNavigate, useResolvedPath, Link as RLink } from "react-router-dom";
import { transicionar } from "./transicion";


export function VLink({ to, children, ...rest }) {
  const navigate = useNavigate();
  const loc = useLocation();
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

