import { createContext, useContext, useState } from "react";

// Hilo conductor: el cultivo recomendado viaja entre secciones.
const Flujo = createContext(null);

export function FlujoProvider({ children }) {
  const [cultivo, setCultivo] = useState(null); // {cultivo, confianza, top3, producto_serie, ...}
  return <Flujo.Provider value={{ cultivo, setCultivo }}>{children}</Flujo.Provider>;
}

export const useFlujo = () => useContext(Flujo);
