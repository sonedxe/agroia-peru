import { useState } from "react";
import { FileText, FlaskConical } from "lucide-react";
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
    <div>
      <h2 className="seccion"><FileText aria-hidden="true" />5. Resumen de boletines técnicos</h2>
      <p className="lead">TextRank extractivo (TF-IDF con PageRank). Soporta texto pegado y PDF.</p>
      <div className="cta" style={{ marginTop: 0 }}>
        <button type="button" className="btn fantasma" style={{ marginTop: 0 }} onClick={() => setFuente("texto")} aria-pressed={fuente === "texto"}>Pegar texto</button>
        <button type="button" className="btn fantasma" style={{ marginTop: 0 }} onClick={() => setFuente("pdf")} aria-pressed={fuente === "pdf"}>Subir PDF</button>
        <button type="button" className="btn fantasma" style={{ marginTop: 0 }} onClick={cargarEjemplo}>Ejemplo MIDAGRI</button>
      </div>
      {fuente === "texto" && (
        <>
          <label className="campo" htmlFor="tx-informe">Informe técnico</label>
          <textarea id="tx-informe" name="informe" rows="10" value={texto} onChange={(e) => setTexto(e.target.value)}
            placeholder="Pega aquí el boletín de MIDAGRI/INIA…" />
          <label className="campo" htmlFor="rg-frases">Frases del resumen: {n}</label>
          <input type="range" id="rg-frases" name="frases" min="2" max="8" value={n} onChange={(e) => setN(+e.target.value)} />
          <br />
          <button type="button" className="btn" onClick={resumir} disabled={cargando}>{cargando ? "Resumiendo…" : "Resumir"}</button>
        </>
      )}
      {fuente === "pdf" && (
        <div className="card">
          <label className="campo" htmlFor="pdf-boletin">Boletín en PDF (máx. 15 MB)</label>
          <input id="pdf-boletin" name="pdf" type="file" accept=".pdf" onChange={(e) => subirPdf(e.target.files[0])} />
        </div>
      )}
      {err && <Estado tipo="error" titulo="No se pudo resumir">{err}</Estado>}
      {cargando && <div className="skeleton" aria-label="Resumiendo" />}
      {r && (
        <Estado tipo="ok" titulo={<span>Resumen <span className="badge">{r.n_origen} → {r.n_resumen} frases</span></span>}>
          {r.paginas && <div>Páginas del PDF: {r.paginas}</div>}
          <p>{r.resumen}</p>
          <ul className="frase">{r.frases.map((f, i) => <li key={i}>{f}</li>)}</ul>
        </Estado>
      )}
      <div className="card">
        <h3><FlaskConical aria-hidden="true" style={{ width: 20, verticalAlign: -4 }} /> Evaluación ROUGE-1</h3>
        <label className="campo" htmlFor="tx-ref">Resumen humano (referencia)</label>
        <textarea id="tx-ref" name="referencia" rows="3" value={ref} onChange={(e) => setRef(e.target.value)} />
        <label className="campo" htmlFor="tx-cand">Resumen del sistema</label>
        <textarea id="tx-cand" name="candidato" rows="3" value={cand} onChange={(e) => setCand(e.target.value)} />
        <button type="button" className="btn" onClick={async () => { try { setRouge(await api.rouge(ref, cand)); } catch (e) { setErr(e.message); } }}>Calcular ROUGE-1</button>
        {rouge && <p style={{ fontVariantNumeric: "tabular-nums" }}>F1={rouge.rouge1_f1} · P={rouge.precision} · R={rouge.recall}</p>}
      </div>
    </div>
  );
}
