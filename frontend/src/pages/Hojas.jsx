import { useEffect, useState } from "react";
import { FileText, Upload } from "lucide-react";
import { api } from "../lib/api";
import { VLink } from "../lib/Nav";
import Estado from "../lib/Estado";

const QUE_HACER = {
  "Papa sana": "No se ve enfermedad en la foto. Revisa las hojas bajas cada semana, sobre todo después de lluvias.",
  "Papa tizón temprano": "Coincide con tizón temprano (manchas con anillos). Retira las hojas más afectadas y consulta a tu agencia agraria antes de aplicar nada.",
  "Papa tizón tardío (rancha)": "Coincide con rancha, que avanza muy rápido con humedad alta. Separa las plantas afectadas y consulta a un técnico el mismo día.",
  "Tomate sano": "No se ve enfermedad en la foto. Mantén el riego al pie de la planta y la buena ventilación.",
  "Tomate tizón temprano": "Coincide con tizón temprano. Lleva una muestra a tu agencia agraria: el tratamiento depende de la etapa del cultivo.",
  "Tomate tizón tardío": "Coincide con tizón tardío, que se propaga rápido con humedad. Separa las plantas afectadas y consulta a un técnico pronto.",
  "Tomate septoriosis": "Coincide con septoriosis (manchas pequeñas con centro claro). Retira las hojas bajas afectadas y evita mojar el follaje.",
  "Maíz sana": "No se ve enfermedad en la foto. Sigue revisando las hojas bajas durante la campaña.",
  "Maíz roya común": "Coincide con roya común. Revisa si hay pústulas en las hojas bajas y consulta el umbral de daño antes de fumigar.",
  "Maíz tizón foliar": "Coincide con tizón foliar (lesiones alargadas). Consulta a un técnico sobre variedades resistentes y manejo de rastrojo.",
  "Maíz mancha gris": "Coincide con mancha gris. Favorecen la humedad y el rastrojo; consulta a un técnico antes de decidir un tratamiento.",
};

const NOMBRE_MODELO = {
  logreg_mobilenet_mixto: "MobileNetV2 + regresión logística, con fotos de campo",
  logreg_mobilenet: "MobileNetV2 + regresión logística, solo laboratorio",
  logreg_color_textura: "Color y textura + regresión logística",
  rf_color_textura: "Color y textura + Random Forest (referencia, no desplegable)",
};

