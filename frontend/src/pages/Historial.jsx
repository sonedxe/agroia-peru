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

function fecha(iso) {
  try {
    const d = new Date(iso);
    return d.toLocaleString("es-PE", { dateStyle: "short", timeStyle: "short" });
  } catch {
    return iso;
  }
}

function resumir(obj) {
  if (obj == null) return "—";
  if (typeof obj !== "object") return String(obj);
  const keys = Object.keys(obj).slice(0, 4);
  return keys.map((k) => {
    const v = obj[k];
    const s = typeof v === "object" ? JSON.stringify(v).slice(0, 60) : String(v);
    return `${k}: ${s}`;
  }).join(" · ").slice(0, 160);
}

export default function Historial() {
  const [datos, setDatos] = useState(null);
  const [error, setError] = useState("");

  const cargar = () => {
    setError("");
    api.historial(50).then(setDatos).catch((e) => setError(e.message));
  };

  useEffect(cargar, []);

  const borrar = async () => {
    if (!window.confirm("¿Borrar todo el historial de consultas?")) return;
    try {
      await api.borrarHistorial();
      cargar();
    } catch (e) {
      setError(e.message);
    }
  };

  return (
    <section>
      <h1>Registro de actividad</h1>
      <p className="ayuda">
        Lo que se consultó en esta instalación, en lenguaje simple. Sirve para trazabilidad; no se envía a ningún servidor externo.
      </p>
      <p>
        <button type="button" onClick={cargar}>Recargar</button>{" "}
        <button type="button" onClick={borrar}>Borrar historial</button>
      </p>
      {error && <Estado tipo="fallo" titulo="No se pudo cargar">{error}</Estado>}
      {datos && (
        <p>Total en servidor: <b>{datos.total}</b> (mostrando {datos.consultas.length})</p>
      )}
      {datos && datos.consultas.length > 0 && (
        <div style={{ overflowX: "auto" }}>
        <table className="datos" style={{ fontSize: "0.82rem", tableLayout: "fixed", width: "100%" }}>
          <colgroup><col style={{ width: "19%" }} /><col style={{ width: "10%" }} /><col style={{ width: "35%" }} /><col style={{ width: "36%" }} /></colgroup>
          <thead>
            <tr><th>Cuándo</th><th>Qué hiciste</th><th>Datos que ingresaste</th><th>Resultado</th></tr>
          </thead>
          <tbody>
            {datos.consultas.map((c) => (
              <tr key={c.id}>
                <td style={{ overflowWrap: "anywhere" }}>{fecha(c.created_at)}</td>
                <td>{MODULO[c.modulo] || c.modulo}</td>
                <td style={{ overflowWrap: "anywhere" }}>{resumir(c.entrada)}</td>
                <td style={{ overflowWrap: "anywhere" }}>{resumir(c.salida)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        </div>
      )}
      {datos && datos.consultas.length === 0 && (
        <Estado tipo="aviso" titulo="Sin consultas todavía">
          Usa los módulos (Cultivo, Precios, Hojas, Resumen) y aparecerán aquí.
        </Estado>
      )}
    </section>
  );
}
