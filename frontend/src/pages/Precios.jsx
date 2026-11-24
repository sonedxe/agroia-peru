import { useEffect, useState } from "react";
import { ChartLine } from "lucide-react";
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from "recharts";
import { api } from "../lib/api";
import { useFlujo } from "../flujo";
import Estado from "../lib/Estado";

const FALLBACK = ["papa", "arroz", "palta", "cebolla", "tomate"];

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
        const pron = p.fechas.map((f, i) => ({ mes: f, pronostico: p.pronostico[i], inf: p.ic_inf[i], sup: p.ic_sup[i] }));
        setDatos({ puntos: [...hist, ...pron], tabla: pron });
        setMet(mm);
      })
      .catch((e) => vivo && setErr(e.message))
      .finally(() => vivo && setCargando(false));
    return () => { vivo = false; };
  }, [producto, pasos]);

  return (
    <div>
      <h2 className="seccion"><ChartLine aria-hidden="true" />2. Pronóstico de precio mayorista</h2>
      <p className="lead">Baseline estacional ingenua → SARIMA, con intervalo de confianza 95%. Estructura MIDAGRI (demo 2019–2024).</p>
      <div className="grid2">
        <div>
          <label className="campo" htmlFor="sel-producto">Producto</label>
          <select id="sel-producto" name="producto" value={producto}
            onChange={(e) => { setProducto(e.target.value); setManual(true); }}>
            {prods.map((p) => <option key={p} value={p}>{p}</option>)}
          </select>
          {manual && cultivo?.producto_serie && producto !== cultivo.producto_serie && (
            <p style={{ fontSize: "0.85rem" }}>Venías de Cultivo → {cultivo.producto_serie}; ahora exploras {producto}.</p>
          )}
          {!manual && cultivo?.producto_serie && (
            <p style={{ fontSize: "0.85rem" }}>Preseleccionado desde tu cultivo: <b>{cultivo.producto_serie}</b>.</p>
          )}
        </div>
        <div>
          <label className="campo" htmlFor="rg-pasos">Meses a pronosticar: {pasos}</label>
          <input type="range" id="rg-pasos" name="pasos" min="3" max="12" value={pasos} onChange={(e) => setPasos(+e.target.value)} />
        </div>
      </div>
      {err && <Estado tipo="error" titulo="No se pudo cargar el pronóstico">{err} <div><button className="btn" onClick={() => setPasos((p) => p)}>Reintentar</button></div></Estado>}
      {cargando && !err && <div className="skeleton alto" aria-label="Cargando pronóstico" />}
      {datos && (
        <div className="card">
          <h3>Precio mensual S/. por kg — {producto}</h3>
          <ResponsiveContainer width="100%" height={320}>
            <LineChart data={datos.puntos} role="img" aria-label={`Gráfico de historia y pronóstico de ${producto}. Los valores están en la tabla siguiente.`}>
              <CartesianGrid stroke="#e2ddd0" strokeDasharray="3 3" />
              <XAxis dataKey="mes" tick={{ fontSize: 11 }} interval={2} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip content={({ active, payload, label }) => active && payload?.length ? (
                <div className="tip"><div className="t-mes">{label}</div>
                  {payload.map((p) => <div key={p.dataKey}>{p.name}: {p.value}</div>)}
                </div>
              ) : null} />
              <Legend />
              <Line type="monotone" dataKey="historia" stroke="#2d6a4f" strokeWidth={2} dot={false} name="historia (S/.)" />
              <Line type="monotone" dataKey="pronostico" stroke="#9c6644" strokeWidth={2} strokeDasharray="6 3" dot={false} name="pronóstico" />
              <Line type="monotone" dataKey="inf" stroke="#adb5bd" strokeWidth={1} dot={false} name="IC95 inf" />
              <Line type="monotone" dataKey="sup" stroke="#adb5bd" strokeWidth={1} dot={false} name="IC95 sup" />
            </LineChart>
          </ResponsiveContainer>
          <table className="datos">
            <caption>Pronóstico con intervalo de confianza 95%</caption>
            <thead><tr><th>Mes</th><th>Pronóstico S/.</th><th>IC inf</th><th>IC sup</th></tr></thead>
            <tbody>
              {datos.tabla.map((t) => <tr key={t.mes}><td>{t.mes}</td><td>{t.pronostico}</td><td>{t.inf}</td><td>{t.sup}</td></tr>)}
            </tbody>
          </table>
        </div>
      )}
      {met && (
        <div className="card">
          <h3>📊 Métricas en tramo de prueba (últimos 12 meses)</h3>
          <div className="grid2">
            <div>Baseline: MAE={met.baseline.mae} · RMSE={met.baseline.rmse} · MAPE={met.baseline.mape}%</div>
            <div><b>SARIMA: MAE={met.sarima.mae} · RMSE={met.sarima.rmse} · MAPE={met.sarima.mape}%</b></div>
          </div>
          <p style={{ fontSize: "0.85rem", color: "#6c757d" }}>
            {met.sarima.mae < met.baseline.mae ? "SARIMA supera a la baseline en este producto." : "La baseline gana en este producto (serie estable o con shocks). Se declara en el informe."}
          </p>
        </div>
      )}
    </div>
  );
}
