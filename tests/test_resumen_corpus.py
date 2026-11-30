"""Tests for the summary corpus builder (SciELO) and the evaluation script."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts import descargar_resumenes as dr  # noqa: E402
from scripts import evaluar_resumen as ev  # noqa: E402

HTML = """<html><body>
<p><font>Resumen</font></p><p>Este resumen no debe entrar al cuerpo del texto.</p>
<p><font>1. Introducción</font></p>
<p>La quinua es un cultivo andino de gran valor nutricional para el Perú.</p>
<p>Su producción creció en la región Puno durante la última década.</p>
<p><font>4. Conclusiones</font></p>
<p>El rendimiento depende de la altitud y del manejo del&nbsp;agua.</p>
<p><font>5. Referencias bibliográficas</font></p>
<p>Autor A. 2010. Un artículo citado que no debe entrar.</p>
</body></html>"""


class ExtraerCuerpoTest(unittest.TestCase):
    def test_body_goes_from_introduction_to_references(self):
        cuerpo = dr.extraer_cuerpo(HTML)
        self.assertIn("La quinua es un cultivo andino", cuerpo)
        self.assertIn("manejo del agua.", cuerpo)  # entities unescaped
        self.assertNotIn("Este resumen no debe entrar", cuerpo)
        self.assertNotIn("artículo citado", cuerpo)
        self.assertNotIn("Introducción", cuerpo)  # headings are dropped

    def test_paragraphs_are_separated_by_blank_lines(self):
        self.assertEqual(dr.extraer_cuerpo(HTML).count("\n\n"), 2)

    def test_inline_hyphenated_words_are_rejoined_when_the_word_exists(self):
        pagina = ("<p>1. Introducción</p><p>La producción de arándano es correspon-diente al clima "
                  "y la región correspondiente lo confirma. El cultivo socio-económico importa.</p>"
                  "<p>Referencias</p>")
        cuerpo = dr.extraer_cuerpo(pagina)
        self.assertIn("es correspondiente al clima", cuerpo)
        self.assertIn("socio-económico", cuerpo)  # a real compound word is kept

    def test_html_without_introduction_returns_empty(self):
        self.assertEqual(dr.extraer_cuerpo("<p>Sin secciones.</p>"), "")


class ParticionTest(unittest.TestCase):
    def test_split_is_deterministic_disjoint_and_balanced(self):
        ids = [f"S2077-9917{i:010d}" for i in range(40)]
        sel, rep = ev.particion(ids)
        self.assertEqual(sel, ev.particion(list(reversed(ids)))[0])
        self.assertEqual(set(sel) & set(rep), set())
        self.assertEqual(len(sel) + len(rep), 40)
        self.assertLessEqual(abs(len(sel) - len(rep)), 10)

    def test_summary_length_follows_author_abstract(self):
        self.assertEqual(ev.n_frases_objetivo("Una frase corta de prueba aquí."), 3)
        largo = " ".join(f"Esta es la frase número {i} del resumen." for i in range(12))
        self.assertEqual(ev.n_frases_objetivo(largo), 8)

    def test_near_tie_prefers_mmr_by_a_rule_fixed_before_evaluating(self):
        sel = {"textrank": {"rouge1_f1": 0.3770, "rouge2_f1": 0.1590, "rougeL_f1": 0.2350},
               "textrank_mmr": {"rouge1_f1": 0.3769, "rouge2_f1": 0.1564, "rougeL_f1": 0.2304}}
        self.assertEqual(ev.elegir(sel), "textrank_mmr")  # mean difference 0.0024 < 0.005
        sel["textrank"] = {"rouge1_f1": 0.40, "rouge2_f1": 0.18, "rougeL_f1": 0.26}
        self.assertEqual(ev.elegir(sel), "textrank")

    def test_method_is_chosen_on_selection_half(self):
        sel = {"primeras": {"rouge1_f1": 0.30, "rouge2_f1": 0.10, "rougeL_f1": 0.25},
               "textrank": {"rouge1_f1": 0.35, "rouge2_f1": 0.12, "rougeL_f1": 0.28}}
        self.assertEqual(ev.elegir(sel), "textrank")


if __name__ == "__main__":
    unittest.main()
