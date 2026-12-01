// End-to-end test: drives the running app (backend :8000 + frontend :5173) like a user.
// Usage (from tests/e2e): npm install && npm run e2e
// Env: WEB (default http://localhost:5173), CHROMIUM (browser path), OUT (screenshots dir).
import { existsSync, mkdirSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "playwright-core";

const AQUI = dirname(fileURLToPath(import.meta.url));
const WEB = process.env.WEB || "http://localhost:5173";
const OUT = process.env.OUT || join(tmpdir(), "agroia-e2e");
mkdirSync(OUT, { recursive: true });
const CHROMIUM = process.env.CHROMIUM ||
  ["/usr/bin/chromium", "/usr/bin/chromium-browser", "/usr/bin/google-chrome", "/usr/bin/brave"].find(existsSync);
const resultados = [];
const ok = (nombre, cond, detalle = "") => {
  resultados.push(`${cond ? "PASS" : "FAIL"} ${nombre}${detalle ? " — " + detalle : ""}`);
};

const browser = await chromium.launch({ executablePath: CHROMIUM, headless: true });
const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
const errores = [];
// Section 4e provokes 4xx answers on purpose; they are not counted as failures there.
let erroresEsperados = false;
page.on("console", (m) => { if (m.type() === "error" && !erroresEsperados) errores.push(m.text()); });
page.on("pageerror", (e) => errores.push(String(e)));
const externos = new Set();
page.on("request", (r) => {
  const u = new URL(r.url());
  if (["http:", "https:"].includes(u.protocol) && !["localhost", "127.0.0.1"].includes(u.hostname)) externos.add(u.hostname);
});
const apiFallidas = [];
page.on("response", (r) => { if (r.url().includes(":8000") && r.status() >= 400 && !erroresEsperados) apiFallidas.push(`${r.status()} ${r.url()}`); });

try {
  // 1. Cultivo -> recommendation and link to prices
  await page.goto(`${WEB}/cultivo`, { waitUntil: "networkidle" });
  await page.waitForFunction(() => document.querySelector("#sel-dist")?.value === "210101", null, { timeout: 15000 });
  await page.click('form[aria-label="Datos de tu zona"] button[type="submit"]');
  await page.waitForSelector("text=/Ver a cuánto se vende|No hay precios mayoristas/", { timeout: 20000 });
  const puno = (await page.locator(".respuesta").innerText()).replace(/\s+/g, " ");
  ok("cultivo: distrito por defecto (Puno) recomienda papa y muestra lo que se cosecha ahí",
     /sembrar papa/.test(puno) && /Lo que se cosecha en PUNO \(promedio de \d encuestas? ENA/.test(puno), puno.slice(0, 260));
  const conSerie = await page.locator("text=/Ver a cuánto se vende/").count();
  const textoCultivo = (await page.locator(".respuesta").innerText()).replace(/\s+/g, " ");
  ok("cultivo: el flujo siempre lleva a un producto con precio", conSerie > 0, textoCultivo.slice(0, 260));
  await page.screenshot({ path: `${OUT}/1-cultivo.png`, fullPage: true });

  // 2. Precios page reached by clicking (SPA navigation keeps the crop flow state)
  await page.click("text=/Ver a cuánto se vende/");
  await page.waitForURL("**/precios");
  await page.waitForSelector("text=/Pronóstico ·/", { timeout: 30000 });
  const opciones = await page.locator("#sel-producto option").count();
  ok("precios: selector lista los 22 productos reales", opciones === 22, `${opciones} opciones`);
  const sugerido = await page.locator("#sel-producto").inputValue();
  const ayuda = (await page.locator(".ayuda").first().innerText().catch(() => "")).replace(/\s+/g, " ");
  ok("precios: producto sugerido por el flujo de Cultivo", sugerido && /Cultivo/.test(ayuda) && ayuda.includes(sugerido), `${sugerido} · ${ayuda}`);
  const nota = await page.locator("text=MIDAGRI (SISAP)").count();
  ok("precios: muestra la fuente real (no 'demostración')", nota > 0 && (await page.locator("text=datos de demostración").count()) === 0);
  const titulo = await page.locator(".respuesta h2").innerText();
  ok("precios: rango de pronóstico con valores positivos", /S\/ \d+\.\d\d/.test(titulo), titulo.replace(/\s+/g, " "));
  await page.screenshot({ path: `${OUT}/2-precios.png`, fullPage: true });

  // 2b. Grupos reached by clicking keeps the crop and shows its risk group
  await page.click("text=/Ver el riesgo de/");
  await page.waitForURL("**/grupos");
  await page.waitForSelector(".respuesta .rotulo", { timeout: 15000 });
  const tuCultivo = (await page.locator(".respuesta h2").innerText()).replace(/\s+/g, " ");
  ok("grupos: muestra el grupo de riesgo del producto del flujo", tuCultivo.startsWith(`${sugerido}:`), tuCultivo);
  await page.goBack();
  await page.waitForSelector("text=/Pronóstico ·/", { timeout: 30000 });

  // 3. Technical metrics: four models (incl. El Niño), one marked as used
  await page.click("summary:has-text('Para el informe')");
  const filas = await page.locator("table.datos tbody tr").allInnerTexts();
  const tablaMet = filas.filter((f) => /Regla simple|SARIMA|Holt-Winters/.test(f));
  ok("métricas: tabla con los 4 modelos (incluye El Niño)", tablaMet.length === 4 && /El Niño/.test(tablaMet.join(" ")), tablaMet.map((f) => f.replace(/\s+/g, " ")).join(" | "));
  ok("métricas: exactamente un modelo marcado como usado", tablaMet.filter((f) => f.includes("(usado)")).length === 1);
  const caption = await page.locator("table.datos caption").last().innerText();
  ok("métricas: describe la validación walk-forward", /repetido desde \d+ fechas/.test(caption), caption.replace(/\s+/g, " "));
  await page.screenshot({ path: `${OUT}/3-metricas.png`, fullPage: true });

  // 4. Switch to a new product (did not exist before) and change horizon
  for (const prod of ["limon", "garbanzo", "uva"]) {
    await page.selectOption("#sel-producto", prod);
    await page.waitForFunction((p) => document.querySelector(".respuesta .rotulo")?.textContent.includes(p), prod, { timeout: 30000 });
    const h2 = await page.locator(".respuesta h2").innerText();
    ok(`precios: cambia a ${prod}`, /S\/ \d+\.\d\d/.test(h2), h2.replace(/\s+/g, " "));
  }
  await page.locator("#rg-pasos").fill("12");
  await page.waitForTimeout(2500);
  const filasPron = await page.locator("table.datos").first().locator("tbody tr").count();
  ok("precios: horizonte de 12 meses", filasPron === 12, `${filasPron} filas en la tabla de pronóstico`);
  await page.screenshot({ path: `${OUT}/4-uva-12m.png`, fullPage: true });

  // 4b. Another district changes the recommendation; manual mode warns out of range
  await page.goto(`${WEB}/cultivo`, { waitUntil: "networkidle" });
  await page.waitForFunction(() => document.querySelector("#sel-dist")?.value === "210101", null, { timeout: 15000 });
  await page.selectOption("#sel-dep", "ICA");
  await page.selectOption("#sel-prov", "ICA");
  await page.selectOption("#sel-dist", "110101");
  await page.click('form[aria-label="Datos de tu zona"] button[type="submit"]');
  await page.waitForFunction(() => /ICA/.test(document.querySelector(".respuesta .rotulo")?.textContent || ""), null, { timeout: 20000 });
  const ica = (await page.locator(".respuesta").innerText()).replace(/\s+/g, " ");
  ok("cultivo: Ica recomienda vid (uva)", /sembrar vid/.test(ica), ica.slice(0, 160));
  await page.click("text=Ingresar condiciones a mano");
  await page.fill("#in-altitud", "6000");
  await page.click('form[aria-label="Datos de tu zona"] button[type="submit"]');
  await page.waitForFunction(() => /fuera del rango/.test(document.querySelector(".respuesta")?.textContent || ""), null, { timeout: 20000 });
  const aviso = (await page.locator(".respuesta").innerText()).replace(/\s+/g, " ");
  ok("cultivo: modo manual avisa entrada fuera de rango", /fuera del rango/.test(aviso) && /altitud/.test(aviso) && /No fiable/.test(aviso), aviso.slice(0, 200));

  // 4c. Hojas: lab photo vs field photo
  const FOTOS = join(AQUI, "fixtures");
  await page.goto(`${WEB}/hojas`, { waitUntil: "networkidle" });
  ok("hojas: modelo real cargado (sin aviso de falta de modelo)", (await page.locator("text=Falta el modelo").count()) === 0);
  await page.setInputFiles("#foto-hoja", `${FOTOS}/plantvillage_papa_rancha.jpg`);
  await page.waitForSelector("text=/Confianza \\d+%/", { timeout: 30000 });
  const lab = (await page.locator(".tarjeta:has(img.vista)").innerText()).replace(/\s+/g, " ");
  ok("hojas: foto de laboratorio clasificada como rancha", /rancha/i.test(lab), lab.slice(0, 160));
  await page.screenshot({ path: `${OUT}/6-hojas-lab.png`, fullPage: false });
  await page.setInputFiles("#foto-hoja", `${FOTOS}/plantdoc_papa_rancha.jpg`);
  await page.waitForFunction(() => document.querySelector(".tarjeta img.vista") && !document.body.innerText.includes("Analizando"), null, { timeout: 30000 });
  await page.waitForTimeout(500);
  const campo = (await page.locator(".tarjeta:has(img.vista)").innerText()).replace(/\s+/g, " ");
  ok("hojas: foto de campo nueva clasificada como rancha, con el acierto real en campo",
     /rancha/i.test(campo) && /en fotos de campo/.test(campo) && /Confírmalo con un técnico/.test(campo), campo.slice(0, 260));
  await page.screenshot({ path: `${OUT}/6-hojas-campo.png`, fullPage: false });
  await page.setInputFiles("#foto-hoja", `${FOTOS}/plantdoc_papa_atipica.jpg`);
  await page.waitForSelector("text=/no la tomamos como diagnóstico/", { timeout: 30000 });
  ok("hojas: foto de campo atípica no se da como diagnóstico", true);
  await page.click("summary:has-text('métricas del modelo')");
  const tecH = await page.locator("details.tecnico").innerText();
  ok("hojas: métricas muestran laboratorio y campo", /Aciertos campo/i.test(tecH) && /PlantVillage \+ PlantDoc/.test(tecH));

  // 4c1. Forecast months are written with the full year (not "nov 26", which reads as a day)
  await page.goto(`${WEB}/precios`, { waitUntil: "networkidle" });
  await page.waitForSelector("text=/Pronóstico ·/", { timeout: 30000 });
  const titular = (await page.locator(".respuesta h2").innerText()).replace(/\s+/g, " ");
  ok("precios: el mes del pronóstico dice el año completo", /el kilo en [a-z]+ de 20\d\d/.test(titular), titular);

  // 4c2. Precios with the El Niño model: mango forecast warns about extrapolation
  await page.goto(`${WEB}/precios`, { waitUntil: "networkidle" });
  await page.selectOption("#sel-producto", "mango");
  await page.waitForSelector("text=/Pronóstico · mango/", { timeout: 30000 });
  await page.waitForSelector("text=/El Niño fuera de lo conocido/", { timeout: 30000 });
  ok("precios: mango usa El Niño y avisa que la anomalía supera lo visto al entrenar", true);
  await page.screenshot({ path: `${OUT}/3b-precios-nino.png`, fullPage: false });

  // 4d. Resumen: real article example, summary and comparison with the authors' abstract
  await page.goto(`${WEB}/resumen`, { waitUntil: "networkidle" });
  await page.click("text=Usar un artículo real de ejemplo");
  await page.waitForSelector("text=/Ver artículo original/", { timeout: 15000 });
  ok("resumen: el ejemplo es un artículo agrícola (Scientia Agropecuaria)", (await page.locator("text=/Scientia Agropecuaria/").count()) > 0);
  await page.click("button:has-text('Resumir')");
  await page.waitForSelector(".respuesta", { timeout: 20000 });
  await page.click("text=Comparar con el resumen de los autores");
  await page.waitForSelector("text=/ROUGE-1 0\\.\\d+/", { timeout: 15000 });
  const res = (await page.locator(".respuesta").innerText()).replace(/\s+/g, " ");
  ok("resumen: artículo real resumido y comparado con el resumen de los autores", /ROUGE-L 0\.\d+/.test(res) && /textrank/i.test(res), res.slice(0, 160));
  await page.click("summary:has-text('evaluación con artículos reales')");
  ok("resumen: muestra la evaluación de los 3 métodos", (await page.locator("details.tecnico").first().innerText()).includes("Primeras frases"));

  // 4e. Error and edge cases found in the exploratory session
  erroresEsperados = true;
  await page.goto(`${WEB}/hojas`, { waitUntil: "networkidle" });
  await page.setInputFiles("#foto-hoja", `${FOTOS}/no_es_imagen.jpg`);
  await page.waitForSelector(".estado.fallo", { timeout: 15000 });
  const errImg = await page.locator(".estado.fallo").innerText();
  ok("hojas: un archivo que no es imagen da un error claro, sin detalles técnicos", /no es una imagen válida/.test(errImg) && !/BytesIO|cannot identify/.test(errImg), errImg.replace(/\s+/g, " "));
  await page.goto(`${WEB}/resumen`, { waitUntil: "networkidle" });
  await page.click("button:has-text('Subir PDF')");
  await page.setInputFiles("#pdf-boletin", `${FOTOS}/pdf_sin_texto.pdf`);
  await page.waitForSelector(".estado.fallo", { timeout: 20000 });
  const errPdf = (await page.locator(".estado.fallo").innerText()).replace(/\s+/g, " ");
  erroresEsperados = false;
  ok("resumen: un PDF escaneado (sin texto) explica el problema y no muestra NaN", /no tiene texto/.test(errPdf) && !(await page.locator("body").innerText()).includes("NaN"), errPdf);
  await page.click("button:has-text('Pegar texto')");
  await page.fill("#tx-informe", "La papa subió de precio en Lima durante octubre por las lluvias.");
  await page.click("button:has-text('Resumir')");
  await page.waitForSelector(".respuesta h2");
  ok("resumen: singular correcto con una sola frase", (await page.locator(".respuesta h2").innerText()).includes("en 1 frase") && !(await page.locator(".respuesta h2").innerText()).includes("1 frases"));
  await page.click("summary:has-text('Calcular ROUGE')");
  await page.fill("#tx-ref", ""); await page.fill("#tx-cand", "");
  ok("resumen: la calculadora ROUGE pide los dos textos antes de calcular", await page.locator("button:has-text('Calcular ROUGE')").isDisabled());
  await page.goto(`${WEB}/cultivo`, { waitUntil: "networkidle" });
  await page.click("button:has-text('Ingresar condiciones a mano')");
  await page.fill("#in-altitud", "4000"); await page.fill("#in-temp_media", "25"); await page.fill("#in-lluvia_anual", "0");
  await page.selectOption("#sel-region", "costa");
  await page.click("button:has-text('Ver mi recomendación')");
  await page.waitForSelector("text=/no se parecen a ningún distrito/", { timeout: 15000 });
  ok("cultivo: condiciones imposibles (costa a 4000 m, 25 °C, 0 mm) avisan y no dan porcentajes", (await page.locator(".respuesta").innerText()).includes("No fiable"));

  // 5. Other screens still load (regression)
  for (const ruta of ["grupos", "hojas", "resumen", ""]) {
    await page.goto(`${WEB}/${ruta}`, { waitUntil: "networkidle" });
    const txt = await page.locator("body").innerText();
    ok(`pantalla /${ruta} carga sin error de backend`, !/No hay conexión con el servidor|No se pudo (conectar|cargar|calcular|analizar)/.test(txt));
  }

  // 6. Home numbers come from the models' metrics (no stale hard-coded figures)
  await page.goto(`${WEB}/`, { waitUntil: "networkidle" });
  await page.waitForSelector(".registro .v:has-text('%')", { timeout: 15000 });
  const cifras = await page.locator(".registro .v").allInnerTexts();
  ok("inicio: cifras leídas de las métricas de los modelos", cifras.filter((c) => /^\d+%$/.test(c)).length === 3 && !cifras.includes("0.99"), cifras.join(" | "));

  // 7. Phone width: no horizontal overflow on any screen
  await page.setViewportSize({ width: 390, height: 844 });
  const anchos = [];
  for (const ruta of ["", "cultivo", "precios", "grupos", "hojas", "resumen"]) {
    await page.goto(`${WEB}/${ruta}`, { waitUntil: "networkidle" });
    anchos.push([ruta || "inicio", await page.evaluate(() => document.documentElement.scrollWidth)]);
  }
  // 8. Phone width: chart labels and the file picker are readable
  const solapes = async (selector) => page.evaluate((sel) => {
    const cajas = [...document.querySelectorAll(sel)].map((e) => e.getBoundingClientRect()).filter((r) => r.width > 0);
    let n = 0;
    for (let i = 0; i < cajas.length; i++) for (let j = i + 1; j < cajas.length; j++) {
      const a = cajas[i], b = cajas[j];
      if (a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1) n++;
    }
    return n;
  }, selector);
  await page.goto(`${WEB}/grupos`, { waitUntil: "networkidle" });
  await page.waitForSelector(".recharts-scatter-symbol text");
  const nGrupos = await solapes(".recharts-scatter-symbol text");
  await page.goto(`${WEB}/precios`, { waitUntil: "networkidle" });
  await page.waitForSelector(".recharts-xAxis-tick-labels text");
  const nFechas = await solapes(".recharts-xAxis-tick-labels text");
  await page.goto(`${WEB}/hojas`, { waitUntil: "networkidle" });
  const botonFoto = await page.locator("label[for='foto-hoja']:has-text('Elegir foto')").count();
  ok("celular: nombres del mapa de grupos sin superponerse", nGrupos === 0, `${nGrupos} solapes`);
  ok("celular: fechas del gráfico de precios sin superponerse", nFechas === 0, `${nFechas} solapes`);
  ok("hojas: botón para elegir la foto en español", botonFoto === 1);
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.goto(`${WEB}/grupos`, { waitUntil: "networkidle" });
  await page.waitForSelector(".recharts-scatter-symbol text");
  const nGruposDesk = await solapes(".recharts-scatter-symbol text");
  ok("escritorio: nombres del mapa de grupos sin superponerse", nGruposDesk === 0, `${nGruposDesk} solapes`);
  // 9. Step bar fits without its own scrollbar at every common width (with a crop chosen)
  const recortes = [];
  for (const ancho of [390, 600, 768, 900, 960, 1000, 1024, 1280]) {
    await page.setViewportSize({ width: ancho, height: 800 });
    await page.goto(`${WEB}/resumen`, { waitUntil: "networkidle" });
    const r = await page.evaluate(() => {
      const ol = document.querySelector(".pasos");
      const chip = document.querySelector(".chip-cultivo")?.getBoundingClientRect();
      const ultimo = [...ol.querySelectorAll("a")].pop().getBoundingClientRect();
      return { scroll: ol.scrollWidth - ol.clientWidth, choca: chip ? ultimo.right > chip.left && ultimo.top < chip.bottom && chip.top < ultimo.bottom : false };
    });
    if (r.scroll > 1 || r.choca) recortes.push(`${ancho}px`);
  }
  await page.setViewportSize({ width: 390, height: 844 });
  ok("barra de pasos entra completa en 390–1280 px", recortes.length === 0, recortes.join(" "));
  ok("celular: ninguna pantalla se desborda a lo ancho", anchos.every(([, w]) => w <= 390), anchos.map(([r, w]) => `${r}=${w}`).join(" "));
  // 6. Grupos: three risk groups from real prices, technical details
  await page.goto(`${WEB}/grupos`, { waitUntil: "networkidle" });
  const cuerpo = await page.locator("body").innerText();
  for (const et of ["Riesgo bajo", "Riesgo medio", "Riesgo alto"]) ok(`grupos: muestra ${et}`, cuerpo.includes(et));
  ok("grupos: 3 grupos de comportamiento", cuerpo.includes("Los 3 grupos de comportamiento"));
  ok("grupos: arroz en riesgo bajo y limón en riesgo alto",
     /Riesgo bajo[\s\S]{0,400}arroz/.test(cuerpo) && /Riesgo alto[\s\S]{0,400}limon/.test(cuerpo));
  await page.click("summary:has-text('métricas del agrupamiento')");
  const tec = await page.locator("details.tecnico").innerText();
  ok("grupos: detalle técnico con algoritmo y comparación", /Algoritmo usado/.test(tec) && /Silhouette con k=6/.test(tec) && /descartado/.test(tec),
     tec.match(/Algoritmo usado.*\n?.*/)?.[0]?.replace(/\s+/g, " "));
  await page.screenshot({ path: `${OUT}/5-grupos.png`, fullPage: true });
} catch (e) {
  ok("recorrido sin excepciones", false, String(e).slice(0, 300));
  await page.screenshot({ path: `${OUT}/error.png`, fullPage: true });
} finally {
  ok("sin errores en la consola del navegador", errores.length === 0, errores.slice(0, 3).join(" | "));
  ok("sin respuestas de error de la API", apiFallidas.length === 0, apiFallidas.slice(0, 3).join(" | "));
  ok("sin pedidos a servidores externos (funciona offline)", externos.size === 0, [...externos].join(", "));
  await browser.close();
  console.log(resultados.join("\n"));
  const fallas = resultados.filter((r) => r.startsWith("FAIL")).length;
  console.log(`${resultados.length - fallas}/${resultados.length} en verde · capturas en ${OUT}`);
  process.exitCode = fallas ? 1 : 0;
}
