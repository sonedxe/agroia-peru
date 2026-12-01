"""Smoke test: verifica los endpoints y genera docs/evidencia_smoke.json.

La evidencia incluye la fecha, la fuente de datos y las cifras clave de cada
modelo (bloque "hechos"), no solo los códigos HTTP.

Uso: ./.venv/bin/python scripts/smoke.py  (con el backend en :8000)
La rúbrica (docs/rubrica.md) cita este archivo como evidencia reproducible.
"""
import json
import sys
from collections import Counter
from datetime import datetime
import urllib.request
from pathlib import Path

BASE = "http://localhost:8000"
OUT = Path(__file__).resolve().parent.parent / "docs" / "evidencia_smoke.json"
resultados = []


def check(nombre, metodo, ruta, cuerpo=None, archivo=None, espera=200):
    import io
    import mimetypes
    url = BASE + ruta
    data, headers = None, {}
    if archivo:
        limite = "----agroia" + "x" * 8
        with open(archivo, "rb") as f:
            contenido = f.read()
        tipo = mimetypes.guess_type(archivo)[0] or "application/octet-stream"
        data = (f"--{limite}\r\nContent-Disposition: form-data; name=\"archivo\"; "
                f"filename=\"{Path(archivo).name}\"\r\nContent-Type: {tipo}\r\n\r\n"
                ).encode() + contenido + f"\r\n--{limite}--\r\n".encode()
        headers = {"Content-Type": f"multipart/form-data; boundary={limite}"}
    elif cuerpo is not None:
        data = json.dumps(cuerpo).encode()
        headers = {"Content-Type": "application/json"}
    req = urllib.request.Request(url, data=data, headers=headers, method=metodo)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            body = json.loads(r.read().decode())
            ok = r.status == espera
            extra = {"status": r.status}
    except Exception as e:
        ok, body, extra = False, {}, {"error": str(e)[:200]}
    resultados.append({"prueba": nombre, "ok": ok, "detalle": extra})
    print(("PASS " if ok else "FAIL ") + nombre)
    return body if ok else {}


if __name__ == "__main__":
    s = check("salud", "GET", "/api/salud")
    assert s.get("modelos", {}).get("cultivo"), "falta modelo cultivo"
    c = check("cultivo.predecir", "POST", "/api/cultivo/predecir", {"ubigeo": "210101"})  # Puno
    assert c.get("cultivo") == "papa" and c.get("observado"), c
    assert c.get("producto_serie") or c.get("alternativa"), c
    cm = check("cultivo.metricas", "GET", "/api/cultivo/metricas")
    check("precios.serie", "GET", "/api/precios/serie?producto=papa&meses=12")
    p = check("precios.pronosticar", "POST", "/api/precios/pronosticar",
              {"producto": "papa", "pasos": 3})
    assert len(p.get("pronostico", [])) == 3, p
    check("precios.metricas", "GET", "/api/precios/metricas?producto=papa")
    pt = check("precios.todas", "GET", "/api/precios/todas-metricas")
    g = check("grupos", "GET", "/api/grupos")
    assert g.get("silhouette", 0) > 0, g
    e = check("hojas.estado", "GET", "/api/hojas/estado")
    assert e.get("modo") == "mobilenet_onnx", e
    hm = check("hojas.metricas", "GET", "/api/hojas/metricas")
    check("resumen.texto", "POST", "/api/resumen/texto",
          {"texto": "La papa bajó por mayor oferta. El arroz siguió estable. "
                    "La palta subió por estacionalidad.", "n_frases": 2})
    ej = check("resumen.ejemplo", "GET", "/api/resumen/ejemplo")
    assert ej.get("fuente") and ej.get("resumen_autores"), "el ejemplo debe ser un artículo real citado"
    rm = check("resumen.metricas", "GET", "/api/resumen/metricas")
    check("resumen.rouge", "POST", "/api/resumen/rouge",
          {"referencia": "La papa bajó por mayor oferta.",
           "candidato": "La papa bajó por mayor oferta de Huánuco."})
    hechos = {
        "fuente_datos": s.get("fuente_datos"),
        "precios": {"productos": len(pt),
                    "modelo_usado": dict(Counter(v.get("modelo", "?") for v in pt.values())),
                    "evaluacion": next(iter(pt.values()), {}).get("evaluacion")},
        "grupos": {k: g.get(k) for k in ("algoritmo", "k", "silhouette")},
        "cultivo": {"modelos": cm.get("modelos"), "n_distritos": cm.get("n_distritos"),
                    "acierto_top3_prueba": {k: cm.get("prueba", {}).get(v, {}).get("acierto_top3")
                                            for k, v in (cm.get("modelos") or {}).items()},
                    "referencia_region_top3_prueba": cm.get("prueba", {}).get("frecuencia_region", {})
                    .get("acierto_top3")},
        "resumen": {"metodo": rm.get("metodo"), "n_documentos": rm.get("n_documentos"),
                    "reporte": (rm.get("reporte") or {}).get(rm.get("metodo", ""))},
        "hojas": {"modo": e.get("modo"), "modelo": hm.get("modelo"), "f1_laboratorio": hm.get("f1_macro"),
                  "campo": hm.get("campo", {}).get(hm.get("modelo", ""))},
    }
    OUT.write_text(json.dumps({"backend": BASE, "fecha": datetime.now().isoformat(timespec="seconds"),
                               "hechos": hechos, "pruebas": resultados},
                              ensure_ascii=False, indent=2), encoding="utf-8")
    fallos = [r for r in resultados if not r["ok"]]
    print(f"{len(resultados) - len(fallos)}/{len(resultados)} en verde -> {OUT}")
    sys.exit(1 if fallos else 0)
