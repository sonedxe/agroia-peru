import { Compass } from "lucide-react";
import { VLink } from "../lib/Nav";

export default function NotFound() {
  return (
    <div>
      <h2 className="seccion"><Compass aria-hidden="true" />Página no encontrada</h2>
      <p className="lead">Esa ruta no existe. El flujo es: Cultivo → Precios → Grupos → Hojas → Resumen.</p>
      <VLink className="btn" to="/">Volver al inicio</VLink>
    </div>
  );
}
