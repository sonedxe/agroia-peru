"""Genera los PDF entregables en docs/pdf/ desde los .md, con carátula del curso.

La carátula ya trae título, curso, docente e integrantes: el cuerpo del PDF
omite el bloque de título del .md para no repetirlo en la página 2.

Pipeline: pandoc (md → HTML) + Chrome headless (HTML → PDF).

Uso:  python3 scripts/generar_pdfs.py   (requiere pandoc y Google Chrome)
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DOCS = BASE / "docs"
PDF = DOCS / "pdf"
CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

PORTADA = {
    "informe": ("Informe Técnico de Desarrollo", "AgroIA_Informe_Tecnico.pdf",
                "Informe técnico de desarrollo", "docs/informe-tecnico.md", "informe"),
    "instalacion": ("Manual de Instalación", "AgroIA_Manual_Instalacion.pdf",
                    "Manual de instalación", "docs/manual-instalacion.md", "instalacion"),
    "usuario": ("Manual de Usuario", "AgroIA_Manual_Usuario.pdf",
                "Manual de usuario", "docs/manual-usuario.md", "usuario"),
}

NOMBRES = """León Robles, Illary Marcelo<br>
Chavez Gave, Jose Luis<br>
Limachi Sarmiento, José Luis<br>
Gutierrez Campos, Edson Luis<br>
Arias Chumpitaz, Giovanni"""

CSS_BASE = """
@page { size: A4; margin: 2.2cm 2cm 2.2cm 2cm; }
body { font-family: sans-serif; font-size: 10.5pt; line-height: 1.5; color: #222; }
.portada { text-align: center; padding-top: 3cm; }
.portada .escudo svg { width: 3.6cm; height: auto; margin-bottom: 0.6cm; }
.portada .fac { font-size: 12pt; }
.portada .titulo-doc { font-size: 16pt; font-weight: bold; margin-top: 1.2cm; }
.portada .proyecto { font-size: 14pt; margin-top: 0.4cm; }
.portada .grupo { margin-top: 1.2cm; font-size: 11pt; }
h1 { font-size: 17pt; color: #1d3a2a; }
h2 { font-size: 13pt; color: #1d3a2a; border-bottom: 1px solid #ccc; padding-bottom: 4px; }
h3, h4 { color: #1d3a2a; }
table { border-collapse: collapse; width: 100%; font-size: 9pt; margin: 0.6em 0; }
th, td { border: 1px solid #bbb; padding: 4px 6px; text-align: left; vertical-align: top; }
img { max-width: 100%; }
pre, code { font-size: 8.5pt; background: #f4f4f4; }
pre { padding: 8px; white-space: pre-wrap; }
a { color: #1d3a2a; }
"""

CSS_PIE = """
@page { @bottom-center { content: "AgroIA Perú · __PIE__ · Página " counter(page);
  font-size: 8pt; color: #6b6b6b; font-family: sans-serif; } }
"""


def cuerpo_sin_portada(md: str, modo: str) -> str:
    """Quita el bloque de título del .md (la carátula del PDF ya lo trae)."""
    lineas = md.splitlines()
    if modo == "informe":
        # Informe: quitar todo hasta la primera sección "## ".
        for i, ln in enumerate(lineas):
            if ln.startswith("## "):
                return "\n".join(lineas[i:])
        return md
    # Manuales: quitar solo la primera línea "# ...".
    if lineas and lineas[0].startswith("# "):
        return "\n".join(lineas[1:]).lstrip("\n")
    return md


def md_a_html(md: str) -> str:
    r = subprocess.run(
        ["pandoc", "--from", "gfm", "--to", "html5", "--resource-path", str(DOCS)],
        input=md, capture_output=True, text=True, check=True)
    return r.stdout


def escudo_inline() -> str:
    """Escudo UNMSM en línea (un <img> file:// no siempre lo pinta al imprimir)."""
    svg = (DOCS / "img" / "escudo-unmsm.svg").read_text(encoding="utf-8")
    svg = svg[svg.find("<svg"):]
    return f'<div class="escudo">{svg}</div>'


def portada_html(subtitulo: str) -> str:
    return f"""<div class="portada">
{escudo_inline()}
<div class="fac">Facultad de Ingeniería de Sistemas e Informática<br>
Escuela Profesional de Ingeniería de Software</div>
<div class="titulo-doc">Software Inteligente - {subtitulo}</div>
<div class="proyecto">AgroIA Perú / Asistente Inteligente para el Agricultor</div>
<div class="grupo"><b>Grupo 4:</b><br>{NOMBRES}<br><br>
<b>Docente:</b><br>Calderón Vilca, David<br><br>
<b>Curso:</b> Software Inteligente<br><br>
Lima, Perú<br>2026</div>
</div>"""


def imprimir(html: str, destino: Path) -> None:
    """Imprime un HTML a PDF con Chrome headless (sin encabezados propios)."""
    tmp = DOCS / ".tmp-pdf.html"
    tmp.write_text(html, encoding="utf-8")
    try:
        r = subprocess.run(
            [str(CHROME), "--headless", "--disable-gpu", "--no-pdf-header-footer",
             f"--print-to-pdf={destino}", str(tmp)],
            capture_output=True, text=True, check=False)
        if not destino.exists():
            raise RuntimeError(f"Chrome no generó el PDF: {r.stderr[-500:]}")
    finally:
        tmp.unlink(missing_ok=True)


def generar(clave: str) -> Path:
    from pypdf import PdfReader, PdfWriter  # import tardío: solo se necesita al generar
    subtitulo, pdf_nombre, pie, md_rel, modo = PORTADA[clave]
    md = (BASE / md_rel).read_text(encoding="utf-8")
    html_cuerpo = md_a_html(cuerpo_sin_portada(md, modo))
    html_portada = (f"<html><head><meta charset='utf-8'><style>{CSS_BASE}</style>"
                    f"</head><body>{portada_html(subtitulo)}</body></html>")
    html_cuerpo = (f"<html><head><meta charset='utf-8'><style>{CSS_BASE}"
                   f"{CSS_PIE.replace('__PIE__', pie)}</style></head>"
                   f"<body>{html_cuerpo}</body></html>")
    destino = PDF / pdf_nombre
    tmp_portada = PDF / ".portada.pdf"
    tmp_cuerpo = PDF / ".cuerpo.pdf"
    imprimir(html_portada, tmp_portada)
    imprimir(html_cuerpo, tmp_cuerpo)
    writer = PdfWriter()
    for tmp in (tmp_portada, tmp_cuerpo):
        for pagina in PdfReader(str(tmp)).pages:
            writer.add_page(pagina)
        tmp.unlink(missing_ok=True)
    with open(destino, "wb") as f:
        writer.write(f)
    return destino


def main() -> int:
    PDF.mkdir(parents=True, exist_ok=True)
    for clave in ("informe", "instalacion", "usuario"):
        try:
            destino = generar(clave)
            print(f"OK {destino.relative_to(BASE)} ({destino.stat().st_size // 1024} KB)")
        except Exception as e:  # noqa: BLE001 - informar qué documento falló
            print(f"FALLO {clave}: {e}")
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
