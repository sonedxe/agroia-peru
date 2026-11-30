"""Módulo 5 — Resumen: TextRank extractivo para boletines MIDAGRI / INIA.

Motor real de apoyo a decisión: TF-IDF español (stopwords + bigramas),
PageRank, MMR anti-redundancia, bonus por cifras (%/S//ton) y por frases de
recomendación (se recomienda/conviene). Extrae además palabras clave y
recomendación accionable.
Interfaz: resumir_texto() / resumir_pdf() / rouge1_manual().
Soporta PDF vía pypdf y texto pegado.
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

SENT_SPLIT = re.compile(r"(?<=[.!?¿¡])\s+|\n+")

PRODUCTOS = ["papa", "arroz", "palta", "cebolla", "tomate", "ajo", "limón", "limon", "zanahoria", "arveja", "frijol", "choclo", "yuca", "camote", "manzana", "naranja"]

STOP_ES = [
    "el", "la", "los", "las", "un", "una", "unos", "unas", "de", "del",
    "en", "y", "o", "que", "se", "por", "para", "con", "sin", "al",
    "como", "más", "muy", "su", "sus", "este", "esta", "estos", "estas",
    "ese", "esa", "lo", "le", "les", "nos", "ante", "entre",
    "durante", "sobre", "tras", "hacia", "desde", "hasta", "donde",
    "cuando", "porque", "pero", "aunque", "también",
    "tanto", "así", "además", "mismo", "misma", "cada", "todo", "toda",
    "fue", "fueron", "ser", "estar", "haber", "hacer", "esto",
    "eso", "cual", "quien", "ni", "tan", "si", "no", "ya", "aun",
]

PAT_CIFRA = re.compile(r"(\d+\s*%|S/\s*\d+|tonelada|kilo|\bkg\b|\b\d+[.,]\d+\b|\b\d+\b)")
PAT_ACCION = re.compile(
    r"(se recomienda|conviene|debe|deben|programar|diversificar|consultar|"
    r"monitorear|escalonar|asociarse|negociar|vigilar|revisar)", re.I)


def dividir_frases(texto: str) -> list[str]:
    frases = [f.strip() for f in SENT_SPLIT.split(texto.strip()) if f.strip()]
    limpias = []
    for f in frases:
        u = f.upper()
        if u.startswith("BOLET") or u.startswith("FUENTE:") or u.startswith("DATOS ILUSTRAT"):
            continue
        if len(f.split()) < 4:
            continue
        limpias.append(f)
    return limpias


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


def _bonus(frase: str) -> float:
    b = 0.0
    if PAT_CIFRA.search(frase):
        b += 0.30
    if PAT_ACCION.search(frase):
        b += 0.20
    n = len(frase.split())
    if 12 <= n <= 32:
        b += 0.05
    return b


def _mmr_elegir(scores: np.ndarray, sim: np.ndarray, frases: list[str],
                n: int, lam: float = 0.85) -> list[int]:
    cands = list(range(len(frases)))
    pos = np.zeros(len(frases))
    if len(frases) > 1:
        pos[0] += 0.04
        pos[-1] += 0.03
    bon = np.array([_bonus(f) for f in frases])
    rel = scores + pos + bon
    elegidos: list[int] = []
    while cands and len(elegidos) < n:
        mejor, mejor_v = None, -1e9
        for i in cands:
            red = max((sim[i][j] for j in elegidos), default=0.0)
            v = lam * rel[i] - (1 - lam) * red
            if v > mejor_v:
                mejor, mejor_v = i, v
        elegidos.append(mejor)
        cands.remove(mejor)
    return sorted(elegidos)


def palabras_clave(frases: list[str], k: int = 8) -> list[str]:
    if not frases:
        return []
    vec = TfidfVectorizer(stop_words=STOP_ES,
                          ngram_range=(1, 2), max_features=200)
    try:
        X = vec.fit_transform(frases)
    except ValueError:
        return []
    punt = np.asarray(X.sum(axis=0)).ravel()
    terms = vec.get_feature_names_out()
    top = sorted(range(len(terms)), key=lambda i: punt[i], reverse=True)[:k]
    return [terms[i] for i in top]


def resumir_texto(texto: str, n_frases: int = 3) -> dict:
    frases = dividir_frases(texto)
    if not frases:
        return {"resumen": "", "frases": [], "n_origen": 0, "n_resumen": 0,
                "palabras_clave": [], "recomendacion": ""}
    if len(frases) <= n_frases:
        rec = next((f for f in frases if PAT_ACCION.search(f)), "")
        return {"resumen": " ".join(frases), "frases": frases,
                "n_origen": len(frases), "n_resumen": len(frases),
                "tasa_compresion": 1.0,
                "palabras_clave": palabras_clave(frases),
                "recomendacion": rec}
    vec = TfidfVectorizer(stop_words=STOP_ES, ngram_range=(1, 2))
    tfidf = vec.fit_transform(frases)
    sim = cosine_similarity(tfidf)
    scores = pagerank(sim.copy())
    top = _mmr_elegir(scores, sim, frases, n_frases)
    elegidas = [frases[i] for i in top]
    rec = next((f for f in elegidas if PAT_ACCION.search(f)),
               next((f for f in frases if PAT_ACCION.search(f)), ""))
    return {"resumen": " ".join(elegidas), "frases": elegidas,
            "n_origen": len(frases), "n_resumen": len(elegidas),
            "tasa_compresion": round(len(elegidas) / len(frases), 3),
            "palabras_clave": palabras_clave(frases),
            "productos": [p for p in PRODUCTOS if p in texto.lower()],
            "recomendacion": rec}


def resumir_pdf(pdf_path: str | Path, n_frases: int = 5) -> dict:
    from pypdf import PdfReader
    reader = PdfReader(str(pdf_path))
    texto = "\n".join([(p.extract_text() or "") for p in reader.pages])
    texto = re.sub(r"\s*\n\s*", " ", texto)
    out = resumir_texto(texto, n_frases=n_frases)
    out["paginas"] = len(reader.pages)
    return out


def rouge1_manual(referencia: str, candidato: str) -> dict:
    """ROUGE-1 (unigramas, F1) con stemming ligero español."""
    SUF = ("ando", "iendo", "aron", "ieron", "ando", "endo",
           "ción", "cion", "mente", "idad", "idades", "es", "s")

    def stem(w: str) -> str:
        for s in SUF:
            if len(w) > len(s) + 3 and w.endswith(s):
                return w[: -len(s)]
        return w

    def toks(t):
        return [stem(w) for w in re.findall(r"\w+", t.lower())
                if w not in STOP_ES and len(w) > 2]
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
