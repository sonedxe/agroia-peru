import { useEffect, useState } from "react";
import { Outlet, useLocation } from "react-router-dom";
import { Sprout, ChartLine, FileText, History, Layers, Leaf, Wheat } from "lucide-react";
import { api } from "./lib/api";
import { useFlujo } from "./flujoContexto";
import { VLink, VNavLink } from "./lib/Nav";
import Estado from "./lib/Estado";

const PASOS = [
  ["/cultivo", "Cultivo", Wheat],
  ["/precios", "Precios", ChartLine],
  ["/grupos", "Grupos", Layers],
  ["/hojas", "Hojas", Leaf],
  ["/resumen", "Resumen", FileText],
];

// A step shows a check only if the user visited it in this session.
function Pasos({ actual, visitados }) {
  const idx = PASOS.findIndex(([to]) => to === actual);
  return (
    <nav aria-label="Recorrido">
      <ol className="pasos">
        {PASOS.map(([to, label], i) => (
          <li key={to}>
            <VNavLink
              to={to.slice(1)}
              className={i !== idx && visitados.has(to) ? "hecho" : ""}
              {...(i === idx ? { "aria-current": "step" } : {})}
              aria-label={`Paso ${i + 1}: ${label}`}
            >
              <span className="num" aria-hidden="true">{i !== idx && visitados.has(to) ? "✓" : i + 1}</span>
              <span className="etq">{label}</span>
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
  const [visitados, setVisitados] = useState(() => new Set([loc.pathname]));
  if (!visitados.has(loc.pathname)) setVisitados(new Set(visitados).add(loc.pathname));

  useEffect(() => {
    api.salud().then(() => setBackend("ok")).catch(() => setBackend("caido"));
  }, [loc.pathname]);

  return (
    <>
      <header className="barra">
        <div className="barra-int">
          <VLink to="/" className="marca">
            <span className="logo"><Sprout aria-hidden="true" size={20} /></span>
            <b>AgroIA Perú</b>
          </VLink>
          <Pasos actual={loc.pathname} visitados={visitados} />
          <VLink to="/historial" className="enlace-registro" title="Ver lo consultado en esta instalación">
            <History aria-hidden="true" size={14} />
            Registro
          </VLink>
          {cultivo ? (
            <VLink to="/precios" className="chip-cultivo" title="Ver el precio de este cultivo">
              <Wheat aria-hidden="true" size={14} />
              {cultivo.nombre || cultivo.cultivo} · {Math.round(cultivo.confianza * 100)}%
            </VLink>
          ) : (
            <span className="chip-cultivo" style={{ background: "transparent", borderColor: "var(--linea-fuerte)", color: "var(--tinta-3)", fontWeight: 500 }}>
              Sin cultivo elegido
            </span>
          )}
        </div>
      </header>
      <main>
        {backend === "caido" && (
          <Estado tipo="fallo" titulo="No hay conexión con el servidor">
            Ejecuta <span className="mono">uvicorn backend.main:app --port 8000</span> en la raíz del proyecto y recarga.
          </Estado>
        )}
        <Outlet />
        <footer className="pie">
          AgroIA Perú · Software Inteligente, trabajo final · Datos reales: precios de MIDAGRI (SISAP),
          cultivos de la Encuesta Nacional Agropecuaria (INEI) y clima de WorldClim, El Niño de NOAA,
          fotos de PlantVillage y PlantDoc, artículos de SciELO Perú; fuentes en el informe ·
          Los resultados orientan la decisión; no sustituyen a un técnico. ·{" "}
          <VLink to="/historial">Registro de actividad</VLink>
        </footer>
      </main>
    </>
  );
}