export default function Hojas() {
  const [estado, setEstado] = useState(null);
  const [metricas, setMetricas] = useState(null);
  const [prev, setPrev] = useState(null);
  const [nombreFoto, setNombreFoto] = useState("");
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
    setNombreFoto(f.name);
    if (prev) URL.revokeObjectURL(prev);
    setPrev(URL.createObjectURL(f));
    setCargando(true); setErr(""); setR(null);
    try { setR(await api.hojas(f)); }
    catch (e) { setErr(e.message); }
    finally { setCargando(false); }
  };

  const sinModelo = estado?.modo === "sin_modelo";

  // Measured on PlantDoc test photos (never used to train): accuracy among "probable" answers.
  const aciertoCampo = metricas?.campo_regla_final?.accuracy_confiables == null
    ? null : Math.round(metricas.campo_regla_final.accuracy_confiables * 100);

  return (
    <div className="pagina">
      <header className="cabeza">
        <h1>¿Qué le pasa a mi planta?</h1>
        <p className="proposito">
          Sube una foto clara de una sola hoja de papa, tomate o maíz. El sistema la
          compara con 11 casos (hoja sana y enfermedades comunes) y te dice cuánto confía.
        </p>
      </header>

      {sinModelo && (
        <Estado tipo="aviso" titulo="Falta el modelo">
          Este equipo no tiene el modelo de hojas (se genera con{" "}
          <span className="mono">scripts/train_hojas.py</span>).
        </Estado>
      )}

      <div className="tarjeta">
        <div className="campo" id="foto-hoja-titulo">Foto de la hoja (JPG, PNG o WEBP · máximo 8 MB)</div>
        {/* Native input kept for accessibility; the visible control is a Spanish button. */}
        <div className="selector-foto">
          <input id="foto-hoja" name="foto" type="file" accept="image/jpeg,image/png,image/webp"
            className="oculto-accesible" aria-labelledby="foto-hoja-titulo"
            onChange={(e) => subir(e.target.files[0])} />
          <label htmlFor="foto-hoja" className="btn sec">
            <Upload aria-hidden="true" /> Elegir foto
          </label>
          <span className="nombre-foto">{nombreFoto || "Ninguna foto elegida"}</span>
        </div>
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
            {r && !r.clase && <Estado tipo="aviso" titulo="Sin modelo">{r.advertencia}</Estado>}
            {r?.clase && (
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
                    ? ` Es la categoría más probable${aciertoCampo === null ? "." : `: en fotos de campo nuevas, cuando el modelo está así de seguro acierta ${aciertoCampo}% de las veces.`}`
                    : r.foto_atipica
                      ? " Esta foto es muy distinta a las de entrenamiento (laboratorio), así que no la tomamos como diagnóstico: consulta a un técnico."
                      : " Por debajo del 70% no lo tomamos como diagnóstico: consulta a un técnico."}
                </p>
                <p style={{ marginTop: "0.7rem" }}>{(r.es_confiable && QUE_HACER[r.clase] && `Confírmalo con un técnico antes de aplicar productos. ${QUE_HACER[r.clase]}`) || "Como el resultado no es confiable, no sigas ningún tratamiento por esta foto: lleva una muestra de la hoja a tu agencia agraria o consulta a un técnico."}</p>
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
          <li>El modelo aprendió con fotos de laboratorio y de campo. En fotos de campo nuevas, con fondo y luz reales, acierta mucho menos que en laboratorio{metricas?.campo ? ` (${Math.round(metricas.campo[metricas.modelo].accuracy * 100)}% de aciertos, contra ${Math.round(metricas.prueba_laboratorio[metricas.modelo].accuracy * 100)}% en laboratorio)` : ""}.</li>
        </ul>
      </div>

      {metricas?.validacion_cruzada && (
        <details className="tecnico">
          <summary>Para el informe: métricas del modelo</summary>
          <div className="cuerpo">
            <p style={{ color: "var(--tinta-2)" }}>
              Transferencia de aprendizaje: MobileNetV2 (ImageNet, ONNX) congelada + regresión logística,
              comparada con medidas de color y textura. Entrenamiento con PlantVillage (laboratorio,
              {" "}{metricas.n_train} fotos){metricas.n_campo_entrenamiento ? <> y, en el modelo mixto, PlantVillage + PlantDoc (parte de entrenamiento, {metricas.n_campo_entrenamiento} fotos de campo)</> : null}.
              Regla fija: entre los modelos con F1 de laboratorio de al menos {metricas.piso_lab ?? 0.85} en validación cruzada,
              el de mejor F1 de campo en validación cruzada. La prueba de laboratorio ({metricas.n_test} fotos) y la
              parte de prueba de PlantDoc ({metricas.n_campo} fotos de campo que nunca se usan para entrenar ni elegir) solo se reportan.
            </p>
            <table className="datos">
              <thead><tr><th style={{ textAlign: "left" }}>Modelo</th><th>F1 val. cruzada lab</th><th>F1 val. cruzada campo</th><th>F1 laboratorio</th><th>Aciertos campo</th></tr></thead>
              <tbody>
                {Object.entries(NOMBRE_MODELO).map(([k, nombre]) => metricas.validacion_cruzada[k] && (
                  <tr key={k} style={k === metricas.modelo ? { fontWeight: 600 } : undefined}>
                    <td style={{ textAlign: "left" }}>{nombre}{k === metricas.modelo ? " (usado)" : ""}</td>
                    <td>{metricas.validacion_cruzada[k].f1_media}</td>
                    <td>{metricas.validacion_cruzada[k].f1_campo_cv ?? "—"}</td>
                    <td>{metricas.prueba_laboratorio[k].f1_macro}</td>
                    <td>{metricas.campo[k].accuracy}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p style={{ fontSize: "0.85rem", color: "var(--tinta-3)", marginBottom: 0 }}>
              En campo, con el modelo usado: {Math.round(metricas.campo[metricas.modelo].cobertura_umbral * 100)}% de las fotos
              superan el umbral de 70%, y entre esas acierta {metricas.campo[metricas.modelo].accuracy_confiables === null ? "—" : `${Math.round(metricas.campo[metricas.modelo].accuracy_confiables * 100)}%`}.
              Con la regla final (confianza ≥ 70% y foto no atípica) en campo
              {" "}{Math.round(metricas.campo_regla_final.confiables * 100)}% de las fotos se dan como diagnóstico probable y
              {" "}{metricas.campo_regla_final.accuracy_confiables === null ? "—" : `${Math.round(metricas.campo_regla_final.accuracy_confiables * 100)}%`} de ellas acierta
              (en laboratorio, {Math.round(metricas.laboratorio_regla_final.confiables * 100)}%, con
              {" "}{Math.round(metricas.laboratorio_regla_final.accuracy_confiables * 100)}% de aciertos).
              PlantDoc no tiene papa sana ni maíz sano. Detalle en <span className="mono">models/hojas.json</span>.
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
