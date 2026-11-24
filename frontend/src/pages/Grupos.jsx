import { useEffect, useState } from "react";
import { Layers } from "lucide-react";
import { ScatterChart, Scatter, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, LabelList } from "recharts";
import { api } from "../lib/api";
import { useFlujo } from "../flujo";
import Estado from "../lib/Estado";

const COLORES = ["#2d6a4f", "#8a5a33", "#5d6f65"];

export default function Grupos() {
  const [g, setG] = useState(null);
  const [err, setErr] = useState("");
  const { cultivo } = useFlujo();

  useEffect(() => { api.grupos().then(setG).catch((e) => setErr(e.message)); }, []);

  if (err) return <Estado tipo="error" titulo="No se pudieron cargar los grupos">{err}</Estado>;
  if (!g) return <div><h2 className="seccion"><Layers aria-hidden="true" />3. Grupos por comportamiento de precio</h2><div className="skeleton alto" aria-label="Cargando grupos" /></div>;

  const puntos = Object.entries(g.pca).map(([producto, [x, y]]) => {
    const grupo = Object.entries(g.grupos).find(([, ps]) => ps.includes(producto))?.[0];
    return { producto, x, y, grupo };
  });
  const miProd = cultivo ? (cultivo.producto_serie || cultivo.producto_equivalente) : null;

  return (
    <div>
      <h2 className="seccion"><Layers aria-hidden="true" />3. Grupos por comportamiento de precio</h2>
      <p className="lead">Problema propio, distinto de pronosticar: agrupar productos por volatilidad, estacionalidad y tendencia para hablar de <b>riesgo</b>. K-Means con PCA.</p>
      <div className="card">
        <p style={{ margin: 0 }}>Silhouette <b>{g.silhouette}</b> con k={g.k} · Codo (inercia): {Object.entries(g.codo_inercia).map(([k, v]) => `${k}:${v}`).join(" → ")}</p>
      </div>
      {Object.entries(g.grupos).map(([gid, prods]) => (
        <div className="grupo-fila" key={gid}>
          <span className="punto" style={{ background: COLORES[+gid % COLORES.length] }} aria-hidden="true" />
          <div>
            <b>Grupo {gid}:</b> {prods.join(", ")}
            {miProd && prods.includes(miProd) && <span> · aquí cae <b>{miProd}</b> <span className="badge">tu cultivo</span></span>}
          </div>
        </div>
      ))}
      <div className="card">
        <h3>Mapa de productos parecidos</h3>
        <ResponsiveContainer width="100%" height={340}>
          <ScatterChart>
            <CartesianGrid stroke="#e2ddd0" />
            <XAxis dataKey="x" name="PC1" tick={{ fontSize: 11 }} />
            <YAxis dataKey="y" name="PC2" tick={{ fontSize: 11 }} />
            <Tooltip content={({ active, payload }) => active && payload?.length ? (
              <div className="tip"><div className="t-mes">{payload[0].payload.producto}</div><div>Grupo {payload[0].payload.grupo}</div></div>
            ) : null} />
            <Scatter data={puntos} fill="#2d6a4f">
              <LabelList dataKey="producto" position="top" style={{ fontSize: 12, fontWeight: 700, fill: "#1b4332" }} />
            </Scatter>
          </ScatterChart>
        </ResponsiveContainer>
        <p style={{ fontSize: "0.85rem", color: "var(--gris-verde)" }}>Los productos cercanos se comportan parecido ante el mercado.</p>
      </div>
      <div className="card">
        <h3>Cómo leer tu grupo</h3>
        <ul>
          <li><b>Estable</b> (volatilidad baja): menor riesgo comercial.</li>
          <li><b>Estacional</b> (fuerza estacional alta): conviene vender fuera del pico de oferta.</li>
          <li><b>Volátil o al alza</b>: más riesgo y más oportunidad; seguimiento mensual.</li>
        </ul>
      </div>
    </div>
  );
}
