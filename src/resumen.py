"""Módulo 5 — Resumen extractivo de textos agrícolas en español.

Métodos (se comparan con ROUGE contra resúmenes escritos por los autores de
artículos reales; ver scripts/evaluar_resumen.py):
  - primeras: las primeras n frases (referencia fuerte en textos técnicos).
  - textrank: grafo de frases por similitud TF-IDF + PageRank.
  - textrank_mmr: TextRank con Maximal Marginal Relevance para no repetir frases.
Tokenización en español: minúsculas, sin tildes y sin palabras vacías.
El separador de frases une los renglones de un PDF, las palabras cortadas con guion
y respeta abreviaturas y números.
Interfaz: resumir_texto() / resumir_pdf() / rouge(); no requiere entrenamiento.
"""
from __future__ import annotations

import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

METODOS = ("primeras", "textrank", "textrank_mmr")
LAMBDA_MMR = 0.7
UMBRAL_REDUNDANCIA = 0.6  # a sentence this similar to an already chosen one is skipped
METRICAS = Path(__file__).resolve().parent.parent / "models" / "resumen.json"

STOPWORDS = set("""
a al algo algun alguna algunas alguno algunos ante antes aqui asi aun bien cada como con contra cual
cuales cuando de del desde donde dos e el ella ellas ello ellos en entre era eran es esa esas ese eso esos
esta estaba estado estan estar estas este esto estos fue fueron ha han hasta hay la las le les lo los mas
me mi mientras muy mucho muchos ni no nos o otra otras otro otros para pero poco por porque que quien se
sea segun ser si sin sino sobre son su sus tal tambien tan tanto te tiene tienen todo todos tras tu un una
uno unos y ya ademas asimismo cuya cuyo dicha dicho entonces este esto fueron sido siendo cual cuales
""".split())
ABREVIATURAS = ("Dr", "Dra", "Sr", "Sra", "Srta", "Ing", "Lic", "Mg", "Prof", "aprox", "Fig", "fig", "Tab",
                "pág", "Pág", "etc", "vs", "Av", "Ud", "Uds", "Ej", "ej", "cap", "Cap", "N", "No", "et al", "S")
_ABREV_RE = re.compile(r"\b(" + "|".join(re.escape(a) for a in ABREVIATURAS) + r")\.")
_FIN_FRASE = re.compile(r"(?<=[.!?])\s+(?=[\"“(¿¡]?[A-ZÁÉÍÓÚÑ0-9])")
_PUNTO = "․"  # placeholder for protected dots


def dividir_frases(texto: str) -> list[str]:
    texto = re.sub(r"(\w)-\n(\w)", r"\1\2", texto)          # hyphenation at line end
    parrafos = re.split(r"\n\s*\n", texto.strip())
    frases = []
    for p in parrafos:
        p = re.sub(r"\s*\n\s*", " ", p)                      # PDF line breaks inside a paragraph
        p = _ABREV_RE.sub(lambda m: m.group(1) + _PUNTO, p)
        for f in _FIN_FRASE.split(p):
            f = f.replace(_PUNTO, ".").strip()
            if len(f.split()) >= 4:
                frases.append(f)
    return frases


MAX_PALABRAS_FRASE = 60
_ANIO = re.compile(r"\b(19|20)\d{2}\b")


def frase_util(f: str) -> bool:
    """False for sentences that are noise as summary candidates: citation lists, tables or
    figure captions, mostly numbers, or overlong run-ons (often PDF/HTML artefacts)."""
    palabras = f.split()
    if len(palabras) > MAX_PALABRAS_FRASE:
        return False
    if re.match(r"^\s*(Tabla|Cuadro|Figura|Fig\.|Gráfico)\s*\d", f):
        return False
    if f.count("et al") + len(_ANIO.findall(f)) >= 3:
        return False
    numericas = sum(any(c.isdigit() for c in w) for w in palabras)
    return numericas / max(len(palabras), 1) <= 0.25


def tokens(texto: str) -> list[str]:
    plano = unicodedata.normalize("NFKD", texto.lower()).encode("ascii", "ignore").decode()
    return [t for t in re.findall(r"[a-z0-9]+", plano) if t not in STOPWORDS and len(t) > 1]


def pagerank(sim: np.ndarray, damping: float = 0.85, iters: int = 100, tol: float = 1e-6) -> np.ndarray:
    n = sim.shape[0]
    sim = sim.copy()
    np.fill_diagonal(sim, 0.0)
    col = sim.sum(axis=0, keepdims=True)
    col[col == 0] = 1.0
    trans = sim / col
    r = np.ones(n) / n
    for _ in range(iters):
        nuevo = (1 - damping) / n + damping * trans @ r
        if np.abs(nuevo - r).sum() < tol:
            return nuevo
        r = nuevo
    return r


def _similitud(frases: list[str]) -> np.ndarray:
    tfidf = TfidfVectorizer(tokenizer=tokens, lowercase=False, token_pattern=None).fit_transform(frases)
    return cosine_similarity(tfidf)


def _seleccionar(frases: list[str], n: int, metodo: str) -> list[int]:
    if metodo == "primeras":
        return list(range(n))
    sim = _similitud(frases)
    puntaje = pagerank(sim)
    if metodo == "textrank":
        return sorted(range(len(frases)), key=lambda i: -puntaje[i])[:n]
    rel = puntaje / puntaje.max()
    elegidas: list[int] = []
    while len(elegidas) < n:
        def redundancia(i):
            return max(sim[i, j] for j in elegidas) if elegidas else 0.0
        resto = [i for i in range(len(frases)) if i not in elegidas]
        no_repetidas = [i for i in resto if redundancia(i) <= UMBRAL_REDUNDANCIA] or resto
        elegidas.append(max(no_repetidas, key=lambda i: LAMBDA_MMR * rel[i] - (1 - LAMBDA_MMR) * redundancia(i)))
    return elegidas


