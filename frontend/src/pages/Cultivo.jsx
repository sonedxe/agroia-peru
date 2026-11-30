import { useEffect, useRef, useState } from "react";
import { ArrowRight, ChartLine, Wheat, TriangleAlert } from "lucide-react";
import { api } from "../lib/api";
import { useFlujo } from "../flujo";
import { VLink } from "../lib/Nav";
import Estado from "../lib/Estado";

const DEF = { N: 80, P: 45, K: 45, temperature: 24, humidity: 75, ph: 6.5, rainfall: 180 };
const CAMPOS = Object.keys(DEF);
const AYUDA = {
  N: "Nitrógeno del suelo (kg/ha / 200 máx.)",
  P: "Fósforo del suelo (kg/ha / 200 máx.)",
  K: "Potasio del suelo (kg/ha / 250 máx.)",
  temperature: "Temperatura media anual (°C)",
  humidity: "Humedad relativa promedio (%)",
  ph: "Acidez del suelo (3 a 10)",
  rainfall: "Lluvia al año (mm). Si llueve más de 1000, ingrésalo igual: el modelo avisará si queda fuera de rango.",
};
const MIN = { N: 0, P: 0, K: 0, temperature: 0, humidity: 0, ph: 3, rainfall: 0 };
const MAX = { N: 200, P: 200, K: 250, temperature: 45, humidity: 100, ph: 10, rainfall: 5000 };

