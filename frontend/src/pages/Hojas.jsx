import { useEffect, useRef, useState } from "react";
import { ArrowRight, FileText, Leaf, Upload } from "lucide-react";
import { api } from "../lib/api";
import { useFlujo } from "../flujo";
import { VLink } from "../lib/Nav";
import Estado from "../lib/Estado";

const esSana = (c) => /sano|sana/i.test(c || "");
const esOtra = (c) => /otra hoja|no cubierta/i.test(c || "");

const NOMBRE = {
  "No es una hoja": "No parece una hoja",
  "Otra hoja (no cubierta)": "Cultivo o enfermedad no cubierta",
  "Papa tizon temprano": "Papa: tizón temprano",
  "Papa tizon tardio": "Papa: tizón tardío",
  "Papa sana": "Papa sana",
  "Maiz roya comun": "Maíz: roya común",
  "Maiz tizon norte": "Maíz: tizón del norte",
  "Maiz mancha gris": "Maíz: mancha gris",
  "Maiz sano": "Maíz sano",
  "Manzana sarna": "Manzana: sarna",
  "Manzana podredumbre negra": "Manzana: podredumbre negra",
  "Manzana roya cedar": "Manzana: roya cedar",
  "Manzana sana": "Manzana sana",
  "Uva podredumbre negra": "Uva: podredumbre negra",
  "Uva esca": "Uva: esca",
  "Uva tizon de hoja": "Uva: tizón de hoja",
  "Uva sana": "Uva sana",
  "Tomate mancha bacteriana": "Tomate: mancha bacteriana",
  "Tomate tizon temprano": "Tomate: tizón temprano",
  "Tomate tizon tardio": "Tomate: tizón tardío",
  "Tomate moho de hoja": "Tomate: moho de hoja",
  "Tomate septoriosis": "Tomate: septoriosis",
  "Tomate arana roja": "Tomate: araña roja",
  "Tomate mancha diana": "Tomate: mancha diana",
  "Tomate virus amarillo": "Tomate: virus del amarillamiento",
  "Tomate mosaico": "Tomate: mosaico",
  "Tomate sano": "Tomate sano",
};

const QUE_HACER = {
  "Papa tizon temprano": "Manchas marrones con anillos. Retira hojas afectadas, mejora ventilación y consulta fungicida con tu agencia agraria.",
  "Papa tizon tardio": "Avanza rápido con humedad alta. Separa plantas afectadas y consulta a un técnico el mismo día.",
  "Papa sana": "No se ve enfermedad. Mantén riego parejo y revisa hojas nuevas cada semana.",
  "Maiz roya comun": "Pústulas marrones. Revisa hojas bajas y consulta el umbral de daño antes de fumigar.",
  "Maiz tizon norte": "Lesiones alargadas grisáceas. Rota cultivo y consulta manejo antes de aplicar.",
  "Maiz mancha gris": "Manchas grises alargadas. Retira rastrojos y consulta manejo con tu técnico.",
  "Maiz sano": "No se ve enfermedad. Vigila humedad y nutrientes.",
  "Manzana sarna": "Manchas oliváceas en hoja y fruto. Retira hojas caídas y consulta el plan de fungicidas de tu zona.",
  "Manzana podredumbre negra": "Manchas oscuras. Poda lo afectado y consulta manejo preventivo.",
  "Manzana roya cedar": "Manchas anaranjadas. Revisa el cedro cercano (hospedero) y consulta control.",
  "Manzana sana": "No se ve enfermedad. Mantén poda y ventilación.",
  "Uva podredumbre negra": "Retira racimos afectados y consulta el manejo permitido en tu zona.",
  "Uva esca": "Hojas con zonas necróticas; no hay cura rápida. Consulta poda y manejo a un técnico.",
  "Uva tizon de hoja": "Manchas por Isariopsis. Retira hojas afectadas y mejora ventilación; consulta fungicida.",
  "Uva sana": "No se ve enfermedad. Mantén poda sanitaria y revisa brotes nuevos.",
  "Tomate mancha bacteriana": "Manchas oscuras con halo. Evita mojar hojas y consulta manejo bacteriano.",
  "Tomate tizon temprano": "Retira hojas bajas afectadas y consulta antes de aplicar.",
  "Tomate tizon tardio": "Avanza rápido con humedad. Separa plantas y consulta hoy a un técnico.",
  "Tomate moho de hoja": "Manchas amarillas con pelusa. Baja humedad, ventila y consulta manejo.",
  "Tomate septoriosis": "Manchas pequeñas con puntos. Retira hojas afectadas y consulta fungicida.",
  "Tomate arana roja": "Punteado fino y telaraña. Revisa el envés y consulta acaricida autorizado.",
  "Tomate mancha diana": "Manchas con anillos concéntricos. Retira hojas y consulta manejo.",
  "Tomate virus amarillo": "Hojas enrolladas y amarillas: no se cura. Elimina plantas afectadas y controla mosca blanca.",
  "Tomate mosaico": "Mosaico verde: virus. Elimina plantas afectadas y desinfecta herramientas.",
  "Tomate sano": "No se ve enfermedad. Mantén riego y ventilación; revisa hojas nuevas cada semana.",
};

