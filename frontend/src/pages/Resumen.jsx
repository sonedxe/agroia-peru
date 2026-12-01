import { useEffect, useState } from "react";
import { FileText, Upload } from "lucide-react";
import { api } from "../lib/api";
import Estado from "../lib/Estado";

const NOMBRE_METODO = {
  primeras: "Primeras frases del texto",
  textrank: "TextRank",
  textrank_mmr: "TextRank + MMR (sin frases repetidas)",
};

const frases = (n) => `${n} ${n === 1 ? "frase" : "frases"}`;

export default function Resumen() {
  const [fuente, setFuente] = useState("texto");
  const [texto, setTexto] = useState("");
  const [n, setN] = useState(3);
  const [r, setR] = useState(null);
  const [err, setErr] = useState("");
  const [cargando, setCargando] = useState(false);
  const [ref, setRef] = useState("");
  const [cand, setCand] = useState("");
  const [rouge, setRouge] = useState(null);
  const [cita, setCita] = useState(null);
  const [met, setMet] = useState(null);

  useEffect(() => { api.resumenMetricas().then(setMet).catch(() => {}); }, []);

  const cargarEjemplo = async () => {
    try {
      const e = await api.ejemplo();
      setTexto(e.texto); setFuente("texto"); setCita(e.fuente); setRouge(null); setR(null);
      if (e.resumen_autores) setRef(e.resumen_autores);
    } catch (ex) { setErr(ex.message); }
  };

  const resumir = async () => {
    if (!texto.trim()) { setErr("Pega o carga un texto primero."); return; }
    setCargando(true); setErr(""); setR(null);
    try { const out = await api.resumir(texto, n); setR(out); setCand(out.resumen); setRouge(null); }
    catch (e) { setErr(e.message); }
    finally { setCargando(false); }
  };

  const subirPdf = async (f) => {
    if (!f) return;
    setCargando(true); setErr(""); setR(null);
    try { setR(await api.resumirPdf(f, 5)); }
    catch (e) { setErr(e.message); }
    finally { setCargando(false); }
  };

  return (
    <div className="pagina">
      <header className="cabeza">
        <h1>¿Qué dice el informe?</h1>
        <p className="proposito">
          Pega un informe técnico, un boletín o un artículo (o sube el PDF) y quédate con las
          frases que importan. El resumen no inventa: elige frases que ya están escritas.
        </p>
      </header>

      <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", marginBottom: "1rem" }}>
        <button type="button" className="btn sec" aria-pressed={fuente === "texto"} onClick={() => setFuente("texto")}>Pegar texto</button>
        <button type="button" className="btn sec" aria-pressed={fuente === "pdf"} onClick={() => setFuente("pdf")}>Subir PDF</button>
        <button type="button" className="btn sec" onClick={cargarEjemplo}>Usar un artículo real de ejemplo</button>
      </div>

      {fuente === "texto" && (
        <>
          <label className="campo" htmlFor="tx-informe">Texto del informe</label>
          <textarea id="tx-informe" name="informe" rows="7" value={texto}
            onChange={(e) => setTexto(e.target.value)}
            placeholder="Pega aquí el boletín de MIDAGRI o INIA, o un artículo técnico…" />
          {cita && (
            <span className="ayuda">
              Ejemplo: «{cita.titulo}» ({cita.revista}, {cita.anio}). Licencia {cita.licencia}.{" "}
              <a href={cita.url} target="_blank" rel="noreferrer">Ver artículo original</a>.
            </span>
          )}
          <label className="campo" htmlFor="rg-frases">¿Cuántas frases quieres? <b>{n}</b></label>
          <input type="range" id="rg-frases" name="frases" min="2" max="8" value={n} onChange={(e) => setN(+e.target.value)} />
          <div>
            <button type="button" className="btn" onClick={resumir} disabled={cargando}>
              <FileText aria-hidden="true" />{cargando ? "Resumiendo…" : "Resumir"}
            </button>
          </div>
        </>
      )}

      {fuente === "pdf" && (
        <div className="tarjeta">
          <label className="campo" htmlFor="pdf-boletin">
            <Upload aria-hidden="true" size={16} style={{ verticalAlign: -3, marginRight: 6 }} />
            Boletín en PDF (máximo 15 MB)
          </label>
          <input id="pdf-boletin" name="pdf" type="file" accept=".pdf"
            onChange={(e) => subirPdf(e.target.files[0])} />
          <span className="ayuda">Si el PDF es una foto escaneada sin texto, no se puede leer.</span>
        </div>
      )}

      {err && <Estado tipo="fallo" titulo="No se pudo resumir">{err}</Estado>}
      {cargando && fuente === "pdf" && <div className="skeleton" aria-label="Resumiendo PDF" />}

      {r && (
        <section className="respuesta" aria-live="polite">
          <div className="rotulo">Resumen · {NOMBRE_METODO[r.metodo] || r.metodo} · {frases(r.n_origen)} {r.n_origen === 1 ? "original" : "originales"}</div>
          <h2>Lo esencial, en {frases(r.n_resumen)}</h2>
          <ul className="frase" style={{ color: "#e6f0e8", fontSize: "1.02rem", lineHeight: 1.7 }}>
            {r.frases.map((f, i) => <li key={i}>{f}</li>)}
          </ul>
          <div className="cifras">
            <div><span className="v">{r.n_origen}</span><span className="k">Frases en el documento</span></div>
            <div><span className="v">{r.n_resumen}</span><span className="k">Frases en el resumen</span></div>
            <div><span className="v">{r.n_origen ? `${Math.round((r.n_resumen / r.n_origen) * 100)}%` : "—"}</span><span className="k">Del texto original conservado</span></div>
          </div>
          {ref && cita && (
            <div className="acciones">
              <button type="button" className="btn sec" onClick={async () => {
                try { setRouge(await api.rouge(ref, r.resumen)); } catch (e) { setErr(e.message); }
              }}>Comparar con el resumen de los autores</button>
            </div>
          )}
          {rouge && cita && (
            <p style={{ fontSize: "0.88rem", color: "#b9d6c5" }}>
              Coincidencia con el resumen que escribieron los autores: ROUGE-1 {rouge.rouge1_f1} ·
              ROUGE-2 {rouge.rouge2_f1} · ROUGE-L {rouge.rougeL_f1} (de 0 a 1; más es mejor).
            </p>
          )}
        </section>
      )}

      {met?.seleccion && (
        <details className="tecnico">
          <summary>Para el informe: evaluación con artículos reales</summary>
          <div className="cuerpo">
            <p style={{ color: "var(--tinta-2)" }}>
              {met.n_documentos} artículos de {met.fuente}. Cada resumen tiene tantas frases como el
              de los autores. El método se elige con {met.n_seleccion} artículos y se reporta con otros {met.n_reporte}.
            </p>
            <table className="datos">
              <thead><tr><th style={{ textAlign: "left" }}>Método</th><th>ROUGE-1</th><th>ROUGE-2</th><th>ROUGE-L</th></tr></thead>
              <tbody>
                {Object.entries(NOMBRE_METODO).map(([k, nombre]) => met.reporte[k] && (
                  <tr key={k} style={k === met.metodo ? { fontWeight: 600 } : undefined}>
                    <td style={{ textAlign: "left" }}>{nombre}{k === met.metodo ? " (usado)" : ""}</td>
                    <td>{met.reporte[k].rouge1_f1}</td><td>{met.reporte[k].rouge2_f1}</td><td>{met.reporte[k].rougeL_f1}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p style={{ fontSize: "0.85rem", color: "var(--tinta-3)", marginBottom: 0 }}>
              Valores en los artículos de reporte (F1 sobre palabras de contenido, sin tildes ni palabras vacías).
            </p>
          </div>
        </details>
      )}

      <details className="tecnico">
        <summary>Calcular ROUGE con tu propio resumen</summary>
        <div className="cuerpo">
          <p style={{ color: "var(--tinta-2)" }}>
            Compara el resumen del sistema con un resumen hecho a mano. ROUGE-1 cuenta palabras
            en común, ROUGE-2 pares de palabras seguidas y ROUGE-L la secuencia común más larga.
          </p>
          <label className="campo" htmlFor="tx-ref">Resumen humano (referencia)</label>
          <textarea id="tx-ref" name="referencia" rows="3" value={ref} onChange={(e) => setRef(e.target.value)} />
          <label className="campo" htmlFor="tx-cand">Resumen del sistema</label>
          <textarea id="tx-cand" name="candidato" rows="3" value={cand} onChange={(e) => setCand(e.target.value)} />
          <button type="button" className="btn" disabled={!ref.trim() || !cand.trim()} onClick={async () => {
            try { setRouge(await api.rouge(ref, cand)); } catch (e) { setErr(e.message); }
          }}>Calcular ROUGE</button>
          {(!ref.trim() || !cand.trim()) && <span className="ayuda">Escribe los dos resúmenes para compararlos.</span>}
          {rouge && (
            <table className="datos" style={{ marginTop: "1rem" }}>
              <thead><tr><th style={{ textAlign: "left" }}>Medida</th><th>Valor</th></tr></thead>
              <tbody>
                <tr><td style={{ textAlign: "left" }}>ROUGE-1 F1</td><td>{rouge.rouge1_f1}</td></tr>
                <tr><td style={{ textAlign: "left" }}>ROUGE-2 F1</td><td>{rouge.rouge2_f1}</td></tr>
                <tr><td style={{ textAlign: "left" }}>ROUGE-L F1</td><td>{rouge.rougeL_f1}</td></tr>
                <tr><td style={{ textAlign: "left" }}>Precisión (ROUGE-1)</td><td>{rouge.precision}</td></tr>
                <tr><td style={{ textAlign: "left" }}>Cobertura (ROUGE-1)</td><td>{rouge.recall}</td></tr>
              </tbody>
            </table>
          )}
        </div>
      </details>

      <div className="siguiente">
        <div className="txt"><b>Terminaste el recorrido.</b> Puedes volver a tu terreno con otra condición y comparar.</div>
        <a className="btn sec" href="/cultivo">Empezar de nuevo</a>
      </div>
    </div>
  );
}
