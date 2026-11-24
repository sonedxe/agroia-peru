"""Módulo 5 — Resumen: TextRank extractivo para boletines MIDAGRI / INIA.

Sin dependencias pesadas: TF-IDF (sklearn) + PageRank (numpy).
Interfaz: entrenar() no aplica (no supervisado) / resumir_texto() / evaluar_rouge1().
Soporta PDF vía pypdf y texto pegado.
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

SENT_SPLIT = re.compile(r"(?<=[.!?¿¡])\s+|\n+")


def dividir_frases(texto: str) -> list[str]:
    frases = [f.strip() for f in SENT_SPLIT.split(texto.strip()) if f.strip()]
    return [f for f in frases if len(f.split()) >= 4]


def pagerank(sim: np.ndarray, damping: float = 0.85,
             iters: int = 100, tol: float = 1e-6) -> np.ndarray:
    n = sim.shape[0]
    np.fill_diagonal(sim, 0.0)
    col = sim.sum(axis=0, keepdims=True)
    col[col == 0] = 1.0
    trans = sim / col
    r = np.ones(n) / n
    for _ in range(iters):
        nuevo = (1 - damping) / n + damping * trans @ r
        if np.abs(nuevo - r).sum() < tol:
            r = nuevo
            break
        r = nuevo
    return r


def resumir_texto(texto: str, n_frases: int = 3) -> dict:
    frases = dividir_frases(texto)
    if not frases:
        return {"resumen": "", "frases": [], "n_origen": 0, "n_resumen": 0}
    if len(frases) <= n_frases:
        return {"resumen": " ".join(frases), "frases": frases,
                "n_origen": len(frases), "n_resumen": len(frases)}
    tfidf = TfidfVectorizer().fit_transform(frases)
    sim = cosine_similarity(tfidf)
    scores = pagerank(sim.copy())
    top = sorted(range(len(frases)), key=lambda i: scores[i], reverse=True)[:n_frases]
    top = sorted(top)  # mantener orden original
    elegidas = [frases[i] for i in top]
    return {"resumen": " ".join(elegidas), "frases": elegidas,
            "n_origen": len(frases), "n_resumen": len(elegidas),
            "tasa_compresion": round(len(elegidas) / len(frases), 3)}


def resumir_pdf(pdf_path: str | Path, n_frases: int = 5) -> dict:
    from pypdf import PdfReader
    reader = PdfReader(str(pdf_path))
    texto = "\n".join([(p.extract_text() or "") for p in reader.pages])
    out = resumir_texto(texto, n_frases=n_frases)
    out["paginas"] = len(reader.pages)
    return out


def rouge1_manual(referencia: str, candidato: str) -> dict:
    """ROUGE-1 (unigramas, F1) implementado a mano para no añadir dependencias."""
    def toks(t):
        return re.findall(r"\w+", t.lower())
    ref, cand = toks(referencia), toks(candidato)
    if not ref or not cand:
        return {"rouge1_f1": 0.0, "precision": 0.0, "recall": 0.0}
    from collections import Counter
    cr, cc = Counter(ref), Counter(cand)
    overlap = sum((cr & cc).values())
    p = overlap / max(len(cand), 1)
    r = overlap / max(len(ref), 1)
    f1 = 2 * p * r / max(p + r, 1e-9)
    return {"rouge1_f1": round(f1, 4), "precision": round(p, 4),
            "recall": round(r, 4)}
