import { useEffect, useState } from "react";
import { api } from "../lib/api";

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
      <h2 className="seccion">🍃 4. Detección de enfermedades en hojas</h2>
      <p className="lead">Visión por computador sobre 5 clases foliares. Umbral de confianza 0.70: por debajo, deriva a un técnico.</p>
      {estado?.modo === "sklearn_real" && (
        <div className="resultado-ok"><span className="badge">modelo real</span> Clasificador entrenado con fotos reales de PlantVillage. Ver métricas abajo.</div>
      )}
      {estado?.modo === "modelo_mobilenetv2" && (
        <div className="resultado-ok"><span className="badge">modelo real</span> MobileNetV2 con transferencia de aprendizaje.</div>
      )}
      {esDemo && (
        <div className="resultado-warn" role="note">
          <span className="badge demo">MODO DEMO</span> Aún no hay modelo entrenado
          (ejecuta <span className="mono">scripts/train_hojas.py</span>). Resultado orientativo, no un diagnóstico.
        </div>
      )}
      <label className="campo" htmlFor="foto-hoja">Foto de una sola hoja (JPG/PNG/WEBP, máx. 8 MB)</label>
      <input id="foto-hoja" name="foto" type="file" accept="image/jpeg,image/png,image/webp" onChange={(e) => subir(e.target.files[0])} />
      {prev && <div style={{ marginTop: "1rem" }}><img className="vista" src={prev} alt="Hoja subida para análisis" /></div>}
      {cargando && <div className="skeleton" aria-label="Analizando imagen" />}
      {err && <div className="error" role="alert">{err}</div>}
      {r && (
        <div className={r.es_confiable ? "resultado-ok" : "resultado-warn"} role="status">
          <h3 style={{ margin: "0 0 0.4rem" }}>{r.clase} <span className="badge">{Math.round(r.confianza * 100)}% confianza</span></h3>
          <div className="mono">modo: {r.modo}</div>
          {r.top3 && <div>Top-3: {r.top3.map((t) => `${t.clase} (${Math.round(t.prob * 100)}%)`).join(" · ")}</div>}
          {r.advertencia && <p><b>{r.advertencia}</b></p>}
        </div>
      )}
      {metricas && (
        <div className="card">
          <h3>📊 Métricas del modelo ({metricas.modelo}, test 20%)</h3>
          <div className="grid3">
            <div className="kpi"><div className="n">{metricas.accuracy}</div><div className="l">Accuracy</div></div>
            <div className="kpi"><div className="n">{metricas.f1_macro}</div><div className="l">F1 macro</div></div>
            <div className="kpi"><div className="n">{Math.round(metricas.cobertura_umbral_070 * 100)}%</div><div className="l">Casos sobre umbral 0.70</div></div>
          </div>
          <p style={{ fontSize: "0.85rem", color: "#6c757d" }}>
            Clases: {metricas.clases.join(" · ")} · Train={metricas.n_train} · Test={metricas.n_test} ·
            Features: {metricas.features}
          </p>
        </div>
      )}
      <div className="card">
        <p style={{ fontSize: "0.9rem" }}>Limitación: PlantVillage son fotos de laboratorio; con fotos de campo el acierto puede bajar. Nunca apliques agroquímicos solo con este resultado.</p>
      </div>
    </div>
  );
}
