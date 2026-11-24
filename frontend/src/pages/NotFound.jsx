import { Compass } from "lucide-react";
import { VLink } from "../lib/Nav";

export default function NotFound() {
  return (
    <div className="pagina">
      <header className="cabeza">
        <h1>Esa página no existe</h1>
        <p className="proposito">El recorrido tiene cinco pasos: Cultivo, Precios, Grupos, Hojas y Resumen.</p>
      </header>
      <VLink className="btn" to="/"><Compass aria-hidden="true" />Volver al inicio</VLink>
    </div>
  );
}
