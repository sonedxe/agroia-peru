"""Smoke test: verifica los 17 endpoints y genera docs/evidencia_smoke.json.

Uso: ./.venv/bin/python scripts/smoke.py  (con el backend en :8000)
La rúbrica (docs/rubrica.md) cita este archivo como evidencia reproducible.
Cada prueba guarda métricas resumidas reales (no solo status 200).
Espera al backend hasta 60 s antes de empezar.

Honestidad:
- hojas.predecir usa 1 imagen REAL PlantVillage (Tomato healthy, HuggingFace)
  si hay internet; si no, fallback verde = solo conectividad, no precisión.
  La evidencia de precisión es models/hojas_sklearn.json (0.99 en test).
- resumen.rouge usa un par realista (referencia humana vs resumen del
  sistema, F1 ~0.38), no un par casi-idéntico.
- El historial se exporta a docs/historial_ejemplo.json ANTES de vaciarlo.
"""
import base64
import io
import json
import mimetypes
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE = "http://localhost:8000"
OUT = Path(__file__).resolve().parent.parent / "docs" / "evidencia_smoke.json"
resultados = []


def esperar_backend(intentos=60):
    for _ in range(intentos):
        try:
            with urllib.request.urlopen(BASE + "/api/salud", timeout=5) as r:
                if r.status == 200:
                    return True
        except Exception:
            time.sleep(1)
    return False


def check(nombre, metodo, ruta, cuerpo=None, archivo=None, espera=200):
    url = BASE + ruta
    data, headers = None, {}
    if archivo:
        limite = "----agroia" + "x" * 8
        nombre_arch, contenido, tipo = archivo
        data = (f"--{limite}\r\nContent-Disposition: form-data; name=\"archivo\"; "
                f"filename=\"{nombre_arch}\"\r\nContent-Type: {tipo}\r\n\r\n"
                ).encode() + contenido + f"\r\n--{limite}--\r\n".encode()
        headers = {"Content-Type": f"multipart/form-data; boundary={limite}"}
    elif cuerpo is not None:
        data = json.dumps(cuerpo).encode()
        headers = {"Content-Type": "application/json"}
    req = urllib.request.Request(url, data=data, headers=headers, method=metodo)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            body = json.loads(r.read().decode())
            ok = r.status == espera
            extra = {"status": r.status}
    except Exception as e:
        ok, body, extra = False, {}, {"error": str(e)[:300]}
    resultados.append({"prueba": nombre, "ok": ok, "detalle": extra})
    print(("PASS " if ok else "FAIL ") + nombre)
    return body if ok else {}


def registrar(nombre, ok, detalle, cuerpo=None):
    resultados.append({"prueba": nombre, "ok": bool(ok), "detalle": detalle})
    print(("PASS " if ok else "FAIL ") + nombre)
    return cuerpo or {}


def hoja_test_png():
    """Devuelve (bytes_png_o_jpg, imagen_modo).

    Intenta 1 imagen REAL PlantVillage (Tomato healthy, mirror HuggingFace
    leoho36/plant_village_dataset). Si no hay internet, fallback a un PNG
    verde sintético etiquetado como 'conectividad': solo prueba que el
    endpoint responde 200, NO precisión. La evidencia de precisión es
    models/hojas_sklearn.json (accuracy 0.99 en test).
    """
    global _IMAGEN_MODO
    urls = [("https://huggingface.co/datasets/leoho36/plant_village_dataset/"
             "resolve/main/color/Tomato___healthy/"
             "000146ff-92a4-4db6-90ad-8fce2ae4fddd___GH_HL%20Leaf%20259.1.JPG")]
    for u in urls:
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "agroia-smoke/1.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                data = r.read()
            if len(data) > 1000 and data[:2] == b"\xff\xd8":  # JPEG real
                _IMAGEN_MODO = "plantvillage_real"
                return data
        except Exception as e:
            print(f"  (imagen real no disponible: {str(e)[:120]}; uso fallback)")
    _IMAGEN_MODO = "conectividad"
    try:
        from PIL import Image
        img = Image.new("RGB", (128, 128), (60, 140, 50))
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()
    except Exception:
        # PNG mínimo 1x1 (fallback sin Pillow)
        return base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwAD"
            "hgGAWjR9awAAAABJRU5ErkJggg==")


_IMAGEN_MODO = "desconocido"


