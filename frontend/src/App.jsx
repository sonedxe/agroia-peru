import { useEffect, useState } from "react";
import { Outlet, useLocation } from "react-router-dom";
import { Sprout, ChartLine, FileText, Layers, Leaf, Wheat } from "lucide-react";
import { api } from "./lib/api";
import { useFlujo, BotonLimpiarCultivo } from "./flujo";
import { VLink, VNavLink } from "./lib/Nav";
import Estado from "./lib/Estado";

const PASOS = [
  ["/cultivo", "Cultivo", Wheat],
  ["/precios", "Precios", ChartLine],
  ["/grupos", "Grupos", Layers],
  ["/hojas", "Hojas", Leaf],
  ["/resumen", "Resumen", FileText],
];

function Pasos({ actual }) {
  const idx = PASOS.findIndex(([to]) => to === actual);
  return (
    <nav aria-label="Recorrido">
      <ol className="pasos">
        {PASOS.map(([to, label], i) => (
          <li key={to}>
            <VNavLink
              to={to}
              {...(i === idx ? { "aria-current": "step" } : {})}
              aria-label={`Paso ${i + 1}: ${label}`}
            >
              <span className="num" aria-hidden="true">{i + 1}</span>
              {label}
            </VNavLink>
          </li>
        ))}
      </ol>
    </nav>
  );
}

export default function App() {
  const { cultivo } = useFlujo();
  const loc = useLocation();
  const [backend, setBackend] = useState("cargando");

  const revisarBackend = () => {
    setBackend("cargando");
    api.salud().then(() => setBackend("ok")).catch(() => setBackend("caido"));
  };

  useEffect(() => {
    revisarBackend();
  }, [loc.pathname]);

  return (
    <>
      <header className="barra">
        <div className="barra-int">
          <VLink to="/" className="marca">
            <span className="logo"><Sprout aria-hidden="true" size={20} /></span>
            <b>AgroIA Perú</b>
          </VLink>
          <Pasos actual={loc.pathname} />
          {cultivo ? (
            <>
              <VLink to="/precios" className="chip-cultivo" title="Ver el precio de este cultivo">
                <Wheat aria-hidden="true" size={14} />
                {cultivo.cultivo_es || cultivo.cultivo} · {Math.round(cultivo.confianza * 100)}%
              </VLink>
              <BotonLimpiarCultivo className="chip-cultivo" />
            </>
          ) : (
            <span className="chip-cultivo" style={{ background: "transparent", borderColor: "var(--linea-fuerte)", color: "var(--tinta-3)", fontWeight: 500 }}>
              Aún sin cultivo
            </span>
          )}
        </div>
      </header>
      <main>
        {backend === "caido" && (
          <Estado tipo="fallo" titulo="No hay conexión con el servidor">
            No hay conexión con el servidor. Revisa que el backend esté encendido y pulsa Reintentar.
            <div style={{ marginTop: "0.6rem" }}>
              <button type="button" className="btn sec" onClick={revisarBackend}>
                Reintentar
              </button>
            </div>
          </Estado>
        )}
        <Outlet />
        <footer className="pie">
          AgroIA Perú · Software Inteligente, Trabajo Final · Datos: cultivo real
          Kaggle, hojas reales PlantVillage y precios de referencia con estructura
          MIDAGRI, declarados en el informe · Los resultados orientan la decisión;
          no sustituyen a un técnico. ·{" "}
          <VLink to="/historial">Registro de actividad</VLink>
        </footer>
      </main>
    </>
  );
}
