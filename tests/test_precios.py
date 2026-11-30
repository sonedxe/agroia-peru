"""Tests for the price forecasting module (model selection, walk-forward, forecast)."""
import json
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts.descargar_precios import PRODUCTOS  # noqa: E402
from src import precios  # noqa: E402
from src.utils import MAPA_CULTIVO_PRODUCTO, PRODUCTOS_CON_SERIE  # noqa: E402

GRID_PEQUENO = [((1, 1, 0), (0, 1, 1, 12)), ((0, 1, 1), (0, 1, 1, 12))]


def _csv_estacional(tmp: Path, meses: int = 96) -> Path:
    rng = np.random.default_rng(0)
    fechas = pd.date_range("2015-01-01", periods=meses, freq="MS")
    t = np.arange(meses)
    precio = 2 + 0.01 * t + 0.6 * np.sin(2 * np.pi * t / 12) + rng.normal(0, 0.05, meses)
    p = tmp / "precios.csv"
    pd.DataFrame({"fecha": fechas, "producto": "papa", "precio": precio.round(3),
                  "unidad": "kg", "mercado": "test"}).to_csv(p, index=False)
    return p


class ElNinoTest(unittest.TestCase):
    def test_noaa_index_file_is_parsed(self):
        from scripts.descargar_enso import parsear
        texto = ("YR MON  NINO1+2   ANOM   NINO3    ANOM   NINO4    ANOM NINO3.4    ANOM\n"
                 "2023   3   27.80    1.95   27.00   -0.10   28.20    0.00   27.10   -0.30\n"
                 "2023   4   27.10    2.40   27.90    0.50   28.50    0.20   27.90    0.10\n")
        d = parsear(texto)
        self.assertEqual(list(d.columns), ["fecha", "nino12_anom", "nino34_anom"])
        self.assertEqual(str(d.fecha.iloc[1].date()), "2023-04-01")
        self.assertAlmostEqual(d.nino12_anom.iloc[1], 2.40)

    def test_exogenous_values_are_already_known_at_the_forecast_origin(self):
        indice = pd.Series(np.arange(24, dtype=float), index=pd.date_range("2020-01-01", periods=24, freq="MS"))
        ultimo_conocido = pd.Timestamp("2021-06-01")
        futuras = pd.date_range(ultimo_conocido + pd.offsets.MonthBegin(1), periods=precios.HORIZONTE, freq="MS")
        x = precios.exog_enso(futuras, indice)
        fuentes = futuras - pd.DateOffset(months=precios.LAG_ENSO)
        self.assertTrue((fuentes <= ultimo_conocido).all())
        self.assertEqual(list(x), list(indice.loc[fuentes]))

    def test_missing_index_discards_the_model_instead_of_failing(self):
        tmp = Path(tempfile.mkdtemp())
        with unittest.mock.patch.object(precios, "ENSO_CSV", tmp / "no_existe.csv"):
            m = precios.entrenar(_csv_estacional(tmp), "papa", tmp / "models", grid=GRID_PEQUENO)
        self.assertIsNone(m["sarimax_nino"])
        self.assertNotEqual(m["modelo"], "sarimax_nino")


class ElNinoPronosticadoTest(unittest.TestCase):
    def _indice(self):
        fechas = pd.date_range("1990-01-01", "2022-12-01", freq="MS")
        return pd.Series(np.sin(np.arange(len(fechas)) / 7.0), index=fechas)

    def test_index_forecast_only_uses_values_up_to_the_cutoff(self):
        indice = self._indice()
        corte = pd.Timestamp("2020-06-01")
        alterado = indice.copy()
        alterado[alterado.index > corte] = 99.0  # the future must not matter
        a = precios.pronostico_indice(indice, corte, 5)
        b = precios.pronostico_indice(alterado, corte, 5)
        self.assertEqual(len(a), 5)
        np.testing.assert_allclose(a, b)

    def test_short_lag_exog_mixes_known_values_and_index_forecast(self):
        indice = self._indice()
        ultimo = pd.Timestamp("2020-06-01")
        futuras = pd.date_range("2020-07-01", periods=6, freq="MS")
        x = precios.exog_enso_ar(futuras, indice, ultimo)
        self.assertEqual(len(x), 6)
        self.assertAlmostEqual(x[0], indice[ultimo])  # July uses June: already known
        alterado = indice.copy()
        alterado[alterado.index > ultimo] = 99.0
        np.testing.assert_allclose(x, precios.exog_enso_ar(futuras, alterado, ultimo))

    def test_future_effect_is_capped_to_the_training_range(self):
        x = precios.limitar(np.array([0.5, 4.0, -3.0]), np.array([-1.0, 0.0, 2.0]))
        np.testing.assert_allclose(x, [0.5, 2.0, -1.0])

    def test_short_lag_model_is_a_candidate(self):
        self.assertIn("sarimax_nino_ar", precios.MODELOS)


