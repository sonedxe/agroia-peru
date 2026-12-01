import { useEffect, useState } from "react";
import { ArrowRight, Leaf } from "lucide-react";
import {
  ScatterChart, Scatter, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
} from "recharts";
import { api } from "../lib/api";
import { productoDelFlujo, useFlujo } from "../flujoContexto";
import { VLink } from "../lib/Nav";
import Estado from "../lib/Estado";

// Semantic risk colours (green / amber / earthy red), assigned by label, not by position.
const COLOR_RIESGO = { "Riesgo bajo": "#2f6b4f", "Riesgo medio": "#b07d16", "Riesgo alto": "#b4472f" };
const colorDe = (etiqueta) => COLOR_RIESGO[etiqueta] || "#7a7a7a";

const MARGEN = { top: 30, right: 30, left: 30, bottom: 24 };
// Candidate label positions around a dot: offset (dx, dy) of the text baseline and anchor.
const LADOS = [
  [0, -12, "middle"], [0, 22, "middle"], [11, 4, "start"], [-11, 4, "end"],
  [7, -9, "start"], [-7, -9, "end"], [7, 18, "start"], [-7, 18, "end"],
];

// Greedy label placement in pixel space: each label takes the first position that
// does not touch another label, another dot or the chart border. If none is free it
// is hidden (the name stays in the tooltip), so labels never overlap.
function ubicarEtiquetas(puntos, ancho, alto, fs) {
  if (!ancho) return puntos.map((p) => ({ ...p, lado: LADOS[0] }));
  const xs = puntos.map((p) => p.x), ys = puntos.map((p) => p.y);
  const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  const pw = ancho - MARGEN.left - MARGEN.right, ph = alto - MARGEN.top - MARGEN.bottom;
  const px = puntos.map((p) => [MARGEN.left + ((p.x - x0) / (x1 - x0 || 1)) * pw,
    MARGEN.top + ((y1 - p.y) / (y1 - y0 || 1)) * ph]);
  const toca = (a, b) => a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3];
  const puntosCaja = px.map(([x, y]) => [x - 8, y - 8, x + 8, y + 8]);
  const vecinos = (i) => px.filter(([x, y]) => Math.hypot(x - px[i][0], y - px[i][1]) < 60).length;
  const orden = puntos.map((_, i) => i).sort((a, b) => vecinos(b) - vecinos(a));
  const puestas = [], out = puntos.map((p) => ({ ...p }));
  for (const i of orden) {
    const w = puntos[i].producto.length * fs * 0.62;
    let elegido = null;
    for (const lado of LADOS) {
      const [dx, dy, anchor] = lado;
      const x = px[i][0] + dx, y = px[i][1] + dy;
      const izq = anchor === "middle" ? x - w / 2 : anchor === "start" ? x : x - w;
      const caja = [izq, y - fs, izq + w, y + 3];
      const fuera = caja[0] < 0 || caja[2] > ancho || caja[1] < 0 || caja[3] > alto;
      if (!fuera && !puestas.some((c) => toca(c, caja)) && !puntosCaja.some((c, k) => k !== i && toca(c, caja))) {
        elegido = { lado, caja };
        break;
      }
    }
    if (elegido) puestas.push(elegido.caja);
    out[i].lado = elegido ? elegido.lado : null;
  }
  return out;
}

function Punto({ cx, cy, payload, fs }) {
  const lado = payload.lado;
  return (
    <g>
      <circle cx={cx} cy={cy} r={7} fill={payload.color} stroke="#fffdf8" strokeWidth={2} />
      {lado && (
        <text x={cx + lado[0]} y={cy + lado[1]} textAnchor={lado[2]} fontSize={fs} fontWeight="600" fill="#17392b">
          {payload.producto}
        </text>
      )}
    </g>
  );
}

// Width of the chart container, kept up to date with a ResizeObserver.
function useAncho() {
  const [ancho, setAncho] = useState(0);
  const [nodo, setNodo] = useState(null);
  useEffect(() => {
    if (!nodo) return undefined;
    const ro = new ResizeObserver(([e]) => setAncho(Math.round(e.contentRect.width)));
    ro.observe(nodo);
    return () => ro.disconnect();
  }, [nodo]);
  return [setNodo, ancho];
}