export default function Cultivo() {
  const [v, setV] = useState(DEF);
  const [tocado, setTocado] = useState({});
  const [modificado, setModificado] = useState(false);
  const [usoEjemplo, setUsoEjemplo] = useState(false);
  const [entiendo, setEntiendo] = useState(false);
  const [r, setR] = useState(null);
  const [m, setM] = useState(null);
  const [err, setErr] = useState("");
  const [cargando, setCargando] = useState(false);
  const [altitud, setAltitud] = useState("");
  const [riego, setRiego] = useState("no");
  const { setCultivo } = useFlujo();
  const formRef = useRef(null);
  const respRef = useRef(null);

  useEffect(() => { api.cultivoMetricas().then(setM).catch(() => {}); }, []);

  const numero = (k) => (v[k] === "" ? NaN : parseFloat(v[k]));
  const invalido = (k) => tocado[k] && (v[k] === "" || isNaN(numero(k)) || numero(k) < MIN[k] || numero(k) > MAX[k]);

  const enviar = async (e) => {
    e.preventDefault();
    const fueEjemplo = !modificado;
    setUsoEjemplo(fueEjemplo);
    setEntiendo(false);
    setTocado(Object.fromEntries(CAMPOS.map((k) => [k, true])));
    if (CAMPOS.some((k) => v[k] === "" || isNaN(numero(k)) || numero(k) < MIN[k] || numero(k) > MAX[k])) {
      formRef.current.querySelector("input[aria-invalid='true']")?.focus();
      return;
    }
    setCargando(true); setErr("");
    try {
      const payload = Object.fromEntries(CAMPOS.map((k) => [k, numero(k)]));
      if (altitud !== "") payload.altitud = parseFloat(String(altitud).replace(",", "."));
      payload.riego = riego === "si";
      const out = await api.cultivoPredecir(payload);
      setR(out); setCultivo(out);
      setTimeout(() => respRef.current?.focus(), 60);
    } catch (ex) { setErr(ex.message); } finally { setCargando(false); }
  };

  const campo = (k, etiqueta) => (
    <div key={k}>
      <label className="campo" htmlFor={`in-${k}`}>{etiqueta}</label>
      <input type="text" inputMode="decimal" id={`in-${k}`} name={k}
        value={v[k]} required aria-invalid={invalido(k) ? "true" : undefined}
        aria-describedby={`ay-${k}${invalido(k) ? ` er-${k}` : ""}`}
        onChange={(e) => {
          const crudo = e.target.value.replace(",", ".");
          setModificado(true);
          setV({ ...v, [k]: crudo });
        }}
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
          <div className="grid3" style={{ marginTop: "0.2rem" }}>
            <div>
              <label className="campo" htmlFor="in-altitud">Altitud de tu chacra (msnm, opcional)</label>
              <input type="text" inputMode="numeric" id="in-altitud" name="altitud"
                value={altitud} placeholder="Ej. 2800"
                onChange={(e) => { setModificado(true); setAltitud(e.target.value.replace(",", ".")); }} />
              <span className="ayuda">Con la altitud avisamos si el cultivo no corresponde a tu piso.</span>
            </div>
            <div>
              <label className="campo" htmlFor="in-riego">¿Tienes riego?</label>
              <select id="in-riego" name="riego" value={riego}
                onChange={(e) => { setModificado(true); setRiego(e.target.value); }}>
                <option value="no">No, solo lluvia</option>
                <option value="si">Sí, canal / pozo / aspersión</option>
              </select>
              <span className="ayuda">Si no alcanza la lluvia, te avisamos que necesitas riego.</span>
            </div>
            <div />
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
          {usoEjemplo && (
            <div style={{ marginBottom: "0.6rem" }}>
              <span className="badge">Valores de ejemplo — ingresa tu análisis para una recomendación a tu medida</span>
              <label className="ayuda" style={{ display: "flex", gap: "0.45rem", alignItems: "flex-start", marginTop: "0.5rem", cursor: "pointer" }}>
                <input type="checkbox" checked={entiendo} onChange={(e) => setEntiendo(e.target.checked)} />
                Entiendo que son valores de ejemplo
              </label>
            </div>
          )}
          <h2>
            {r.aptitud_clima?.bloqueante
              ? "No recomendado para tu zona: "
              : r.confianza >= 0.85
                ? "Te conviene sembrar "
                : r.confianza >= 0.60
                  ? "Una opción posible: "
                  : "El modelo no se decide; una posibilidad es "}
            <span className="destacado">{r.cultivo_es || r.cultivo}</span>
          </h2>
          {r.producto_serie && (
            <p style={{ fontSize: "0.9rem", color: "#b9d6c5", marginTop: "0.2rem" }}>
              Precios de referencia que usaremos: {r.producto_serie}.
            </p>
          )}
          {r.aptitud_peru && r.aptitud_peru.nivel !== "directo" && (
            <div className="aviso-peru" role="status" style={{ background: "#fdf3d7", color: "#5c4300", border: "1px solid #e3c878", borderRadius: "0.6rem", padding: "0.8rem 1rem", marginTop: "0.8rem" }}>
              <b>{r.aptitud_peru.nivel === "no-apto" ? "⚠ No apto para el Perú. " : "⚠ Ojo: referencia de precio. "}</b>
              {r.aptitud_peru.nota}
            </div>
          )}
          {r.aptitud_clima?.avisos?.length > 0 && (
            <div role="status" style={{ background: "#fdf3d7", color: "#5c4300", border: "1px solid #e3c878", borderRadius: "0.6rem", padding: "0.8rem 1rem", marginTop: "0.6rem" }}>
              <b>⚠ Revisa la altitud, lluvia o riego:</b>
              <ul style={{ margin: "0.4rem 0 0", paddingLeft: "1.1rem" }}>
                {r.aptitud_clima.avisos.map((a, i) => <li key={i}>{a}</li>)}
              </ul>
              <span style={{ fontSize: "0.78rem" }}>
                Rangos: {r.aptitud_clima.fuente}.
              </span>
            </div>
          )}
          <p>
            {r.confianza >= 0.7
              ? "El modelo está seguro de esta recomendación para las condiciones que ingresaste. En tu chacra el resultado puede variar por suelo y microclima: confírmalo con tu técnico."
              : "El modelo tiene confianza media: úsalo como orientación y confirma con tu técnico o con un análisis de suelo."}
          </p>
          <div className="cifras">
            <div><span className="v">{r.confianza >= 0.995 ? ">99" : Math.round(r.confianza * 100)}%</span><span className="k">Confianza del modelo</span></div>
            <div><span className="v">{r.top3[1] ? (r.top3[1].prob < 0.005 ? "<1%" : Math.round(r.top3[1].prob * 100) + "%") : "—"}</span><span className="k">Segunda opción: {r.top3[1]?.cultivo_es || r.top3[1]?.cultivo || "—"}</span></div>
            <div><span className="v">{r.top3[2] ? (r.top3[2].prob < 0.005 ? "<1%" : Math.round(r.top3[2].prob * 100) + "%") : "—"}</span><span className="k">Tercera opción: {r.top3[2]?.cultivo_es || r.top3[2]?.cultivo || "—"}</span></div>
          </div>
          {r.aptitud_clima?.bloqueante ? (
            <p style={{ fontSize: "0.92rem", color: "#ffd9a8", marginTop: "0.8rem" }}>
              No uses esta recomendación para sembrar: la altitud o temperatura está
              fuera del rango del cultivo. Consulta a tu agencia agraria con estos datos.
            </p>
          ) : r.producto_serie ? (
            <div className="acciones">
              <VLink to="/precios">Ver a cuánto se vende <ArrowRight aria-hidden="true" /></VLink>
              <VLink to="/grupos" className="sec">Ver si es riesgoso</VLink>
            </div>
          ) : (
            <>
              <p style={{ fontSize: "0.88rem", color: "#b9d6c5" }}>
                No tenemos serie de precios para {r.cultivo_es || r.cultivo}. No te
                mostramos el precio de otro cultivo para no confundirte: puedes
                consultar los 15 productos disponibles en Precios.
              </p>
              <div className="acciones">
                <VLink to="/precios">Ver precios de otro producto <ArrowRight aria-hidden="true" /></VLink>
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
              Random Forest comparado con regresión logística, sobre {m.clases.length} cultivos aptos
              para el Perú y 7 variables. Prueba con 20% de los datos ({m.n_test} casos).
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

      {r && (
        <div className="siguiente">
          <div className="txt"><b>Siguiente paso:</b> saber a qué precio se vende lo que te recomendaron.</div>
          <VLink className="btn sec" to="/precios"><ChartLine aria-hidden="true" />Ir a Precios</VLink>
        </div>
      )}
    </div>
  );
}
