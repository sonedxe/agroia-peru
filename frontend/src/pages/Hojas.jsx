import { useEffect, useState } from "react";
import { ArrowRight, FileText, Leaf, Upload } from "lucide-react";
import { api } from "../lib/api";
import { VLink } from "../lib/Nav";
import Estado from "../lib/Estado";

const QUE_HACER = {
  "Tomate sano": "No se ve enfermedad en la foto. Mantén el riego y la ventilación, y revisa las hojas nuevas cada semana.",
  "Tomate tizon temprano": "Coincide con tizón temprano. Lleva una muestra a tu agencia agraria antes de aplicar nada: el tratamiento depende de la etapa del cultivo.",
  "Papa tizon tardio": "Coincide con tizón tardío, que avanza rápido con humedad alta. Separa las plantas afectadas y consulta a un técnico el mismo día.",
  "Maiz roya comun": "Coincide con roya común. Revisa si hay pústulas en las hojas bajas y consulta el umbral de daño antes de fumigar.",
  "Uva podredumbre negra": "Coincide con podredumbre negra. Retira los racimos afectados y consulta el manejo permitido en tu zona.",
};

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
  }, []);

  useEffect(() => () => { if (prev) URL.revokeObjectURL(prev); }, [prev]);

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
    <div className="pagina">
      <header className="cabeza">
        <h1>¿Qué le pasa a mi planta?</h1>
        <p className="proposito">
          Sube una foto clara de una sola hoja. El sistema compara lo que ve con
          5 enfermedades conocidas y te dice cuánto confía en el resultado.
        </p>
      </header>

      {esDemo && (
        <Estado tipo="aviso" titulo="Modo demostración">
          Todavía no hay modelo entrenado en este equipo (se genera con{" "}
          <span className="mono">scripts/train_hojas.py</span>). El resultado es
          orientativo y no debe usarse como diagnóstico.
        </Estado>
      )}

      <div className="tarjeta">
        <label className="campo" htmlFor="foto-hoja">
          <Upload aria-hidden="true" size={16} style={{ verticalAlign: -3, marginRight: 6 }} />
          Foto de la hoja (JPG, PNG o WEBP · máximo 8 MB)
        </label>
        <input id="foto-hoja" name="foto" type="file" accept="image/jpeg,image/png,image/webp"
          onChange={(e) => subir(e.target.files[0])} />
        <span className="ayuda">
          Que se vea una sola hoja, con luz natural y sin sombras fuertes.
        </span>
      </div>

      {prev && (
        <div className="tarjeta" style={{ display: "flex", gap: "1.2rem", flexWrap: "wrap", alignItems: "flex-start" }}>
          <img className="vista" src={prev} alt="Hoja que subiste para analizar" />
          <div style={{ flex: 1, minWidth: "240px" }}>
            {cargando && <p className="silencio">Analizando la imagen…</p>}
            {err && <Estado tipo="fallo" titulo="No se pudo analizar">{err}</Estado>}
            {r && (
              <>
                <div className="rotulo" style={{ color: "var(--tinta-3)", fontSize: "0.72rem", letterSpacing: "0.14em", textTransform: "uppercase", fontWeight: 700 }}>
                  Resultado
                </div>
                <h2 style={{ fontFamily: "var(--display)", fontSize: "1.7rem", color: "var(--verde-950)", marginTop: "0.3rem" }}>
                  {r.clase}
                </h2>
                <p style={{ color: "var(--tinta-2)", marginTop: "0.4rem" }}>
                  Confianza {Math.round(r.confianza * 100)}%.
                  {r.es_confiable
                    ? " El modelo está seguro de esta categoría."
                    : " Por debajo del 70% no lo tomamos como diagnóstico: consulta a un técnico."}
                </p>
                <p style={{ marginTop: "0.7rem" }}>{QUE_HACER[r.clase] || "Consulta a un técnico agrícola antes de tomar una decisión."}</p>
                <p className="silencio" style={{ marginTop: "0.6rem" }}>
                  Otras posibilidades: {r.top3.slice(1).map((t) => `${t.clase} (${Math.round(t.prob * 100)}%)`).join(" · ")}
                </p>
              </>
            )}
          </div>
        </div>
      )}

      <div className="tarjeta">
        <h3>Cómo leer el resultado</h3>
        <ul style={{ margin: 0, paddingLeft: "1.1rem", color: "var(--tinta-2)" }}>
          <li><b>Confianza alta (70% o más):</b> la imagen se parece mucho a esa categoría en las fotos de entrenamiento.</li>
          <li><b>Confianza baja:</b> la foto no se parece lo suficiente a ninguna; puede ser otra enfermedad, una plaga o una foto con poca luz.</li>
          <li>Las fotos de entrenamiento son de laboratorio. En campo, con fondo y luz reales, el acierto baja.</li>
        </ul>
      </div>

      {metricas && (
        <details className="tecnico">
          <summary>Para el informe: métricas del modelo</summary>
          <div className="cuerpo">
            <p style={{ color: "var(--tinta-2)" }}>
              Clasificador {metricas.modelo} entrenado con fotos reales de PlantVillage
              (5 clases, 300 imágenes por clase, partición 80/20).
            </p>
            <table className="datos">
              <thead><tr><th style={{ textAlign: "left" }}>Indicador</th><th>Valor</th></tr></thead>
              <tbody>
                <tr><td style={{ textAlign: "left" }}>Aciertos (accuracy)</td><td>{metricas.accuracy}</td></tr>
                <tr><td style={{ textAlign: "left" }}>F1 macro</td><td>{metricas.f1_macro}</td></tr>
                <tr><td style={{ textAlign: "left" }}>Casos con confianza ≥ 0.70</td><td>{Math.round(metricas.cobertura_umbral_070 * 100)}%</td></tr>
                <tr><td style={{ textAlign: "left" }}>Entrenamiento / prueba</td><td>{metricas.n_train} / {metricas.n_test}</td></tr>
              </tbody>
            </table>
            <p style={{ fontSize: "0.85rem", color: "var(--tinta-3)", marginBottom: 0 }}>
              Clases: {metricas.clases.join(" · ")}. Matriz de confusión en{" "}
              <span className="mono">models/hojas_sklearn.json</span>.
            </p>
          </div>
        </details>
      )}

      <div className="siguiente">
        <div className="txt"><b>Siguiente paso:</b> sacar lo esencial de un boletín técnico.</div>
        <VLink className="btn sec" to="/resumen"><FileText aria-hidden="true" />Ir a Resumen</VLink>
      </div>
    </div>
  );
}