export default function Grupos() {
  const [g, setG] = useState(null);
  const [err, setErr] = useState("");
  const [refMapa, anchoMapa] = useAncho();
  const { cultivo } = useFlujo();

  useEffect(() => { api.grupos().then(setG).catch((e) => setErr(e.message)); }, []);

  if (err) {
    return (
      <div className="pagina">
        <header className="cabeza"><h1>¿Qué tan riesgoso es mi producto?</h1></header>
        <Estado tipo="fallo" titulo="No se pudieron cargar los grupos">{err}</Estado>
      </div>
    );
  }
  if (!g) {
    return (
      <div className="pagina">
        <header className="cabeza"><h1>¿Qué tan riesgoso es mi producto?</h1></header>
        <div className="skeleton alto" aria-label="Cargando grupos" />
      </div>
    );
  }

  const miProd = cultivo ? (productoDelFlujo(cultivo) || cultivo.producto_equivalente) : null;
  const miGrupo = miProd
    ? Object.entries(g.detalle).find(([, d]) => d.productos.includes(miProd))
    : null;

  const angosto = anchoMapa > 0 && anchoMapa < 560;
  const altoMapa = angosto ? 380 : 300;
  const fs = angosto ? 11 : 12;
  const puntos = ubicarEtiquetas(Object.entries(g.pca).map(([producto, [x, y]]) => {
    const gid = Object.entries(g.grupos).find(([, ps]) => ps.includes(producto))?.[0];
    return { producto, x, y, color: colorDe(g.detalle[gid]?.etiqueta) };
  }), anchoMapa, altoMapa, fs);
  const ocultos = puntos.filter((p) => !p.lado).length;

  return (
    <div className="pagina">
      <header className="cabeza">
        <h1>¿Qué tan riesgoso es mi producto?</h1>
        <p className="proposito">
          Los productos se agrupan por cómo se mueve su precio durante el año.
          Saber en qué grupo cae el tuyo te dice si conviene vender ya o esperar.
        </p>
      </header>

      {!miProd && (
        <Estado tipo="aviso" titulo="Aún no has elegido un cultivo">
          Ve a <VLink to="/cultivo">Cultivo</VLink> y obtén una recomendación; aquí
          te diremos en qué grupo de riesgo cae.
        </Estado>
      )}

      {miGrupo && (
        <section className="respuesta" aria-live="polite">
          <div className="rotulo">Tu cultivo</div>
          <h2>{miProd}: <span className="destacado">{miGrupo[1].etiqueta.toLowerCase()}</span></h2>
          <p>{miGrupo[1].explicacion}</p>
          <div className="cifras">
            <div><span className="v">{miGrupo[1].variacion_media_pct}%</span><span className="k">Variación típica del precio</span></div>
            <div><span className="v">{miGrupo[1].estacionalidad_pct}%</span><span className="k">Peso de la temporada</span></div>
            <div><span className="v">{miGrupo[1].productos.length}</span><span className="k">Productos en su grupo</span></div>
          </div>
          <div className="acciones">
            <VLink to="/hojas">Revisar una hoja <ArrowRight aria-hidden="true" /></VLink>
          </div>
        </section>
      )}

      <div className="tarjeta">
        <h3>Los {g.orden.length} grupos de comportamiento</h3>
        {g.orden.map((gid) => {
          const d = g.detalle[gid];
          const esMio = miGrupo && miGrupo[0] === gid;
          return (
            <div className="grupo" key={gid}>
              <span className="marca-color" style={{ background: colorDe(d.etiqueta) }} aria-hidden="true" />
              <div>
                <h4>
                  {d.etiqueta}
                  {esMio && <span className="badge" style={{ marginLeft: "0.5rem" }}>tu cultivo</span>}
                </h4>
                <p>{d.explicacion}</p>
                <p className="miembros">
                  {d.productos.join(" · ")}
                  <span className="mi"> · variación {d.variacion_media_pct}% · temporada {d.estacionalidad_pct}%</span>
                </p>
              </div>
            </div>
          );
        })}
      </div>

      <div className="tarjeta">
        <div className="fila-titulo">
          <h3>Mapa de productos parecidos</h3>
          <span className="nota">Cada punto es un producto</span>
        </div>
        <div ref={refMapa}>
        <ResponsiveContainer width="100%" height={altoMapa}>
          <ScatterChart margin={MARGEN}>
            <CartesianGrid stroke="#e6e0cf" strokeDasharray="2 4" />
            <XAxis dataKey="x" type="number" hide domain={["dataMin", "dataMax"]} />
            <YAxis dataKey="y" type="number" hide domain={["dataMin", "dataMax"]} />
            <Tooltip
              content={({ active, payload }) => active && payload?.length ? (
                <div className="tip"><div className="t">{payload[0].payload.producto}</div></div>
              ) : null}
            />
            <Scatter data={puntos} shape={<Punto fs={fs} />} isAnimationActive={false} />
          </ScatterChart>
        </ResponsiveContainer>
        </div>
        {ocultos > 0 && (
          <p style={{ margin: "0.2rem 0 0", fontSize: "0.8rem", color: "var(--tinta-3)" }}>
            {ocultos} {ocultos === 1 ? "nombre no entra" : "nombres no entran"} en esta pantalla: toca un punto para verlo.
          </p>
        )}
        <div style={{ display: "flex", gap: "1.2rem", flexWrap: "wrap", marginTop: "0.4rem" }}>
          {g.orden.map((gid) => (
            <span key={gid} style={{ display: "flex", alignItems: "center", gap: "0.45rem", fontSize: "0.82rem", color: "var(--tinta-2)" }}>
              <span style={{ width: 11, height: 11, borderRadius: "50%", background: colorDe(g.detalle[gid].etiqueta), display: "inline-block" }} aria-hidden="true" />
              {g.detalle[gid].etiqueta}
            </span>
          ))}
        </div>
        <p className="silencio" style={{ marginBottom: 0 }}>
          Los productos que quedan cerca se comportan parecido. La posición es una
          simplificación de cuatro medidas de precio, no una escala de calidad.
        </p>
      </div>

      <details className="tecnico">
        <summary>Para el informe: métricas del agrupamiento</summary>
        <div className="cuerpo">
          <p style={{ color: "var(--tinta-2)" }}>
            Cuatro medidas por producto que no dependen del nivel de precio: cambio mes a
            mes, peso de la temporada (STL), tendencia anual y frecuencia de saltos de ±20%.
            Se comparan K-Means y agrupamiento jerárquico (Ward) para 2 a 6 grupos; se usa
            el de mayor silhouette, descartando grupos de un solo producto y prefiriendo
            menos grupos ante un empate. Precios reales MIDAGRI (SISAP).
          </p>
          <table className="datos">
            <thead><tr><th style={{ textAlign: "left" }}>Indicador</th><th>Valor</th></tr></thead>
            <tbody>
              <tr><td style={{ textAlign: "left" }}>Algoritmo usado</td><td>{g.algoritmo === "jerarquico" ? "Jerárquico (Ward)" : "K-Means"}</td></tr>
              <tr><td style={{ textAlign: "left" }}>Grupos (k)</td><td>{g.k}</td></tr>
              <tr><td style={{ textAlign: "left" }}>Separación entre grupos (silhouette)</td><td>{g.silhouette}</td></tr>
              <tr><td style={{ textAlign: "left" }}>Inercia por k (K-Means)</td><td>{Object.entries(g.codo_inercia).map(([k, v]) => `${k}: ${v}`).join(" · ")}</td></tr>
              {Object.entries(g.comparacion).map(([k, d]) => (
                <tr key={k}>
                  <td style={{ textAlign: "left" }}>Silhouette con k={k}</td>
                  <td>{Object.entries(d).map(([a, v]) => `${a === "jerarquico" ? "jerárquico" : "K-Means"}: ${v ?? "descartado"}`).join(" · ")}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p style={{ fontSize: "0.85rem", color: "var(--tinta-3)", marginBottom: 0 }}>
            "Descartado" significa que esa opción dejaba algún producto solo en su grupo.
          </p>
        </div>
      </details>

      <div className="siguiente">
        <div className="txt"><b>Siguiente paso:</b> revisar si una hoja está sana o enferma.</div>
        <VLink className="btn sec" to="/hojas"><Leaf aria-hidden="true" />Ir a Hojas</VLink>
      </div>
    </div>
  );
}
