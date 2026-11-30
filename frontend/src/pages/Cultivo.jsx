import { useEffect, useMemo, useRef, useState } from "react";
import { ArrowRight, ChartLine, MapPin, SlidersHorizontal, Wheat } from "lucide-react";
import { api } from "../lib/api";
import { useFlujo } from "../flujoContexto";
import { VLink } from "../lib/Nav";
import Estado from "../lib/Estado";

// Default district for the demo: Puno, Puno, Puno (papa and quinua; papa has Lima prices).
const DISTRITO_DEFECTO = "210101";
const MANUAL_DEF = { altitud: 3800, temp_media: 8, lluvia_anual: 700, region_natural: "sierra", riego: false };
const MANUAL_MIN = { altitud: 0, temp_media: -20, lluvia_anual: 0 };
const MANUAL_MAX = { altitud: 7000, temp_media: 40, lluvia_anual: 12000 };
const NOMBRE_VARIABLE = {
  altitud: "altitud", temp_media: "temperatura media", temp_max_calido: "temperatura máxima",
  temp_min_frio: "temperatura mínima", lluvia_anual: "lluvia anual", lluvia_mes_seco: "lluvia del mes seco",
  estacionalidad_lluvia: "estacionalidad de la lluvia", riego_pct: "riego", costa: "costa", sierra: "sierra", selva: "selva",
};
const NOMBRE_MODELO = {
  bosque_distrito: "Random Forest · por distrito",
  logistica_distrito: "Regresión logística · por distrito",
  bosque_manual: "Random Forest · condiciones a mano",
  logistica_manual: "Regresión logística · condiciones a mano",
  frecuencia_region: "Referencia: lo más común en tu región natural",
  frecuencia_global: "Referencia: lo más común en todo el Perú",
};
const pct = (x) => `${Math.round(x * 100)}%`;

