import { useState } from "react";
import { Flujo } from "./flujoContexto";

export function FlujoProvider({ children }) {
  const [cultivo, setCultivo] = useState(null); // {cultivo, confianza, top3, producto_serie, ...}
  return <Flujo.Provider value={{ cultivo, setCultivo }}>{children}</Flujo.Provider>;
}
