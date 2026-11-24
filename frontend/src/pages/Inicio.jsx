import { useEffect, useState } from "react";
import { ArrowRight } from "lucide-react";
import { api } from "../lib/api";
import { VLink } from "../lib/Nav";

export default function Inicio() {
  const [salud, setSalud] = useState(null);
  const [metricas, setMetricas] = useState(null);
  useEffect(() => {
    api.salud().then(setSalud).catch(() => setSalud({ error: true }));
    api.cultivoMetricas().then(setMetricas).catch(() => {});
  }, []);

  const acc = metricas?.random_forest.accuracy ?? "…";
  const f1 = metricas?.random_forest.f1_macro ?? "…";

  return (
    <div>
      <section className="heroe">
        <h2>Del terreno a la venta, <em>con datos que sí se entienden</em></h2>
        <p className="lead">
          AgroIA Perú reúne cinco herramientas de inteligencia artificial en un solo
          recorrido: recomienda <b>qué sembrar</b> según tu suelo, pronostica el{" "}
          <b>precio</b> de venta, ubica tu producto por <b>riesgo</b>, revisa la{" "}
          <b>salud de tus hojas</b> y resume los <b>boletines técnicos</b>.
          En español, sin tecnicismos, con métricas y límites a la vista.
        </p>
        <div className="cta">
          <VLink className="btn grande" to="/cultivo">Empezar por mi terreno<ArrowRight aria-hidden="true" /></VLink>
          <VLink className="btn fantasma" to="/precios">Ver precios primero</VLink>
        </div>
      </section>

      <section className="banda" aria-label="Resultados verificados">
        <div><div className="dato">{acc}</div><p>Accuracy del recomendador en prueba, 22 cultivos.</p></div>
        <div><div className="dato">{f1}</div><p>F1 macro: rinde parejo, no solo en el cultivo fácil.</p></div>
        <div><div className="dato">0.99</div><p>Accuracy en hojas: 5 enfermedades reales de PlantVillage.</p></div>
        <div><div className="dato">13/13</div><p>Pruebas de la API en verde, reproducibles con un script.</p></div>
      </section>

      <div className="card">
        <h3>El recorrido, paso a paso</h3>
        <ol className="trayecto">
          <li><span className="nro" aria-hidden="true">1</span><div className="txt"><b><VLink to="/cultivo">Cultivo</VLink>:</b><p>Ingresas N, P, K, clima y lluvia; sale un cultivo con su confianza.</p></div></li>
          <li><span className="nro" aria-hidden="true">2</span><div className="txt"><b><VLink to="/precios">Precios</VLink>:</b><p>Ese cultivo ya viene seleccionado: ves su pronóstico con intervalo de confianza.</p></div></li>
          <li><span className="nro" aria-hidden="true">3</span><div className="txt"><b><VLink to="/grupos">Grupos</VLink>:</b><p>Descubres si tu producto es estable, estacional o volátil.</p></div></li>
          <li><span className="nro" aria-hidden="true">4</span><div className="txt"><b><VLink to="/hojas">Hojas</VLink>:</b><p>Subes una foto; si el sistema duda, te deriva a un técnico.</p></div></li>
          <li><span className="nro" aria-hidden="true">5</span><div className="txt"><b><VLink to="/resumen">Resumen</VLink>:</b><p>Pegas un boletín MIDAGRI y obtienes lo esencial en pocas frases.</p></div></li>
        </ol>
      </div>

      <div className="card">
        <h3>Estado de modelos, avance Semana 14</h3>
        {!salud && <div className="skeleton" aria-hidden="true" />}
        {salud?.error && <p>Backend no alcanzable: los módulos se activan al levantar el servidor.</p>}
        {salud && !salud.error && (
          <table className="datos">
            <thead><tr><th style={{ textAlign: "left" }}>Modelo</th><th>Estado</th></tr></thead>
            <tbody>
              <tr><td style={{ textAlign: "left" }}>Cultivo · Random Forest</td><td>{salud.modelos.cultivo ? "Operativo" : "Pendiente"}</td></tr>
              {Object.entries(salud.modelos.precios).map(([p, v]) => (
                <tr key={p}><td style={{ textAlign: "left" }}>Precios · {p} · SARIMA</td><td>{v ? "Operativo" : "Pendiente"}</td></tr>
              ))}
              <tr><td style={{ textAlign: "left" }}>Grupos · K-Means</td><td>{salud.modelos.grupos ? "Operativo" : "Pendiente"}</td></tr>
              <tr><td style={{ textAlign: "left" }}>Hojas · visión por computador</td><td>{salud.modelos.hojas_real ? "Operativo" : "Demo"}</td></tr>
            </tbody>
          </table>
        )}
        <p style={{ fontSize: "0.85rem", color: "var(--gris-verde)" }}>Fuente de datos: {salud?.fuente_datos || "…"}</p>
      </div>
    </div>
  );
}
