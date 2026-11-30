"""Tests for the Cultivo -> Precios link: fallback to the best crop that has prices."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.utils import CULTIVO_MODEL, PRODUCTOS_CON_SERIE, mejor_alternativa_con_precio  # noqa: E402

# Form defaults in frontend/src/pages/Cultivo.jsx (DEF).
DEFAULTS_FORM = {"N": 80, "P": 45, "K": 45, "temperature": 24, "humidity": 75, "ph": 6.5, "rainfall": 180}


class AlternativaTest(unittest.TestCase):
    def test_skips_crops_without_prices_and_keeps_model_order(self):
        ranking = [{"cultivo": "jute", "prob": 0.6}, {"cultivo": "coffee", "prob": 0.2},
                   {"cultivo": "banana", "prob": 0.15}, {"cultivo": "rice", "prob": 0.05}]
        self.assertEqual(mejor_alternativa_con_precio(ranking),
                         {"cultivo": "banana", "producto": "platano", "prob": 0.15})

    def test_none_when_no_crop_has_prices(self):
        self.assertIsNone(mejor_alternativa_con_precio([{"cultivo": "jute", "prob": 1.0}]))


@unittest.skipUnless(CULTIVO_MODEL.exists(), "train the model first: python scripts/train_cultivo.py")
class EndpointCultivoTest(unittest.TestCase):
    def test_default_form_always_leads_to_a_product_with_prices(self):
        from backend import main
        r = main.cultivo_predecir(main.CultivoIn(**DEFAULTS_FORM))
        if r["producto_serie"] is None:
            self.assertIsNotNone(r["alternativa"])
            self.assertIn(r["alternativa"]["producto"], PRODUCTOS_CON_SERIE)
            self.assertNotEqual(r["alternativa"]["cultivo"], r["cultivo"])
        else:
            self.assertIsNone(r["alternativa"])
        self.assertNotIn("ranking", r)  # internal detail, not part of the API response


if __name__ == "__main__":
    unittest.main()
