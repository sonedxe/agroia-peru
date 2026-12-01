"""Prepare the MobileNetV2 feature extractor used by the leaf-disease module.

Source: onnxmodelzoo/mobilenetv2_100_Opset17 on Hugging Face (timm MobileNetV2,
ImageNet weights, Apache-2.0). The download is checked against a pinned SHA-256.
The ImageNet classifier (final Gemm) is removed so the model outputs the 1280
pooled features, and the batch dimension is made dynamic.

Output (versioned in the repo, ONNX is a data format and does not run code on
load, unlike pickle): models/mobilenetv2_features.onnx + .json
Requires the `onnx` package (preparation only; the app needs onnxruntime).
Usage: python scripts/preparar_mobilenet.py
"""
from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
MODELS = BASE / "models"
URL = ("https://huggingface.co/onnxmodelzoo/mobilenetv2_100_Opset17/resolve/main/"
       "mobilenetv2_100_Opset17.onnx")
PAGINA = "https://huggingface.co/onnxmodelzoo/mobilenetv2_100_Opset17"
SHA256 = "fbfdd0ff7c3404264a44644a8d134e5a488e97a926beffb64c774cc534f90681"
SALIDA_FEATURES = "/global_pool/flatten/Flatten_output_0"


def _bajar(url: str = URL, timeout: int = 300) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "agroia-peru-academic/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def recortar(origen: Path, destino: Path) -> int:
    """Cut the graph at the pooled features and make the batch dimension dynamic."""
    import onnx
    from onnx.utils import extract_model

    extract_model(str(origen), str(destino), ["x"], [SALIDA_FEATURES])
    m = onnx.load(str(destino))
    del m.graph.value_info[:]  # stale shapes inferred for batch=1
    for t in list(m.graph.input) + list(m.graph.output):
        dim = t.type.tensor_type.shape.dim[0]
        dim.Clear()
        dim.dim_param = "N"
    m = onnx.shape_inference.infer_shapes(m)
    onnx.checker.check_model(m)
    onnx.save(m, str(destino))
    return m.graph.output[0].type.tensor_type.shape.dim[1].dim_value


def main(argv: list[str] | None = None) -> int:
    contenido = _bajar()
    sha = hashlib.sha256(contenido).hexdigest()
    if sha != SHA256:
        print(f"ERROR: SHA-256 inesperado ({sha}); no se escribe nada", file=sys.stderr)
        return 1
    MODELS.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        origen = Path(tmp) / "mobilenetv2_100.onnx"
        origen.write_bytes(contenido)
        dim = recortar(origen, MODELS / "mobilenetv2_features.onnx")
    meta = {"fuente": "timm mobilenetv2_100 (ImageNet), export ONNX de onnxmodelzoo",
            "url": PAGINA, "licencia": "Apache-2.0", "sha256_original": sha,
            "sha256_recortado": hashlib.sha256((MODELS / "mobilenetv2_features.onnx").read_bytes()).hexdigest(),
            "salida": SALIDA_FEATURES, "dimension": dim,
            "preproceso": "RGB, redimensionar lado corto a 256 (bicúbico), recorte central 224, "
                          "normalizar con media/desv de ImageNet, NCHW float32"}
    (MODELS / "mobilenetv2_features.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2),
                                                      encoding="utf-8")
    print(f"OK models/mobilenetv2_features.onnx ({dim} características)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