export default function Hojas() {
  const [estado, setEstado] = useState(null);
  const { cultivo } = useFlujo();
  const CUBIERTOS = ["Tomate", "Papa", "Maíz", "Manzana", "Uva"];
  const noCubierto = cultivo && !CUBIERTOS.includes(cultivo.cultivo_es);
  const [metricas, setMetricas] = useState(null);
  const [prev, setPrev] = useState(null);
  const [r, setR] = useState(null);
  const [err, setErr] = useState("");
  const [cargando, setCargando] = useState(false);
  const resRef = useRef(null);

  useEffect(() => {
    api.hojasEstado().then((e) => {
      setEstado(e);
      if (e.metricas_disponibles) api.hojasMetricas().then(setMetricas).catch(() => {});
    }).catch(() => setEstado({ modo: "desconocido" }));
  }, []);

  useEffect(() => () => { if (prev) URL.revokeObjectURL(prev); }, [prev]);

  const subir = async (f) => {
    if (!f) return;
    const TIPOS = ["image/jpeg", "image/png", "image/webp"];
    if (!TIPOS.includes(f.type)) {
      setErr("Ese archivo no es una foto válida. Usa JPG, PNG o WEBP.");
      return;
    }
    if (f.size > 8 * 1024 * 1024) {
      setErr("La foto pesa más de 8 MB. Usa una más liviana o tómala de nuevo.");
      return;
    }
    if (prev) URL.revokeObjectURL(prev);
    setPrev(URL.createObjectURL(f));
    setCargando(true); setErr(""); setR(null);
    try {
      const out = await api.hojas(f);
      setR(out);
      setTimeout(() => resRef.current?.focus(), 60);
    }
    catch (e) { setErr(e.message); }
    finally { setCargando(false); }
  };

  const esDemo = estado?.modo === "demo_heuristico";

  const probarEjemplo = async () => {
    try {
      const resp = await fetch("/hoja_ejemplo.jpg");
      const blob = await resp.blob();
      const f = new File([blob], "hoja_ejemplo.jpg", { type: "image/jpeg" });
      await subir(f);
    } catch {
      setErr("No se pudo cargar la hoja de ejemplo.");
    }
  };

  return (
    <div className="pagina">
      <header className="cabeza">
        <h1>¿Qué le pasa a mi planta?</h1>
        <p className="proposito">
          Sube una foto clara de una sola hoja. Sirve para <b>tomate, papa, maíz, manzana y uva</b>:
          compara lo que ve con 20 enfermedades y 5 estados sanos, y te dice cuánto confía.
          Si tu cultivo es otro (arroz, café, cacao, palta), este módulo todavía no lo cubre.
        </p>
      </header>

      {esDemo && (
        <Estado tipo="aviso" titulo="Modelo no disponible en este equipo">
          No se encontró el modelo de hojas. Reinstala los archivos de
          <span className="mono">models/</span> y recarga.
        </Estado>
      )}

      {noCubierto && (
        <Estado tipo="aviso" titulo={`Tu cultivo (${cultivo.cultivo_es}) no está cubierto`}>
          Este módulo solo reconoce hojas de tomate, papa, maíz, manzana y uva. Para
          {" "}{cultivo.cultivo_es} no puede dar un resultado válido: consulta a tu
          agencia agraria o a un técnico.
        </Estado>
      )}

      {estado?.cobertura && (
        <details className="tecnico" style={{ marginBottom: "1rem" }}>
          <summary>Cobertura real: qué cultivos y cuántas enfermedades</summary>
          <div className="cuerpo">
            <table className="datos">
              <thead><tr><th style={{ textAlign: "left" }}>Cultivo</th><th>Enfermedades</th><th>Estado</th></tr></thead>
              <tbody>
                {estado.cobertura.map((c) => (
                  <tr key={c.cultivo}>
                    <td style={{ textAlign: "left" }}>{c.cultivo}</td>
                    <td>{c.enfermedades}</td>
                    <td>{c.estado}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p style={{ fontSize: "0.85rem", color: "var(--tinta-3)", marginBottom: 0 }}>
              No se muestran resultados para cultivos fuera de esta tabla: preferimos
              decir “próximamente” antes que inventar un diagnóstico.
            </p>
          </div>
        </details>
      )}

      <div className="tarjeta">
        <label className="campo" htmlFor="foto-hoja">
          <Upload aria-hidden="true" size={16} style={{ verticalAlign: -3, marginRight: 6 }} />
          Foto de la hoja (JPG, PNG o WEBP · máximo 8 MB)
        </label>
        <input id="foto-hoja" name="foto" type="file" accept="image/jpeg,image/png,image/webp"
          style={{ position: "absolute", width: 1, height: 1, opacity: 0, overflow: "hidden" }}
          disabled={noCubierto}
          onChange={(e) => subir(e.target.files[0])} />
        <label htmlFor="foto-hoja" className="btn sec" style={{ display: "inline-flex", marginTop: "0.5rem", cursor: noCubierto ? "not-allowed" : "pointer", opacity: noCubierto ? 0.45 : 1 }}>
          <Upload aria-hidden="true" size={16} style={{ marginRight: 6 }} />
          Elegir foto de mi hoja
        </label>
        <span className="ayuda">
          Que se vea una sola hoja, con luz natural y sin sombras fuertes.
          Si pesa más de 8 MB o no es JPG, PNG o WEBP, te avisaremos antes de enviarla.
        </span>
        <div style={{ marginTop: "0.7rem" }}>
          <button type="button" className="btn sec" onClick={probarEjemplo} disabled={cargando || noCubierto}>
            {cargando ? "Analizando…" : "Probar con una hoja de ejemplo (tomate sano)"}
          </button>
          <span className="ayuda" style={{ display: "block", marginTop: "0.3rem" }}>
            Foto real de laboratorio para que veas cómo funciona sin subir la tuya.
          </span>
        </div>
      </div>

      {prev && (
        <div className="tarjeta" style={{ display: "flex", gap: "1.2rem", flexWrap: "wrap", alignItems: "flex-start" }}>
          <img className="vista" src={prev} alt="Hoja que subiste para analizar" />
          <div style={{ flex: 1, minWidth: "240px" }} ref={resRef} tabIndex="-1" aria-live="polite">
            {cargando && <p className="silencio">Analizando la imagen…</p>}
            {err && <Estado tipo="fallo" titulo="No se pudo analizar">{err}</Estado>}
            {r && (
              <>
                <div className="rotulo" style={{ color: "var(--tinta-3)", fontSize: "0.72rem", letterSpacing: "0.14em", textTransform: "uppercase", fontWeight: 700 }}>
                  Resultado
                </div>
                <h2 style={{ fontFamily: "var(--display)", fontSize: "1.7rem", color: "var(--verde-950)", marginTop: "0.3rem" }}>
                  {r.clase === "No es una hoja"
                    ? "No parece una hoja"
                    : esOtra(r.clase) && r.es_confiable
                      ? "Esta hoja no está cubierta"
                    : esSana(r.clase) && r.es_confiable
                      ? `Se ve sana: ${NOMBRE[r.clase] || r.clase}`
                      : r.es_confiable ? (NOMBRE[r.clase] || r.clase) : "No estoy seguro"}
                </h2>
                <p style={{ color: "var(--tinta-2)", marginTop: "0.4rem" }}>
                  {r.clase === "No es una hoja"
                    ? r.advertencia
                    : esOtra(r.clase)
                      ? "El modelo no la reconoce como una de las 25 clases cubiertas."
                      : <>Confianza {r.confianza >= 0.995 ? ">99" : Math.round(r.confianza * 100)}%.
                        {r.es_confiable
                          ? " El modelo está seguro de esta categoría."
                          : " No llega al 70% necesario para dar un diagnóstico."}</>}
                </p>
                {esOtra(r.clase) && r.es_confiable ? (
                  <p style={{ marginTop: "0.7rem" }}>
                    <b>No puedo diagnosticar esta hoja:</b> no es de tomate, papa,
                    maíz, manzana ni uva, o tiene una enfermedad que no está entre
                    las 20 que reconozco. Llévala a tu agencia agraria o a un técnico.
                    No apliques nada basándote en esta app.
                  </p>
                ) : r.es_confiable ? (
                  <>
                    <p style={{ marginTop: "0.7rem" }}>{QUE_HACER[r.clase] || "Consulta a un técnico agrícola antes de tomar una decisión."}</p>
                    {esSana(r.clase) && (
                      <p style={{ fontSize: "0.86rem", color: "var(--tinta-3)" }}>
                        Esto vale para la hoja de la foto, no para toda la planta:
                        revisa otras hojas y el tallo antes de dar por sana la parcela.
                      </p>
                    )}
                  </>
                ) : (
                  <p style={{ marginTop: "0.7rem" }}>
                    <b>Qué hacer:</b> toma otra foto de una sola hoja, con luz natural y sin sombras.
                    Si sigue sin estar seguro, lleva la hoja a tu agencia agraria. No apliques nada basándote en esto.
                  </p>
                )}
                {r.top3.length > 1 && !esOtra(r.clase) && (
                  <p className="silencio" style={{ marginTop: "0.6rem" }}>
                    Otras posibilidades: {r.top3.slice(1).map((t) => `${NOMBRE[t.clase] || t.clase} (${t.prob < 0.005 ? '<1' : Math.round(t.prob * 100)}%)`).join(" · ")}
                  </p>
                )}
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
          <li>El porcentaje es un <b>puntaje del modelo</b>, no una probabilidad calibrada: úsalo para comparar, no como garantía.</li>
          <li>Si la hoja no es de tomate, papa, maíz, manzana o uva, el resultado no es válido aunque muestre confianza alta.</li>
          <li>Solo reconozco las 20 enfermedades de la tabla de cobertura. Si tu hoja tiene otra enfermedad distinta, puede que no la nombre: ante la duda, responde “no estoy seguro”.</li>
        </ul>
      </div>

      {metricas && (
        <details className="tecnico">
          <summary>Para el informe: métricas del modelo</summary>
          <div className="cuerpo">
            <p style={{ color: "var(--tinta-2)" }}>
              Clasificador {metricas.modelo} entrenado con fotos reales de PlantVillage
              (26 clases: 25 de 5 cultivos + rechazo de no cubiertas).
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
