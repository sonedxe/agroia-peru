import { useEffect, useRef, useState } from "react";
import { Wheat } from "lucide-react";
import { api } from "../lib/api";
import { useFlujo } from "../flujo";
import { VLink } from "../lib/Nav";
import Estado from "../lib/Estado";

const DEF = { N: 80, P: 45, K: 45, temperature: 24, humidity: 75, ph: 6.5, rainfall: 180 };
const AYUDA = {
  N: "Nitrógeno disponible (0–200 kg/ha)", P: "Fósforo disponible (0–200 kg/ha)",
  K: "Potasio disponible (0–250 kg/ha)", temperature: "Promedio anual en °C (0–45)",
  humidity: "Humedad relativa % (0–100)", ph: "Acidez del suelo (3.0–10.0)",
  rainfall: "Lluvia anual en mm (0–1000)",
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

  useEffect(() => { api.cultivoMetricas().then(setM).catch(() => {}); }, []);

  const invalido = (k) => tocado[k] && (v[k] === "" || isNaN(v[k]) || v[k] < MIN[k] || v[k] > MAX[k]);

  const enviar = async (e) => {
    e.preventDefault();
    setTocado(Object.fromEntries(Object.keys(DEF).map((k) => [k, true])));
    if (Object.keys(DEF).some((k) => v[k] === "" || isNaN(v[k]) || v[k] < MIN[k] || v[k] > MAX[k])) {
      const primero = formRef.current.querySelector("input[aria-invalid='true']");
      primero?.focus();
      return;
    }
    setCargando(true); setErr("");
    try {
      const out = await api.cultivoPredecir(v);
      setR(out); setCultivo(out);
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
    <div>
      <h2 className="seccion"><Wheat aria-hidden="true" />1. Recomendación de cultivo</h2>
      <p className="lead">Random Forest (comparado con regresión logística) a partir de suelo y clima.</p>
      <form ref={formRef} onSubmit={enviar} aria-labelledby="t-cultivo" noValidate={false}>
        <h3 id="t-cultivo" className="mono" style={{ display: "none" }}>Formulario de terreno</h3>
        <fieldset>
          <legend>Suelo (análisis de laboratorio o valores de referencia)</legend>
          <div className="grid3">
            {campo("N", "Nitrógeno N")}{campo("P", "Fósforo P")}{campo("K", "Potasio K")}{campo("ph", "pH del suelo")}
          </div>
        </fieldset>
        <fieldset>
          <legend>Clima de tu zona</legend>
          <div className="grid3">
            {campo("temperature", "Temperatura °C")}{campo("humidity", "Humedad %")}{campo("rainfall", "Lluvia anual (mm)")}
          </div>
        </fieldset>
        <button className="btn" type="submit" disabled={cargando}>{cargando ? "Recomendando…" : "Recomendar cultivo"}</button>
      </form>
      {err && <Estado tipo="error" titulo="No se pudo recomendar">{err}</Estado>}
      {r && (
        <Estado tipo={r.advertencia ? "aviso" : "ok"} titulo={<span>Cultivo recomendado: {r.cultivo} <span className="badge">{Math.round(r.confianza * 100)}% confianza</span></span>}>
          <div>Top-3: {r.top3.map((t) => `${t.cultivo} (${Math.round(t.prob * 100)}%)`).join(" · ")}</div>
          {r.advertencia && <p>{r.advertencia}</p>}
          {r.producto_serie
            ? <div>Tiene serie de precios (<b>{r.producto_serie}</b>). Sigue en <VLink to="/precios">Precios</VLink> y <VLink to="/grupos">Grupos</VLink>.</div>
            : <div>Nota: equivale a “{r.producto_equivalente}”, aún sin serie en la demo. Puedes explorar <VLink to="/precios">Precios</VLink> con los 5 productos disponibles.</div>}
        </Estado>
      )}
      {m && (
        <div className="card">
          <h3>📊 Métricas del modelo (test 20%)</h3>
          <div className="grid3">
            <div className="kpi"><div className="n">{m.random_forest.accuracy}</div><div className="l">Accuracy RF</div></div>
            <div className="kpi"><div className="n">{m.random_forest.f1_macro}</div><div className="l">F1 macro RF</div></div>
            <div className="kpi"><div className="n">{m.logistic_regression.accuracy}</div><div className="l">Baseline LogReg</div></div>
          </div>
          <p className="mono">Importancia: {Object.entries(m.importancia_variables).map(([k, x]) => `${k}=${x}`).join(" · ")}</p>
          <p style={{ fontSize: "0.85rem", color: "#6c757d" }}>Train={m.n_train} · Test={m.n_test} · matriz de confusión en models/rf_cultivo.json</p>
        </div>
      )}
    </div>
  );
}
