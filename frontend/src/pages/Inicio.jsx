import { useEffect, useState } from "react";
import { ArrowRight, ChartLine, FileText, Layers, Leaf, Wheat } from "lucide-react";
import { api } from "../lib/api";
import { VLink } from "../lib/Nav";

const PASOS = [
  ["/cultivo", Wheat, "Cultivo", "¿Qué me conviene sembrar?", "Eliges tu distrito (o ingresas altitud, clima y riego) y te dice qué se cosecha en zonas como la tuya."],
  ["/precios", ChartLine, "Precios", "¿A cuánto lo voy a vender?", "El cultivo que elegiste ya viene cargado con su pronóstico y el rango probable."],
  ["/grupos", Layers, "Grupos", "¿Qué tan riesgoso es?", "Comparas tu producto con los demás y ves si su precio es de riesgo bajo, medio o alto."],
  ["/hojas", Leaf, "Hojas", "¿Qué le pasa a mi planta?", "Subes una foto de la hoja y te dice si parece sana o enferma, sin inventar si duda."],
  ["/resumen", FileText, "Resumen", "¿Qué dice el informe?", "Pegas un informe, un boletín o un PDF y saca lo importante en pocas frases."],
];

const pct = (x) => `${Math.round(x * 100)}%`;
const mediana = (xs) => {
  const v = [...xs].sort((a, b) => a - b);
  const m = Math.floor(v.length / 2);
  return v.length % 2 ? v[m] : (v[m - 1] + v[m]) / 2;
};

// Headline numbers are read from the trained models' metrics, so they never go stale.
function useCifras() {
  const [cifras, setCifras] = useState({});
  useEffect(() => {
    let vivo = true;
    Promise.allSettled([api.cultivoMetricas(), api.todasMetricas(), api.hojasMetricas()]).then(([c, p, h]) => {
      if (!vivo) return;
      const out = {};
      if (c.status === "fulfilled" && c.value?.prueba) {
        out.cultivo = pct(c.value.prueba[c.value.modelos.distrito].acierto_top3);
        out.nCultivos = c.value.clases.length;
      }
      if (p.status === "fulfilled" && p.value) {
        const usados = Object.values(p.value).map((m) => m[m.modelo]?.mape).filter((x) => x != null);
        if (usados.length) out.precios = `${mediana(usados).toFixed(0)}%`;
        out.nProductos = usados.length;
      }
      if (h.status === "fulfilled" && h.value?.campo) out.hojas = pct(h.value.campo[h.value.modelo].accuracy);
      setCifras(out);
    });
    return () => { vivo = false; };
  }, []);
  return cifras;
}

export default function Inicio() {
  const c = useCifras();
  return (
    <div className="pagina">
      <section className="hero">
        <h1>Toma cinco decisiones del campo <em>sin adivinar</em>.</h1>
        <p className="sub">
          AgroIA Perú pone cinco herramientas en un mismo recorrido: qué sembrar,
          a qué precio vender, cuánto riesgo corres, qué le pasa a tu hoja y qué
          dicen los informes técnicos. En español, con datos reales del Perú y las cuentas a la vista.
        </p>
        <div className="acciones">
          <VLink className="btn grande" to="/cultivo">Empezar con mi terreno <ArrowRight aria-hidden="true" /></VLink>
          <VLink className="btn sec grande" to="/precios">Ver precios primero</VLink>
        </div>
      </section>

      <section className="registro" aria-label="Resultados del proyecto">
        <div><div className="v">{c.cultivo ?? "—"}</div><div className="k">De las veces, lo que se cosecha en un distrito está entre las 3 recomendaciones ({c.nCultivos ?? "—"} cultivos, departamentos que el modelo no vio).</div></div>
        <div><div className="v">{c.precios ?? "—"}</div><div className="k">Error típico del pronóstico de precios a 6 meses ({c.nProductos ?? "—"} productos, años que el modelo no vio).</div></div>
        <div><div className="v">{c.hojas ?? "—"}</div><div className="k">De aciertos con fotos de campo nuevas de hojas de papa, tomate y maíz (11 casos).</div></div>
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
          No reemplaza a un técnico ni a un análisis de suelo. Con fotos de campo el
          clasificador de hojas acierta bastante menos que en laboratorio. Los precios
          son reales (MIDAGRI, mercados mayoristas de Lima) y el pronóstico considera
          El Niño costero, pero no anticipa paros ni plagas. Cuando el modelo no está
          seguro, te lo dice y te deriva.
        </p>
      </div>
    </div>
  );
}
