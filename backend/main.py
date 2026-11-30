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
from pydantic import BaseModel, Field
from PIL import Image

from src import cultivo as M_cultivo
from src import grupos as M_grupos
from src import hojas as M_hojas
from src import precios as M_precios
from src import resumen as M_resumen
from src.utils import (BASE, CULTIVO_MODEL, GRUPOS_MODEL, HOJAS_MODEL, MODELS,
                       PRODUCTOS_CON_SERIE, aptitud_climatica, aptitud_peru,
                       cultivo_a_producto, etiqueta_es)
from backend.db import contar as _db_contar
from backend.db import estado_db as _db_estado
from backend.db import limpiar as _db_limpiar
from backend.db import log_consulta as _log
from backend.db import ultimas as _db_ultimas

app = FastAPI(title="AgroIA Perú API",
              description="Software inteligente de apoyo al pequeño productor",
              version="1.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

MAX_UPLOAD_MB = 8
VERSION = "1.1.0"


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
    N: float = Field(80, ge=0, le=200)
    P: float = Field(45, ge=0, le=200)
    K: float = Field(45, ge=0, le=250)
    temperature: float = Field(24, ge=0, le=45)
    humidity: float = Field(75, ge=0, le=100)
    ph: float = Field(6.5, ge=3, le=10)
    rainfall: float = Field(180, ge=0, le=5000)
    altitud: float | None = Field(None, ge=0, le=5000,
                                  description="Altitud de la chacra (msnm)")
    riego: bool = Field(False, description="¿Tiene riego disponible?")


class PronosticoIn(BaseModel):
    producto: str
    pasos: int = Field(6, ge=3, le=12)


class ResumenIn(BaseModel):
    texto: str
    n_frases: int = Field(3, ge=2, le=8)


class RougeIn(BaseModel):
    referencia: str
    candidato: str


# ---------- salud ----------
@app.get("/api/salud")
def salud():
    import joblib
    grupos_tabla = None
    if GRUPOS_MODEL.exists():
        grupos_tabla = joblib.load(GRUPOS_MODEL)["tabla"].round(3).to_dict()
    return {
        "modelos": {
            "cultivo": CULTIVO_MODEL.exists(),
            "precios": {p: (MODELS / f"sarima_{p}.pkl").exists()
                        for p in PRODUCTOS_CON_SERIE},
            "grupos": GRUPOS_MODEL.exists(),
            "hojas_real": M_hojas.hay_modelo_real(),
        },
        "productos_con_serie": PRODUCTOS_CON_SERIE,
        "fuente_datos": "cultivo REAL Kaggle 2200 filas + precios 15x72 "
                        "anclados en boletines MIDAGRI (aumentacion temporal "
                        "declarada, ver informe S4) + hojas reales PlantVillage "
                        "+ resumen piloto 3 docs + historial SQLite",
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
    r = M_cultivo.predecir(d.model_dump(), CULTIVO_MODEL)
    prod = cultivo_a_producto(r["cultivo"])
    r["producto_serie"] = prod if prod in PRODUCTOS_CON_SERIE else None
    r["cultivo_es"] = etiqueta_es(r["cultivo"])
    r["aptitud_peru"] = aptitud_peru(r["cultivo"])
    r["aptitud_clima"] = aptitud_climatica(r["cultivo"], d.model_dump())
    for t in r.get("top3", []):
        t["cultivo_es"] = etiqueta_es(t.get("cultivo", ""))
        t["aptitud_peru"] = aptitud_peru(t.get("cultivo", ""))
    r["producto_equivalente"] = prod
    try:
        _log("cultivo", d.model_dump(), r)
    except Exception:
        pass
    return r


@app.get("/api/cultivo/metricas")
def cultivo_metricas():
    return _json("rf_cultivo.json")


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


@app.post("/api/precios/pronosticar")
def precios_pronosticar(d: PronosticoIn):
    mpkl = MODELS / f"sarima_{d.producto}.pkl"
    if not mpkl.exists():
        raise HTTPException(404, f"Sin modelo para {d.producto}")
    r = M_precios.pronosticar(mpkl, pasos=d.pasos)
    try:
        _log("precios", d.model_dump(), r)
    except Exception:
        pass
    return r


@app.get("/api/precios/metricas")
def precios_metricas(producto: str):
    return _json(f"sarima_{producto}.json")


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
    import joblib
    if not GRUPOS_MODEL.exists():
        raise HTTPException(404, "Modelo de grupos no entrenado")
    m = _json("kmeans_grupos.json")
    tabla = joblib.load(GRUPOS_MODEL)["tabla"]
    detalle, stats = {}, {}
    for gid, prods in m["grupos"].items():
        sub = tabla.loc[[p for p in prods if p in tabla.index]]
        stats[gid] = {
            "volatilidad": float(sub["cv_volatilidad"].mean()),
            "estacionalidad": float(sub["fuerza_estacional"].mean()),
            "tendencia": float(sub["pendiente_norm"].mean()),
            "n": len(sub),
        }
    orden = sorted(stats, key=lambda g: stats[g]["volatilidad"])
    NIVELES = ["Riesgo bajo", "Riesgo medio", "Riesgo alto"]
    for i, gid in enumerate(orden):
        s = stats[gid]
        if len(orden) == 1:
            nivel = 0
        else:
            nivel = round(i * (len(NIVELES) - 1) / (len(orden) - 1))
        var = round(s["volatilidad"] * 100, 1)
        est = round(s["estacionalidad"] * 100, 1)
        if nivel == 0:
            explica = (f"Su precio cambia poco de un mes a otro: variación media de "
                       f"{var}% y temporada de {est}%. Es el grupo más seguro para "
                       f"planificar la venta.")
        elif nivel == len(NIVELES) - 1:
            explica = (f"Es el grupo que más se mueve: variación media de {var}% y "
                       f"temporada de {est}%. Conviene vender por partes y revisar el "
                       f"precio cada semana.")
        else:
            explica = (f"Se mueve bastante: variación media de {var}% y temporada de "
                       f"{est}%. Buena parte del cambio se repite cada año, así que "
                       f"conviene programar la venta fuera del pico de oferta.")
        detalle[gid] = {
            "etiqueta": NIVELES[nivel],
            "explicacion": explica,
            "variacion_media_pct": var,
            "estacionalidad_pct": est,
            "tendencia_anual_pct": round(s["tendencia"], 1),
            "productos": m["grupos"][gid],
        }
    m["detalle"] = detalle
    m["orden"] = orden
    m["interpretacion"] = M_grupos.INTERPRETACION
    por_producto = {}
    for prod in tabla.index:
        f = tabla.loc[prod].to_dict()
        por_producto[prod] = M_grupos.accion_riesgo(f)
    m["por_producto"] = por_producto
    try:
        _log("grupos", {}, {"k": m.get("k"),
                            "silhouette": m.get("silhouette"),
                            "orden": orden})
    except Exception:
        pass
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
    except Exception as e:
        raise HTTPException(400, f"Imagen inválida: {e}") from e
    # CPU-bound (features + predict): no bloquear el event loop
    r = await asyncio.to_thread(M_hojas.predecir, img)
    try:
        _log("hojas", {"filename": archivo.filename,
                       "content_type": archivo.content_type},
             r)
    except Exception:
        pass
    return r


@app.get("/api/hojas/estado")
def hojas_estado():
    return {"modo": M_hojas.modo_activo(),
            "clases": M_hojas.CLASES,
            "cobertura": M_hojas.COBERTURA,
            "umbral": M_hojas.UMBRAL_CONFIANZA,
            "metricas_disponibles": (MODELS / "hojas_sklearn.json").exists()}


@app.get("/api/hojas/metricas")
def hojas_metricas():
    return _json("hojas_sklearn.json")


# ---------- F6 resumen ----------
@app.post("/api/resumen/texto")
def resumen_texto(d: ResumenIn):
    if not d.texto.strip():
        raise HTTPException(400, "Texto vacío")
    r = M_resumen.resumir_texto(d.texto, n_frases=d.n_frases)
    try:
        _log("resumen", d.model_dump(), r)
    except Exception:
        pass
    return r


@app.post("/api/resumen/pdf")
async def resumen_pdf(archivo: UploadFile = File(...),
                      n_frases: int = Query(5, ge=2, le=8)):
    if not (archivo.filename or "").lower().endswith(".pdf"):
        raise HTTPException(400, "Sube un PDF")
    import tempfile
    data = await _leer_upload(archivo, max_mb=15)
    fd, ruta = tempfile.mkstemp(prefix="agroia_", suffix=".pdf")
    tmp = Path(ruta)
    with open(fd, "wb") as f:
        f.write(data)
    try:
        r = M_resumen.resumir_pdf(tmp, n_frases=n_frases)
        try:
            _log("resumen", {"filename": archivo.filename,
                             "n_frases": n_frases}, r)
        except Exception:
            pass
        return r
    except Exception as e:
        raise HTTPException(400, f"No se pudo leer el PDF: {e}") from e
    finally:
        tmp.unlink(missing_ok=True)


@app.post("/api/resumen/rouge")
def resumen_rouge(d: RougeIn):
    r = M_resumen.rouge1_manual(d.referencia, d.candidato)
    try:
        _log("resumen", d.model_dump(), r)
    except Exception:
        pass
    return r


@app.get("/api/resumen/ejemplo")
def resumen_ejemplo():
    p = BASE / "data" / "boletin_midagri_ejemplo.txt"
    return {"texto": p.read_text(encoding="utf-8") if p.exists() else ""}


# ---------- F7 historial (persistencia SQLite) ----------
@app.get("/api/historial")
def historial_listar(limite: int = Query(20, ge=1, le=100)):
    registros = _db_ultimas(limite)
    return {"total": _db_contar(), "limite": limite, "consultas": registros}


@app.delete("/api/historial")
def historial_borrar():
    eliminadas = _db_limpiar()
    return {"eliminadas": eliminadas, "total": _db_contar()}
