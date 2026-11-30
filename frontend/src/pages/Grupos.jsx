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

// Labels of points that sit almost on top of a previous one go below the dot.
function conEtiquetasSinChoque(puntos) {
  const xs = puntos.map((p) => p.x), ys = puntos.map((p) => p.y);
  const rx = Math.max(...xs) - Math.min(...xs) || 1, ry = Math.max(...ys) - Math.min(...ys) || 1;
  return puntos.map((p, i) => {
    const vecino = puntos.slice(0, i).find((q) => Math.abs(q.x - p.x) / rx < 0.08 && Math.abs(q.y - p.y) / ry < 0.08);
    return { ...p, abajo: Boolean(vecino) };
  });
}

function Punto({ cx, cy, payload }) {
  return (
    <g>
      <circle cx={cx} cy={cy} r={7} fill={payload.color} stroke="#fffdf8" strokeWidth={2} />
      <text x={cx} y={payload.abajo ? cy + 22 : cy - 12} textAnchor="middle" fontSize="12" fontWeight="600" fill="#17392b">
        {payload.producto}
      </text>
    </g>
  );
}

export default function Grupos() {
  const [g, setG] = useState(null);
  const [err, setErr] = useState("");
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

  const puntos = conEtiquetasSinChoque(Object.entries(g.pca).map(([producto, [x, y]]) => {
    const gid = Object.entries(g.grupos).find(([, ps]) => ps.includes(producto))?.[0];
    return { producto, x, y, color: colorDe(g.detalle[gid]?.etiqueta) };
  }));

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
        <ResponsiveContainer width="100%" height={300}>
          <ScatterChart margin={{ top: 40, right: 40, left: 40, bottom: 28 }}>
            <CartesianGrid stroke="#e6e0cf" strokeDasharray="2 4" />
            <XAxis dataKey="x" type="number" hide />
            <YAxis dataKey="y" type="number" hide />
            <Tooltip
              content={({ active, payload }) => active && payload?.length ? (
                <div className="tip"><div className="t">{payload[0].payload.producto}</div></div>
              ) : null}
            />
            <Scatter data={puntos} shape={<Punto />} isAnimationActive={false} />
          </ScatterChart>
        </ResponsiveContainer>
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
