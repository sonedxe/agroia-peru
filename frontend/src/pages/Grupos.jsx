import { useEffect, useState } from "react";
import { ScatterChart, Scatter, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, LabelList } from "recharts";
import { api } from "../lib/api";
import { useFlujo } from "../flujo";

const COLORES = ["#2d6a4f", "#9c6644", "#6c757d", "#40916c", "#b08968"];

export default function Grupos() {
  const [g, setG] = useState(null);
  const [err, setErr] = useState("");
  const { cultivo } = useFlujo();

  useEffect(() => { api.grupos().then(setG).catch((e) => setErr(e.message)); }, []);

  if (err) return <div className="error">{err}</div>;
  if (!g) return <p>Cargando grupos…</p>;

  const puntos = Object.entries(g.pca).map(([producto, [x, y]]) => {
    const grupo = Object.entries(g.grupos).find(([, ps]) => ps.includes(producto))?.[0];
    return { producto, x, y, grupo };
  });
  const miProd = cultivo ? (cultivo.producto_serie || cultivo.producto_equivalente) : null;

  return (
    <div>
      <h2 className="seccion">🗂️ 3. Grupos por comportamiento de precio</h2>
      <p className="lead">Problema propio (≠ pronosticar): agrupar productos por volatilidad, estacionalidad y tendencia para hablar de <b>riesgo</b>. K-Means + PCA.</p>
      <div className="card">
        <p>Silhouette: <b>{g.silhouette}</b> · k={g.k} · Codo (inercia): {Object.entries(g.codo_inercia).map(([k, v]) => `${k}:${v}`).join(" → ")}</p>
      </div>
      {Object.entries(g.grupos).map(([gid, prods]) => (
        <div className="resultado-ok" key={gid} style={{ borderLeft: `6px solid ${COLORES[+gid % COLORES.length]}` }}>
          <b>Grupo {gid}:</b> {prods.join(", ")}
          {miProd && prods.includes(miProd) && <span> ← aquí cae <b>{miProd}</b> (tu cultivo) <span className="badge">tu cultivo</span></span>}
        </div>
      ))}
      <div className="card">
        <h3>Mapa PCA (productos parecidos quedan juntos)</h3>
        <ResponsiveContainer width="100%" height={340}>
          <ScatterChart>
            <CartesianGrid />
            <XAxis dataKey="x" name="PC1" tick={{ fontSize: 11 }} />
            <YAxis dataKey="y" name="PC2" tick={{ fontSize: 11 }} />
            <Tooltip cursor={{ strokeDasharray: "3 3" }} />
            <Scatter data={puntos} fill="#2d6a4f">
              <LabelList dataKey="producto" position="top" style={{ fontSize: 12, fontWeight: 700 }} />
            </Scatter>
          </ScatterChart>
        </ResponsiveContainer>
      </div>
      <div className="card">
        <h3>📖 Guía de lectura</h3>
        <ul>
          <li><b>Estable</b> (CV bajo): menor riesgo comercial.</li>
          <li><b>Estacional</b> (fuerza estacional alta): vender fuera del pico de oferta.</li>
          <li><b>Volátil / al alza</b>: más riesgo y oportunidad; seguimiento mensual.</li>
        </ul>
      </div>
    </div>
  );
}
