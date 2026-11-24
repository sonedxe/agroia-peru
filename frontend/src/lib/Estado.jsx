import { CircleCheck, TriangleAlert, OctagonX } from "lucide-react";

// Bloque de estado consistente: icono dibujado + contenido (nunca solo color).
export default function Estado({ tipo = "ok", titulo, children, role }) {
  const Icono = tipo === "ok" ? CircleCheck : tipo === "aviso" ? TriangleAlert : OctagonX;
  const clase = tipo === "ok" ? "resultado-ok" : tipo === "aviso" ? "resultado-warn" : "error";
  return (
    <div className={clase} role={role || (tipo === "error" ? "alert" : tipo === "ok" ? "status" : "note")}>
      <Icono aria-hidden="true" />
      <div>
        {titulo && <h3 style={{ margin: "0 0 0.4rem" }}>{titulo}</h3>}
        {children}
      </div>
    </div>
  );
}
