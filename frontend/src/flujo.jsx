import { createContext, useContext, useEffect, useState } from "react";

// Hilo conductor: el cultivo recomendado viaja entre secciones.
// Persiste en localStorage para que sobreviva a recargas y navegación.
const CLAVE = "agroia-cultivo";

const Flujo = createContext(null);

function leerGuardado() {
  try {
    const crudo = localStorage.getItem(CLAVE);
    return crudo ? JSON.parse(crudo) : null;
  } catch {
    return null;
  }
}

export function FlujoProvider({ children }) {
  const [cultivo, setCultivo] = useState(leerGuardado); // {cultivo, cultivo_es, confianza, top3, producto_serie, ...}

  useEffect(() => {
    try {
      if (cultivo) localStorage.setItem(CLAVE, JSON.stringify(cultivo));
      else localStorage.removeItem(CLAVE);
    } catch {
      // almacenamiento no disponible: la app sigue funcionando en memoria
    }
  }, [cultivo]);

  const limpiar = () => setCultivo(null);

  return <Flujo.Provider value={{ cultivo, setCultivo, limpiar }}>{children}</Flujo.Provider>;
}

export const useFlujo = () => useContext(Flujo);

// Botón para borrar el cultivo elegido y empezar de nuevo.
export function BotonLimpiarCultivo({ className = "btn sec", children = "Limpiar mi cultivo" }) {
  const ctx = useFlujo();
  const [borrado, setBorrado] = useState(false);
  if (!ctx?.cultivo) {
    return borrado ? (
      <span className="ayuda" role="status" style={{ alignSelf: "center" }}>
        Cultivo borrado. Puedes empezar de nuevo.
      </span>
    ) : null;
  }
  return (
    <span style={{ display: "inline-flex", alignItems: "center", gap: "0.5rem" }}>
      <button type="button" className={className}
        onClick={() => {
          if (window.confirm("¿Borrar tu cultivo? Precios y Grupos volverán al inicio.")) {
            ctx.limpiar();
            setBorrado(true);
          }
        }}
        title="Borrar el cultivo elegido" style={{ cursor: "pointer", font: "inherit" }}>
        {children}
      </button>
      {borrado && (
        <span className="ayuda" role="status">Cultivo borrado. Puedes empezar de nuevo.</span>
      )}
    </span>
  );
}