class AvisoElNinoTest(unittest.TestCase):
    def test_forecast_warns_when_the_index_is_outside_the_training_range(self):
        tmp = Path(tempfile.mkdtemp())
        csv = _csv_estacional(tmp)  # prices 2015-01 .. 2022-12
        fechas = pd.date_range("2010-01-01", "2022-12-01", freq="MS")
        anom = np.where(fechas >= pd.Timestamp("2022-07-01"), 4.5, np.sin(np.arange(len(fechas)) / 6))
        enso = tmp / "enso.csv"
        pd.DataFrame({"fecha": fechas, "nino12_anom": anom, "nino34_anom": 0.0}).to_csv(enso, index=False)
        cfg = tmp / "precios_papa.json"
        cfg.write_text(json.dumps({"producto": "papa", "modelo": "sarimax_nino",
                                   "config": {"order": [1, 1, 0], "seasonal_order": [0, 1, 1, 12]}}))
        with unittest.mock.patch.object(precios, "ENSO_CSV", enso):
            r = precios.pronosticar(cfg, csv)
        self.assertTrue(r["enso"]["fuera_de_rango"])
        self.assertEqual(len(r["enso"]["anomalia"]), 6)
        self.assertAlmostEqual(r["enso"]["max_entrenamiento"], 1.0, places=2)

    def test_models_without_the_index_report_no_enso_block(self):
        tmp = Path(tempfile.mkdtemp())
        cfg = tmp / "precios_papa.json"
        cfg.write_text(json.dumps({"producto": "papa", "modelo": "sarima",
                                   "config": {"order": [1, 1, 0], "seasonal_order": [0, 1, 1, 12]}}))
        self.assertIsNone(precios.pronosticar(cfg, _csv_estacional(tmp))["enso"])


class EntrenarTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.csv = _csv_estacional(cls.tmp)
        cls.m = precios.entrenar(cls.csv, "papa", cls.tmp / "models", grid=GRID_PEQUENO)

    def test_reports_every_candidate_model_with_error_metrics(self):
        self.assertIn("sarimax_nino", precios.MODELOS)
        for modelo in precios.MODELOS:
            self.assertEqual(set(self.m[modelo]), {"mae", "rmse", "mape"})

    def test_chosen_model_has_lowest_mae_in_the_selection_window(self):
        sel = self.m["seleccion"]
        mejor = min((k for k in precios.MODELOS if sel[k]), key=lambda k: sel[k]["mae"])
        self.assertEqual(self.m["modelo"], mejor)

    def test_selection_and_report_windows_do_not_overlap(self):
        ev = self.m["evaluacion"]
        self.assertLess(ev["seleccion"]["hasta"], ev["reporte"]["desde"])
        self.assertGreater(ev["seleccion"]["origenes"], 1)
        self.assertGreater(ev["reporte"]["origenes"], 1)
        self.assertEqual((ev["desde"], ev["origenes"]), (ev["reporte"]["desde"], ev["reporte"]["origenes"]))

    def test_evaluation_is_walk_forward_over_several_origins(self):
        ev = self.m["evaluacion"]
        self.assertEqual(ev["tipo"], "walk-forward")
        self.assertGreater(ev["origenes"], 1)
        self.assertEqual(ev["horizonte"], 6)

    def test_writes_json_config_and_no_pickle(self):
        destino = self.tmp / "models"
        data = json.loads((destino / "precios_papa.json").read_text())
        self.assertIn(tuple(data["config"]["order"]), {o for o, _ in GRID_PEQUENO})
        self.assertEqual(list(destino.glob("*.pkl")), [])

    def test_short_series_is_rejected(self):
        corto = _csv_estacional(Path(tempfile.mkdtemp()), meses=30)
        with self.assertRaises(ValueError):
            precios.entrenar(corto, "papa", self.tmp / "x", grid=GRID_PEQUENO)


