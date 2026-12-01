"""Tests for the price-behaviour clustering module."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src import grupos  # noqa: E402

FECHAS = pd.date_range("2012-01-01", periods=120, freq="MS")
T = np.arange(120)


def _serie(valores):
    return pd.Series(valores, index=FECHAS)


def _estable(rng):
    return 2 * np.exp(rng.normal(0, 0.02, 120))


def _volatil(rng):
    return 2 * np.exp(np.cumsum(rng.normal(0, 0.25, 120)) * 0.3 + rng.normal(0, 0.25, 120))


def _estacional(rng):
    return 2 * np.exp(0.4 * np.sin(2 * np.pi * T / 12) + rng.normal(0, 0.02, 120))


def _alza(rng):
    return 2 * np.exp(0.01 * T + rng.normal(0, 0.02, 120))


class FeaturesTest(unittest.TestCase):
    def setUp(self):
        self.rng = np.random.default_rng(1)

    def test_features_ignore_price_level(self):
        v = _estacional(self.rng)
        a, b = grupos.features_de_serie(_serie(v)), grupos.features_de_serie(_serie(v * 10))
        for k in grupos.FEATURE_COLS:
            self.assertAlmostEqual(a[k], b[k], places=6, msg=k)

    def test_volatile_series_has_higher_volatility_and_jumps(self):
        e = grupos.features_de_serie(_serie(_estable(self.rng)))
        v = grupos.features_de_serie(_serie(_volatil(self.rng)))
        self.assertGreater(v["volatilidad_mensual"], e["volatilidad_mensual"])
        self.assertGreater(v["saltos_pct"], e["saltos_pct"])

    def test_seasonal_series_has_higher_seasonal_strength(self):
        e = grupos.features_de_serie(_serie(_estable(self.rng)))
        s = grupos.features_de_serie(_serie(_estacional(self.rng)))
        self.assertGreater(s["fuerza_estacional"], 0.8)
        self.assertGreater(s["fuerza_estacional"], e["fuerza_estacional"])

    def test_rising_series_reports_annual_growth(self):
        f = grupos.features_de_serie(_serie(_alza(self.rng)))
        self.assertAlmostEqual(f["tendencia_anual_pct"], 12.7, delta=1.5)  # exp(0.12) - 1


class ValidacionTest(unittest.TestCase):
    def test_non_positive_price_is_rejected_with_clear_error(self):
        v = _estable(np.random.default_rng(3))
        v[5] = 0
        with self.assertRaisesRegex(ValueError, "positivos"):
            grupos.features_de_serie(_serie(v))

    def test_short_series_is_rejected_with_clear_error(self):
        corta = pd.Series(np.full(20, 2.0), index=FECHAS[:20])
        with self.assertRaisesRegex(ValueError, "24 meses"):
            grupos.features_de_serie(corta)


class EntrenarTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rng = np.random.default_rng(2)
        filas = []
        gens = {"estable": _estable, "volatil": _volatil, "estacional": _estacional}
        for tipo, gen in gens.items():
            for i in range(4):
                for f, p in zip(FECHAS, gen(rng)):
                    filas.append({"fecha": f, "producto": f"{tipo}{i}", "precio": p})
        cls.tmp = Path(tempfile.mkdtemp())
        cls.csv = cls.tmp / "precios.csv"
        pd.DataFrame(filas).to_csv(cls.csv, index=False)
        cls.destino = cls.tmp / "grupos.json"
        cls.m = grupos.entrenar(cls.csv, cls.destino)

    def test_candidates_cover_both_algorithms_and_k_2_to_6(self):
        self.assertEqual(set(self.m["comparacion"]), {"2", "3", "4", "5", "6"})
        for d in self.m["comparacion"].values():
            self.assertEqual(set(d), {"kmeans", "jerarquico"})

    def test_selection_prefers_smallest_k_within_tolerance_without_singletons(self):
        cands = [(int(k), alg, s) for k, d in self.m["comparacion"].items()
                 for alg, s in d.items() if s is not None]
        mejor = max(s for _, _, s in cands)
        validos = sorted((k, alg) for k, alg, s in cands if s >= mejor - grupos.TOLERANCIA_SIL)
        self.assertEqual(self.m["k"], validos[0][0])
        self.assertTrue(all(len(v) >= 2 for v in self.m["grupos"].values()))

    def test_singleton_solutions_are_discarded(self):
        # Two tight groups plus one moderate outlier next to the second group.
        X = np.array([[0.0, 0], [0.1, 0], [0, 0.1], [0.1, 0.1],
                      [5, 5], [5.1, 5], [5, 5.1], [5.1, 5.1], [6.5, 6.5]])
        sel = grupos.seleccionar(X, random_state=0)
        self.assertTrue(all(np.bincount(sel["labels"]) >= 2))
        self.assertIsNone(sel["comparacion"]["3"]["kmeans"])  # would isolate the outlier

    def test_recovers_the_three_behaviours(self):
        self.assertEqual(self.m["k"], 3)
        for lista in self.m["grupos"].values():
            self.assertEqual(len({p.rstrip("0123456789") for p in lista}), 1, lista)

    def test_saves_json_only_with_features_table(self):
        data = json.loads(self.destino.read_text())
        self.assertEqual(set(data["tabla"]), set(data["productos"]))
        self.assertEqual(list(self.tmp.glob("*.pkl")), [])

    def test_predecir_assigns_training_product_to_its_group(self):
        data = json.loads(self.destino.read_text())
        r = grupos.predecir(data["tabla"]["volatil0"], self.destino)
        self.assertIn("volatil0", self.m["grupos"][str(r["grupo"])])


class ModeloVersionadoTest(unittest.TestCase):
    def test_predecir_reproduces_stored_group_for_every_product(self):
        from src.utils import GRUPOS_MODEL
        m = json.loads(GRUPOS_MODEL.read_text())
        for g, prods in m["grupos"].items():
            for p in prods:
                self.assertEqual(str(grupos.predecir(m["tabla"][p], GRUPOS_MODEL)["grupo"]), g, p)


class EndpointTest(unittest.TestCase):
    def test_grupos_endpoint_labels_risk_levels(self):
        from backend import main
        g = main.grupos()
        self.assertEqual(g["detalle"][g["orden"][0]]["etiqueta"], "Riesgo bajo")
        self.assertEqual(g["detalle"][g["orden"][-1]]["etiqueta"], "Riesgo alto")
        todos = sorted(p for d in g["detalle"].values() for p in d["productos"])
        self.assertEqual(len(todos), 22)
        tabla = main.salud()["grupos_tabla"]
        self.assertEqual(set(tabla), set(grupos.FEATURE_COLS))  # feature -> product -> value
        self.assertEqual(len(tabla["volatilidad_mensual"]), 22)


if __name__ == "__main__":
    unittest.main()
