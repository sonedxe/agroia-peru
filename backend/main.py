"""AgroIA Perú — Backend FastAPI.

Expone los 5 módulos de IA como API REST para el frontend React (Vite).
Reutiliza los modelos de src/ y los artefactos de models/.
Ejecutar:  uvicorn backend.main:app --reload --port 8000
"""
from __future__ import annotations

import io
import json
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from typing import Literal

from pydantic import BaseModel, Field
from PIL import Image

from src import cultivo as M_cultivo
from src import grupos as M_grupos
from src import hojas as M_hojas
from src import precios as M_precios
from src import resumen as M_resumen
from src.utils import (BASE, CULTIVO_MODEL, GRUPOS_MODEL, HOJAS_MODEL, MODELS,
                       PRODUCTOS_CON_SERIE, cultivo_a_producto, mejor_alternativa_con_precio)
from backend.db import contar as _db_contar
from backend.db import estado_db as _db_estado
from backend.db import limpiar as _db_limpiar
from backend.db import log_consulta as _log
from backend.db import ultimas as _db_ultimas

app = FastAPI(title="AgroIA Perú API",
              description="Software inteligente de apoyo al pequeño productor",
              version="0.2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

MAX_UPLOAD_MB = 8
VERSION = "1.0.0"


async def _leer_upload(archivo: UploadFile, max_mb: int = MAX_UPLOAD_MB) -> bytes:
    data = await archivo.read()
    if len(data) > max_mb * 1024 * 1024:
        raise HTTPException(413, f"Archivo muy grande (máx. {max_mb} MB)")
    if not data:
        raise HTTPException(400, "Archivo vacío")
    return data


def _json(nombre: str):
    p = MODELS / nombre
    if not p.exists():
        raise HTTPException(404, f"Métricas no encontradas: {nombre}. "
                                 "Ejecuta los scripts/train_*.py")
    return json.loads(p.read_text(encoding="utf-8"))


# ---------- esquemas ----------
class CultivoIn(BaseModel):
    """Either a district (ubigeo) or the manual conditions of a place."""
    ubigeo: str | None = Field(None, pattern=r"^\d{6}$")
    altitud: float | None = Field(None, ge=0, le=7000)
    temp_media: float | None = Field(None, ge=-20, le=40)
    lluvia_anual: float | None = Field(None, ge=0, le=12000)
    riego: bool = False
    region_natural: Literal["costa", "sierra", "selva"] | None = None


class PronosticoIn(BaseModel):
    producto: str
    pasos: int = Field(6, ge=3, le=12)


class ResumenIn(BaseModel):
    texto: str
    n_frases: int = Field(3, ge=2, le=8)
    metodo: Literal["primeras", "textrank", "textrank_mmr"] | None = None


class RougeIn(BaseModel):
    referencia: str
    candidato: str


# ---------- salud ----------
@app.get("/api/salud")
def salud():
    grupos_tabla = None
    if GRUPOS_MODEL.exists():
        por_producto = json.loads(GRUPOS_MODEL.read_text(encoding="utf-8"))["tabla"]
        # Same orientation as before: feature -> product -> value.
        grupos_tabla = {c: {p: round(f[c], 3) for p, f in por_producto.items()}
                        for c in M_grupos.FEATURE_COLS}
    return {
        "modelos": {
            "cultivo": CULTIVO_MODEL.exists(),
            "precios": {p: (MODELS / f"precios_{p}.json").exists()
                        for p in PRODUCTOS_CON_SERIE},
            "grupos": GRUPOS_MODEL.exists(),
            "hojas_real": M_hojas.hay_modelo_real(),
        },
        "productos_con_serie": PRODUCTOS_CON_SERIE,
        "fuente_datos": "precios: reales MIDAGRI SISAP 2010-01..2026-10; imágenes: "
                        "PlantVillage (lab) + PlantDoc (campo); cultivo: INEI ENA 2019/2022/2024 + WorldClim "
                        "(distritos del Perú) (ver informe §4)",
        "version": VERSION,
        "clases_hojas": M_hojas.CLASES,
        "grupos_tabla": grupos_tabla,
        "db_ok": _db_estado()["ok"],
        "total_consultas": _db_contar(),
    }


# ---------- F2 cultivo ----------
@app.post("/api/cultivo/predecir")
def cultivo_predecir(d: CultivoIn):
    if not CULTIVO_MODEL.exists():
        raise HTTPException(404, "Modelo de cultivo no entrenado")
    entrada = d.model_dump()
    manuales = (d.altitud, d.temp_media, d.lluvia_anual, d.region_natural)
    if d.ubigeo and any(v is not None for v in manuales):
        raise HTTPException(422, "Envía un ubigeo o las condiciones a mano, no ambos")
    if not d.ubigeo and None in manuales:
        raise HTTPException(422, "Envía un ubigeo, o altitud, temp_media, lluvia_anual y region_natural")
    try:
        r = M_cultivo.predecir(entrada, CULTIVO_MODEL)
    except ValueError as e:
        raise HTTPException(404 if d.ubigeo else 422, str(e)) from e
    ranking = r.pop("ranking")
    prod = cultivo_a_producto(r["cultivo"])
    r["producto_serie"] = prod if prod in PRODUCTOS_CON_SERIE else None
    r["producto_equivalente"] = prod
    # If the top crop has no Lima wholesale price, offer the best crop that has one.
    r["alternativa"] = None if r["producto_serie"] else mejor_alternativa_con_precio(ranking)
    _log("cultivo", entrada, r)
    return r


@app.get("/api/cultivo/metricas")
def cultivo_metricas():
    return _json(CULTIVO_MODEL.with_suffix(".json").name)


@app.get("/api/cultivo/distritos")
def cultivo_distritos():
    """Districts with data (ENA 2019/2022/2024), for the department > province > district selectors."""
    return M_cultivo.listar_distritos()


# ---------- F3 precios ----------
@app.get("/api/precios/serie")
def precios_serie(producto: str, meses: int = Query(24, ge=1, le=72)):
    try:
        serie = M_precios.cargar_serie(BASE / "data" / "precios_midagri.csv", producto)
    except ValueError as e:
        raise HTTPException(404, str(e)) from e
    s = serie.iloc[-meses:]
    return {"producto": producto,
            "fechas": [d.strftime("%Y-%m") for d in s.index],
            "precios": [round(float(v), 2) for v in s.values]}


def _validar_producto(producto: str) -> None:
    if producto not in PRODUCTOS_CON_SERIE:
        raise HTTPException(404, f"Sin serie de precios para '{producto}'")


@app.post("/api/precios/pronosticar")
def precios_pronosticar(d: PronosticoIn):
    _validar_producto(d.producto)
    cfg = MODELS / f"precios_{d.producto}.json"
    if not cfg.exists():
        raise HTTPException(404, f"Sin modelo para {d.producto}")
    r = M_precios.pronosticar(cfg, BASE / "data" / "precios_midagri.csv", pasos=d.pasos)
    _log("precios", d.model_dump(), r)
    return r


@app.get("/api/precios/metricas")
def precios_metricas(producto: str):
    _validar_producto(producto)
    return _json(f"precios_{producto}.json")


@app.get("/api/precios/todas-metricas")
def precios_todas():
    p = MODELS / "precios_metricas.json"
    if not p.exists():
        raise HTTPException(404, "Ejecuta scripts/train_precios.py")
    return json.loads(p.read_text(encoding="utf-8"))


# ---------- F4 grupos ----------
@app.get("/api/grupos")
def grupos():
    """Grupos de riesgo con etiqueta legible y explicación en lenguaje llano."""
    if not GRUPOS_MODEL.exists():
        raise HTTPException(404, "Modelo de grupos no entrenado")
    m = _json(GRUPOS_MODEL.name)
    tabla = m.pop("tabla")
    m.pop("modelo", None)
    detalle, stats = {}, {}

    def promedio(prods, col):
        return sum(tabla[p][col] for p in prods) / len(prods)

    for gid, prods in m["grupos"].items():
        stats[gid] = {
            "volatilidad": promedio(prods, "volatilidad_mensual"),
            "estacionalidad": promedio(prods, "fuerza_estacional"),
            "tendencia": promedio(prods, "tendencia_anual_pct"),
            "saltos": promedio(prods, "saltos_pct"),
            "n": len(prods),
        }
    orden = sorted(stats, key=lambda g: stats[g]["volatilidad"])
    NIVELES = ["Riesgo bajo", "Riesgo medio", "Riesgo alto"]
    for i, gid in enumerate(orden):
        s = stats[gid]
        if len(orden) == 1:
            nivel = 0
        else:
            nivel = round(i * (len(NIVELES) - 1) / (len(orden) - 1))
        var = round(s["volatilidad"], 1)
        est = round(s["estacionalidad"] * 100, 1)
        saltos = round(s["saltos"], 1)
        if nivel == 0:
            explica = (f"Su precio cambia poco de un mes a otro: en promedio {var}%, con "
                       f"saltos bruscos (±20% o más) en solo {saltos}% de los meses. Es el "
                       f"grupo más seguro para planificar la venta.")
        elif nivel == len(NIVELES) - 1:
            explica = (f"Es el grupo que más se mueve: en promedio {var}% de un mes a otro "
                       f"y saltos bruscos en {saltos}% de los meses. Conviene vender por "
                       f"partes y revisar el precio cada semana.")
        else:
            explica = (f"Se mueve bastante: en promedio {var}% de un mes a otro; la "
                       f"temporada explica {est}% de sus cambios, así que conviene "
                       f"programar la venta fuera del pico de oferta.")
        detalle[gid] = {
            "etiqueta": NIVELES[nivel],
            "explicacion": explica,
            "variacion_media_pct": var,
            "estacionalidad_pct": est,
            "tendencia_anual_pct": round(s["tendencia"], 1),
            "saltos_pct": saltos,
            "productos": m["grupos"][gid],
        }
    m["detalle"] = detalle
    m["orden"] = orden
    m["interpretacion"] = M_grupos.INTERPRETACION
    _log("grupos", {}, {"k": m.get("k"), "grupos": m.get("grupos")})
    return m


# ---------- F5 hojas ----------
@app.post("/api/hojas/predecir")
async def hojas_predecir(archivo: UploadFile = File(...)):
    import asyncio
    if archivo.content_type not in ("image/jpeg", "image/png", "image/webp"):
        raise HTTPException(400, "Sube una imagen JPG/PNG/WEBP")
    data = await _leer_upload(archivo)
    try:
        img = Image.open(io.BytesIO(data))
    except Exception as e:  # noqa: BLE001 - Pillow raises varied errors; never leak them
        raise HTTPException(400, "El archivo no es una imagen válida: sube una foto JPG, PNG o WEBP.") from e
    # CPU-bound (features + predict): no bloquear el event loop
    r = await asyncio.to_thread(M_hojas.predecir, img)
    await asyncio.to_thread(_log, "hojas", {"filename": archivo.filename}, r)
    return r


@app.get("/api/hojas/estado")
def hojas_estado():
    return {"modo": M_hojas.modo_activo(),
            "clases": M_hojas.CLASES,
            "umbral": M_hojas.UMBRAL_CONFIANZA,
            "metricas_disponibles": M_hojas.METRICAS.exists()}


@app.get("/api/hojas/metricas")
def hojas_metricas():
    return _json(M_hojas.METRICAS.name)


# ---------- F6 resumen ----------
@app.post("/api/resumen/texto")
def resumen_texto(d: ResumenIn):
    if not d.texto.strip():
        raise HTTPException(400, "Texto vacío")
    r = M_resumen.resumir_texto(d.texto, n_frases=d.n_frases, metodo=d.metodo)
    _log("resumen", d.model_dump(), r)
    return r


@app.post("/api/resumen/pdf")
async def resumen_pdf(archivo: UploadFile = File(...),
                      n_frases: int = Query(5, ge=2, le=8)):
    if not (archivo.filename or "").lower().endswith(".pdf"):
        raise HTTPException(400, "Sube un PDF")
    import tempfile
    data = await _leer_upload(archivo, max_mb=15)
    # Random name in the system temp dir: concurrent uploads never collide or overwrite.
    with tempfile.NamedTemporaryFile(prefix="agroia_", suffix=".pdf", delete=False) as f:
        f.write(data)
        tmp = Path(f.name)
    try:
        r = M_resumen.resumir_pdf(tmp, n_frases=n_frases)
        _log("resumen", {"filename": archivo.filename, "n_frases": n_frases}, r)
        return r
    except ValueError as e:  # our own, already user-facing (e.g. scanned PDF without text)
        raise HTTPException(422, str(e)) from e
    except Exception as e:  # noqa: BLE001 - damaged or protected PDF; never leak parser errors
        raise HTTPException(400, "No se pudo leer el PDF: puede estar dañado o protegido con contraseña.") from e
    finally:
        tmp.unlink(missing_ok=True)


@app.post("/api/resumen/rouge")
def resumen_rouge(d: RougeIn):
    r = M_resumen.rouge1_manual(d.referencia, d.candidato)
    _log("resumen", {"referencia": d.referencia[:200], "candidato": d.candidato[:200]}, r)
    return r


@app.get("/api/resumen/ejemplo")
def resumen_ejemplo():
    """A real article from the evaluation corpus, with citation and the authors' abstract."""
    corpus = BASE / "data" / "resumen_corpus.jsonl"
    if corpus.exists():
        docs = [json.loads(x) for x in corpus.read_text(encoding="utf-8").splitlines() if x.strip()]
        if docs:
            d = M_resumen.elegir_ejemplo(docs)  # shortest article of the agricultural journal
            return {"texto": d["texto"], "resumen_autores": d["resumen_autores"],
                    "fuente": {k: d.get(k) for k in ("titulo", "revista", "anio", "url", "doi", "licencia")}}
    p = BASE / "data" / "boletin_midagri_ejemplo.txt"
    return {"texto": p.read_text(encoding="utf-8") if p.exists() else "", "resumen_autores": None, "fuente": None}


@app.get("/api/resumen/metricas")
def resumen_metricas():
    return _json(M_resumen.METRICAS.name)


# ---------- registro de actividad (SQLite local, de main) ----------
@app.get("/api/historial")
def historial_listar(limite: int = Query(20, ge=1, le=100)):
    return {"total": _db_contar(), "limite": limite, "consultas": _db_ultimas(limite)}


@app.delete("/api/historial")
def historial_borrar():
    eliminadas = _db_limpiar()
    return {"eliminadas": eliminadas, "total": _db_contar()}
