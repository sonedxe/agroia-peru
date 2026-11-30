"""Train the leaf-disease classifier and measure it in the lab and in the field.

Data (downloaded by this script, not versioned):
  - PlantVillage (Hugging Face DScomp380/plant_village, CC0): lab photos, used to
    train and to measure on a held-out lab test split. CAP images per class.
  - PlantDoc (github.com/pratikkayal/PlantDoc-Dataset, CC BY 4.0): field photos
    (9 of the 11 classes exist there). Its official "train" split may be used to
    train; its "test" split is the field test and is never used to train or choose.

Candidates (each scored by stratified 5-fold CV twice: lab F1 on the PlantVillage
training split and field F1 on the PlantDoc train split). Fixed rule: among the
deployable candidates with lab CV F1 >= PISO_LAB, the best field CV F1. The lab test
and the PlantDoc test are only reported.
  - rf_color_textura: hand-made colour/texture features + RandomForest (the
    previous approach; reference only, not deployable without pickle)
  - logreg_color_textura: same features + logistic regression (deployable)
  - logreg_mobilenet: MobileNetV2 ONNX features + logistic regression (deployable)
  - logreg_mobilenet_mixto: same, trained on PlantVillage + PlantDoc train (deployable)
Deployable heads are saved as .npz arrays (no pickle): models/hojas_cabeza.npz,
metrics in models/hojas.json.

Usage: python scripts/train_hojas.py [--cap 200] [--sin-cache]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src import hojas  # noqa: E402

BASE = Path(__file__).resolve().parent.parent
CACHE = BASE / "data" / "hojas_cache"
PLANTDOC_DIR = BASE / "data" / "plantdoc"
PLANTDOC_URL = "https://github.com/pratikkayal/PlantDoc-Dataset"
SEED = 42


# ---------- data ----------
def recolectar_plantvillage(cap: int):
    """Stream PlantVillage and compute both feature sets per image (low memory)."""
    from datasets import load_dataset
    inv = {v: k for k, v in hojas.CLASES_PLANTVILLAGE.items()}
    cuenta = defaultdict(int)
    emb, hand, y, lote, muestras = [], [], [], [], {}
    ds = load_dataset("DScomp380/plant_village", split="train", streaming=True)
    nombres = ds.features["label"].names

    def vaciar():
        if lote:
            emb.append(hojas.embeddings([im for im, _ in lote]))
            hand.extend(hojas.extraer_features(im) for im, _ in lote)
            y.extend(c for _, c in lote)
            lote.clear()

    for row in ds:
        clase = inv.get(nombres[row["label"]])
        if clase is None or cuenta[clase] >= cap:
            continue
        cuenta[clase] += 1
        im = row["image"].convert("RGB")
        muestras.setdefault(clase, im.copy())
        lote.append((im, clase))
        if len(lote) == 64:
            vaciar()
        if len(cuenta) == len(inv) and all(v >= cap for v in cuenta.values()):
            break
    vaciar()
    faltan = set(inv.values()) - set(cuenta)
    if faltan:
        raise RuntimeError(f"PlantVillage sin imágenes para: {faltan}")
    print("PlantVillage:", dict(cuenta), flush=True)
    return np.concatenate(emb), np.array(hand), np.array(y), muestras


def descargar_plantdoc() -> Path:
    """Sparse clone: only the 9 folders (train + test) that match our classes."""
    if not (PLANTDOC_DIR / ".git").exists():
        subprocess.run(["git", "clone", "--depth", "1", "--filter=blob:none", "--sparse",
                        PLANTDOC_URL, str(PLANTDOC_DIR)], check=True)
    rutas = [f"{split}/{carpeta}" for split in ("train", "test") for carpeta in hojas.CLASES_PLANTDOC]
    subprocess.run(["git", "-C", str(PLANTDOC_DIR), "sparse-checkout", "set", "--no-cone", *rutas],
                   check=True)
    return PLANTDOC_DIR


def recolectar_plantdoc():
    raiz = descargar_plantdoc()
    imgs, y, splits = [], [], []
    for carpeta, clase in hojas.CLASES_PLANTDOC.items():
        for split in ("train", "test"):
            for f in sorted((raiz / split / carpeta).glob("*")):
                try:
                    imgs.append(Image.open(f).convert("RGB"))
                    y.append(clase)
                    splits.append(split)
                except Exception:  # noqa: BLE001 - a few files in PlantDoc are broken
                    continue
    print(f"PlantDoc (campo): {len(imgs)} imágenes", flush=True)
    emb = hojas.embeddings(imgs)
    hand = np.array([hojas.extraer_features(im) for im in imgs])
    return emb, hand, np.array(y), np.array(splits)


def cargar_datos(cap: int, usar_cache: bool):
    archivo = CACHE / f"features_cap{cap}.npz"
    if usar_cache and archivo.exists():
        with np.load(archivo, allow_pickle=False) as z:
            datos = {k: z[k] for k in z.files}
        if "split_campo" not in datos:  # older cache: recompute only the PlantDoc part
            datos["emb_campo"], datos["hand_campo"], datos["y_campo"], datos["split_campo"] = recolectar_plantdoc()
            np.savez(archivo, **datos)
        return datos
    emb, hand, y, muestras = recolectar_plantvillage(cap)
    emb_c, hand_c, y_c, split_c = recolectar_plantdoc()
    CACHE.mkdir(parents=True, exist_ok=True)
    (CACHE / "muestras").mkdir(exist_ok=True)
    for clase, im in muestras.items():
        im.save(CACHE / "muestras" / f"{clase}.jpg")
    datos = {"emb": emb, "hand": hand, "y": y, "emb_campo": emb_c, "hand_campo": hand_c, "y_campo": y_c,
             "split_campo": split_c}
    np.savez(archivo, **datos)
    return datos


# ---------- models ----------
def candidatos():
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler

    def logreg():
        return Pipeline([("sc", StandardScaler()), ("clf", LogisticRegression(max_iter=3000, C=1.0))])
    # name: (features, factory, deployable, also trained on PlantDoc train)
    return {
        "rf_color_textura": ("hand", lambda: RandomForestClassifier(n_estimators=300, random_state=SEED,
                                                                    n_jobs=-1), False, False),
        "logreg_color_textura": ("hand", logreg, True, False),
        "logreg_mobilenet": ("emb", logreg, True, False),
        "logreg_mobilenet_mixto": ("emb", logreg, True, True),
    }


PISO_LAB = 0.85  # a field-friendly model must not break lab photos


def elegir(cv: dict) -> str:
    """Fixed rule: among deployable candidates with lab CV F1 >= PISO_LAB (all deployable
    ones if none qualifies), the best field CV F1 (lab CV F1 when there is no field score)."""
    desplegables = {k: v for k, v in cv.items() if v["desplegable"]}
    aptos = {k: v for k, v in desplegables.items() if v["f1_media"] >= PISO_LAB} or desplegables
    return max(aptos, key=lambda k: (aptos[k].get("f1_campo_cv", aptos[k]["f1_media"]), aptos[k]["f1_media"]))


def _f1(y_true, pred) -> float:
    from sklearn.metrics import f1_score
    return float(f1_score(y_true, pred, labels=sorted(set(y_true)), average="macro", zero_division=0))


def _unir(X, y, Xc, yc, idx_c):
    """Training pool: PlantVillage rows plus, optionally, the given PlantDoc train rows."""
    if idx_c is None or not len(idx_c):
        return X, y
    return np.vstack([X, Xc[idx_c]]), np.concatenate([y, yc[idx_c]])


def validar(fabrica, mixto, X, y, idx_tr, Xc, yc, idx_ctr, cv) -> tuple[list, list]:
    """Lab CV (folds of the PlantVillage training split) and field CV (folds of the
    PlantDoc train split). The PlantDoc test split is never passed here."""
    lab, campo = [], []
    for a, b in cv.split(idx_tr, y[idx_tr]):
        Xf, yf = _unir(X[idx_tr[a]], y[idx_tr[a]], Xc, yc, idx_ctr if mixto else None)
        lab.append(_f1(y[idx_tr[b]], fabrica().fit(Xf, yf).predict(X[idx_tr[b]])))
    fijo = None if mixto else fabrica().fit(X[idx_tr], y[idx_tr])
    for a, b in cv.split(idx_ctr, yc[idx_ctr]):
        modelo = fijo if fijo is not None else fabrica().fit(*_unir(X[idx_tr], y[idx_tr], Xc, yc, idx_ctr[a]))
        campo.append(_f1(yc[idx_ctr[b]], modelo.predict(Xc[idx_ctr[b]])))
    return lab, campo


def metricas_campo(y, pred, conf, umbral: float = hojas.UMBRAL_CONFIANZA) -> dict:
    from sklearn.metrics import f1_score
    y, pred, conf = np.asarray(y), np.asarray(pred), np.asarray(conf)
    confiables = conf >= umbral
    return {"n": int(len(y)),
            "accuracy": round(float((y == pred).mean()), 4),
            "f1_macro": round(float(f1_score(y, pred, labels=sorted(set(y)), average="macro",
                                             zero_division=0)), 4),
            "cobertura_umbral": round(float(confiables.mean()), 4),
            "accuracy_confiables": round(float((y[confiables] == pred[confiables]).mean()), 4)
            if confiables.any() else None}


def entrenar(datos: dict) -> dict:
    from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
    from sklearn.model_selection import StratifiedKFold, train_test_split

    y, yc, split = datos["y"], datos["y_campo"], datos["split_campo"]
    idx_tr, idx_te = train_test_split(np.arange(len(y)), test_size=0.2, random_state=SEED, stratify=y)
    idx_ctr, idx_cte = np.flatnonzero(split == "train"), np.flatnonzero(split == "test")
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    res_cv, prueba, campo, ajustados, pools = {}, {}, {}, {}, {}
    for nombre, (feat, fabrica, desplegable, mixto) in candidatos().items():
        X, Xc = datos[feat], datos[f"{feat}_campo"]
        lab, cmp_ = validar(fabrica, mixto, X, y, idx_tr, Xc, yc, idx_ctr, cv)
        res_cv[nombre] = {"f1_media": round(float(np.mean(lab)), 4), "f1_std": round(float(np.std(lab)), 4),
                          "f1_campo_cv": round(float(np.mean(cmp_)), 4), "desplegable": desplegable,
                          "features": feat, "entrena_con_campo": mixto}
        pools[nombre] = _unir(X[idx_tr], y[idx_tr], Xc, yc, idx_ctr if mixto else None)
        modelo = fabrica().fit(*pools[nombre])
        ajustados[nombre] = modelo
        pred = modelo.predict(X[idx_te])
        prueba[nombre] = {"accuracy": round(float(accuracy_score(y[idx_te], pred)), 4),
                          "f1_macro": round(float(f1_score(y[idx_te], pred, average="macro")), 4)}
        proba_c = modelo.predict_proba(Xc[idx_cte])
        campo[nombre] = metricas_campo(yc[idx_cte], modelo.classes_[proba_c.argmax(1)], proba_c.max(1))
        print(f"{nombre:24s} CV lab F1={res_cv[nombre]['f1_media']:.3f}  CV campo F1={res_cv[nombre]['f1_campo_cv']:.3f}  "
              f"lab={prueba[nombre]['f1_macro']:.3f}  campo test acc={campo[nombre]['accuracy']:.3f}", flush=True)

    elegido = elegir(res_cv)
    feat = res_cv[elegido]["features"]
    modelo = ajustados[elegido]
    sc, clf = modelo.named_steps["sc"], modelo.named_steps["clf"]
    clases = [str(c) for c in clf.classes_]
    X_tr, y_tr = pools[elegido]
    # Atypical-photo detector: centroids and the 95th percentile of training distances.
    centroides = np.array([sc.transform(X_tr[y_tr == c]).mean(axis=0) for c in clases])
    cab = {"media": sc.mean_, "escala": sc.scale_, "centroides": centroides}
    umbral = float(np.percentile(hojas.distancia_minima(X_tr, {**cab, "umbral_distancia": 0}), 95))
    hojas.guardar_cabeza(hojas.CABEZA, W=clf.coef_, b=clf.intercept_, media=sc.mean_, escala=sc.scale_,
                         centroides=centroides, umbral_distancia=umbral)
    cab["umbral_distancia"] = umbral
    proba_te = modelo.predict_proba(datos[feat][idx_te])
    pred_te = clf.classes_[proba_te.argmax(1)]

    def regla_final(X, y_true):
        proba = modelo.predict_proba(X)
        conf, pred = proba.max(1), clf.classes_[proba.argmax(1)]
        atip = hojas.es_atipica(hojas.distancia_minima(X, cab), cab)
        ok = np.array([hojas.regla_confiable(c, a) for c, a in zip(conf, atip)])
        return {"atipicas": round(float(atip.mean()), 4), "confiables": round(float(ok.mean()), 4),
                "accuracy_confiables": round(float((pred[ok] == y_true[ok]).mean()), 4) if ok.any() else None}
    return {
        "clases": clases, "modelo": elegido, "features": feat,
        "accuracy": prueba[elegido]["accuracy"], "f1_macro": prueba[elegido]["f1_macro"],
        "cobertura_umbral_070": round(float((proba_te.max(1) >= hojas.UMBRAL_CONFIANZA).mean()), 4),
        "n_train": int(len(idx_tr)), "n_test": int(len(idx_te)), "n_campo": int(len(idx_cte)),
        "n_campo_entrenamiento": int(len(idx_ctr)), "piso_lab": PISO_LAB,
        "validacion_cruzada": res_cv, "prueba_laboratorio": prueba, "campo": campo,
        "campo_clases_cubiertas": sorted(set(yc[idx_cte].tolist())),
        "umbral_distancia_p95": round(umbral, 3),
        "laboratorio_regla_final": regla_final(datos[feat][idx_te], y[idx_te]),
        "campo_regla_final": regla_final(datos[f"{feat}_campo"][idx_cte], yc[idx_cte]),
        "n_por_clase": {c: int((y == c).sum()) for c in clases},
        "matriz_confusion": confusion_matrix(y[idx_te], pred_te, labels=clases).tolist(),
        "fuentes": {"entrenamiento": "PlantVillage (Hugging Face DScomp380/plant_village, CC0)",
                    "campo": "PlantDoc (github.com/pratikkayal/PlantDoc-Dataset, CC BY 4.0); "
                             "split train para entrenar/elegir, split test solo para reportar",
                    "extractor": "MobileNetV2 timm/ImageNet, ONNX (Apache-2.0)"},
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cap", type=int, default=200, help="PlantVillage images per class")
    ap.add_argument("--sin-cache", action="store_true", help="download and recompute features")
    a = ap.parse_args(argv)
    if not hojas.MODELO_ONNX.exists():
        print("Falta models/mobilenetv2_features.onnx: ejecuta scripts/preparar_mobilenet.py",
              file=sys.stderr)
        return 1
    m = entrenar(cargar_datos(a.cap, not a.sin_cache))
    hojas.METRICAS.write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Usa {m['modelo']}: laboratorio F1={m['f1_macro']} · campo accuracy="
          f"{m['campo'][m['modelo']]['accuracy']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
