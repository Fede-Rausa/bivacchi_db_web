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

    def test_contiene_il_marchio_completo(self) -> None:
        # Il marchio e' disegnato per intero nell'HTML: cerchio di sfondo, sole,
        # montagne, neve, baita, tetto e porta.
        self.assertIn('<svg class="biv-intro__mark"', self.html)
        self.assertEqual(self.html.count("<path"), 7)
        self.assertEqual(self.html.count("<circle"), 2)
        self.assertIn("<rect", self.html)
        self.assertIn("ESPLORA LE ALPI", self.html)
        for lettera in intro._PAROLA:
            self.assertIn(f">{lettera}</span>", self.html)

    def test_ogni_parte_animata_ha_la_sua_animazione(self) -> None:
        # Tendina, gruppo, respiro del marchio, lettere, riga finale, app, barra.
        self.assertEqual(self.html.count("animation: biv-"), 7)

    def test_il_marchio_e_completo_dal_primo_fotogramma(self) -> None:
        # Niente animazione d'ingresso sugli elementi del marchio: chi apre
        # l'app deve vedere subito il logo, non un cerchio vuoto che si riempie.
        self.assertNotIn("biv-el", self.html)
        self.assertNotIn("stroke-dashoffset", self.html)

    def test_lettere_del_nome_con_ritardo_crescente(self) -> None:
        self.assertEqual(self.html.count("<span style="), len(intro._PAROLA))
        self.assertIn(f"animation-delay:{intro._INIZIO_LETTERE:.2f}s", self.html)
        ultima = intro._INIZIO_LETTERE + (len(intro._PAROLA) - 1) * intro._PASSO_LETTERE
        self.assertIn(f"animation-delay:{ultima:.2f}s", self.html)

    def test_l_app_carica_dietro_la_tendina(self) -> None:
        # L'app resta nascosta con visibility, non con display: cosi' Streamlit
        # la disegna e carica i dati mentre la tendina e' a schermo.
        inizio = self.html.index('[data-testid="stAppViewContainer"] {')
        regola = self.html[inizio : self.html.index("}", inizio)]
        self.assertIn("visibility: hidden", regola)
        self.assertNotIn("display: none", regola)

    def test_svanisce_e_non_blocca_i_click(self) -> None:
        self.assertIn("pointer-events: none", self.html)
        self.assertIn("@keyframes biv-esci", self.html)
        self.assertGreaterEqual(intro.DURATA_SECONDI, 3)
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
