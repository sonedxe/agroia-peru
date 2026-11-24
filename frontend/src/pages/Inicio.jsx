import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../lib/api";

export default function Inicio() {
  const [salud, setSalud] = useState(null);
  const [metricas, setMetricas] = useState(null);
  useEffect(() => {
    api.salud().then(setSalud).catch(() => setSalud({ error: true }));
    api.cultivoMetricas().then(setMetricas).catch(() => {});
  }, []);

  const ok = (v) => (v ? "✅" : "⏳");

  return (
    <div>
      <section className="heroe">
        <p className="sobretitulo">Software inteligente · Agricultura peruana</p>
        <h2>Del terreno a la venta, con datos que el productor sí entiende</h2>
        <p className="lead">
          AgroIA Perú conecta cinco herramientas de inteligencia artificial en un solo
          recorrido: recomienda <b>qué sembrar</b> según tu suelo, pronostica el{" "}
          <b>precio</b> de venta, ubica tu producto por <b>riesgo</b>, revisa la{" "}
          <b>salud de tus hojas</b> y resume los <b>boletines técnicos</b>. Sin
          tecnicismos, con métricas y límites a la vista.
        </p>
        <div className="cta">
          <Link className="btn grande" to="/cultivo">Empezar por mi terreno →</Link>
          <Link className="btn fantasma" to="/precios">Ver precios primero</Link>
        </div>
      </section>

      <div className="grid5">
        {[
          ["🌾", "1. Cultivo", "Recomienda qué sembrar", "Random Forest"],
          ["📈", "2. Precios", "Pronostica el precio", "SARIMA + IC95%"],
          ["🗂️", "3. Grupos", "Mide el riesgo", "K-Means + PCA"],
          ["🍃", "4. Hojas", "Detecta enfermedades", "Visión por computador"],
          ["📝", "5. Resumen", "Resume boletines", "TextRank"],
        ].map(([ico, t, a, m]) => (
          <div className="card kpi" key={t}>
            <div style={{ fontSize: "1.6rem" }}>{ico}</div>
            <div className="n" style={{ fontSize: "1rem" }}>{t}</div>
            <div className="l">{a}<br />{m}</div>
          </div>
        ))}
      </div>

      <div className="grid3">
        <div className="card kpi">
          <div className="n">{metricas ? metricas.random_forest.accuracy : "…"}</div>
          <div className="l">Accuracy recomendador (test 20%)</div>
        </div>
        <div className="card kpi">
          <div className="n">{metricas ? metricas.random_forest.f1_macro : "…"}</div>
          <div className="l">F1 macro · 22 cultivos</div>
        </div>
        <div className="card kpi">
          <div className="n">5</div>
          <div className="l">Módulos conectados por el cultivo</div>
        </div>
      </div>

      <div className="card">
        <h3>Cómo funciona el flujo</h3>
        <ol className="flujo-lista">
          <li><b>Cultivo:</b> ingresas N, P, K, clima y lluvia → sale un cultivo con confianza.</li>
          <li><b>Precios:</b> ese cultivo ya viene seleccionado para ver su pronóstico e intervalo de confianza.</li>
          <li><b>Grupos:</b> ves en qué grupo de riesgo cae (estable, estacional o volátil).</li>
          <li><b>Hojas:</b> subes una foto y el sistema advierte si no está seguro.</li>
          <li><b>Resumen:</b> pegas un boletín MIDAGRI y obtienes lo esencial en 3 frases.</li>
        </ol>
      </div>

      <div className="card">
        <h3>Estado de modelos (avance Semana 14)</h3>
        {!salud && <div className="skeleton" aria-hidden="true" />}
        {salud?.error && <p>Backend no alcanzable: los módulos se activan al levantar el servidor.</p>}
        {salud && !salud.error && (
          <table className="datos">
            <thead><tr><th style={{ textAlign: "left" }}>Modelo</th><th>Estado</th></tr></thead>
            <tbody>
              <tr><td style={{ textAlign: "left" }}>Cultivo · Random Forest</td><td>{ok(salud.modelos.cultivo)}</td></tr>
              {Object.entries(salud.modelos.precios).map(([p, v]) => (
                <tr key={p}><td style={{ textAlign: "left" }}>Precios · {p} · SARIMA</td><td>{ok(v)}</td></tr>
              ))}
              <tr><td style={{ textAlign: "left" }}>Grupos · K-Means</td><td>{ok(salud.modelos.grupos)}</td></tr>
              <tr><td style={{ textAlign: "left" }}>Hojas · visión por computador</td><td>{ok(salud.modelos.hojas_real)}{salud.modelos.hojas_real ? "" : " demo"}</td></tr>
            </tbody>
          </table>
        )}
        <p style={{ fontSize: "0.85rem", color: "#6c757d" }}>Fuente de datos: {salud?.fuente_datos || "…"}</p>
      </div>
    </div>
  );
}
