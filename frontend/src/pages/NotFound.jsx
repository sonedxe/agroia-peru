import { Link } from "react-router-dom";

export default function NotFound() {
  return (
    <div>
      <h2 className="seccion">Página no encontrada</h2>
      <p className="lead">Esa ruta no existe. El flujo es: Cultivo → Precios → Grupos → Hojas → Resumen.</p>
      <Link className="btn" to="/">Volver al inicio</Link>
    </div>
  );
}