if __name__ == "__main__":
    if not esperar_backend():
        print("Backend no disponible en :8000 tras 60 s")
        sys.exit(2)

    # 1. salud: modelos + persistencia
    s = check("salud", "GET", "/api/salud")
    assert s.get("modelos", {}).get("cultivo"), s
    assert s.get("db_ok") is True, f"db_ok debe ser true: {s}"
    assert isinstance(s.get("total_consultas"), int), s
    resultados[-1]["detalle"].update({
        "db_ok": s.get("db_ok"),
        "total_consultas": s.get("total_consultas"),
        "productos_con_serie": s.get("productos_con_serie"),
        "hojas_clases": s.get("clases_hojas"),
    })

    # 2. cultivo.predecir (tolerante: otro agente puede ampliar el mapa)
    c = check("cultivo.predecir", "POST", "/api/cultivo/predecir",
              {"N": 90, "P": 45, "K": 45, "temperature": 24,
               "humidity": 82, "ph": 6.5, "rainfall": 220})
    assert c.get("cultivo"), f"sin cultivo: {c}"
    assert c.get("producto_serie") or c.get("producto_equivalente"), c
    resultados[-1]["detalle"].update({
        "cultivo": c.get("cultivo"),
        "confianza": c.get("confianza"),
        "producto_serie": c.get("producto_serie"),
        "producto_equivalente": c.get("producto_equivalente"),
    })

    # 3. cultivo.metricas (RF real)
    cm = check("cultivo.metricas", "GET", "/api/cultivo/metricas")
    acc = (cm.get("random_forest") or {}).get("accuracy")
    f1 = (cm.get("random_forest") or {}).get("f1_macro")
    assert (acc or 0) >= 0.8, cm
    resultados[-1]["detalle"].update({"rf_accuracy": acc, "rf_f1_macro": f1})

    # 4. precios.serie
    ps = check("precios.serie", "GET", "/api/precios/serie?producto=papa&meses=12")
    assert len(ps.get("precios", [])) == 12, ps
    resultados[-1]["detalle"].update({"n_puntos": len(ps.get("precios", []))})

    # 5. precios.pronosticar
    p = check("precios.pronosticar", "POST", "/api/precios/pronosticar",
              {"producto": "papa", "pasos": 3})
    assert len(p.get("pronostico", [])) == 3, p
    resultados[-1]["detalle"].update({"pronostico": p.get("pronostico")})

    # 6. precios.metricas
    pm = check("precios.metricas", "GET", "/api/precios/metricas?producto=papa")
    mae_sar = (pm.get("sarima") or {}).get("mae")
    mae_base = (pm.get("baseline") or {}).get("mae")
    assert mae_sar is not None, pm
    resultados[-1]["detalle"].update({
        "papa_mae_sarima": mae_sar, "papa_mae_baseline": mae_base})

    # 7. precios.todas (tolerante a 5 o 15 productos)
    pt = check("precios.todas", "GET", "/api/precios/todas-metricas")
    n_prod = len(pt) if isinstance(pt, dict) else 0
    assert n_prod >= 5, f"se esperaban >=5 productos, hay {n_prod}"
    resultados[-1]["detalle"].update({
        "n_productos": n_prod, "productos": sorted(pt.keys()) if isinstance(pt, dict) else []})

    # 8. grupos
    g = check("grupos", "GET", "/api/grupos")
    assert g.get("silhouette", 0) > 0, g
    resultados[-1]["detalle"].update({
        "silhouette": g.get("silhouette"),
        "k": g.get("k"),
        "grupos_n": len(g.get("grupos", {})) if isinstance(g.get("grupos"), dict) else None})

    # 9. hojas.estado (modo real sklearn)
    e = check("hojas.estado", "GET", "/api/hojas/estado")
    assert e.get("modo") == "sklearn_real", e
    resultados[-1]["detalle"].update({
        "modo": e.get("modo"), "umbral": e.get("umbral"),
        "metricas_disponibles": e.get("metricas_disponibles")})

    # 10. hojas.metricas (RF 0.99 real)
    hm = check("hojas.metricas", "GET", "/api/hojas/metricas")
    assert (hm.get("accuracy") or 0) >= 0.9, hm
    resultados[-1]["detalle"].update({
        "accuracy": hm.get("accuracy"), "f1_macro": hm.get("f1_macro"),
        "modelo": hm.get("modelo"),
        "cobertura_umbral_070": hm.get("cobertura_umbral_070")})

    # 11. hojas.predecir (imagen real vía API; solo conectividad, no precisión)
    # La evidencia de precisión es models/hojas_sklearn.json (0.99 en test).
    # Aquí basta 200 con clase+confianza+modo; la confianza puede ser <0.70.
    png = hoja_test_png()
    nombre_arch = ("tomate_sano_real.jpg" if _IMAGEN_MODO == "plantvillage_real"
                   else "hoja_test.png")
    tipo_mime = ("image/jpeg" if _IMAGEN_MODO == "plantvillage_real"
                 else "image/png")
    hp = check("hojas.predecir", "POST", "/api/hojas/predecir",
               archivo=(nombre_arch, png, tipo_mime))
    assert hp.get("clase"), f"sin clase: {hp}"
    assert hp.get("modo") in ("sklearn_real", "modelo_mobilenetv2",
                              "demo_heuristico"), hp
    resultados[-1]["detalle"].update({
        "clase": hp.get("clase"), "confianza": hp.get("confianza"),
        "es_confiable": hp.get("es_confiable"),
        "modo": hp.get("modo"),
        "imagen_modo": _IMAGEN_MODO,
        "nota": ("imagen PlantVillage real; solo conectividad, no precisión"
                 if _IMAGEN_MODO == "plantvillage_real" else
                 "fallback sintético: solo conectividad, no precisión")})

    # 12. resumen.texto (ejemplo + compresión)
    rt = check("resumen.texto", "POST", "/api/resumen/texto",
               {"texto": "La papa bajó por mayor oferta. El arroz siguió estable. "
                         "La palta subió por estacionalidad.", "n_frases": 2})
    assert rt.get("n_resumen") == 2, rt
    resultados[-1]["detalle"].update({
        "n_origen": rt.get("n_origen"), "n_resumen": rt.get("n_resumen"),
        "tasa_compresion": rt.get("tasa_compresion")})

    # 13. resumen.ejemplo (boletín demo de ejemplo en data/)
    re = check("resumen.ejemplo", "GET", "/api/resumen/ejemplo")
    assert len(re.get("texto", "")) > 100, "ejemplo vacío"
    resultados[-1]["detalle"].update({"n_caracteres": len(re.get("texto", ""))})

    # 14. resumen.rouge (par REALISTA: referencia humana vs resumen del
    # sistema del boletín; F1 esperado 0.3-0.5, se registra el valor real)
    rr = check("resumen.rouge", "POST", "/api/resumen/rouge",
               {"referencia":
                "El abastecimiento de papa al Gran Mercado Mayorista de Lima "
                "se incrementó por las cosechas de Huánuco y Junín, "
                "presionando los precios a la baja en 8%. La palta elevó su "
                "precio mayorista en 12% por la menor oferta estacional entre "
                "cosechas en la sierra. Las hortalizas perecibles como cebolla "
                "y tomate muestran alta volatilidad frente a eventos "
                "climáticos, por lo que se recomienda diversificar cultivos y "
                "consultar reportes semanales.",
                "candidato":
                "El abastecimiento de papa al Gran Mercado Mayorista de Lima "
                "se incrementó en el último mes debido al ingreso de cosechas "
                "procedentes de Huánuco y Junín. El mayor volumen ofertado "
                "presionó los precios a la baja, con una caída promedio de 8% "
                "respecto al mes anterior. Finalmente, el tomate presentó una "
                "baja moderada ante el ingreso de producción de los valles "
                "de Lima."})
    assert 0 <= rr.get("rouge1_f1", -1) <= 1, rr
    assert 0.3 <= rr.get("rouge1_f1", 0) <= 0.5, rr
    resultados[-1]["detalle"].update({
        "rouge1_f1": rr.get("rouge1_f1"),
        "precision": rr.get("precision"), "recall": rr.get("recall"),
        "nota": "par realista referencia-humana vs resumen-sistema (F1 0.3-0.5)"})

    # 15. historial.get (debe contener los POSTs anteriores)
    h = check("historial.get", "GET", "/api/historial?limite=20")
    assert isinstance(h.get("consultas"), list), h
    assert h.get("total", 0) >= 4, f"historial pobre: {h.get('total')}"
    mods = sorted({r.get("modulo") for r in h.get("consultas", [])})
    assert {"cultivo", "precios", "resumen"} <= set(mods), mods
    resultados[-1]["detalle"].update({
        "total": h.get("total"), "modulos": mods})

    # 15b. exportar historial a docs/ ANTES de vaciar (no es prueba:
    # el conteo de 17 pruebas no cambia; la evidencia persiste en git)
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        from scripts.exportar_db import exportar as _exportar
        _exp = _exportar()
        print(f"  (historial exportado: {_exp.get('mostradas')} consultas "
              f"-> docs/historial_ejemplo.json)")
        resultados[-1]["detalle"].update({
            "exportado_a": "docs/historial_ejemplo.json",
            "export_mostradas": _exp.get("mostradas")})
    except Exception as e:
        print(f"  (exportación historial falló: {str(e)[:200]})")

    # 16. historial.delete (limpia)
    hd = check("historial.delete", "DELETE", "/api/historial")
    assert isinstance(hd.get("eliminadas"), int), hd
    resultados[-1]["detalle"].update({"eliminadas": hd.get("eliminadas")})

    # 17. historial.vacio (tras borrar, total 0)
    hv = check("historial.vacio", "GET", "/api/historial?limite=5")
    assert hv.get("total") == 0, hv
    assert hv.get("consultas") == [], hv
    resultados[-1]["detalle"].update({"total": hv.get("total")})

    OUT.write_text(json.dumps({
        "backend": BASE,
        "generado": datetime.now(timezone.utc).isoformat(),
        "resumen": {
            "total": len(resultados),
            "en_verde": sum(1 for r in resultados if r["ok"]),
            "en_rojo": sum(1 for r in resultados if not r["ok"]),
        },
        "pruebas": resultados,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    fallos = [r for r in resultados if not r["ok"]]
    print(f"{len(resultados) - len(fallos)}/{len(resultados)} en verde -> {OUT}")
    sys.exit(1 if fallos else 0)
