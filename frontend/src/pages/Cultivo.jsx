import { useEffect, useRef, useState } from "react";
import { ArrowRight, ChartLine, Wheat, TriangleAlert } from "lucide-react";
import { api } from "../lib/api";
import { useFlujo } from "../flujo";
import { VLink } from "../lib/Nav";
import Estado from "../lib/Estado";

const DEF = { N: 80, P: 45, K: 45, temperature: 24, humidity: 75, ph: 6.5, rainfall: 180 };
const AYUDA = {
  N: "Nitrógeno del suelo (kg/ha / 200 máx.)",
  P: "Fósforo del suelo (kg/ha / 200 máx.)",
  K: "Potasio del suelo (kg/ha / 250 máx.)",
  temperature: "Temperatura media anual (°C)",
  humidity: "Humedad relativa promedio (%)",
  ph: "Acidez del suelo (3 a 10)",
  rainfall: "Lluvia al año (mm)",
};
const MIN = { N: 0, P: 0, K: 0, temperature: 0, humidity: 0, ph: 3, rainfall: 0 };
const MAX = { N: 200, P: 200, K: 250, temperature: 45, humidity: 100, ph: 10, rainfall: 1000 };

export default function Cultivo() {
  const [v, setV] = useState(DEF);
  const [tocado, setTocado] = useState({});
  const [r, setR] = useState(null);
  const [m, setM] = useState(null);
  const [err, setErr] = useState("");
  const [cargando, setCargando] = useState(false);
  const { setCultivo } = useFlujo();
  const formRef = useRef(null);
  const respRef = useRef(null);

  useEffect(() => { api.cultivoMetricas().then(setM).catch(() => {}); }, []);

  const invalido = (k) => tocado[k] && (v[k] === "" || isNaN(v[k]) || v[k] < MIN[k] || v[k] > MAX[k]);

  const enviar = async (e) => {
    e.preventDefault();
    setTocado(Object.fromEntries(Object.keys(DEF).map((k) => [k, true])));
    if (Object.keys(DEF).some((k) => v[k] === "" || isNaN(v[k]) || v[k] < MIN[k] || v[k] > MAX[k])) {
      formRef.current.querySelector("input[aria-invalid='true']")?.focus();
      return;
    }
    setCargando(true); setErr("");
    try {
      const out = await api.cultivoPredecir(v);
      setR(out); setCultivo(out);
      setTimeout(() => respRef.current?.focus(), 60);
    } catch (ex) { setErr(ex.message); } finally { setCargando(false); }
  };

  const campo = (k, etiqueta) => (
    <div key={k}>
      <label className="campo" htmlFor={`in-${k}`}>{etiqueta}</label>
      <input type="number" id={`in-${k}`} name={k} step="any" min={MIN[k]} max={MAX[k]}
        value={v[k]} required aria-invalid={invalido(k) ? "true" : undefined}
        aria-describedby={`ay-${k}${invalido(k) ? ` er-${k}` : ""}`}
        onChange={(e) => setV({ ...v, [k]: e.target.value === "" ? "" : parseFloat(e.target.value) })}
        onBlur={() => setTocado({ ...tocado, [k]: true })} />
      <span id={`ay-${k}`} className="ayuda">{AYUDA[k]}</span>
      {invalido(k) && <span id={`er-${k}`} className="error-linea" role="alert">Debe estar entre {MIN[k]} y {MAX[k]}.</span>}
    </div>
  );

  return (
    <div className="pagina">
      <header className="cabeza">
        <h1>¿Qué me conviene sembrar?</h1>
        <p className="proposito">
          Ingresa lo que sepas de tu terreno. Si no tienes análisis de suelo, deja
          los valores de ejemplo: igual te da una orientación.
        </p>
      </header>

      <form ref={formRef} onSubmit={enviar} aria-label="Datos del terreno">
        <fieldset>
          <legend>Suelo</legend>
          <div className="grid4">
            {campo("N", "Nitrógeno (N)")}{campo("P", "Fósforo (P)")}{campo("K", "Potasio (K)")}{campo("ph", "pH")}
          </div>
        </fieldset>
        <fieldset>
          <legend>Clima de tu zona</legend>
          <div className="grid3">
            {campo("temperature", "Temperatura (°C)")}{campo("humidity", "Humedad (%)")}{campo("rainfall", "Lluvia anual (mm)")}
          </div>
        </fieldset>
        <button className="btn" type="submit" disabled={cargando}>
          <Wheat aria-hidden="true" />{cargando ? "Calculando…" : "Ver mi recomendación"}
        </button>
      </form>

      {err && <Estado tipo="fallo" titulo="No se pudo calcular">{err}</Estado>}
      {cargando && <div className="skeleton alto" aria-label="Calculando recomendación" />}

      {r && (
        <section className="respuesta" ref={respRef} tabIndex="-1" aria-live="polite">
          <div className="rotulo">Recomendación</div>
          <h2>Te conviene sembrar <span className="destacado">{r.cultivo}</span></h2>
          <p>
            {r.confianza >= 0.7
              ? "El modelo tiene buena confianza en esta recomendación para las condiciones que ingresaste."
              : "El modelo tiene confianza media: úsalo como orientación y confirma con tu técnico o con un análisis de suelo."}
          </p>
          <div className="cifras">
            <div><span className="v">{Math.round(r.confianza * 100)}%</span><span className="k">Confianza del modelo</span></div>
            <div><span className="v">{r.top3[1] ? Math.round(r.top3[1].prob * 100) + "%" : "—"}</span><span className="k">Segunda opción: {r.top3[1]?.cultivo || "—"}</span></div>
            <div><span className="v">{r.top3[2] ? Math.round(r.top3[2].prob * 100) + "%" : "—"}</span><span className="k">Tercera opción: {r.top3[2]?.cultivo || "—"}</span></div>
          </div>
          {r.producto_serie ? (
            <div className="acciones">
              <VLink to="/precios">Ver a cuánto se vende <ArrowRight aria-hidden="true" /></VLink>
              <VLink to="/grupos" className="sec">Ver si es riesgoso</VLink>
            </div>
          ) : (
            <>
              <p style={{ fontSize: "0.88rem", color: "#b9d6c5" }}>
                No hay precios mayoristas en Lima para {r.producto_equivalente || r.cultivo}.
                {r.alternativa && (r.alternativa.adecuada ? (
                  <> Entre los cultivos que sí tienen precio, el que mejor se adapta a tu terreno
                    es <b>{r.alternativa.producto}</b> ({Math.round(r.alternativa.prob * 100)}% según el modelo).</>
                ) : (
                  <> Ningún cultivo con precio en Lima se adapta bien a tu terreno según el modelo; el
                    más cercano es <b>{r.alternativa.producto}</b>. Tómalo solo como referencia de precio.</>
                ))}
              </p>
              <div className="acciones">
                {r.alternativa ? (
                  <>
                    <VLink to="/precios">Ver a cuánto se vende {r.alternativa.producto} <ArrowRight aria-hidden="true" /></VLink>
                    <VLink to="/grupos" className="sec">Ver si es riesgoso</VLink>
                  </>
                ) : (
                  <VLink to="/precios">Ver precios de otro producto <ArrowRight aria-hidden="true" /></VLink>
                )}
              </div>
            </>
          )}
        </section>
      )}

      {m && (
        <details className="tecnico">
          <summary>Para el informe: métricas del modelo</summary>
          <div className="cuerpo">
            <p style={{ color: "var(--tinta-2)" }}>
              Random Forest comparado con regresión logística, sobre 22 cultivos y
              7 variables. Prueba con 20% de los datos (440 casos).
            </p>
            <table className="datos">
              <thead><tr><th style={{ textAlign: "left" }}>Modelo</th><th>Aciertos</th><th>F1 macro</th></tr></thead>
              <tbody>
                <tr><td style={{ textAlign: "left" }}>Random Forest (usado)</td><td>{m.random_forest.accuracy}</td><td>{m.random_forest.f1_macro}</td></tr>
                <tr><td style={{ textAlign: "left" }}>Regresión logística (comparación)</td><td>{m.logistic_regression.accuracy}</td><td>{m.logistic_regression.f1_macro}</td></tr>
              </tbody>
            </table>
            <p style={{ fontSize: "0.85rem", color: "var(--tinta-3)", marginBottom: 0 }}>
              Variables que más pesan: {Object.entries(m.importancia_variables).sort((a, b) => b[1] - a[1]).slice(0, 3).map(([k, x]) => `${k} ${x}`).join(", ")}.
              Train {m.n_train} · Test {m.n_test} · matriz completa en <span className="mono">models/rf_cultivo.json</span>.
            </p>
          </div>
        </details>
      )}

      <div className="siguiente">
        <div className="txt"><b>Siguiente paso:</b> saber a qué precio se vende lo que te recomendaron.</div>
        <VLink className="btn sec" to="/precios"><ChartLine aria-hidden="true" />Ir a Precios</VLink>
      </div>
    </div>
  );
}
