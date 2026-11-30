import { createContext, useContext } from "react";

// Hilo conductor: el cultivo recomendado viaja entre secciones.
export const Flujo = createContext(null);

export const useFlujo = () => useContext(Flujo);

// Product to follow in Precios/Grupos: the recommended crop if it has Lima
// wholesale prices, otherwise the best alternative crop that has them.
export const productoDelFlujo = (c) => c?.producto_serie || c?.alternativa?.producto || null;
