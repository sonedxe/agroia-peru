import { useEffect, useMemo, useState } from "react";
import { ArrowRight, ChartLine, Layers } from "lucide-react";
import {
  ComposedChart, Area, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
} from "recharts";
import { api } from "../lib/api";
import { useFlujo } from "../flujo";
import { VLink } from "../lib/Nav";
import Estado from "../lib/Estado";

const FALLBACK = ["papa", "arroz", "palta", "cebolla", "tomate"];
const MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "set", "oct", "nov", "dic"];

const corto = (ym) => {
  const [a, m] = ym.split("-");
  return `${MESES[parseInt(m, 10) - 1]} ${a.slice(2)}`;
};

export default function Precios() {
  const { cultivo } = useFlujo();
  const sugerido = cultivo?.producto_serie || "papa";
  const [prods, setProds] = useState(FALLBACK);
  const [producto, setProducto] = useState(sugerido);
  const [manual, setManual] = useState(false);
  const [pasos, setPasos] = useState(6);
  const [datos, setDatos] = useState(null);
  const [met, setMet] = useState(null);
  const [err, setErr] = useState("");
  const [cargando, setCargando] = useState(true);

  useEffect(() => { api.salud().then((s) => setProds(s.productos_con_serie)).catch(() => {}); }, []);
  useEffect(() => { if (!manual) setProducto(sugerido); }, [sugerido, manual]);

  useEffect(() => {
    let vivo = true;
    setErr(""); setDatos(null); setMet(null); setCargando(true);
    Promise.all([api.serie(producto), api.pronosticar(producto, pasos), api.precioMetricas(producto)])
      .then(([s, p, mm]) => {
        if (!vivo) return;
        const hist = s.fechas.map((f, i) => ({ mes: f, historia: s.precios[i] }));
        const pron = p.fechas.map((f, i) => ({
          mes: f, pronostico: p.pronostico[i], banda: [p.ic_inf[i], p.ic_sup[i]],
        }));
        setDatos({ puntos: [...hist, ...pron], tabla: pron });
        setMet(mm);
      })
      .catch((e) => vivo && setErr(e.message))
      .finally(() => vivo && setCargando(false));
    return () => { vivo = false; };
  }, [producto, pasos]);

  const resumen = useMemo(() => {
    if (!datos?.tabla?.length) return null;
    const primero = datos.tabla[0];
    const ultimo = datos.tabla[datos.tabla.length - 1];
    return { primero, ultimo, mes: corto(primero.mes), mesFin: corto(ultimo.mes) };
  }, [datos]);

  const ganaSarima = met ? met.sarima.mae < met.baseline.mae : null;

  return (
    <div className="pagina">
      <header className="cabeza">
        <h1>¿A cuánto voy a vender?</h1>
        <p className="proposito">
          Pronóstico del precio mayorista por kilogramo para los meses siguientes al
          último dato de la serie (octubre 2026), con el rango donde probablemente
          caiga el precio real. La serie histórica 2019–2026 tiene estructura MIDAGRI
          y valores de referencia de los boletines incluidos.
        </p>
        <p style={{ fontSize: "0.88rem", color: "var(--tinta-2)", marginTop: "0.3rem" }}>
          Es precio <b>mayorista de Lima (GMML)</b>, por kilo y sin flete, comisión ni merma:
          lo que te queda en chacra es menor.
        </p>
      </header>

      <div className="grid2">
        <div>
          <label className="campo" htmlFor="sel-producto">Producto</label>
          <select id="sel-producto" name="producto" value={producto}
            onChange={(e) => { setProducto(e.target.value); setManual(true); }}>
            {prods.map((p) => <option key={p} value={p}>{p}</option>)}
          </select>
          {!cultivo && (
            <span className="ayuda">
              No elegiste cultivo: mostramos <b>papa</b> como ejemplo. Puedes cambiarlo arriba.
            </span>
          )}
          {!manual && cultivo?.producto_serie && (
            <span className="ayuda">Elegido por ti en Cultivo: {cultivo.cultivo_es || cultivo.cultivo} (precios de {cultivo.producto_serie}).</span>
          )}
          {manual && cultivo?.producto_serie && producto !== cultivo.producto_serie && (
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
                <span className="v">{met ? `± S/ ${met.sarima.mae.toFixed(2)}` : "—"}</span>
                <span className="k">Error típico del pronóstico por kilo</span>
              </div>
            </div>
            <div className="acciones">
              <VLink to={{ pathname: "/grupos", search: `?producto=${encodeURIComponent(producto)}` }}>Ver el riesgo de {producto} <ArrowRight aria-hidden="true" /></VLink>
            </div>
          </section>

          <div className="tarjeta">
            <div className="fila-titulo">
              <h3>Precio por kilo: historia y pronóstico</h3>
              <span className="nota">Soles por kg · precios de referencia (ver informe §4)</span>
            </div>
            <ResponsiveContainer width="100%" height={300}>
              <ComposedChart data={datos.puntos} margin={{ top: 8, right: 8, left: -12, bottom: 0 }}>
                <CartesianGrid stroke="#e6e0cf" vertical={false} />
                <XAxis dataKey="mes" tickFormatter={corto} tick={{ fontSize: 11, fill: "#5f6f66" }} minTickGap={28} axisLine={{ stroke: "#ded7c5" }} tickLine={false} />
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
                        {p.pronostico != null && <div>Pronóstico: S/ {p.pronostico}</div>}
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
              Línea verde: precios ya ocurridos. Línea punteada: pronóstico. Franja: banda empírica ±1.96·RMSE del test (no es un IC calibrado).
            </p>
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
                    <caption>Error en los últimos 12 meses (menor es mejor)</caption>
                    <thead><tr><th style={{ textAlign: "left" }}>Método</th><th>MAE</th><th>RMSE</th><th>MAPE</th></tr></thead>
                    <tbody>
                      <tr><td style={{ textAlign: "left" }}>Regla simple (mismo mes del año pasado)</td><td>{met.baseline.mae}</td><td>{met.baseline.rmse}</td><td>{met.baseline.mape}%</td></tr>
                      <tr><td style={{ textAlign: "left" }}>SARIMA (usado)</td><td>{met.sarima.mae}</td><td>{met.sarima.rmse}</td><td>{met.sarima.mape}%</td></tr>
                    </tbody>
                  </table>
                  <p style={{ fontSize: "0.85rem", color: "var(--tinta-3)", marginBottom: 0 }}>
                    {ganaSarima
                      ? "SARIMA supera a la regla simple en este producto."
                      : "En este producto la regla simple gana: la serie es estable o tuvo eventos externos. Se reporta tal cual."}
                  </p>
                </>
              )}
            </div>
          </details>
        </>
      )}

      <div className="siguiente">
        <div className="txt"><b>Siguiente paso:</b> ver si el precio de {producto} es estable o riesgoso.</div>
        <VLink className="btn sec" to={{ pathname: "/grupos", search: `?producto=${encodeURIComponent(producto)}` }}><Layers aria-hidden="true" />Ir a Grupos</VLink>
      </div>
    </div>
  );
}
