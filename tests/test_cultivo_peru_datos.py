"""Tests for building the Peruvian district crop table (ENA 2019 + ubigeo + WorldClim)."""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts import descargar_cultivo_peru as dcp  # noqa: E402

ENA = pd.DataFrame({
    "CCDD": ["01", "01", "01", "01", "02", "02"],
    "CCPP": ["01", "01", "01", "01", "01", "01"],
    "CCDI": ["01", "01", "01", "01", "02", "02"],
    "REGION": [2, 2, 2, 2, 1, 1],
    "FACTOR": [10.0, 10.0, 10.0, 10.0, 5.0, 5.0],
    "P204_NOM": ["PAPA BLANCA", "PAPA NATIVA", "PASTO BRAQUEARIA", "QUINUA", "ARROZ CASCARA", "CEBOLLA"],
    "P212": [1, 1, 1, 2, 3, 3],
    "P217_SUP_ha": [1.0, 2.0, 50.0, 1.0, 4.0, 1.0],
})
UBIGEO = pd.DataFrame({"inei": ["010101", "020102"], "departamento": ["AMAZONAS", "ANCASH"],
                       "provincia": ["P1", "P2"], "distrito": ["D1", "D2"], "altitude": [3300, 50],
                       "latitude": [-13.5, -9.0], "longitude": [-72.0, -78.5]})


def muestreador(lat, lon):
    return {b: float(i) for i, b in enumerate(dcp.BIOCLIM, start=1)}


class ConstruirTablaTest(unittest.TestCase):
    def setUp(self):
        self.t = dcp.construir_tabla(ENA, UBIGEO, muestreador).set_index("ubigeo")

    def test_one_row_per_district_joined_with_coordinates(self):
        self.assertEqual(sorted(self.t.index), ["010101", "020102"])
        self.assertEqual(self.t.loc["010101", "altitud"], 3300)
        self.assertEqual(self.t.loc["020102", "departamento"], "ANCASH")

    def test_shares_ignore_forage_and_group_varieties(self):
        # Papa = (1+2)*10 = 30 ha, quinua = 10 ha; pasture (500 ha) is excluded.
        self.assertAlmostEqual(self.t.loc["010101", "share_papa"], 0.75)
        self.assertAlmostEqual(self.t.loc["010101", "share_quinua"], 0.25)
        self.assertAlmostEqual(self.t.loc["020102", "share_arroz"], 0.8)

    def test_region_irrigation_and_climate(self):
        self.assertEqual(self.t.loc["010101", "region_natural"], "sierra")
        self.assertEqual(self.t.loc["020102", "region_natural"], "costa")
        self.assertAlmostEqual(self.t.loc["010101", "riego_pct"], 0.25)  # 1 of 4 plots irrigated
        self.assertAlmostEqual(self.t.loc["020102", "riego_pct"], 1.0)
        self.assertEqual(self.t.loc["010101", "temp_media"], 1.0)  # bio1 from the sampler

    def test_crop_mapping_has_no_forage(self):
        todos = {n for nombres in dcp.CLASES_ENA.values() for n in nombres}
        self.assertFalse(any(n.startswith(("PASTO", "ALFALFA", "AVENA FORRAJERA", "COCA")) for n in todos))


class SinCoordenadasTest(unittest.TestCase):
    def test_districts_without_coordinates_are_dropped(self):
        u = UBIGEO.copy()
        u.loc[1, "latitude"] = np.nan
        t = dcp.construir_tabla(ENA, u, muestreador)
        self.assertEqual(t["ubigeo"].tolist(), ["010101"])


class SinClimaTest(unittest.TestCase):
    def test_districts_without_climate_are_dropped_and_columns_kept(self):
        def sin_clima_en_costa(lat, lon):
            v = muestreador(lat, lon)
            return {k: (float("nan") if lat > -10 else x) for k, x in v.items()}
        t = dcp.construir_tabla(ENA, UBIGEO, sin_clima_en_costa)
        self.assertEqual(t["ubigeo"].tolist(), ["010101"])
        self.assertEqual(list(t.columns), list(dcp.construir_tabla(ENA, UBIGEO, muestreador).columns))
        self.assertEqual(list(t.index), [0])


class MuestreoTest(unittest.TestCase):
    def test_global_grid_pixel_lookup(self):
        grilla = np.arange(18 * 36, dtype=np.float32).reshape(18, 36)  # 10-degree global grid
        self.assertEqual(dcp.valor_en(grilla, lat=85.0, lon=-175.0), 0.0)
        self.assertEqual(dcp.valor_en(grilla, lat=-85.0, lon=175.0), float(18 * 36 - 1))

    def test_nodata_pixel_takes_nearest_valid_neighbour(self):
        grilla = np.full((18, 36), 5.0, dtype=np.float32)
        grilla[0, 0] = -3.4e38  # WorldClim nodata (e.g. a sea cell)
        grilla[1, 0] = -3.4e38  # so (0, 1) is the only valid cell at distance 1 (no tie)
        grilla[0, 1] = 7.0
        self.assertEqual(dcp.valor_en(grilla, lat=85.0, lon=-175.0), 7.0)
        self.assertTrue(np.isnan(dcp.valor_en(np.full((18, 36), -3.4e38, dtype=np.float32), 0.0, 0.0)))


if __name__ == "__main__":
    unittest.main()
