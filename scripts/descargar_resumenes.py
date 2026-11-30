"""Build the evaluation corpus for the summary module from real Peruvian articles.

Source: Scientia Agropecuaria (Universidad Nacional de Trujillo, ISSN 2077-9917) on
SciELO Perú, license CC BY-NC (academic, non-commercial use with attribution).
For each article with Spanish abstract and Spanish HTML full text:
  - reference summary = the abstract written by the authors;
  - text to summarise = the article body, from the Introduction up to the
    References/Acknowledgements (the abstract itself is excluded).

Output (versioned): data/resumen_corpus.jsonl (one article per line, with citation)
Usage: python scripts/descargar_resumenes.py [--max 40]
"""
from __future__ import annotations

import argparse
import html as htmllib
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"
API = "http://articlemeta.scielo.org/api/v1"
ISSN = "2077-9917"
REVISTA = "Scientia Agropecuaria (Universidad Nacional de Trujillo)"
LICENCIA = "CC BY-NC (SciELO Perú)"
UA = {"User-Agent": "agroia-peru-academic/1.0"}

_INICIO = re.compile(r"^\s*(\d+\.\s*)?introducci[oó]n\s*$", re.I)
_FIN = re.compile(r"^\s*(\d+\.\s*)?(referencias|agradecimiento|literatura citada|bibliograf)", re.I)
_TITULO = re.compile(r"^\s*(\d+(\.\d+)*\.?\s*)?[A-ZÁÉÍÓÚÑa-záéíóúñ ,y]{3,60}$")


def _limpiar(fragmento: str) -> str:
    texto = re.sub(r"<[^>]+>", " ", fragmento)
    return re.sub(r"\s+", " ", htmllib.unescape(texto).replace("\xa0", " ")).strip()


def extraer_cuerpo(pagina: str) -> str:
    """Article body (Introduction → References) as paragraphs separated by blank lines."""
    pagina = re.sub(r"<script.*?</script>|<style.*?</style>", "", pagina, flags=re.S | re.I)
    parrafos = [_limpiar(p) for p in re.findall(r"<p[^>]*>(.*?)</p>", pagina, flags=re.S | re.I)]
    cuerpo, dentro = [], False
    for p in parrafos:
        if not p:
            continue
        if not dentro:
            dentro = bool(_INICIO.match(p))
            continue
        if _FIN.match(p):
            break
        if len(p.split()) < 8 and _TITULO.match(p):  # section heading such as "4. Conclusiones"
            continue
        cuerpo.append(p)
    return _unir_guiones("\n\n".join(cuerpo))


def _unir_guiones(texto: str) -> str:
    """Rejoin words split by an inline hyphen ("correspon-diente") when the joined word
    appears elsewhere in the text; real compounds ("socio-económico") are kept."""
    vocabulario = set(re.findall(r"\w+", texto.lower()))

    def unir(m):
        unida = m.group(1) + m.group(2)
        return unida if unida.lower() in vocabulario else m.group(0)
    return re.sub(r"\b([a-záéíóúñ]+)-([a-záéíóúñ]+)\b", unir, texto)


def _json(url: str):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as r:
        return json.load(r)


def _texto(url: str) -> str:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as r:
        return r.read().decode("utf-8", errors="replace")


def recolectar(maximo: int, pausa: float = 0.5) -> list[dict]:
    ids = _json(f"{API}/article/identifiers/?collection=per&issn={ISSN}&limit=1000")["objects"]
    corpus = []
    for o in ids:
        if len(corpus) >= maximo:
            break
        try:
            a = _json(f"{API}/article/?code={o['code']}&collection=per")
        except OSError:
            continue
        resumenes = [x.get("a", "") for x in a["article"].get("v83", []) if x.get("l") == "es"]
        url = a.get("fulltexts", {}).get("html", {}).get("es")
        if not resumenes or not url:
            continue
        try:
            cuerpo = extraer_cuerpo(_texto(url))
        except OSError:
            continue
        if len(cuerpo.split()) < 800:  # skip very short or badly formatted articles
            continue
        titulos = [t.get("_", "") for t in a["article"].get("v12", []) if t.get("l") == "es"]
        resumen = re.sub(r"^\s*Resumen\s*", "", resumenes[0]).strip()
        corpus.append({"pid": o["code"], "doi": o.get("doi"), "anio": a.get("publication_year"),
                       "titulo": titulos[0] if titulos else "", "url": url, "revista": REVISTA,
                       "licencia": LICENCIA, "resumen_autores": resumen, "texto": cuerpo})
        print(f"{len(corpus):2d} {o['code']} {len(cuerpo.split())} palabras", flush=True)
        time.sleep(pausa)
    return corpus


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--max", type=int, default=40)
    a = ap.parse_args(argv)
    try:
        corpus = recolectar(a.max)
    except OSError as e:
        print(f"ERROR: {e}; no se escribe nada", file=sys.stderr)
        return 1
    if len(corpus) < 10:
        print(f"ERROR: solo {len(corpus)} artículos; no se escribe nada", file=sys.stderr)
        return 1
    with open(DATA / "resumen_corpus.jsonl", "w", encoding="utf-8") as f:
        for d in corpus:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
    print(f"OK data/resumen_corpus.jsonl: {len(corpus)} artículos")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
