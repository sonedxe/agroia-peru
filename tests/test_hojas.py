"""Tests for the leaf-disease classifier (MobileNetV2 ONNX features + linear head, no pickle)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts import preparar_mobilenet, train_hojas  # noqa: E402
from src import hojas  # noqa: E402


def _hoja(color=(40, 140, 40), lado=300):
    img = Image.new("RGB", (lado, lado + 60), (230, 230, 230))
    img.paste(Image.new("RGB", (lado // 2, lado // 2), color), (lado // 4, lado // 4))
    return img


class ClasesTest(unittest.TestCase):
    def test_eleven_peruvian_relevant_classes_each_crop_with_healthy(self):
        self.assertEqual(len(hojas.CLASES), 11)
        for cultivo in ("Papa", "Tomate", "Maíz"):
            self.assertIn(f"{cultivo} sana" if cultivo != "Tomate" else "Tomate sano", hojas.CLASES)

    def test_field_mapping_only_uses_known_classes(self):
        self.assertEqual(set(hojas.CLASES_PLANTDOC.values()) - set(hojas.CLASES), set())
        self.assertEqual(len(hojas.CLASES_PLANTDOC), 9)


class PreprocesoTest(unittest.TestCase):
    def test_resize_center_crop_and_imagenet_normalization(self):
        x = hojas.preprocesar(_hoja())
        self.assertEqual(x.shape, (1, 3, 224, 224))
        self.assertEqual(x.dtype, np.float32)
        blanco = hojas.preprocesar(Image.new("RGB", (50, 80), (255, 255, 255)))
        np.testing.assert_allclose(blanco[0, :, 0, 0], (1 - np.array(hojas.MEDIA)) / np.array(hojas.DESV),
                                   rtol=1e-4)


@unittest.skipUnless(hojas.MODELO_ONNX.exists(), "run scripts/preparar_mobilenet.py")
class EmbeddingTest(unittest.TestCase):
    def test_shipped_onnx_returns_1280_features_and_accepts_batches(self):
        e = hojas.embeddings([_hoja(), _hoja((120, 80, 30))])
        self.assertEqual(e.shape, (2, 1280))
        self.assertFalse(np.allclose(e[0], e[1]))


class CabezaLinealTest(unittest.TestCase):
    def test_linear_head_roundtrip_without_pickle(self):
        rng = np.random.default_rng(0)
        cab = {"W": rng.normal(size=(3, 4)), "b": rng.normal(size=3), "media": np.zeros(4),
               "escala": np.ones(4), "centroides": np.zeros((3, 4)), "umbral_distancia": 5.0}
        tmp = Path(tempfile.mkdtemp()) / "cabeza.npz"
        hojas.guardar_cabeza(tmp, **cab)
        p = hojas.proba_lineal(rng.normal(size=(2, 4)), hojas.cargar_cabeza(tmp))
        np.testing.assert_allclose(p.sum(axis=1), 1.0)
        self.assertEqual(np.load(tmp, allow_pickle=False)["W"].shape, (3, 4))


class AtipicaTest(unittest.TestCase):
    def test_distance_to_nearest_centroid_flags_unfamiliar_photos(self):
        cab = {"media": np.zeros(2), "escala": np.ones(2),
               "centroides": np.array([[0.0, 0.0], [10.0, 0.0]]), "umbral_distancia": np.array(2.0)}
        d = hojas.distancia_minima(np.array([[9.0, 0.5], [5.0, 5.0]]), cab)
        np.testing.assert_allclose(d, [np.hypot(1, 0.5), np.hypot(5, 5)])
        self.assertEqual(hojas.es_atipica(d, cab).tolist(), [False, True])

    def test_confident_requires_threshold_and_familiar_photo(self):
        self.assertTrue(hojas.regla_confiable(0.8, atipica=False))
        self.assertFalse(hojas.regla_confiable(0.95, atipica=True))
        self.assertFalse(hojas.regla_confiable(0.6, atipica=False))


class SeleccionTest(unittest.TestCase):
    def test_only_deployable_candidates_can_be_chosen(self):
        cv = {"rf_color_textura": {"f1_media": 0.99, "desplegable": False},
              "logreg_color_textura": {"f1_media": 0.90, "desplegable": True},
              "logreg_mobilenet": {"f1_media": 0.95, "desplegable": True}}
        self.assertEqual(train_hojas.elegir(cv), "logreg_mobilenet")

    def test_field_metrics_are_computed_over_covered_classes(self):
        y = np.array(["A", "A", "B", "B"])
        pred = np.array(["A", "C", "B", "B"])
        conf = np.array([0.9, 0.4, 0.8, 0.95])
        m = train_hojas.metricas_campo(y, pred, conf, umbral=0.7)
        self.assertAlmostEqual(m["accuracy"], 0.75)
        self.assertAlmostEqual(m["cobertura_umbral"], 0.75)
        self.assertAlmostEqual(m["accuracy_confiables"], 1.0)
        self.assertEqual(m["n"], 4)


class CampoTest(unittest.TestCase):
    def test_selection_prefers_field_cv_but_keeps_a_lab_floor(self):
        cv = {"logreg_mobilenet": {"f1_media": 0.93, "f1_campo_cv": 0.30, "desplegable": True},
              "logreg_mobilenet_mixto": {"f1_media": 0.90, "f1_campo_cv": 0.55, "desplegable": True},
              "malo_en_lab": {"f1_media": 0.60, "f1_campo_cv": 0.70, "desplegable": True},
              "rf_color_textura": {"f1_media": 0.99, "f1_campo_cv": 0.90, "desplegable": False}}
        self.assertEqual(train_hojas.elegir(cv), "logreg_mobilenet_mixto")

    def test_plantdoc_test_split_is_never_used_to_train_or_choose(self):
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import Pipeline
        from sklearn.preprocessing import StandardScaler
        vistos = []

        class Registro(Pipeline):
            def fit(self, X, y=None, **kw):
                vistos.append(np.asarray(X)[:, 0].copy())
                return super().fit(X, y, **kw)

        def fabrica():
            return Registro([("sc", StandardScaler()), ("clf", LogisticRegression(max_iter=500))])
        rng = np.random.default_rng(0)
        clases = np.array(["a", "b", "c"])
        y = np.repeat(clases, 30)
        y_c = np.repeat(clases, 14)
        split = np.array((["train"] * 10 + ["test"] * 4) * 3)
        emb, emb_c = rng.normal(size=(90, 5)), rng.normal(size=(42, 5))
        emb_c[split == "test", 0] = 999.0  # marker: must never reach fit()
        datos = {"emb": emb, "hand": emb, "y": y, "emb_campo": emb_c, "hand_campo": emb_c,
                 "y_campo": y_c, "split_campo": split}
        cand = {"logreg_mobilenet": ("emb", fabrica, True, False),
                "logreg_mobilenet_mixto": ("emb", fabrica, True, True)}
        with mock.patch.object(train_hojas, "candidatos", lambda: cand), \
                mock.patch.object(hojas, "guardar_cabeza"):
            m = train_hojas.entrenar(datos)
        self.assertTrue(vistos)
        self.assertFalse(any((v == 999.0).any() for v in vistos))
        self.assertEqual(m["n_campo"], 12)  # field metrics only over the PlantDoc test split
        self.assertEqual(m["campo"]["logreg_mobilenet"]["n"], 12)
        self.assertIn("f1_campo_cv", m["validacion_cruzada"]["logreg_mobilenet_mixto"])


class PrepararTest(unittest.TestCase):
    def test_checksum_mismatch_writes_nothing(self):
        tmp = Path(tempfile.mkdtemp())
        with mock.patch.object(preparar_mobilenet, "_bajar", return_value=b"no es onnx"), \
                mock.patch.object(preparar_mobilenet, "MODELS", tmp):
            self.assertNotEqual(preparar_mobilenet.main([]), 0)
        self.assertEqual(list(tmp.iterdir()), [])


@unittest.skipUnless(hojas.MODELO_ONNX.exists() and hojas.CABEZA.exists(), "train the model first")
class PredecirTest(unittest.TestCase):
    def test_prediction_contract_and_mode(self):
        r = hojas.predecir(_hoja())
        self.assertEqual(r["modo"], "mobilenet_onnx")
        self.assertIn(r["clase"], hojas.CLASES)
        self.assertEqual(len(r["top3"]), 3)
        self.assertIn("foto_atipica", r)
        self.assertEqual(r["es_confiable"], hojas.regla_confiable(r["confianza"], r["foto_atipica"]))

    def test_metrics_report_lab_and_field(self):
        m = json.loads(hojas.METRICAS.read_text())
        self.assertIn("campo", m)
        self.assertIn("validacion_cruzada", m)
        self.assertIn("campo_regla_final", m)  # field metrics with the atypical-photo rule


if __name__ == "__main__":
    unittest.main()
