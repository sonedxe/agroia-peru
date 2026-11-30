"""Tests for the SISAP price downloader (parsing and variety selection only, no network)."""
import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import tempfile  # noqa: E402
from unittest import mock  # noqa: E402

from scripts import descargar_precios  # noqa: E402
from scripts.descargar_precios import elegir_variedad, parsear_tabla, quitar_mes_en_curso  # noqa: E402

HTML = (
    "<h1>Lima Metropolitana: Precio Promedio</h1><table>"
    "<tr class=encabezado><td rowspan=2>Fecha</td><td colspan=1>Papa Amarilla</td>"
    "<td colspan=1>Papa Blanca</td></tr>"
    "<tr class=encabezado><td class=numero>Precio Promedio</td><td class=numero>Precio Promedio</td></tr>"
    "<tr class=contenido><td>FEB-2023</td><td class=numero>2.52</td><td class=numero></td></tr>"
    "<tr class=contenido><td>ENE-2023</td><td class=numero>3.59</td><td class=numero>2.08</td></tr>"
    "<tr class=contenido><td>DIC-2022</td><td class=numero>1,234.50</td><td class=numero>-</td></tr>"
    "</table>"
)


class ParsearTablaTest(unittest.TestCase):
    def test_returns_one_column_per_variety_indexed_by_month(self):
        df = parsear_tabla(HTML)
        self.assertEqual(list(df.columns), ["Papa Amarilla", "Papa Blanca"])
        self.assertEqual(list(df.index), list(pd.to_datetime(["2022-12-01", "2023-01-01", "2023-02-01"])))
        self.assertAlmostEqual(df.loc["2023-01-01", "Papa Amarilla"], 3.59)
        self.assertAlmostEqual(df.loc["2022-12-01", "Papa Amarilla"], 1234.5)

    def test_empty_or_dash_cells_become_nan(self):
        df = parsear_tabla(HTML)
        self.assertTrue(pd.isna(df.loc["2023-02-01", "Papa Blanca"]))
        self.assertTrue(pd.isna(df.loc["2022-12-01", "Papa Blanca"]))

    def test_html_without_table_returns_empty_frame(self):
        self.assertTrue(parsear_tabla("<p>No se encontraron datos</p>").empty)


class ElegirVariedadTest(unittest.TestCase):
    def test_picks_variety_with_most_months_reported(self):
        self.assertEqual(elegir_variedad(parsear_tabla(HTML)), "Papa Amarilla")

    def test_preferred_variety_wins_when_present(self):
        self.assertEqual(elegir_variedad(parsear_tabla(HTML), preferida="Papa Blanca"), "Papa Blanca")


class MesEnCursoTest(unittest.TestCase):
    def test_current_incomplete_month_and_later_are_dropped(self):
        df = parsear_tabla(HTML)  # 2022-12, 2023-01, 2023-02
        recortado = quitar_mes_en_curso(df, hoy=pd.Timestamp("2023-02-15"))
        self.assertEqual(list(recortado.index), list(pd.to_datetime(["2022-12-01", "2023-01-01"])))


class IntegridadCsvTest(unittest.TestCase):
    def test_versioned_csv_matches_recorded_sha256(self):
        import hashlib
        import json
        base = Path(__file__).resolve().parent.parent / "data"
        meta = json.loads((base / "precios_midagri_fuente.json").read_text())
        sha = hashlib.sha256((base / "precios_midagri.csv").read_bytes()).hexdigest()
        self.assertEqual(sha, meta["sha256_csv"])


class DescargaParcialTest(unittest.TestCase):
    def _main_con(self, respuesta_por_codigo):
        tmp = Path(tempfile.mkdtemp())
        productos = {"papa": (("1", "M"), "A", None), "cebolla": (("1", "M"), "B", None)}
        with mock.patch.object(descargar_precios, "DATA", tmp), \
                mock.patch.object(descargar_precios, "PRODUCTOS", productos), \
                mock.patch.object(descargar_precios, "consultar",
                                  side_effect=lambda m, c, d, h: respuesta_por_codigo[c]), \
                mock.patch.object(descargar_precios.time, "sleep"):
            codigo = descargar_precios.main(["--desde", "2023", "--hasta", "2023"])
        return codigo, tmp

    def test_missing_product_fails_and_keeps_existing_csv(self):
        codigo, tmp = self._main_con({"A": HTML, "B": "<p>sin datos</p>"})
        self.assertNotEqual(codigo, 0)
        self.assertFalse((tmp / "precios_midagri.csv").exists())

    def test_complete_download_writes_csv(self):
        codigo, tmp = self._main_con({"A": HTML, "B": HTML})
        self.assertEqual(codigo, 0)
        self.assertEqual(set(pd.read_csv(tmp / "precios_midagri.csv")["producto"]), {"papa", "cebolla"})


if __name__ == "__main__":
    unittest.main()
