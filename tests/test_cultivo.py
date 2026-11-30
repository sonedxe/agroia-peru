"""Tests for the crop recommendation module trained on the real Crop Recommendation data."""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts import descargar_cultivo  # noqa: E402
from src import cultivo  # noqa: E402
from src.utils import BASE, NOMBRES_CULTIVO  # noqa: E402

CSV = BASE / "data" / "cultivo_recomendacion.csv"
ARROZ = {"N": 90, "P": 42, "K": 43, "temperature": 20.9, "humidity": 82, "ph": 6.5, "rainfall": 203}


class EntrenarTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.destino = cls.tmp / "rf_cultivo.pkl"
        cls.m = cultivo.entrenar(CSV, cls.destino, n_splits=3)

    def test_data_is_the_real_dataset(self):
        df = pd.read_csv(CSV)
        self.assertEqual(df.shape, (2200, 8))
        self.assertEqual(df["label"].value_counts().unique().tolist(), [100])

    def test_model_is_chosen_by_cross_validation_on_training_data_only(self):
        cv = self.m["validacion_cruzada"]
        self.assertEqual(set(cv["modelos"]), {"logistic_regression", "random_forest", "hist_gradient_boosting"})
        self.assertEqual(cv["n"], self.m["n_train"])
        self.assertEqual(self.m["n_train"] + self.m["n_test"], 2200)
        mejor = max(cv["modelos"], key=lambda k: cv["modelos"][k]["f1_media"])
        self.assertEqual(self.m["modelo"], mejor)

    def test_reports_held_out_test_metrics_for_every_candidate(self):
        for k in ("logistic_regression", "random_forest", "hist_gradient_boosting"):
            self.assertEqual(set(self.m[k]), {"accuracy", "f1_macro"})
            self.assertGreater(self.m[k]["accuracy"], 0.9)

    def test_calibration_is_chosen_on_training_cross_validation_not_on_test(self):
        c = self.m["calibracion"]
        self.assertEqual(c["usa_calibracion"], c["ece_cv_calibrado"] < c["ece_cv_sin_calibrar"])
        self.assertIn("ece_prueba", c)  # test ECE is only reported
        self.assertNotIn("ece_calibrado", c)

    def test_training_ranges_are_recorded(self):
        df = pd.read_csv(CSV)
        self.assertEqual(self.m["rangos"]["rainfall"][1], round(float(df["rainfall"].max()), 2))

    def test_prediction_uses_spanish_names_and_flags_out_of_range_inputs(self):
        r = cultivo.predecir(ARROZ, self.destino)
        self.assertEqual(r["cultivo"], "rice")
        self.assertEqual(r["nombre"], "arroz")
        self.assertEqual(r["top3"][0]["nombre"], "arroz")
        self.assertEqual(r["fuera_de_rango"], [])
        fuera = cultivo.predecir({**ARROZ, "rainfall": 800}, self.destino)["fuera_de_rango"]
        self.assertEqual([f["variable"] for f in fuera], ["rainfall"])
        self.assertIn("fuera", cultivo.predecir({**ARROZ, "rainfall": 800}, self.destino)["advertencia"])


class NombresTest(unittest.TestCase):
    def test_every_class_has_a_spanish_name(self):
        clases = set(pd.read_csv(CSV)["label"])
        self.assertEqual(clases - set(NOMBRES_CULTIVO), set())


class DescargaTest(unittest.TestCase):
    def test_checksum_mismatch_fails_and_writes_nothing(self):
        tmp = Path(tempfile.mkdtemp())
        with mock.patch.object(descargar_cultivo, "_bajar", return_value=b"N,P\n1,2\n"), \
                mock.patch.object(descargar_cultivo, "DATA", tmp):
            self.assertNotEqual(descargar_cultivo.main([]), 0)
        self.assertEqual(list(tmp.iterdir()), [])

    def test_matching_checksum_writes_csv_and_source(self):
        tmp = Path(tempfile.mkdtemp())
        contenido = CSV.read_bytes()
        with mock.patch.object(descargar_cultivo, "_bajar", return_value=contenido), \
                mock.patch.object(descargar_cultivo, "DATA", tmp), \
                mock.patch.object(descargar_cultivo, "SHA256", hashlib.sha256(contenido).hexdigest()):
            self.assertEqual(descargar_cultivo.main([]), 0)
        self.assertEqual((tmp / "cultivo_recomendacion.csv").read_bytes(), contenido)
        self.assertIn("CC BY 4.0", json.loads((tmp / "cultivo_fuente.json").read_text())["licencia"])


if __name__ == "__main__":
    unittest.main()
