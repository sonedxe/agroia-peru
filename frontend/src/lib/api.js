// BASE configurable: VITE_API_URL (ej. despliegue) o localhost por defecto.
const BASE = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "");
const TIMEOUT_MS = 45000;

async function req(path, opts = {}) {
  const ctrl = new AbortController();
  const t = setTimeout(() => ctrl.abort(), TIMEOUT_MS);
  try {
    const r = await fetch(BASE + path, { ...opts, signal: ctrl.signal });
    const data = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(data.detail || `Error ${r.status} del servidor`);
    return data;
  } catch (e) {
    if (e.name === "AbortError")
      throw new Error("El servidor tardó demasiado. Revisa tu conexión e inténtalo de nuevo.");
    if (e instanceof TypeError || e.message?.toLowerCase().includes("fetch") || e.message?.toLowerCase().includes("network") || e.message?.toLowerCase().includes("load failed"))
      throw new Error("No se pudo conectar con el servidor. Revisa que el backend esté encendido e inténtalo de nuevo.");
    throw e;
  } finally {
    clearTimeout(t);
  }
}

export const API_BASE = BASE;

export const api = {
  salud: () => req("/api/salud"),
  cultivoPredecir: (v) =>
    req("/api/cultivo/predecir", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(v) }),
  cultivoMetricas: () => req("/api/cultivo/metricas"),
  serie: (producto, meses = 24) => req(`/api/precios/serie?producto=${encodeURIComponent(producto)}&meses=${meses}`),
  pronosticar: (producto, pasos) =>
    req("/api/precios/pronosticar", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ producto, pasos }) }),
  precioMetricas: (producto) => req(`/api/precios/metricas?producto=${encodeURIComponent(producto)}`),
  todasMetricas: () => req("/api/precios/todas-metricas"),
  grupos: () => req("/api/grupos"),
  hojasEstado: () => req("/api/hojas/estado"),
  hojasMetricas: () => req("/api/hojas/metricas"),
  hojas: (file) => {
    const fd = new FormData();
    fd.append("archivo", file);
    return req("/api/hojas/predecir", { method: "POST", body: fd });
  },
  resumir: (texto, n_frases) =>
    req("/api/resumen/texto", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ texto, n_frases }) }),
  resumirPdf: (file, n_frases = 5) => {
    const fd = new FormData();
    fd.append("archivo", file);
    return req(`/api/resumen/pdf?n_frases=${n_frases}`, { method: "POST", body: fd });
  },
  rouge: (referencia, candidato) =>
    req("/api/resumen/rouge", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ referencia, candidato }) }),
  ejemplo: () => req("/api/resumen/ejemplo"),
  historial: (limite = 20) => req(`/api/historial?limite=${limite}`),
  borrarHistorial: () => req("/api/historial", { method: "DELETE" }),
};
