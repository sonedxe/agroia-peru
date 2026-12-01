import { useEffect, useMemo, useState } from "react";
import { ArrowRight, Layers } from "lucide-react";
import {
  ComposedChart, Area, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
} from "recharts";
import { api } from "../lib/api";
import { productoDelFlujo, useFlujo } from "../flujoContexto";
import { VLink } from "../lib/Nav";
import Estado from "../lib/Estado";

const FALLBACK = ["papa", "arroz", "palta", "cebolla", "tomate"];
const NOMBRE_MODELO = {
  baseline: "Regla simple (mismo mes del año pasado)",
  sarima: "SARIMA",
  holt_winters: "Holt-Winters",
  sarimax_nino: "SARIMAX + El Niño costero",
};
const MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "set", "oct", "nov", "dic"];

const MESES_LARGOS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
  "setiembre", "octubre", "noviembre", "diciembre"];

// "2026-11" -> "nov 2026" (axis, table) and "noviembre de 2026" (sentences).
// The full year avoids reading "nov 26" as a day of the month.
const corto = (ym) => {
  const [a, m] = ym.split("-");
  return `${MESES[parseInt(m, 10) - 1]} ${a}`;
};
const largo = (ym) => {
  const [a, m] = ym.split("-");
  return `${MESES_LARGOS[parseInt(m, 10) - 1]} de ${a}`;
};

