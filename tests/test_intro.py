"""Test dell'intro animata (HTML e CSS, nessun browser)."""

from __future__ import annotations

import unittest
from pathlib import Path

from db import intro

ROOT = Path(__file__).resolve().parents[1]

#: Le pagine dell'app: l'intro deve partire in ognuna.
ENTRY_FILES = (
    "Home.py",
    "pages/1_Mappa.py",
    "pages/2_Explorer_Bivacco.py",
    "pages/3_Dati.py",
    "pages/4_Inserisci_Modifica.py",
)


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
        # 9 elementi del marchio + tendina, gruppo, lettere, riga finale, app e barra.
        self.assertEqual(self.html.count("animation: biv-"), 15)

    def test_lettere_del_nome_con_ritardo_crescente(self) -> None:
        self.assertEqual(self.html.count("<span style="), len(intro._PAROLA))
        self.assertIn(f"animation-delay:{intro._INIZIO_LETTERE:.2f}s", self.html)
        ultima = intro._INIZIO_LETTERE + (len(intro._PAROLA) - 1) * intro._PASSO_LETTERE
        self.assertIn(f"animation-delay:{ultima:.2f}s", self.html)

    def test_prima_del_video_c_e_una_schermata_bianca(self) -> None:
        # All'apertura si vede un foglio bianco e vuoto, non pezzi di app: il
        # video parte mezzo secondo dopo, quando il browser ha finito di
        # disporre la pagina.
        inizio = self.html.index(".biv-intro {")
        regola = self.html[inizio : self.html.index("}", inizio)]
        self.assertIn("background: #FFFFFF", regola)
        self.assertIn("biv-el--sfondo { animation: biv-pop 0.7s ease-out 0.5s both; }", self.html)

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
        # Il contenuto torna quando la tendina comincia a svanire, la barra alla fine.
        self.assertIn(
            f"biv-mostra 0s linear {intro.INIZIO_DISSOLVENZA:g}s", self.html
        )
        self.assertIn(f"biv-torna 0.35s ease-out {intro.DURATA_SECONDI:g}s", self.html)

    def test_app_nascosta_fino_alla_fine_dell_intro(self) -> None:
        # L'app non deve disegnarsi sotto la tendina: contenuto, barra laterale,
        # intestazione e indicatore di stato restano nascosti per tutta l'intro.
        for testid in (
            "stAppViewContainer",
            "stSidebar",
            "stHeader",
            "stStatusWidget",
        ):
            self.assertIn(f'[data-testid="{testid}"]', self.html)
        # Il contenuto torna quando la tendina comincia a svanire, la barra alla fine.
        self.assertIn(
            f"biv-mostra 0s linear {intro.INIZIO_DISSOLVENZA:g}s", self.html
        )
        self.assertIn(f"biv-torna 0.35s ease-out {intro.DURATA_SECONDI:g}s", self.html)

    def test_tendina_visibile_sopra_l_app_nascosta(self) -> None:
        # La visibilita' si eredita: la tendina deve riaccenderla su se stessa,
        # altrimenti sparirebbe insieme all'app che copre.
        inizio = self.html.index(".biv-intro {")
        regola = self.html[inizio : self.html.index("}", inizio)]
        self.assertIn("visibility: visible", regola)

    def test_chi_riduce_le_animazioni_vede_subito_l_app(self) -> None:
        inizio = self.html.index("prefers-reduced-motion")
        regola = self.html[inizio:]
        self.assertIn(".biv-intro { display: none; }", regola)
        self.assertIn("animation: none", regola)
        self.assertIn("visibility: visible", regola)
        self.assertIn("opacity: 1", regola)

    def test_rispetta_chi_riduce_le_animazioni(self) -> None:
        self.assertIn("prefers-reduced-motion", self.html)


class BootstrapOrderTest(unittest.TestCase):
    """Il CSS che nasconde l'app deve partire prima di ogni import pesante."""

    def test_bootstrap_subito_dopo_page_config_in_ogni_pagina(self) -> None:
        for name in ENTRY_FILES:
            source = (ROOT / name).read_text(encoding="utf-8")
            self.assertIn("bootstrap()", source, name)
            self.assertNotIn("render_intro", source, name)
            self.assertLess(
                source.index("st.set_page_config"), source.index("bootstrap()"), name
            )

    def test_bootstrap_prima_degli_import_pesanti(self) -> None:
        pesanti = (
            "import pandas",
            "import altair",
            "import streamlit_folium",
            "from streamlit_folium",
            "from db import queries",
            "from db.ui_utils",
        )
        for name in ENTRY_FILES:
            source = (ROOT / name).read_text(encoding="utf-8")
            avvio = source.index("bootstrap()")
            for modulo in pesanti:
                if modulo in source:
                    self.assertLess(
                        avvio,
                        source.index(modulo),
                        f"{name}: {modulo} importato prima di bootstrap()",
                    )


if __name__ == "__main__":
    unittest.main()
