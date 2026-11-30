import { createContext, useContext, useState } from "react";

// Hilo conductor: el cultivo recomendado viaja entre secciones.
const Flujo = createContext(null);

export function FlujoProvider({ children }) {
  const [cultivo, setCultivo] = useState(null); // {cultivo, confianza, top3, producto_serie, ...}
  return <Flujo.Provider value={{ cultivo, setCultivo }}>{children}</Flujo.Provider>;
}

export const useFlujo = () => useContext(Flujo);

// Product to follow in Precios/Grupos: the recommended crop if it has Lima
// wholesale prices, otherwise the best alternative crop that has them.
export const productoDelFlujo = (c) => c?.producto_serie || c?.alternativa?.producto || null;
