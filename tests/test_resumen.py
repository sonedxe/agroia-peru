"""Tests for the extractive summary module (sentence splitting, methods, ROUGE)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src import resumen  # noqa: E402


class DividirFrasesTest(unittest.TestCase):
    def test_pdf_line_breaks_are_joined_inside_a_sentence(self):
        texto = "El precio de la papa\nbajó en el mercado mayorista\nde Lima durante el mes.\n\nLa cebolla subió por menor oferta en la sierra."
        self.assertEqual(resumen.dividir_frases(texto), [
            "El precio de la papa bajó en el mercado mayorista de Lima durante el mes.",
            "La cebolla subió por menor oferta en la sierra."])

    def test_hyphenated_words_at_line_end_are_rejoined(self):
        f = resumen.dividir_frases("La pro-\nducción de quinua creció en la región Puno este año.")
        self.assertEqual(f, ["La producción de quinua creció en la región Puno este año."])

    def test_abbreviations_and_decimals_do_not_end_a_sentence(self):
        texto = ("Según el Dr. Pérez el kilo costó S/ 1.50 aprox. en la semana pasada. "
                 "El Ing. Ramos confirmó la caída en la Fig. 2 del informe técnico.")
        self.assertEqual(len(resumen.dividir_frases(texto)), 2)


class FraseUtilTest(unittest.TestCase):
    def test_citation_lists_tables_and_overlong_sentences_are_not_candidates(self):
        self.assertFalse(resumen.frase_util("Iniciadores ISSR (Jian et al., 2004; Su et al., 2008; Zhu et al., 2011) y 834 (Zhao et al., 2005)."))
        self.assertFalse(resumen.frase_util("Tabla 2. Valores 12,5 18,3 22,1 30,4 41,2 55,0 12,1 13,4 en los tratamientos T1 T2."))
        self.assertFalse(resumen.frase_util(" ".join(["palabra"] * 80) + "."))
        self.assertTrue(resumen.frase_util("El rendimiento de la quinua aumentó 25% con riego por goteo en la campaña."))

    def test_noisy_sentences_are_never_selected_but_still_counted(self):
        ruido = "Datos (Pérez et al., 2001; Gómez et al., 2003; Ruiz et al., 2005; Díaz et al., 2007). "
        texto = MetodosTest.TEXTO + " " + ruido * 3
        r = resumen.resumir_texto(texto, n_frases=3, metodo="textrank")
        self.assertFalse(any("et al" in f for f in r["frases"]))
        self.assertEqual(r["n_origen"], len(resumen.dividir_frases(texto)))


class TokensTest(unittest.TestCase):
    def test_spanish_stopwords_and_accents_are_normalised(self):
        self.assertEqual(resumen.tokens("La producción de PAPA en el Perú"), ["produccion", "papa", "peru"])


class MetodosTest(unittest.TestCase):
    TEXTO = (
        "La rancha es la enfermedad más grave de la papa en los Andes del Perú. "
        "La rancha es la enfermedad más grave de la papa en los Andes peruanos. "
        "El hongo avanza rápido cuando la humedad del aire es alta y llueve seguido. "
        "Los productores aplican fungicidas sin consultar a un técnico agrícola. "
        "Las variedades resistentes reducen las pérdidas de la cosecha de papa. "
        "El INIA recomienda rotar cultivos y eliminar las plantas enfermas a tiempo."
    )

    def test_lead_returns_the_first_sentences(self):
        r = resumen.resumir_texto(self.TEXTO, n_frases=2, metodo="primeras")
        self.assertEqual(r["frases"], resumen.dividir_frases(self.TEXTO)[:2])
        self.assertEqual(r["metodo"], "primeras")

    def test_mmr_avoids_near_duplicate_sentences(self):
        r = resumen.resumir_texto(self.TEXTO, n_frases=2, metodo="textrank_mmr")
        dobles = [f for f in r["frases"] if f.startswith("La rancha es la enfermedad más grave")]
        self.assertLessEqual(len(dobles), 1)

    def test_selected_sentences_keep_original_order(self):
        frases = resumen.dividir_frases(self.TEXTO)
        for metodo in resumen.METODOS:
            r = resumen.resumir_texto(self.TEXTO, n_frases=3, metodo=metodo)
            pos = [frases.index(f) for f in r["frases"]]
            self.assertEqual(pos, sorted(pos), metodo)

    def test_unknown_method_is_rejected(self):
        with self.assertRaises(ValueError):
            resumen.resumir_texto(self.TEXTO, metodo="magia")


class EjemploTest(unittest.TestCase):
    def test_demo_example_is_the_shortest_article_of_the_agricultural_journal(self):
        docs = [{"revista": "Ecología Aplicada (UNALM)", "texto": "corto"},
                {"revista": "Scientia Agropecuaria (UNT)", "texto": "texto agrícola mediano"},
                {"revista": "Scientia Agropecuaria (UNT)", "texto": "texto agrícola bastante más largo"}]
        self.assertEqual(resumen.elegir_ejemplo(docs)["texto"], "texto agrícola mediano")

    def test_falls_back_to_the_shortest_article_without_that_journal(self):
        docs = [{"revista": "Otra", "texto": "largo largo"}, {"revista": "Otra", "texto": "corto"}]
        self.assertEqual(resumen.elegir_ejemplo(docs)["texto"], "corto")


class PdfTest(unittest.TestCase):
    def test_pdf_without_text_is_rejected_with_a_clear_message(self):
        import tempfile
        from pypdf import PdfWriter
        w = PdfWriter()
        w.add_blank_page(width=595, height=842)  # like a scanned page: no text layer
        ruta = Path(tempfile.mkdtemp()) / "escaneado.pdf"
        with open(ruta, "wb") as f:
            w.write(f)
        with self.assertRaises(ValueError) as ctx:
            resumen.resumir_pdf(ruta)
        self.assertIn("no tiene texto", str(ctx.exception))

    def test_repeated_headers_footers_and_page_numbers_are_dropped(self):
        paginas = ["AgroIA Perú · Informe\nLa papa subió de precio en Lima por las lluvias.\nPágina 1",
                   "AgroIA Perú · Informe\nEl arroz se mantuvo estable durante todo el mes.\nPágina 2",
                   "AgroIA Perú · Informe\nLa palta bajó por la mayor oferta de la costa.\n3"]
        texto = resumen.unir_paginas(paginas)
        self.assertNotIn("AgroIA Perú · Informe", texto)
        self.assertNotIn("Página", texto)
        self.assertIn("La palta bajó por la mayor oferta de la costa.", texto)
        self.assertNotRegex(texto, r"(?m)^\s*3\s*$")


class RougeTest(unittest.TestCase):
    def test_identical_texts_score_one(self):
        r = resumen.rouge("el precio de la papa bajó", "el precio de la papa bajó")
        self.assertEqual((r["rouge1_f1"], r["rouge2_f1"], r["rougeL_f1"]), (1.0, 1.0, 1.0))

    def test_rouge2_and_rougeL_on_a_known_example(self):
        # Content tokens: ref = [papa, bajo, lima, julio], cand = [papa, bajo, julio]
        r = resumen.rouge("La papa bajó en Lima en julio", "La papa bajó en julio")
        self.assertAlmostEqual(r["rouge1_f1"], round(2 * 1.0 * 0.75 / 1.75, 4))
        self.assertAlmostEqual(r["rouge2_f1"], round(2 * 0.5 * (1 / 3) / (0.5 + 1 / 3), 4))  # 1 shared bigram
        self.assertAlmostEqual(r["rougeL_f1"], round(2 * 1.0 * 0.75 / 1.75, 4))  # LCS = 3

    def test_backwards_compatible_keys(self):
        r = resumen.rouge1_manual("papa", "papa")
        self.assertEqual(set(r) >= {"rouge1_f1", "precision", "recall"}, True)


if __name__ == "__main__":
    unittest.main()