export default function Precios() {
  const { cultivo } = useFlujo();
  const delFlujo = productoDelFlujo(cultivo);
  const sugerido = delFlujo || "papa";
  const [prods, setProds] = useState(FALLBACK);
  const [elegido, setElegido] = useState(null); // product picked by hand (null = follow the flow)
  const producto = elegido ?? sugerido;
  const manual = elegido !== null;
  const [pasos, setPasos] = useState(6);
  // Result of the last request, tagged with the (producto, pasos) it belongs to.
  const [res, setRes] = useState(null);
  const clave = `${producto}|${pasos}`;
  const actual = res?.clave === clave ? res : null;
  const cargando = actual === null;
  const datos = actual?.datos ?? null;
  const met = actual?.met ?? null;
  const err = actual?.err ?? "";

  useEffect(() => { api.salud().then((s) => setProds(s.productos_con_serie)).catch(() => {}); }, []);

  useEffect(() => {
    let vivo = true;
    Promise.all([api.serie(producto), api.pronosticar(producto, pasos), api.precioMetricas(producto)])
      .then(([s, p, mm]) => {
        if (!vivo) return;
        const hist = s.fechas.map((f, i) => ({ mes: f, historia: s.precios[i] }));
        // Bridge: the forecast line starts at the last observed price (no visual gap).
        const ultimo = hist[hist.length - 1];
        if (ultimo) Object.assign(ultimo, { pronostico: ultimo.historia, puente: true });
        const pron = p.fechas.map((f, i) => ({
          mes: f, pronostico: p.pronostico[i], banda: [p.ic_inf[i], p.ic_sup[i]],
        }));
        setRes({ clave: `${producto}|${pasos}`, datos: { puntos: [...hist, ...pron], tabla: pron, enso: p.enso }, met: mm, err: "" });
      })
      .catch((e) => vivo && setRes({ clave: `${producto}|${pasos}`, datos: null, met: null, err: e.message }));
    return () => { vivo = false; };
  }, [producto, pasos]);

  const resumen = useMemo(() => {
    if (!datos?.tabla?.length) return null;
    const primero = datos.tabla[0];
    const ultimo = datos.tabla[datos.tabla.length - 1];
    return { primero, ultimo, mes: largo(primero.mes), mesFin: largo(ultimo.mes) };
  }, [datos]);

  const usado = met?.modelo;

  return (
    <div className="pagina">
      <header className="cabeza">
        <h1>¿A cuánto voy a vender?</h1>
        <p className="proposito">
          Pronóstico del precio mayorista por kilogramo para los próximos meses,
          con el rango donde probablemente caiga el precio real.
        </p>
      </header>

      <div className="grid2">
        <div>
          <label className="campo" htmlFor="sel-producto">Producto</label>
          <select id="sel-producto" name="producto" value={producto}
            onChange={(e) => setElegido(e.target.value)}>
            {prods.map((p) => <option key={p} value={p}>{p}</option>)}
          </select>
          {!manual && delFlujo && (
            <span className="ayuda">
              {cultivo.producto_serie
                ? `Elegido por ti en Cultivo: ${delFlujo}.`
                : `Alternativa con precio a tu cultivo (${cultivo.nombre || cultivo.cultivo}): ${delFlujo}.`}
            </span>
          )}
          {manual && delFlujo && producto !== delFlujo && (
            <span className="ayuda">Estás explorando otro producto distinto al de tu cultivo.</span>
          )}
        </div>
        <div>
          <label className="campo" htmlFor="rg-pasos">¿Cuántos meses adelante? <b>{pasos}</b></label>
          <input type="range" id="rg-pasos" name="pasos" min="3" max="12" value={pasos} onChange={(e) => setPasos(+e.target.value)} />
          <span className="ayuda">Más meses significa más incertidumbre: el rango se ensancha.</span>
        </div>
      </div>

      {err && <Estado tipo="fallo" titulo="No se pudo cargar el pronóstico">{err}</Estado>}
      {cargando && !err && <div className="skeleton alto" aria-label="Cargando pronóstico" />}

      {datos && resumen && (
        <>
          <section className="respuesta" aria-live="polite">
            <div className="rotulo">Pronóstico · {producto}</div>
            <h2>
              Entre <span className="destacado">S/ {resumen.primero.banda[0].toFixed(2)}</span> y{" "}
              <span className="destacado">S/ {resumen.primero.banda[1].toFixed(2)}</span> el kilo en {resumen.mes}
            </h2>
            <p>
              El punto medio del pronóstico es <b>S/ {resumen.primero.pronostico.toFixed(2)}</b>.
              El rango se amplía hasta S/ {resumen.ultimo.banda[0].toFixed(2)} – S/ {resumen.ultimo.banda[1].toFixed(2)} en {resumen.mesFin}.
            </p>
            <div className="cifras">
              <div><span className="v">S/ {resumen.primero.pronostico.toFixed(2)}</span><span className="k">Precio más probable · {resumen.mes}</span></div>
              <div><span className="v">S/ {resumen.ultimo.pronostico.toFixed(2)}</span><span className="k">Proyectado a {resumen.mesFin}</span></div>
              <div>
                <span className="v">{met ? `${met[usado].mape}%` : "—"}</span>
                <span className="k">Error promedio del modelo en la prueba</span>
              </div>
            </div>
            {datos.enso?.fuera_de_rango && (
              <Estado tipo="aviso" titulo="El Niño fuera de lo conocido">
                Este pronóstico usa la temperatura del mar frente a la costa de {datos.enso.lag_meses} meses antes. Ahora su
                anomalía llega a +{Math.max(...datos.enso.anomalia).toFixed(1)} °C, más que todo lo visto al entrenar
                (hasta {datos.enso.max_entrenamiento.toFixed(1)} °C). Por eso su efecto se limita al máximo conocido, y aun así
                la cifra es menos fiable que en un año normal.
              </Estado>
            )}
            <div className="acciones">
              <VLink to="/grupos">Ver el riesgo de {producto} <ArrowRight aria-hidden="true" /></VLink>
            </div>
          </section>

          <div className="tarjeta">
            <div className="fila-titulo">
              <h3>Precio por kilo: historia y pronóstico</h3>
              <span className="nota">Soles por kg · MIDAGRI (SISAP), mercados mayoristas de Lima</span>
            </div>
            <ResponsiveContainer width="100%" height={300}>
              <ComposedChart data={datos.puntos} margin={{ top: 8, right: 8, left: -12, bottom: 0 }}>
                <CartesianGrid stroke="#e6e0cf" vertical={false} />
                <XAxis dataKey="mes" tickFormatter={corto} tick={{ fontSize: 11, fill: "#5f6f66" }} interval="preserveStartEnd" minTickGap={28} axisLine={{ stroke: "#ded7c5" }} tickLine={false} />
                <YAxis tick={{ fontSize: 11, fill: "#5f6f66" }} axisLine={false} tickLine={false} domain={["auto", "auto"]} />
                <Tooltip
                  labelFormatter={corto}
                  content={({ active, payload, label }) => {
                    if (!active || !payload?.length) return null;
                    const p = payload[0].payload;
                    return (
                      <div className="tip">
                        <div className="t">{corto(label)}</div>
                        {p.historia != null && <div>Precio observado: S/ {p.historia}</div>}
                        {p.pronostico != null && !p.puente && <div>Pronóstico: S/ {p.pronostico}</div>}
                        {p.banda && <div>Rango probable: S/ {p.banda[0]} – {p.banda[1]}</div>}
                      </div>
                    );
                  }}
                />
                <Area type="monotone" dataKey="banda" stroke="none" fill="#cfe3d5" fillOpacity={0.8} isAnimationActive={false} name="Rango probable" />
                <Line type="monotone" dataKey="historia" stroke="#2a5c46" strokeWidth={2.2} dot={false} name="Precio observado" isAnimationActive={false} />
                <Line type="monotone" dataKey="pronostico" stroke="#8a5a33" strokeWidth={2.2} strokeDasharray="5 4" dot={false} name="Pronóstico" isAnimationActive={false} />
              </ComposedChart>
            </ResponsiveContainer>
            <p className="silencio" style={{ marginBottom: 0 }}>
              Línea verde: precios ya ocurridos. Línea punteada: pronóstico. Franja: rango probable (95%).
            </p>
            {met?.modelo === "baseline" && (
              <p className="silencio" style={{ marginBottom: 0 }}>
                En {producto} el método que menos se equivocó es repetir el precio del mismo mes del año
                pasado. Por eso el pronóstico puede saltar respecto del último mes observado: sigue la
                temporada, no la tendencia reciente.
              </p>
            )}
          </div>

          <details className="tecnico">
            <summary>Para el informe: métricas y tabla del pronóstico</summary>
            <div className="cuerpo">
              <table className="datos">
                <caption>Pronóstico con rango probable al 95%</caption>
                <thead><tr><th>Mes</th><th>Pronóstico S/.</th><th>Mínimo</th><th>Máximo</th></tr></thead>
                <tbody>
                  {datos.tabla.map((t) => (
                    <tr key={t.mes}><td>{corto(t.mes)}</td><td>{t.pronostico}</td><td>{t.banda[0]}</td><td>{t.banda[1]}</td></tr>
                  ))}
                </tbody>
              </table>
              {met && (
                <>
                  <table className="datos" style={{ marginTop: "1rem" }}>
                    <caption>
                      Error al pronosticar {met.evaluacion.horizonte} meses, repetido desde {met.evaluacion.origenes} fechas
                      entre {met.evaluacion.desde.slice(0, 7)} y {met.evaluacion.hasta.slice(0, 7)} (menor es mejor)
                      {met.evaluacion.seleccion && `; el modelo se eligió con meses anteriores (${met.evaluacion.seleccion.desde.slice(0, 7)} a ${met.evaluacion.seleccion.hasta.slice(0, 7)}), así esta cifra no es optimista`}
                    </caption>
                    <thead><tr><th style={{ textAlign: "left" }}>Método</th><th>MAE</th><th>RMSE</th><th>MAPE</th></tr></thead>
                    <tbody>
                      {Object.entries(NOMBRE_MODELO).map(([k, nombre]) => (
                        <tr key={k} style={k === usado ? { fontWeight: 600 } : undefined}>
                          <td style={{ textAlign: "left" }}>{nombre}{k === usado ? " (usado)" : ""}</td>
                          {met[k]
                            ? <><td>{met[k].mae}</td><td>{met[k].rmse}</td><td>{met[k].mape}%</td></>
                            : <td colSpan={3}>no se pudo ajustar</td>}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  <p style={{ fontSize: "0.85rem", color: "var(--tinta-3)", marginBottom: 0 }}>
                    {usado === "baseline"
                      ? "En este producto la regla simple gana: la serie es estable o tuvo eventos externos. Se reporta tal cual."
                      : `${NOMBRE_MODELO[usado]} es el que menos se equivocó en este producto, por eso se usa.`}
                    {" "}El modelo con El Niño suma la temperatura del mar frente a la costa (índice Niño 1+2 de NOAA)
                    de seis meses antes, que ya se conoce al momento de pronosticar.
                  </p>
                </>
              )}
            </div>
          </details>
        </>
      )}

      <div className="siguiente">
        <div className="txt"><b>Siguiente paso:</b> ver si el precio de {producto} es estable o riesgoso.</div>
        <VLink className="btn sec" to="/grupos"><Layers aria-hidden="true" />Ir a Grupos</VLink>
      </div>
    </div>
  );
}
