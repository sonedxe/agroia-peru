import { useEffect, useState } from "react";
import { api } from "../lib/api";
import Estado from "../lib/Estado";

const MODULO = {
  cultivo: "Recomendación de cultivo",
  precios: "Pronóstico de precio",
  grupos: "Riesgo de precio",
  hojas: "Foto de hoja",
  resumen: "Resumen de boletín",
};

function fechaCorta(iso) {
  try {
    const d = new Date(iso);
    const dia = d.toLocaleDateString("es-PE", { day: "numeric", month: "short" });
    const hora = d.toLocaleTimeString("es-PE", { hour: "numeric", minute: "2-digit" });
    return `${dia} · ${hora}`;
  } catch {
    return iso;
  }
}

function numero(v) {
  if (Number.isInteger(v)) return String(v);
  return String(Math.round(v * 100) / 100);
}

function valorCorto(v) {
  if (v == null) return "—";
  if (typeof v === "number") return numero(v);
  if (typeof v === "boolean") return v ? "sí" : "no";
  if (Array.isArray(v)) {
    if (v.length === 0) return "—";
    const shown = v.slice(0, 4).map((x) =>
      x != null && typeof x === "object" ? "…" : typeof x === "number" ? numero(x) : String(x)
    ).join(", ");
    return v.length > 4 ? `${shown} (+${v.length - 4} más)` : shown;
  }
  if (typeof v === "object") {
    const ks = Object.keys(v);
    if (ks.length === 0) return "—";
    return ks.slice(0, 3).map((k) => k.replaceAll("_", " ")).join(" · ") +
      (ks.length > 3 ? ` (+${ks.length - 3} más)` : "");
  }
  const s = String(v);
  return s.length > 90 ? s.slice(0, 90) + "…" : s;
}

function Pares({ obj }) {
  if (obj == null || typeof obj !== "object" || Array.isArray(obj)) {
    return <p className="reg-valor">{valorCorto(obj)}</p>;
  }
  const entradas = Object.entries(obj).slice(0, 5);
  if (entradas.length === 0) return <p className="reg-valor">—</p>;
  return (
    <dl className="reg-pares">
      {entradas.map(([k, v]) => (
        <div key={k}>
          <dt>{k.replaceAll("_", " ")}</dt>
          <dd>{valorCorto(v)}</dd>
        </div>
      ))}
    </dl>
  );
}

export default function Historial() {
  const [datos, setDatos] = useState(null);
  const [error, setError] = useState("");

  const cargar = () => {
    api.historial(50).then(setDatos).catch((e) => setError(e.message));
  };

  useEffect(cargar, []);

  const recargar = () => {
    setError("");
    cargar();
  };

  const borrar = async () => {
    if (!window.confirm("¿Borrar todo el historial de consultas?")) return;
    try {
      setError("");
      await api.borrarHistorial();
      cargar();
    } catch (e) {
      setError(e.message);
    }
  };

  return (
    <section className="pagina">
      <div className="cabeza">
        <h1>Registro de actividad</h1>
        <p className="proposito">
          Lo que se consultó en esta instalación, en lenguaje simple. Sirve para trazabilidad; no se envía a ningún servidor externo.
        </p>
      </div>
      <p className="reg-acciones">
        <button type="button" className="btn" onClick={recargar}>Recargar</button>
        <button type="button" className="btn sec" onClick={borrar}>Borrar historial</button>
        {datos && (
          <span className="reg-total">Total en servidor: <b>{datos.total}</b> (mostrando {datos.consultas.length})</span>
        )}
      </p>
      {error && <Estado tipo="fallo" titulo="No se pudo cargar">{error}</Estado>}
      {datos && datos.consultas.length > 0 && (
        <ol className="reg-lista">
          {datos.consultas.map((c) => (
            <li key={c.id} className="reg-tarjeta">
              <div className="reg-cab">
                <span className={`reg-modulo reg-${c.modulo}`}>{MODULO[c.modulo] || c.modulo}</span>
                <time>{fechaCorta(c.created_at)}</time>
              </div>
              <div className="reg-cuerpo">
                <div>
                  <h2>Datos que ingresaste</h2>
                  <Pares obj={c.entrada} />
                </div>
                <div>
                  <h2>Resultado</h2>
                  <Pares obj={c.salida} />
                </div>
              </div>
            </li>
          ))}
        </ol>
      )}
      {datos && datos.consultas.length === 0 && (
        <Estado tipo="aviso" titulo="Sin consultas todavía">
          Usa los módulos (Cultivo, Precios, Grupos, Hojas, Resumen) y aparecerán aquí.
        </Estado>
      )}
    </section>
  );
}