export default function Cultivo() {
  const [modo, setModo] = useState("distrito");
  const [distritos, setDistritos] = useState([]);
  const [sel, setSel] = useState({ dep: "", prov: "", ubigeo: DISTRITO_DEFECTO });
  const [man, setMan] = useState(MANUAL_DEF);
  const [r, setR] = useState(null);
  const [m, setM] = useState(null);
  const [err, setErr] = useState("");
  const [cargando, setCargando] = useState(false);
  const { setCultivo } = useFlujo();
  const respRef = useRef(null);

  useEffect(() => {
    api.cultivoMetricas().then(setM).catch(() => {});
    api.cultivoDistritos().then((d) => {
      setDistritos(d);
      const def = d.find((x) => x.ubigeo === DISTRITO_DEFECTO);
      if (def) setSel({ dep: def.departamento, prov: def.provincia, ubigeo: def.ubigeo });
    }).catch((e) => setErr(e.message));
  }, []);

  const deps = useMemo(() => [...new Set(distritos.map((d) => d.departamento))], [distritos]);
  const provs = useMemo(() => [...new Set(distritos.filter((d) => d.departamento === sel.dep).map((d) => d.provincia))], [distritos, sel.dep]);
  const dists = useMemo(() => distritos.filter((d) => d.departamento === sel.dep && d.provincia === sel.prov), [distritos, sel.dep, sel.prov]);

  const elegirDep = (dep) => {
    const prov = distritos.find((d) => d.departamento === dep)?.provincia || "";
    const ub = distritos.find((d) => d.departamento === dep && d.provincia === prov)?.ubigeo || "";
    setSel({ dep, prov, ubigeo: ub });
  };
  const elegirProv = (prov) => {
    const ub = distritos.find((d) => d.departamento === sel.dep && d.provincia === prov)?.ubigeo || "";
    setSel({ ...sel, prov, ubigeo: ub });
  };
  const manualInvalido = (k) => man[k] === "" || isNaN(man[k]) || man[k] < MANUAL_MIN[k] || man[k] > MANUAL_MAX[k];

  const enviar = async (e) => {
    e.preventDefault();
    if (modo === "distrito" && !sel.ubigeo) return;
    if (modo === "manual" && Object.keys(MANUAL_MIN).some(manualInvalido)) return;
    setCargando(true); setErr("");
    try {
      const out = await api.cultivoPredecir(modo === "distrito" ? { ubigeo: sel.ubigeo } : man);
      setR(out); setCultivo(out);
      setTimeout(() => respRef.current?.focus(), 60);
    } catch (ex) { setErr(ex.message); } finally { setCargando(false); }
  };

  const numero = (k, etiqueta, ayuda) => (
    <div key={k}>
      <label className="campo" htmlFor={`in-${k}`}>{etiqueta}</label>
      <input type="number" id={`in-${k}`} name={k} step="any" min={MANUAL_MIN[k]} max={MANUAL_MAX[k]}
        value={man[k]} required aria-invalid={manualInvalido(k) ? "true" : undefined}
        onChange={(e) => setMan({ ...man, [k]: e.target.value === "" ? "" : parseFloat(e.target.value) })} />
      <span className="ayuda">{ayuda}</span>
      {manualInvalido(k) && <span className="error-linea" role="alert">Debe estar entre {MANUAL_MIN[k]} y {MANUAL_MAX[k]}.</span>}
    </div>
  );

  // Out-of-range values or a combination unlike any real district: percentages are not reliable.
  const noFiable = Boolean(r && (r.fuera_de_rango?.length || r.atipica));

  return (
    <div className="pagina">
      <header className="cabeza">
        <h1>¿Qué me conviene sembrar?</h1>
        <p className="proposito">
          Te mostramos qué cultivos son importantes en zonas del Perú con condiciones como las
          tuyas, según lo que los productores realmente cosechan (Encuesta Nacional Agropecuaria, INEI).
        </p>
      </header>

      <div className="acciones" role="group" aria-label="Cómo quieres describir tu zona" style={{ marginBottom: "0.8rem" }}>
        <button type="button" className={modo === "distrito" ? "btn" : "btn sec"} aria-pressed={modo === "distrito"}
          onClick={() => setModo("distrito")}><MapPin aria-hidden="true" />Elegir mi distrito</button>
        <button type="button" className={modo === "manual" ? "btn" : "btn sec"} aria-pressed={modo === "manual"}
          onClick={() => setModo("manual")}><SlidersHorizontal aria-hidden="true" />Ingresar condiciones a mano</button>
      </div>

      <form onSubmit={enviar} aria-label="Datos de tu zona">
        {modo === "distrito" ? (
          <fieldset>
            <legend>Tu distrito</legend>
            <div className="grid3">
              <div>
                <label className="campo" htmlFor="sel-dep">Departamento</label>
                <select id="sel-dep" value={sel.dep} onChange={(e) => elegirDep(e.target.value)}>
                  {deps.map((d) => <option key={d} value={d}>{d}</option>)}
                </select>
              </div>
              <div>
                <label className="campo" htmlFor="sel-prov">Provincia</label>
                <select id="sel-prov" value={sel.prov} onChange={(e) => elegirProv(e.target.value)}>
                  {provs.map((p) => <option key={p} value={p}>{p}</option>)}
                </select>
              </div>
              <div>
                <label className="campo" htmlFor="sel-dist">Distrito</label>
                <select id="sel-dist" value={sel.ubigeo} onChange={(e) => setSel({ ...sel, ubigeo: e.target.value })}>
                  {dists.map((d) => <option key={d.ubigeo} value={d.ubigeo}>{d.distrito}</option>)}
                </select>
              </div>
            </div>
            <span className="ayuda">Usamos la altitud y el clima del distrito (WorldClim) y cuánto se riega ahí (ENA 2019, 2022 y 2024).</span>
          </fieldset>
        ) : (
          <fieldset>
            <legend>Condiciones de tu zona</legend>
            <div className="grid3">
              {numero("altitud", "Altitud (m s. n. m.)", "De 0 en la costa a más de 4000 en el altiplano.")}
              {numero("temp_media", "Temperatura media anual (°C)", "Promedio del año en tu zona.")}
              {numero("lluvia_anual", "Lluvia al año (mm)", "Total anual; en la costa puede ser casi 0.")}
            </div>
            <div className="grid3">
              <div>
                <label className="campo" htmlFor="sel-region">Región natural</label>
                <select id="sel-region" value={man.region_natural} onChange={(e) => setMan({ ...man, region_natural: e.target.value })}>
                  <option value="costa">Costa</option><option value="sierra">Sierra</option><option value="selva">Selva</option>
                </select>
              </div>
              <div>
                <label className="campo" htmlFor="in-riego">
                  <input type="checkbox" id="in-riego" checked={man.riego} onChange={(e) => setMan({ ...man, riego: e.target.checked })} />
                  {" "}Mi parcela tiene riego
                </label>
                <span className="ayuda">Sin marcar: depende de la lluvia (secano).</span>
              </div>
            </div>
          </fieldset>
        )}
        <button className="btn" type="submit" disabled={cargando}>
          <Wheat aria-hidden="true" />{cargando ? "Calculando…" : "Ver mi recomendación"}
        </button>
      </form>

      {err && <Estado tipo="fallo" titulo="No se pudo calcular">{err}</Estado>}
      {cargando && <div className="skeleton alto" aria-label="Calculando recomendación" />}

      {r && (
        <section className="respuesta" ref={respRef} tabIndex="-1" aria-live="polite">
          <div className="rotulo">Recomendación{r.distrito ? ` · ${r.distrito.distrito}, ${r.distrito.departamento}` : ""}</div>
          <h2>Te conviene sembrar <span className="destacado">{r.nombre}</span></h2>
          {r.advertencia && (
            <p className="aviso-modelo" role="note" style={{ fontSize: "0.9rem", color: "#f2d48a" }}>{r.advertencia}</p>
          )}
          <p>
            {noFiable
              ? "Como estas condiciones están fuera de lo que el modelo conoce, sus porcentajes no son fiables: confirma con tu técnico o tu agencia agraria."
              : `En zonas del Perú con estas condiciones, ${r.nombre} es uno de los cultivos principales con una probabilidad de ${pct(r.confianza)}.`}
          </p>
          <div className="cifras">
            {r.top3.map((t, i) => (
              <div key={t.cultivo}>
                <span className="v">{noFiable ? "No fiable" : pct(t.prob)}</span>
                <span className="k">{["Primera", "Segunda", "Tercera"][i]} opción: {t.nombre}</span>
              </div>
            ))}
          </div>
          {r.observado && (
            <p style={{ fontSize: "0.88rem", color: "#b9d6c5" }}>
              <b>Lo que se cosecha en {r.distrito.distrito}</b> (promedio de {r.distrito.n_anios} {r.distrito.n_anios === 1 ? "encuesta" : "encuestas"} ENA, 2019–2024):{" "}
              {r.observado.length ? r.observado.map((o) => `${o.nombre} ${pct(o.share)}`).join(" · ") : "sin cultivos principales registrados"}.
              {" "}Altitud {Math.round(r.distrito.altitud)} m · {r.distrito.temp_media} °C · {Math.round(r.distrito.lluvia_anual)} mm/año · riego en {pct(r.distrito.riego_pct)} de parcelas.
            </p>
          )}
          {r.producto_serie ? (
            <div className="acciones">
              <VLink to="/precios">Ver a cuánto se vende <ArrowRight aria-hidden="true" /></VLink>
              <VLink to="/grupos" className="sec">Ver si es riesgoso</VLink>
            </div>
          ) : (
            <>
              <p style={{ fontSize: "0.88rem", color: "#b9d6c5" }}>
                No hay precios mayoristas en Lima para {r.nombre || r.cultivo}.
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

      {m?.validacion_cruzada && m?.modelos && (
        <details className="tecnico">
          <summary>Para el informe: métricas del modelo</summary>
          <div className="cuerpo">
            <p style={{ color: "var(--tinta-2)" }}>
              Datos reales del Perú: {m.n_distritos} distritos de la Encuesta Nacional Agropecuaria 2019, 2022 y 2024 (INEI),
              con altitud y clima (WorldClim). Un cultivo es «principal» si ocupa al menos {pct(m.umbral_share)} del
              área cosechada de cultivos alimenticios y comerciales. Para no inflar las cifras, departamentos enteros
              ({m.departamentos_prueba.join(", ")}) se reservan para la prueba, y el modelo se elige con validación
              cruzada agrupada por departamento. Métrica: el cultivo principal del distrito está entre los 3 recomendados.
            </p>
            <table className="datos">
              <thead><tr><th style={{ textAlign: "left" }}>Modelo</th><th>Acierto top-3 validación</th><th>Acierto top-3 prueba</th><th>PR-AUC prueba</th></tr></thead>
              <tbody>
                {Object.entries(NOMBRE_MODELO).map(([k, nombre]) => m.validacion_cruzada[k] && (
                  <tr key={k} style={Object.values(m.modelos).includes(k) ? { fontWeight: 600 } : undefined}>
                    <td style={{ textAlign: "left" }}>{nombre}{Object.values(m.modelos).includes(k) ? " (usado)" : ""}</td>
                    <td>{pct(m.validacion_cruzada[k].acierto_top3)}</td>
                    <td>{pct(m.prueba[k].acierto_top3)}</td>
                    <td>{m.prueba[k].pr_auc_macro}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p style={{ fontSize: "0.85rem", color: "var(--tinta-3)", marginBottom: 0 }}>
              {m.clases.length} cultivos. Variables que más pesan: {Object.entries(m.importancia_variables).sort((a, b) => b[1] - a[1]).slice(0, 3).map(([k, x]) => `${NOMBRE_VARIABLE[k] || k} ${x}`).join(", ")}.
              Detalle en <span className="mono">models/cultivo_peru.json</span>.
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