def metodo_por_defecto() -> str:
    if METRICAS.exists():
        return json.loads(METRICAS.read_text(encoding="utf-8")).get("metodo", "textrank_mmr")
    return "textrank_mmr"


def resumir_texto(texto: str, n_frases: int = 3, metodo: str | None = None) -> dict:
    metodo = metodo or metodo_por_defecto()
    if metodo not in METODOS:
        raise ValueError(f"Método desconocido: {metodo}")
    frases = dividir_frases(texto)
    if not frases:
        return {"resumen": "", "frases": [], "n_origen": 0, "n_resumen": 0, "metodo": metodo}
    if len(frases) <= n_frases:
        return {"resumen": " ".join(frases), "frases": frases, "n_origen": len(frases),
                "n_resumen": len(frases), "metodo": metodo}
    # Noisy sentences (citations, tables...) are counted but never chosen.
    candidatas = [i for i, f in enumerate(frases) if frase_util(f)]
    if len(candidatas) < n_frases:
        candidatas = list(range(len(frases)))
    elegidos = _seleccionar([frases[i] for i in candidatas], n_frases, metodo)
    idx = sorted(candidatas[j] for j in elegidos)  # keep original order
    elegidas = [frases[i] for i in idx]
    return {"resumen": " ".join(elegidas), "frases": elegidas, "n_origen": len(frases),
            "n_resumen": len(elegidas), "tasa_compresion": round(len(elegidas) / len(frases), 3),
            "metodo": metodo}


REVISTA_EJEMPLO = "Scientia Agropecuaria"  # the corpus journal devoted to agriculture


def elegir_ejemplo(docs: list[dict]) -> dict:
    """Demo article: the shortest one from the agricultural journal (reads best and is
    on topic); the shortest overall if that journal is missing."""
    agricolas = [d for d in docs if d.get("revista", "").startswith(REVISTA_EJEMPLO)]
    return min(agricolas or docs, key=lambda d: len(d["texto"]))


_NUMERO_PAGINA = re.compile(r"^\s*((p[aá]gina|p[aá]g\.?|page)\s*)?\d+(\s*(de|/|of)\s*\d+)?\s*$", re.I)


def unir_paginas(paginas: list[str]) -> str:
    """Join PDF pages dropping page numbers and running headers/footers: lines that
    repeat (ignoring digits) on at least half of the pages of a multi-page document."""
    lineas = [[l.strip() for l in p.splitlines()] for p in paginas]
    clave = lambda l: re.sub(r"\d+", "#", l)  # noqa: E731 - "Página 1" and "Página 2" match
    repetidas = set()
    if len(paginas) >= 2:
        conteo = Counter(k for ls in lineas for k in {clave(l) for l in ls if l})
        repetidas = {k for k, n in conteo.items() if n >= max(2, len(paginas) / 2)}
    return "\n".join(l for ls in lineas for l in ls
                     if l and clave(l) not in repetidas and not _NUMERO_PAGINA.match(l))


def resumir_pdf(pdf_path: str | Path, n_frases: int = 5, metodo: str | None = None) -> dict:
    from pypdf import PdfReader
    reader = PdfReader(str(pdf_path))
    texto = unir_paginas([p.extract_text() or "" for p in reader.pages])
    if not dividir_frases(texto):
        raise ValueError("El PDF no tiene texto que se pueda leer: parece escaneado (una imagen). "
                         "Usa un PDF con texto o copia el texto y pégalo.")
    out = resumir_texto(texto, n_frases=n_frases, metodo=metodo)
    out["paginas"] = len(reader.pages)
    return out


# ---------- ROUGE (implemented by hand, no extra dependencies) ----------
def _f1(solape: int, n_ref: int, n_cand: int) -> tuple[float, float, float]:
    if not n_ref or not n_cand or not solape:
        return 0.0, 0.0, 0.0
    p, r = solape / n_cand, solape / n_ref
    return p, r, 2 * p * r / (p + r)


def _ngramas(t: list[str], n: int) -> Counter:
    return Counter(tuple(t[i:i + n]) for i in range(len(t) - n + 1))


def _lcs(a: list[str], b: list[str]) -> int:
    prev = [0] * (len(b) + 1)
    for x in a:
        cur = [0]
        for j, y in enumerate(b, start=1):
            cur.append(prev[j - 1] + 1 if x == y else max(prev[j], cur[j - 1]))
        prev = cur
    return prev[-1]


def rouge(referencia: str, candidato: str) -> dict:
    """ROUGE-1, ROUGE-2 and ROUGE-L F1 over Spanish content tokens."""
    ref, cand = tokens(referencia), tokens(candidato)
    out = {}
    for n in (1, 2):
        gr, gc = _ngramas(ref, n), _ngramas(cand, n)
        p, r, f = _f1(sum((gr & gc).values()), sum(gr.values()), sum(gc.values()))
        out[f"rouge{n}_f1"] = round(f, 4)
        if n == 1:
            out["precision"], out["recall"] = round(p, 4), round(r, 4)
    out["rougeL_f1"] = round(_f1(_lcs(ref, cand), len(ref), len(cand))[2], 4)
    return out


def rouge1_manual(referencia: str, candidato: str) -> dict:
    """Backwards-compatible name used by the API (/api/resumen/rouge)."""
    return rouge(referencia, candidato)
