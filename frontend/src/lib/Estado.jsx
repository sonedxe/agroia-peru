import { CircleCheck, TriangleAlert, OctagonX } from "lucide-react";

// Bloque de estado consistente: icono dibujado + título + contenido.
export default function Estado({ tipo = "ok", titulo, children }) {
  const Icono = tipo === "ok" ? CircleCheck : tipo === "aviso" ? TriangleAlert : OctagonX;
  const rol = tipo === "fallo" ? "alert" : tipo === "ok" ? "status" : "note";
  return (
    <div className={`estado ${tipo}`} role={rol}>
      <Icono aria-hidden="true" />
      <div>
        {titulo && <b>{titulo}</b>}
        {children}
      </div>
    </div>
  );
}