class FalloDeAjusteTest(unittest.TestCase):
    def test_model_that_fails_is_excluded_instead_of_aborting(self):
        tmp = Path(tempfile.mkdtemp())
        csv = _csv_estacional(tmp)
        original = precios._predecir

        def falla_hw(modelo, *a, **k):
            if modelo == "holt_winters":
                raise ValueError("no converge")
            return original(modelo, *a, **k)

        with unittest.mock.patch.object(precios, "_predecir", side_effect=falla_hw):
            m = precios.entrenar(csv, "papa", tmp, grid=GRID_PEQUENO)
        self.assertIsNone(m["holt_winters"])
        self.assertIn(m["modelo"], {"baseline", "sarima"})


class EndpointsTest(unittest.TestCase):
    def test_unknown_product_is_404_and_known_product_forecasts(self):
        from fastapi import HTTPException

        from backend import main
        with self.assertRaises(HTTPException) as ctx:
            main.precios_metricas("../cultivo")
        self.assertEqual(ctx.exception.status_code, 404)
        with self.assertRaises(HTTPException):
            main.precios_pronosticar(main.PronosticoIn(producto="../x", pasos=3))
        r = main.precios_pronosticar(main.PronosticoIn(producto="papa", pasos=3))
        self.assertEqual(len(r["pronostico"]), 3)
        self.assertEqual(main.precios_metricas("papa")["producto"], "papa")


class PronosticarTest(unittest.TestCase):
    def test_forecast_has_requested_steps_and_positive_bounds_around_mean(self):
        tmp = Path(tempfile.mkdtemp())
        csv = _csv_estacional(tmp)
        precios.entrenar(csv, "papa", tmp, grid=GRID_PEQUENO)
        for modelo in ("baseline", "sarima", "holt_winters"):
            cfg = json.loads((tmp / "precios_papa.json").read_text())
            cfg["modelo"] = modelo
            (tmp / "precios_papa.json").write_text(json.dumps(cfg))
            r = precios.pronosticar(tmp / "precios_papa.json", csv, pasos=4)
            self.assertEqual(len(r["fechas"]), 4, modelo)
            self.assertEqual(r["modelo"], modelo)
            for lo, mid, hi in zip(r["ic_inf"], r["pronostico"], r["ic_sup"]):
                self.assertTrue(0 < lo <= mid <= hi, (modelo, lo, mid, hi))
            self.assertEqual(len(r["historia"]), 24)


class IntervaloBaselineTest(unittest.TestCase):
    def test_baseline_band_is_proportional_to_price_not_a_fixed_margin(self):
        tmp = Path(tempfile.mkdtemp())
        csv = _csv_estacional(tmp)
        precios.entrenar(csv, "papa", tmp, grid=GRID_PEQUENO)
        cfg = json.loads((tmp / "precios_papa.json").read_text())
        cfg["modelo"] = "baseline"
        (tmp / "precios_papa.json").write_text(json.dumps(cfg))
        r = precios.pronosticar(tmp / "precios_papa.json", csv, pasos=6)
        for lo, mid, hi in zip(r["ic_inf"], r["pronostico"], r["ic_sup"]):
            self.assertAlmostEqual(hi / mid, mid / lo, delta=0.05)


class CatalogoTest(unittest.TestCase):
    def test_products_with_series_match_downloaded_products(self):
        self.assertEqual(sorted(PRODUCTOS_CON_SERIE), sorted(PRODUCTOS))

    def test_peruvian_crop_classes_map_to_price_products(self):
        self.assertEqual(MAPA_CULTIVO_PRODUCTO["maiz_amarillo_duro"], "maiz")
        self.assertEqual(MAPA_CULTIVO_PRODUCTO["vid"], "uva")
        self.assertEqual(MAPA_CULTIVO_PRODUCTO["papa"], "papa")


if __name__ == "__main__":
    unittest.main()
