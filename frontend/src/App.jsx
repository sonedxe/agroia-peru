import { useEffect, useState } from "react";
import { Outlet, useLocation } from "react-router-dom";
import { Sprout, House, Wheat, ChartLine, Layers, Leaf, FileText } from "lucide-react";
import { api } from "./lib/api";
import { useFlujo } from "./flujo";
import { VNavLink } from "./lib/Nav";
import Estado from "./lib/Estado";

const PASOS = [
  ["/cultivo", "Cultivo", Wheat],
  ["/precios", "Precios", ChartLine],
  ["/grupos", "Grupos", Layers],
  ["/hojas", "Hojas", Leaf],
  ["/resumen", "Resumen", FileText],
];

function Stepper({ actual }) {
  const n = parseInt(actual.replace(/\D/g, "") || "0", 10);
  return (
    <nav aria-label="Progreso del flujo">
      <ol className="stepper">
        {PASOS.map(([to, label, Icono], i) => {
          const activo = actual === to;
          return (
            <li key={to} className={activo ? "paso-actual" : ""} {...(activo ? { "aria-current": "step" } : {})}>
              <VNavLink to={to.slice(1)}>
                <Icono aria-hidden="true" />{i + 1} · {label}
              </VNavLink>
            </li>
          );
        })}
      </ol>
    </nav>
  );
}

export default function App() {
  const { cultivo } = useFlujo();
  const loc = useLocation();
  const [backend, setBackend] = useState("cargando");
  useEffect(() => {
    api.salud().then(() => setBackend("ok")).catch(() => setBackend("caido"));
  }, [loc.pathname]);

  const enFlujo = loc.pathname !== "/";

  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="marca">
          <span className="logo"><Sprout aria-hidden="true" size={24} /></span>
          <h1>AgroIA Perú</h1>
        </div>
        <p className="sub">Decisiones agrícolas con IA</p>
        <nav className="nav" aria-label="Secciones">
          <VNavLink to="/" className={({ isActive }) => (isActive ? "active" : "")}>
            <House aria-hidden="true" />Inicio
          </VNavLink>
          {PASOS.map(([to, label, Icono]) => (
            <VNavLink key={to} to={to.slice(1)} className={({ isActive }) => (isActive ? "active" : "")}>
              <Icono aria-hidden="true" />{label}
            </VNavLink>
          ))}
        </nav>
        {cultivo && (
          <div className="cultivo-chip" role="status">
            Cultivo en curso: <b>{cultivo.cultivo}</b> ({Math.round(cultivo.confianza * 100)}%)
            {cultivo.producto_serie && <div>→ serie: {cultivo.producto_serie}</div>}
            {!cultivo.producto_serie && <div>→ sin serie demo ({cultivo.producto_equivalente})</div>}
          </div>
        )}
        <div className="limites">
          Fotos de laboratorio vs. campo · datos de cultivo no peruanos ·
          precios sensibles a clima y paros · resumen extractivo.
        </div>
      </aside>
      <main>
        {backend === "caido" && (
          <Estado tipo="error" titulo="Sin conexión con el backend">
            Ejecuta en la raíz del proyecto: <span className="mono">uvicorn backend.main:app --port 8000</span>
          </Estado>
        )}
        {enFlujo && <Stepper actual={loc.pathname} />}
        <Outlet />
        <footer className="pie">
          AgroIA Perú · Software Inteligente — avance Semana 14 ·
          Datos demo declarados (estructura MIDAGRI/PlantVillage) ·
          Los resultados orientan, no sustituyen al técnico.
        </footer>
      </main>
    </div>
  );
}
