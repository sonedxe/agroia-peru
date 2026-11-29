import { ArrowRight, ChartLine, FileText, Layers, Leaf, Wheat } from "lucide-react";
import { VLink } from "../lib/Nav";

const PASOS = [
  ["/cultivo", Wheat, "Cultivo", "¿Qué me conviene sembrar?", "Ingresas tu suelo y tu clima; te devuelve un cultivo con su nivel de confianza."],
  ["/precios", ChartLine, "Precios", "¿A cuánto lo voy a vender?", "El cultivo que elegiste ya viene cargado con su pronóstico y el rango probable."],
  ["/grupos", Layers, "Grupos", "¿Qué tan riesgoso es?", "Comparas tu producto con los demás y ves si su precio es de riesgo bajo, medio o alto."],
  ["/hojas", Leaf, "Hojas", "¿Qué le pasa a mi planta?", "Subes una foto de la hoja y te dice si parece sana o enferma, sin inventar si duda."],
  ["/resumen", FileText, "Resumen", "¿Qué dice el boletín?", "Pegas un informe de MIDAGRI y saca lo importante en pocas frases."],
];

export default function Inicio() {
  return (
    <div className="pagina">
      <section className="hero">
        <h1>Toma cinco decisiones del campo <em>sin adivinar</em>.</h1>
        <p className="sub">
          AgroIA Perú pone cinco herramientas en un mismo recorrido: qué sembrar,
          a qué precio vender, cuánto riesgo corres, qué le pasa a tu hoja y qué
          dicen los boletines técnicos. En español, con las cuentas a la vista.
        </p>
        <div className="acciones">
          <VLink className="btn grande" to="/cultivo">Empezar con mi terreno <ArrowRight aria-hidden="true" /></VLink>
          <VLink className="btn sec grande" to="/precios">Ver precios primero</VLink>
        </div>
      </section>

      <section className="registro" aria-label="Resultados del proyecto">
        <div><div className="v">0.87</div><div className="k">Acierto del recomendador en prueba (22 cultivos).</div></div>
        <div><div className="v">0.99</div><div className="k">Acierto al detectar 5 enfermedades en hojas reales.</div></div>
        <div><div className="v">13/13</div><div className="k">Pruebas de la API en verde, reproducibles.</div></div>
        <div><div className="v">5</div><div className="k">Módulos conectados por un mismo cultivo.</div></div>
      </section>

      <div className="tarjeta" style={{ marginTop: "2rem" }}>
        <h3>Qué preguntas responde, en orden</h3>
        <ol className="recorrido">
          {PASOS.map(([to, Icono, titulo, pregunta, texto]) => (
            <li key={to}>
              <span className="bolsa"><Icono aria-hidden="true" size={19} /></span>
              <div>
                <div className="pregunta">{pregunta}</div>
                <h3><VLink to={to}>{titulo}</VLink></h3>
                <p>{texto}</p>
              </div>
            </li>
          ))}
        </ol>
      </div>

      <div className="tarjeta">
        <h3>Lo que este software no hace</h3>
        <p style={{ margin: 0, color: "var(--tinta-2)" }}>
          No reemplaza a un técnico ni a un análisis de laboratorio. Las fotos de
          entrenamiento son de laboratorio y en campo el acierto baja. Los precios
          son reales (MIDAGRI, mercados mayoristas de Lima), pero un pronóstico no
          anticipa eventos externos como un fenómeno El Niño. Cuando el
          modelo no está seguro, te lo dice y te deriva.
        </p>
      </div>
    </div>
  );
}
