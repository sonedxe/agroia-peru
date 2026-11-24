import { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import { api } from "./lib/api";
import { useFlujo } from "./flujo";

const PASOS = [
  ["/cultivo", "1 · Cultivo"],
  ["/precios", "2 · Precios"],
  ["/grupos", "3 · Grupos"],
  ["/hojas", "4 · Hojas"],
  ["/resumen", "5 · Resumen"],
];

const NOMBRES = {
  cultivo: "Cultivo", precios: "Precios", grupos: "Grupos",
  hojas: "Hojas", resumen: "Resumen",
};

function Stepper({ actual }) {
  return (
    <nav aria-label="Progreso del flujo">
      <ol className="stepper">
        {PASOS.map(([to, label]) => {
          const activo = actual === to;
          return (
            <li key={to} className={activo ? "paso-actual" : ""} {...(activo ? { "aria-current": "step" } : {})}>
              <NavLink to={to}>{label}</NavLink>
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
  const [backend, setBackend] = useState("cargando"); // ok | caido | cargando
  useEffect(() => {
    api.salud().then(() => setBackend("ok")).catch(() => setBackend("caido"));
  }, [loc.pathname]);

  const enFlujo = loc.pathname !== "/";

  return (
    <div className="layout">
      <aside className="sidebar">
        <h1>🌱 AgroIA Perú</h1>
        <p className="sub">Decisiones agrícolas con IA</p>
        <nav className="nav" aria-label="Secciones">
          <NavLink to="" end className={({ isActive }) => (isActive ? "active" : "")}>🏠 Inicio</NavLink>
          {PASOS.map(([to]) => (
            <NavLink key={to} to={to.slice(1)} className={({ isActive }) => (isActive ? "active" : "")}>
              {{ cultivo: "🌾", precios: "📈", grupos: "🗂️", hojas: "🍃", resumen: "📝" }[to.slice(1)]} {NOMBRES[to.slice(1)]}
            </NavLink>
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
          <div className="error" role="alert">
            <b>Sin conexión con el backend.</b> Ejecuta en la raíz del proyecto:{" "}
            <span className="mono">uvicorn backend.main:app --port 8000</span>
          </div>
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
