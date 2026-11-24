import { useState } from "react";
import { FileText, Upload } from "lucide-react";
import { api } from "../lib/api";
import Estado from "../lib/Estado";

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

  const cargarEjemplo = async () => {
    try { const e = await api.ejemplo(); setTexto(e.texto); setFuente("texto"); }
    catch (ex) { setErr(ex.message); }
  };

  const resumir = async () => {
    if (!texto.trim()) { setErr("Pega o carga un texto primero."); return; }
    setCargando(true); setErr(""); setR(null);
    try { setR(await api.resumir(texto, n)); }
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
        <h1>¿Qué dice el boletín?</h1>
        <p className="proposito">
          Pega un informe de MIDAGRI o sube el PDF, y quédate solo con las frases
          que importan. El resumen no inventa: recorta lo que ya está escrito.
        </p>
      </header>

      <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", marginBottom: "1rem" }}>
        <button type="button" className="btn sec" aria-pressed={fuente === "texto"} onClick={() => setFuente("texto")}>Pegar texto</button>
        <button type="button" className="btn sec" aria-pressed={fuente === "pdf"} onClick={() => setFuente("pdf")}>Subir PDF</button>
        <button type="button" className="btn sec" onClick={cargarEjemplo}>Usar el boletín de ejemplo</button>
      </div>

      {fuente === "texto" && (
        <>
          <label className="campo" htmlFor="tx-informe">Texto del informe</label>
          <textarea id="tx-informe" name="informe" rows="7" value={texto}
            onChange={(e) => setTexto(e.target.value)}
            placeholder="Pega aquí el boletín de MIDAGRI o INIA…" />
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
          <div className="rotulo">Resumen · {r.n_origen} frases originales</div>
          <h2>Lo esencial, en {r.n_resumen} frases</h2>
          <ul className="frase" style={{ color: "#e6f0e8", fontSize: "1.02rem", lineHeight: 1.7 }}>
            {r.frases.map((f, i) => <li key={i}>{f}</li>)}
          </ul>
          <div className="cifras">
            <div><span className="v">{r.n_origen}</span><span className="k">Frases en el documento</span></div>
            <div><span className="v">{r.n_resumen}</span><span className="k">Frases en el resumen</span></div>
            <div><span className="v">{Math.round((r.n_resumen / r.n_origen) * 100)}%</span><span className="k">Del texto original conservado</span></div>
          </div>
        </section>
      )}

      <details className="tecnico">
        <summary>Para el informe: evaluación ROUGE-1</summary>
        <div className="cuerpo">
          <p style={{ color: "var(--tinta-2)" }}>
            Compara el resumen del sistema con un resumen hecho a mano. ROUGE-1 mide
            cuántas palabras coinciden.
          </p>
          <label className="campo" htmlFor="tx-ref">Resumen humano (referencia)</label>
          <textarea id="tx-ref" name="referencia" rows="3" value={ref} onChange={(e) => setRef(e.target.value)} />
          <label className="campo" htmlFor="tx-cand">Resumen del sistema</label>
          <textarea id="tx-cand" name="candidato" rows="3" value={cand} onChange={(e) => setCand(e.target.value)} />
          <button type="button" className="btn" onClick={async () => {
            try { setRouge(await api.rouge(ref, cand)); } catch (e) { setErr(e.message); }
          }}>Calcular ROUGE-1</button>
          {rouge && (
            <table className="datos" style={{ marginTop: "1rem" }}>
              <thead><tr><th style={{ textAlign: "left" }}>Medida</th><th>Valor</th></tr></thead>
              <tbody>
                <tr><td style={{ textAlign: "left" }}>F1 (equilibrio)</td><td>{rouge.rouge1_f1}</td></tr>
                <tr><td style={{ textAlign: "left" }}>Precisión</td><td>{rouge.precision}</td></tr>
                <tr><td style={{ textAlign: "left" }}>Cobertura</td><td>{rouge.recall}</td></tr>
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
