"""Test dell'intro animata (HTML e CSS, nessun browser)."""

from __future__ import annotations

import unittest

from db import intro


class IntroHtmlTest(unittest.TestCase):
    """L'intro deve essere leggera e comporre il marchio elemento per elemento."""

    def setUp(self) -> None:
        self.html = intro.intro_html()

    def test_contiene_tutti_gli_elementi_del_marchio(self) -> None:
        for classe in (
            "biv-el--sfondo",
            "biv-el--sole",
            "biv-el--montagne",
            "biv-el--neve",
            "biv-el--davanti1",
            "biv-el--davanti2",
            "biv-el--baita",
            "biv-el--tetto",
            "biv-el--porta",
        ):
            self.assertIn(classe, self.html)

    def test_ogni_elemento_ha_la_sua_animazione(self) -> None:
        # 9 elementi del marchio + tendina, gruppo, lettere, riga finale, barra laterale.
        self.assertEqual(self.html.count("animation: biv-"), 14)

    def test_lettere_del_nome_con_ritardo_crescente(self) -> None:
        self.assertEqual(self.html.count("<span style="), len(intro._PAROLA))
        self.assertIn("animation-delay:2.10s", self.html)
        self.assertIn("animation-delay:2.73s", self.html)

    def test_svanisce_e_non_blocca_i_click(self) -> None:
        self.assertIn("pointer-events: none", self.html)
        self.assertIn("@keyframes biv-esci", self.html)
        self.assertGreaterEqual(intro.DURATA_SECONDI, 4)
        self.assertLessEqual(intro.DURATA_SECONDI, 6)

    def test_niente_javascript_ne_immagini(self) -> None:
        self.assertNotIn("<script", self.html.lower())
        self.assertNotIn("<img", self.html.lower())
        self.assertNotIn("base64", self.html.lower())

    def test_leggera(self) -> None:
        self.assertLess(len(intro.intro_html().encode("utf-8")), 6144)

    def test_nasconde_barra_laterale_e_intestazione_fino_alla_fine(self) -> None:
        self.assertIn('[data-testid="stSidebar"]', self.html)
        self.assertIn('[data-testid="stHeader"]', self.html)
        self.assertIn("@keyframes biv-mostra", self.html)
        self.assertIn(
            f"biv-mostra 0s linear {intro.DURATA_SECONDI:g}s", self.html
        )

    def test_rispetta_chi_riduce_le_animazioni(self) -> None:
        self.assertIn("prefers-reduced-motion", self.html)


if __name__ == "__main__":
    unittest.main()
