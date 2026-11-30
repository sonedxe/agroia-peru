"""Tests for the Peruvian crop-recommendation module (ENA 2019 districts + climate)."""
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src import cultivo  # noqa: E402
from src.utils import BASE, NOMBRES_CULTIVO  # noqa: E402

CSV = BASE / "data" / "cultivo_peru_distritos.csv"


class DatosTest(unittest.TestCase):
    def test_real_peruvian_district_table(self):
        t = cultivo.cargar_tabla(CSV)
        self.assertGreater(len(t), 1000)
        self.assertEqual(t["departamento"].nunique(), 25)
        self.assertEqual(set(t["region_natural"]), {"costa", "sierra", "selva"})

    def test_classes_are_crops_important_in_enough_districts(self):
        t = cultivo.cargar_tabla(CSV)
        clases = cultivo.clases_modelo(t)
        self.assertIn("papa", clases)
        self.assertIn("quinua", clases)
        for c in clases:
            self.assertGreaterEqual(int((t[f"share_{c}"] >= cultivo.UMBRAL_SHARE).sum()), cultivo.MIN_DISTRITOS)
        self.assertEqual(set(clases) - set(NOMBRES_CULTIVO), set())


class MetricaTest(unittest.TestCase):
    def test_top3_hit_counts_dominant_crop_in_top_three(self):
        clases = ["a", "b", "c", "d"]
        proba = np.array([[0.9, 0.8, 0.7, 0.1], [0.1, 0.2, 0.3, 0.9]])
        dominante = np.array(["d", "c"])  # row 1: d is 4th (miss); row 2: c is 2nd (hit)
        self.assertAlmostEqual(cultivo.acierto_top3(proba, clases, dominante), 0.5)


class EntrenarTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.destino = Path(tempfile.mkdtemp()) / "cultivo_peru.pkl"
        cls.m = cultivo.entrenar(CSV, cls.destino, n_splits=3)

    def test_test_departments_never_appear_in_training(self):
        self.assertEqual(set(self.m["departamentos_prueba"]) & set(self.m["departamentos_entrenamiento"]), set())
        self.assertEqual(len(self.m["departamentos_prueba"]) + len(self.m["departamentos_entrenamiento"]), 25)

    def test_models_are_chosen_by_grouped_cross_validation(self):
        cv = self.m["validacion_cruzada"]
        for modo in ("distrito", "manual"):
            cand = {k: v for k, v in cv.items() if v["modo"] == modo and not v["referencia"]}
            mejor = max(cand, key=lambda k: cand[k]["acierto_top3"])
            self.assertEqual(self.m["modelos"][modo], mejor)

    def test_reports_baselines_and_held_out_metrics(self):
        for k in ("frecuencia_region", "frecuencia_global"):
            self.assertTrue(self.m["validacion_cruzada"][k]["referencia"])
            self.assertIn(k, self.m["prueba"])
        self.assertIn("acierto_top3", self.m["prueba"][self.m["modelos"]["distrito"]])

    def test_predict_by_district_shows_observed_crops(self):
        t = cultivo.cargar_tabla(CSV)
        fila = t.sort_values("share_arroz", ascending=False).iloc[0]
        r = cultivo.predecir({"ubigeo": fila["ubigeo"]}, self.destino)
        self.assertEqual(r["modo"], "distrito")
        self.assertEqual(r["distrito"]["ubigeo"], fila["ubigeo"])
        self.assertIn("arroz", [o["cultivo"] for o in r["observado"]])
        self.assertEqual(len(r["top3"]), 3)
        self.assertEqual(r["nombre"], NOMBRES_CULTIVO[r["cultivo"]])

    def test_manual_mode_flags_out_of_range_inputs(self):
        ok = cultivo.predecir({"altitud": 3500, "temp_media": 9, "lluvia_anual": 700, "riego": False,
                               "region_natural": "sierra"}, self.destino)
        self.assertEqual(ok["modo"], "manual")
        self.assertEqual(ok["fuera_de_rango"], [])
        fuera = cultivo.predecir({"altitud": 6000, "temp_media": 9, "lluvia_anual": 700, "riego": False,
                                  "region_natural": "sierra"}, self.destino)
        self.assertEqual([f["variable"] for f in fuera["fuera_de_rango"]], ["altitud"])

    def test_unknown_district_is_rejected(self):
        with self.assertRaises(ValueError):
            cultivo.predecir({"ubigeo": "999999"}, self.destino)


if __name__ == "__main__":
    unittest.main()
