import { useState } from "react";
import { api } from "../lib/api";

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
      <h2 className="seccion">📝 5. Resumen de boletines técnicos</h2>
      <p className="lead">TextRank extractivo (TF-IDF + PageRank). Soporta texto pegado y PDF.</p>
      <div>
        <button className="btn" style={{ marginRight: "0.5rem" }} onClick={() => setFuente("texto")}>Pegar texto</button>
        <button className="btn" style={{ marginRight: "0.5rem" }} onClick={() => setFuente("pdf")}>Subir PDF</button>
        <button className="btn" onClick={cargarEjemplo}>Ejemplo MIDAGRI</button>
      </div>
      {fuente === "texto" && (
        <>
          <label className="campo">Informe técnico</label>
          <textarea rows="10" value={texto} onChange={(e) => setTexto(e.target.value)}
            placeholder="Pega aquí el boletín de MIDAGRI/INIA…" />
          <label className="campo">N° de frases: {n}</label>
          <input type="range" min="2" max="8" value={n} onChange={(e) => setN(+e.target.value)} />
          <br />
          <button className="btn" onClick={resumir} disabled={cargando}>{cargando ? "Resumiendo…" : "Resumir"}</button>
        </>
      )}
      {fuente === "pdf" && (
        <div className="card">
          <input type="file" accept=".pdf" onChange={(e) => subirPdf(e.target.files[0])} />
        </div>
      )}
      {err && <div className="error">{err}</div>}
      {r && (
        <div className="resultado-ok">
          <h3 style={{ margin: "0 0 0.4rem" }}>Resumen <span className="badge">{r.n_origen} → {r.n_resumen} frases</span></h3>
          {r.paginas && <div>Páginas del PDF: {r.paginas}</div>}
          <p>{r.resumen}</p>
          <ul className="frase">{r.frases.map((f, i) => <li key={i}>{f}</li>)}</ul>
        </div>
      )}
      <div className="card">
        <h3>📊 Evaluación ROUGE-1</h3>
        <label className="campo">Resumen humano (referencia)</label>
        <textarea rows="3" value={ref} onChange={(e) => setRef(e.target.value)} />
        <label className="campo">Resumen del sistema</label>
        <textarea rows="3" value={cand} onChange={(e) => setCand(e.target.value)} />
        <button className="btn" onClick={async () => setRouge(await api.rouge(ref, cand))}>Calcular ROUGE-1</button>
        {rouge && <p className="mono">F1={rouge.rouge1_f1} · P={rouge.precision} · R={rouge.recall}</p>}
      </div>
    </div>
  );
}
