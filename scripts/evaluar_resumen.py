"""Evaluate the summary methods against the authors' abstracts (ROUGE-1/2/L).

Corpus: data/resumen_corpus.jsonl (real Peruvian articles, see descargar_resumenes.py).
Honest evaluation: a deterministic half of the articles (by hash of their id) is used to
choose the method; the other half is only reported. Each summary has as many sentences
as the authors' abstract (between 3 and 8).
Output: models/resumen.json (chosen method + metrics), read by src/resumen.py.
Usage: python scripts/evaluar_resumen.py
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src import resumen  # noqa: E402

BASE = Path(__file__).resolve().parent.parent
CORPUS = BASE / "data" / "resumen_corpus.jsonl"
METRICAS_KEYS = ("rouge1_f1", "rouge2_f1", "rougeL_f1")


def particion(ids: list[str]) -> tuple[list[str], list[str]]:
    """Deterministic split by hash of the id: (selection, report)."""
    sel = sorted(i for i in ids if int(hashlib.sha256(i.encode()).hexdigest(), 16) % 2 == 0)
    rep = sorted(i for i in ids if i not in set(sel))
    return sel, rep


def n_frases_objetivo(resumen_autores: str) -> int:
    return int(min(8, max(3, len(resumen.dividir_frases(resumen_autores)))))


def evaluar(docs: list[dict]) -> dict:
    out = {}
    for metodo in resumen.METODOS:
        puntos = [resumen.rouge(d["resumen_autores"],
                                resumen.resumir_texto(d["texto"], n_frases_objetivo(d["resumen_autores"]),
                                                      metodo)["resumen"]) for d in docs]
        out[metodo] = {k: round(float(np.mean([p[k] for p in puntos])), 4) for k in METRICAS_KEYS}
    return out


EMPATE = 0.005  # tie-break rule fixed before re-evaluating (DT-29)


def elegir(seleccion: dict) -> str:
    """Highest mean of ROUGE-1, ROUGE-2 and ROUGE-L F1 on the selection half.

    Near tie (difference < EMPATE): prefer textrank_mmr, which avoids repeated sentences.
    """
    prom = {m: float(np.mean([seleccion[m][k] for k in METRICAS_KEYS])) for m in seleccion}
    mejor = max(prom, key=prom.get)
    if "textrank_mmr" in prom and prom[mejor] - prom["textrank_mmr"] < EMPATE:
        return "textrank_mmr"
    return mejor


def main() -> int:
    docs = [json.loads(line) for line in CORPUS.read_text(encoding="utf-8").splitlines() if line.strip()]
    por_id = {d["pid"]: d for d in docs}
    sel, rep = particion(list(por_id))
    m_sel = evaluar([por_id[i] for i in sel])
    m_rep = evaluar([por_id[i] for i in rep])
    metodo = elegir(m_sel)
    salida = {"metodo": metodo, "seleccion": m_sel, "reporte": m_rep,
              "n_documentos": len(docs), "n_seleccion": len(sel), "n_reporte": len(rep),
              "longitud": "tantas frases como el resumen de los autores (3 a 8)",
              "fuente": "3 revistas de SciELO Perú (Scientia Agropecuaria, Ecología Aplicada, Rev. Investigaciones Altoandinas; CC BY y CC BY-NC); referencia = resumen de los autores"}
    (BASE / "models" / "resumen.json").write_text(json.dumps(salida, ensure_ascii=False, indent=2),
                                                  encoding="utf-8")
    print(f"Usa {metodo}")
    for m in resumen.METODOS:
        print(f"{m:13s} selección {m_sel[m]} | reporte {m_rep[m]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
