import { Leaf, BadgeCheck, FlaskConical } from "lucide-react";
import { useEffect, useState } from "react";
import { api } from "../lib/api";
import Estado from "../lib/Estado";

export default function Hojas() {
  const [estado, setEstado] = useState(null);
  const [metricas, setMetricas] = useState(null);
  const [prev, setPrev] = useState(null);
  const [r, setR] = useState(null);
  const [err, setErr] = useState("");
  const [cargando, setCargando] = useState(false);

  useEffect(() => {
    api.hojasEstado().then((e) => {
      setEstado(e);
      if (e.metricas_disponibles) api.hojasMetricas().then(setMetricas).catch(() => {});
    }).catch(() => setEstado({ modo: "desconocido" }));
    return () => { if (prev) URL.revokeObjectURL(prev); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const subir = async (f) => {
    if (!f) return;
    if (prev) URL.revokeObjectURL(prev);
    setPrev(URL.createObjectURL(f));
    setCargando(true); setErr(""); setR(null);
    try { setR(await api.hojas(f)); }
    catch (e) { setErr(e.message); }
    finally { setCargando(false); }
  };

  const esDemo = estado?.modo === "demo_heuristico";

  return (
    <div>
      <h2 className="seccion"><Leaf aria-hidden="true" />4. Detección de enfermedades en hojas</h2>
      <p className="lead">Visión por computador sobre 5 clases foliares. Umbral de confianza 0.70: por debajo, deriva a un técnico.</p>
      {estado?.modo === "sklearn_real" && (
        <Estado tipo="ok" titulo={<span>Modelo real <span className="badge"><BadgeCheck aria-hidden="true" />verificado</span></span>}>
          Clasificador entrenado con fotos reales de PlantVillage. Métricas abajo.
        </Estado>
      )}
      {estado?.modo === "modelo_mobilenetv2" && (
        <Estado tipo="ok" titulo="Modelo real">MobileNetV2 con transferencia de aprendizaje.</Estado>
      )}
      {esDemo && (
        <Estado tipo="aviso" titulo="Modo demo">
          Aún no hay modelo entrenado (ejecuta <span className="mono">scripts/train_hojas.py</span>). Resultado orientativo, no un diagnóstico.
        </Estado>
      )}
      <label className="campo" htmlFor="foto-hoja">Foto de una sola hoja (JPG/PNG/WEBP, máx. 8 MB)</label>
      <input id="foto-hoja" name="foto" type="file" accept="image/jpeg,image/png,image/webp" onChange={(e) => subir(e.target.files[0])} />
      {prev && <div style={{ marginTop: "1rem" }}><img className="vista" src={prev} alt="Hoja subida para análisis" /></div>}
      {cargando && <div className="skeleton" aria-label="Analizando imagen" />}
      {err && <Estado tipo="error" titulo="No se pudo analizar">{err}</Estado>}
      {r && (
        <Estado tipo={r.es_confiable ? "ok" : "aviso"} titulo={<span>{r.clase} <span className="badge">{Math.round(r.confianza * 100)}% confianza</span></span>}>
          <div className="mono">modo: {r.modo}</div>
          {r.top3 && <div>Top-3: {r.top3.map((t) => `${t.clase} (${Math.round(t.prob * 100)}%)`).join(" · ")}</div>}
          {r.advertencia && <p><b>{r.advertencia}</b></p>}
        </Estado>
      )}
      {metricas && (
        <div className="card">
          <h3><FlaskConical aria-hidden="true" style={{ width: 20, verticalAlign: -4 }} /> Métricas del modelo ({metricas.modelo}, prueba 20%)</h3>
          <div className="grid3">
            <div className="kpi"><div className="n">{metricas.accuracy}</div><div className="l">Accuracy</div></div>
            <div className="kpi"><div className="n">{metricas.f1_macro}</div><div className="l">F1 macro</div></div>
            <div className="kpi"><div className="n">{Math.round(metricas.cobertura_umbral_070 * 100)}%</div><div className="l">Casos sobre el umbral 0.70</div></div>
          </div>
          <p style={{ fontSize: "0.85rem", color: "var(--gris-verde)" }}>
            Clases: {metricas.clases.join(" · ")} · Train={metricas.n_train} · Test={metricas.n_test}
          </p>
        </div>
      )}
      <div className="card">
        <p style={{ fontSize: "0.9rem", margin: 0 }}>Limitación: PlantVillage son fotos de laboratorio; con fotos de campo el acierto puede bajar. Nunca apliques agroquímicos solo con este resultado.</p>
      </div>
    </div>
  );
}
