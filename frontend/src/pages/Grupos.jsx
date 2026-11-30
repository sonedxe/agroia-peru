import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { ArrowRight, Leaf, Layers } from "lucide-react";
import {
  ScatterChart, Scatter, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
} from "recharts";
import { api } from "../lib/api";
import { useFlujo } from "../flujo";
import { VLink } from "../lib/Nav";
import Estado from "../lib/Estado";

const COLORES = ["#2a5c46", "#8a5a33", "#8c9a4e"];

export default function Grupos() {
  const [g, setG] = useState(null);
  const [err, setErr] = useState("");
  const { cultivo } = useFlujo();
  const [params] = useSearchParams();
  const productoUrl = params.get("producto");

  useEffect(() => { api.grupos().then(setG).catch((e) => setErr(e.message)); }, []);

  if (err) {
    return (
      <div className="pagina">
        <header className="cabeza"><h1>¿Qué tan riesgoso es el precio de mi producto?</h1></header>
        <Estado tipo="fallo" titulo="No se pudieron cargar los grupos">{err}</Estado>
        <div style={{ marginTop: "0.8rem" }}>
          <button type="button" className="btn sec" onClick={() => window.location.reload()}>
            Reintentar
          </button>
        </div>
      </div>
    );
  }
  if (!g) {
    return (
      <div className="pagina">
        <header className="cabeza"><h1>¿Qué tan riesgoso es el precio de mi producto?</h1></header>
        <div className="skeleton alto" aria-label="Cargando grupos" />
      </div>
    );
  }

  const miProd = cultivo ? (cultivo.producto_serie || cultivo.producto_equivalente) : null;
  // ?producto=… (llegado desde Precios) tiene prioridad para el foco;
  // el cultivo propio se mantiene aparte como referencia.
  const todosProductos = g ? Object.values(g.grupos).flat() : [];
  const productoValido = productoUrl && todosProductos.includes(productoUrl) ? productoUrl : null;
  const productoFoco = productoValido || miProd;
  const esDeCultivo = productoFoco != null && productoFoco === miProd;
  const miGrupo = productoFoco
    ? Object.entries(g.detalle).find(([, d]) => d.productos.includes(productoFoco))
    : null;

  const puntos = Object.entries(g.pca).map(([producto, [x, y]]) => {
    const gid = Object.entries(g.grupos).find(([, ps]) => ps.includes(producto))?.[0];
    const idx = g.orden.indexOf(gid);
    return { producto, x, y, color: COLORES[idx % COLORES.length], esFoco: producto === productoFoco };
  });

  const Punto = ({ cx, cy, payload }) => (
    <g>
      <circle cx={cx} cy={cy} r={payload.esFoco ? 10 : 7} fill={payload.color} stroke="#fffdf8" strokeWidth={payload.esFoco ? 3 : 2} />
      <text x={cx} y={cy - 14} textAnchor="middle" fontSize="12" fontWeight={payload.esFoco ? "800" : "600"} fill="#17392b">
        {payload.producto}
      </text>
    </g>
  );

  return (
    <div className="pagina">
      <header className="cabeza">
        <h1>¿Qué tan riesgoso es el precio de mi producto?</h1>
        <p className="proposito">
          Los productos se agrupan por cómo se mueve su precio durante el año.
          Saber en qué grupo cae el tuyo te dice si conviene vender ya o esperar.
        </p>
      </header>

      {!productoFoco && (
        <Estado tipo="aviso" titulo="Aún no has elegido un cultivo">
          Ve a <VLink to="/cultivo">Cultivo</VLink> y obtén una recomendación; aquí
          te diremos en qué grupo de riesgo cae.
        </Estado>
      )}

      {productoValido && miProd && miProd !== productoValido && (
        <p className="ayuda" role="status">
          Estás viendo <b>{productoValido}</b> (tu cultivo {cultivo?.cultivo_es || miProd} usa precios de {miProd}).
        </p>
      )}

      {miGrupo && (
        <section className="respuesta" aria-live="polite">
          <div className="rotulo">Precio analizado: {productoFoco}</div>
          <h2 style={{ textTransform: "capitalize" }}>
            {productoFoco}:{" "}
            <span className="destacado">
              {(g.por_producto?.[productoFoco]?.nivel || miGrupo[1].etiqueta).toLowerCase()}
            </span>
          </h2>
          <p style={{ fontSize: "0.9rem", color: "#cfe3d5", marginTop: "0.1rem" }}>
            Riesgo de precio (no de plagas ni clima). Grupo de comportamiento: {miGrupo[1].etiqueta.toLowerCase()}.
          </p>
          {cultivo && (cultivo.cultivo_es || "").toLowerCase() !== (productoFoco || "").toLowerCase() && (
            <p style={{ fontSize: "0.88rem", color: "#e6f0e8" }}>
              Tu cultivo es <b>{cultivo.cultivo_es || cultivo.cultivo}</b>
              {cultivo.aptitud_peru?.nivel === "no-apto"
                ? " (no se cultiva en el Perú): este riesgo es el de papa como referencia de precio, no una orden de siembra."
                : ` (usamos ${productoFoco} como referencia de precio).`}
            </p>
          )}
          <p>{miGrupo[1].explicacion}</p>
          {g.por_producto?.[productoFoco] && (
            <div style={{ background: "rgba(255,255,255,0.08)", border: "1px solid rgba(255,255,255,0.25)", borderRadius: "0.6rem", padding: "0.9rem 1rem", marginTop: "0.7rem" }}>
              <div style={{ fontWeight: 800, letterSpacing: "0.06em", fontSize: "0.78rem", textTransform: "uppercase", marginBottom: "0.35rem" }}>
                Qué hacer
              </div>
              <p style={{ margin: "0 0 0.35rem", color: "#fff" }}>
                {g.por_producto[productoFoco].accion}
              </p>
              <p style={{ margin: 0, fontSize: "0.88rem", color: "#d8e8dd" }}>
                {g.por_producto[productoFoco].ventana}{" "}
                {g.por_producto[productoFoco].peor_caida_desde && (
                  <>Su peor caída fue {Math.abs(g.por_producto[productoFoco].peor_caida_pct)}% entre {g.por_producto[productoFoco].peor_caida_desde.slice(0, 7)} y {g.por_producto[productoFoco].peor_caida_hasta.slice(0, 7)}.</>
                )}
              </p>
            </div>
          )}
          <div className="cifras">
            <div><span className="v">{miGrupo[1].variacion_media_pct}%</span><span className="k">Varía de un mes a otro (promedio)</span></div>
            <div><span className="v">{miGrupo[1].estacionalidad_pct}%</span><span className="k">De esa variación, cuánta es por temporada</span></div>
            <div><span className="v">{miGrupo[1].productos.length}</span><span className="k">Productos parecidos en su grupo</span></div>
          </div>
          <div className="acciones">
            <VLink to="/hojas">Revisar una hoja <ArrowRight aria-hidden="true" /></VLink>
          </div>
        </section>
      )}

      <div className="tarjeta">
        <h3>Los {g.orden.length} grupos de comportamiento</h3>
        {g.orden.map((gid, i) => {
          const d = g.detalle[gid];
          const esFoco = miGrupo && miGrupo[0] === gid;
          return (
            <div className="grupo" key={gid}>
              <span className="marca-color" style={{ background: COLORES[i % COLORES.length] }} aria-hidden="true" />
              <div>
                <h4>
                  {d.etiqueta}
                  {esFoco && (
                    <span className="badge" style={{ marginLeft: "0.5rem" }}>
                      {productoValido && !esDeCultivo ? "estás viendo" : "tu cultivo"}
                    </span>
                  )}
                </h4>
                <p>{d.explicacion}</p>
                <p className="miembros">
                  {d.productos.map((p, j) => (
                    <span key={p}>
                      {j > 0 && " · "}
                      {p === productoFoco ? <b>{p}</b> : p}
                    </span>
                  ))}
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
          <ScatterChart margin={{ top: 40, right: 40, left: 40, bottom: 28 }} role="img" aria-label={`Mapa de productos parecidos por comportamiento de precio. ${g.orden.map((gid) => `${gid}: ${g.detalle[gid].etiqueta} (${g.detalle[gid].productos.join(", ")})`).join(". ")}`}>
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
          {g.orden.map((gid, i) => (
            <span key={gid} style={{ display: "flex", alignItems: "center", gap: "0.45rem", fontSize: "0.82rem", color: "var(--tinta-2)" }}>
              <span style={{ width: 11, height: 11, borderRadius: "50%", background: COLORES[i % COLORES.length], display: "inline-block" }} aria-hidden="true" />
              {gid}: {g.detalle[gid].etiqueta}
            </span>
          ))}
        </div>
        <ul className="silencio" style={{ marginBottom: 0, paddingLeft: "1.1rem" }}>
          {g.orden.map((gid) => (
            <li key={gid}>Grupo {gid} — {g.detalle[gid].etiqueta}: {g.detalle[gid].productos.join(", ")}.</li>
          ))}
        </ul>
        <p className="silencio" style={{ marginBottom: 0 }}>
          Los productos que quedan cerca se comportan parecido. La posición es una
          simplificación de seis medidas de precio, no una escala de calidad.
        </p>
        <table className="datos" style={{ marginTop: "1rem" }}>
          <caption>Grupos y sus productos</caption>
          <thead><tr><th style={{ textAlign: "left" }}>Grupo</th><th style={{ textAlign: "left" }}>Etiqueta</th><th style={{ textAlign: "left" }}>Productos</th><th>Variación</th></tr></thead>
          <tbody>
            {g.orden.map((gid) => (
              <tr key={gid}>
                <td style={{ textAlign: "left" }}>{gid}</td>
                <td style={{ textAlign: "left" }}>
                  {g.detalle[gid].etiqueta}
                  {miGrupo && miGrupo[0] === gid && (
                    <span className="badge" style={{ marginLeft: "0.5rem" }}>
                      {productoValido && !esDeCultivo ? "estás viendo" : "tu cultivo"}
                    </span>
                  )}
                </td>
                <td style={{ textAlign: "left" }}>{g.detalle[gid].productos.join(" · ")}</td>
                <td>{g.detalle[gid].variacion_media_pct}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <details className="tecnico">
        <summary>Para el informe: métricas del agrupamiento</summary>
        <div className="cuerpo">
          <p style={{ color: "var(--tinta-2)" }}>
            K-Means sobre seis medidas por producto (media, dispersión, variación,
            tendencia, fuerza de temporada y crecimiento anual), con reducción a dos
            dimensiones para el mapa.
          </p>
          <table className="datos">
            <thead><tr><th style={{ textAlign: "left" }}>Indicador</th><th>Valor</th></tr></thead>
            <tbody>
              <tr><td style={{ textAlign: "left" }}>Grupos (k)</td><td>{g.k}</td></tr>
              <tr><td style={{ textAlign: "left" }}>Separación entre grupos (silhouette)</td><td>{g.silhouette}</td></tr>
              <tr><td style={{ textAlign: "left" }}>Inercia por k</td><td>{Object.entries(g.codo_inercia).map(([k, v]) => `${k}: ${v}`).join(" · ")}</td></tr>
              <tr><td style={{ textAlign: "left" }}>Estabilidad ARI (bootstrap 50)</td><td>{g.estabilidad_ari_bootstrap50 ?? "—"} (mín. {g.estabilidad_ari_min ?? "—"})</td></tr>
            </tbody>
          </table>
          <p style={{ fontSize: "0.85rem", color: "var(--tinta-3)", marginBottom: 0 }}>
            Agrupamiento descriptivo sobre 15 productos: separación moderada y
            estabilidad limitada (el mínimo ARI puede bajar a 0.30). No es una
            probabilidad de riesgo ni una validación agronómica.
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
