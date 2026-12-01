"""Tests for the Cultivo -> Precios link: fallback to the best crop that has prices."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.utils import (BASE, CULTIVO_MODEL, PRODUCTOS_CON_SERIE,  # noqa: E402
                       UMBRAL_ALTERNATIVA, mejor_alternativa_con_precio)

# Default district in frontend/src/pages/Cultivo.jsx (DISTRITO_DEFECTO): Puno, Puno, Puno.
DEFAULTS_FORM = {"ubigeo": "210101"}


class AlternativaTest(unittest.TestCase):
    def test_skips_crops_without_prices_and_keeps_model_order(self):
        ranking = [{"cultivo": "quinua", "prob": 0.6}, {"cultivo": "cafe", "prob": 0.2},
                   {"cultivo": "platano", "prob": 0.15}, {"cultivo": "arroz", "prob": 0.05}]
        self.assertEqual(mejor_alternativa_con_precio(ranking),
                         {"cultivo": "platano", "producto": "platano", "prob": 0.15,
                          "nombre": "plátano", "adecuada": True})

    def test_low_probability_alternative_is_flagged_as_not_suitable(self):
        ranking = [{"cultivo": "quinua", "prob": 0.97}, {"cultivo": "arroz", "prob": 0.03}]
        alt = mejor_alternativa_con_precio(ranking)
        self.assertEqual(alt["producto"], "arroz")
        self.assertFalse(alt["adecuada"])
        self.assertLess(alt["prob"], UMBRAL_ALTERNATIVA)

    def test_none_when_no_crop_has_prices(self):
        self.assertIsNone(mejor_alternativa_con_precio([{"cultivo": "quinua", "prob": 1.0}]))


class EndpointCultivoTest(unittest.TestCase):
    """Runs on fresh checkouts too: trains a temporary model when none exists."""

    @classmethod
    def setUpClass(cls):
        from backend import main
        cls.main = main
        cls.parche = None
        if not CULTIVO_MODEL.exists():
            from src import cultivo
            destino = Path(tempfile.mkdtemp()) / "cultivo_peru.pkl"
            cultivo.entrenar(cultivo.CSV_DISTRITOS, destino, n_splits=3)
            cls.parche = mock.patch.object(main, "CULTIVO_MODEL", destino)
            cls.parche.start()

    @classmethod
    def tearDownClass(cls):
        if cls.parche:
            cls.parche.stop()

    def test_invalid_image_error_has_no_technical_details(self):
        import asyncio
        import io
        from fastapi import HTTPException, UploadFile
        from starlette.datastructures import Headers
        archivo = UploadFile(file=io.BytesIO(b"esto no es una imagen"), filename="hoja.jpg",
                             headers=Headers({"content-type": "image/jpeg"}))
        with self.assertRaises(HTTPException) as ctx:
            asyncio.run(self.main.hojas_predecir(archivo))
        self.assertEqual(ctx.exception.status_code, 400)
        self.assertNotIn("BytesIO", ctx.exception.detail)
        self.assertIn("no es una imagen", ctx.exception.detail)

    def test_impossible_manual_conditions_are_flagged_as_unlike_any_district(self):
        from src import cultivo
        modelo = self.main.CULTIVO_MODEL
        rara = cultivo.predecir(dict(altitud=4000, temp_media=25, lluvia_anual=0, riego=False,
                                     region_natural="costa"), modelo)
        normal = cultivo.predecir(dict(altitud=100, temp_media=21, lluvia_anual=20, riego=True,
                                       region_natural="costa"), modelo)
        self.assertTrue(rara["atipica"])
        self.assertIn("no se parecen a ningún distrito", rara["advertencia"])
        self.assertFalse(normal["atipica"])

    def test_unknown_district_is_404_and_incomplete_or_mixed_input_is_422(self):
        from fastapi import HTTPException
        main = self.main
        for entrada, codigo in [(dict(ubigeo="999999"), 404), (dict(altitud=3000), 422),
                                (dict(ubigeo="210101", altitud=3000), 422)]:
            with self.assertRaises(HTTPException, msg=entrada) as ctx:
                main.cultivo_predecir(main.CultivoIn(**entrada))
            self.assertEqual(ctx.exception.status_code, codigo, entrada)

    def test_districts_endpoint_lists_departments(self):
        d = self.main.cultivo_distritos()
        self.assertGreater(len(d), 1000)
        self.assertEqual(set(d[0]), {"ubigeo", "departamento", "provincia", "distrito"})

    def test_default_form_recommends_a_crop_with_prices_directly(self):
        r = self.main.cultivo_predecir(self.main.CultivoIn(**DEFAULTS_FORM))
        self.assertIsNotNone(r["producto_serie"], r)
        self.assertEqual(r["fuera_de_rango"], [])

    def test_default_form_always_leads_to_a_product_with_prices(self):
        main = self.main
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
