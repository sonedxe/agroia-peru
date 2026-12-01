"""Verificación de coherencia dato → modelo → métricas → documentación.

Versión unificada: comprueba los artefactos reales (data/*.csv con sus fuentes,
modelos JSON/ONNX reproducibles) y el registro de actividad SQLite que aportó
`main`. Falla (exit 1) si una fuente, un modelo o un número publicado no cuadra.

Uso:  python scripts/verificar_coherencia.py
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

OK = []
FAIL = []


def check(nombre: str, cond: bool, detalle: str = "") -> None:
    (OK if cond else FAIL).append(nombre)
    print(("PASS " if cond else "FAIL ") + nombre + ((" · " + detalle) if detalle else ""))


def cargar_json(ruta: str) -> dict:
    return json.loads((BASE / ruta).read_text(encoding="utf-8"))


def filas(ruta: str) -> list[dict]:
    with (BASE / ruta).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main() -> int:
    # --- fuentes declaradas -------------------------------------------------
    enso = cargar_json("data/enso_fuente.json")
    raw = (BASE / "data" / "enso_nino12.csv").read_bytes()
    check("fuente: El Niño SHA-256 del CSV",
          hashlib.sha256(raw).hexdigest() == enso["sha256_csv"])

    precios_fuente = cargar_json("data/precios_midagri_fuente.json")
    ps = filas("data/precios_midagri.csv")
    fechas = sorted(r["fecha"] for r in ps)
    check("fuente: precios SISAP periodo declarado",
          fechas[0].startswith(precios_fuente["periodo"].split(" a ")[0])
          and fechas[-1].startswith(precios_fuente["periodo"].split(" a ")[1]),
          f"{fechas[0]} .. {fechas[-1]}")

    cultivo_fuente = cargar_json("data/cultivo_peru_fuente.json")
    cultivo = filas("data/cultivo_peru_distritos.csv")
    check("fuente: n_distritos == filas del CSV",
          len(cultivo) == cultivo_fuente["n_distritos"], f"{len(cultivo)}")

    # --- cultivo ------------------------------------------------------------
    check("cultivo: ubigeos de 6 dígitos",
          all(r["ubigeo"].isdigit() and len(r["ubigeo"]) == 6 for r in cultivo))
    shares = [c for c in cultivo[0] if c.startswith("share_")]
    check("cultivo: participaciones numéricas",
          all(r[s] not in ("", "NA", "nan") for r in cultivo for s in shares))

    mc = cargar_json("models/cultivo_peru.json")
    check("cultivo: clases del modelo presentes en el CSV",
          set(mc["clases"]).issubset({c[6:] for c in shares}), f"{len(mc['clases'])} clases")
    check("cultivo: n_distritos del modelo == CSV",
          int(mc["n_distritos"]) == len(cultivo))
    cv = mc["validacion_cruzada"]
    check("cultivo: modelo supera a la referencia (top3)",
          cv["bosque_distrito"]["acierto_top3"] > cv["frecuencia_region"]["acierto_top3"],
          f"{cv['bosque_distrito']['acierto_top3']} > {cv['frecuencia_region']['acierto_top3']}")

    # --- precios ------------------------------------------------------------
    por_producto = Counter(r["producto"] for r in ps)
    pm = cargar_json("models/precios_metricas.json")
    check("precios: mismos productos en CSV y métricas",
          set(por_producto) == set(pm), f"{len(por_producto)} productos")
    check("precios: series no vacías", all(v > 0 for v in por_producto.values()))
    check("precios: métricas MAE declaradas",
          all("mae" in v["sarima"] and "mae" in v["baseline"] for v in pm.values()))
    ganadores = sum(1 for v in pm.values() if v["sarima"]["mae"] < v["baseline"]["mae"])
    check("precios: ganadores declarados", ganadores == len(pm), f"{ganadores}/{len(pm)}")
    check("precios: métricas por producto coherentes",
          all(pm[p]["producto"] == p for p in pm))

    # --- hojas --------------------------------------------------------------
    mh = cargar_json("models/hojas.json")
    C = np.array(mh["matriz_confusion"])
    check("hojas: clases == lados de la matriz", C.shape == (len(mh["clases"]), len(mh["clases"])))
    acc = round(float(C.trace() / C.sum()), 4)
    check("hojas: accuracy = traza/total", abs(acc - mh["accuracy"]) <= 5e-4, f"{acc}")
    check("hojas: matriz de confusión == n_test",
          int(C.sum()) == mh["n_test"], f"{int(C.sum())}")
    check("hojas: cobertura del umbral en [0,1]", 0 <= mh["cobertura_umbral_070"] <= 1)
    check("hojas: extractor ONNX presente",
          (BASE / "models" / "mobilenetv2_features.onnx").stat().st_size > 0)

    # --- grupos -------------------------------------------------------------
    mg = cargar_json("models/grupos.json")
    productos = sorted(sum(mg["grupos"].values(), []))
    check("grupos: k == número de grupos", int(mg["k"]) == len(mg["grupos"]))
    check("grupos: silhouette en [-1,1]", -1 <= mg["silhouette"] <= 1, f"{mg['silhouette']}")
    check("grupos: productos cubiertos por las series",
          set(productos).issubset(set(por_producto)), f"{len(productos)} productos")

    # --- resumen ------------------------------------------------------------
    mr = cargar_json("models/resumen.json")
    corpus = (BASE / "data" / "resumen_corpus.jsonl").read_text(encoding="utf-8").splitlines()
    check("resumen: corpus == n_documentos", len(corpus) == mr["n_documentos"], f"{len(corpus)}")
    mejor = max(mr["seleccion"], key=lambda k: mr["seleccion"][k]["rouge1_f1"])
    check("resumen: método declarado es el mejor", mejor == mr["metodo"], mejor)

    # --- registro de actividad (aporte de main) -----------------------------
    from backend.db import contar, estado_db, ultimas
    check("historial: SQLite disponible", estado_db()["ok"])
    check("historial: consulta de historial", isinstance(ultimas(5), list) and contar() >= 0)

    print(f"\n{len(OK)} PASS · {len(FAIL)} FAIL")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
