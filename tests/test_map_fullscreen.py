"""Test della mappa: comandi sulla mappa (schermo intero con uscita, nord)."""

from __future__ import annotations

import unittest
from pathlib import Path

from db.map_view import build_map

ROOT = Path(__file__).resolve().parents[1]


class MapFullscreenTest(unittest.TestCase):
    def setUp(self) -> None:
        self.map_obj = build_map(
            [{"id": 1, "nome": "Bivacco Test", "lat": 46, "lon": 9}],
            [],
            None,
        )
        self.html = self.map_obj.get_root().render()

    def test_la_mappa_ha_il_pulsante_schermo_intero_con_uscita(self) -> None:
        self.assertIn("biv-schermo__bottone", self.html)
        self.assertIn("Schermo intero", self.html)
        # L'etichetta cambia in «Esci» quando la mappa e' a tutto schermo:
        # su un telefono non c'e' il tasto Esc.
        self.assertIn("'Esci'", self.html)
        self.assertIn("requestFullscreen", self.html)
        self.assertIn("exitFullscreen", self.html)

    def test_la_mappa_ha_l_indicatore_del_nord(self) -> None:
        self.assertIn("biv-nord", self.html)
        self.assertIn("biv-nord__punta", self.html)
        # La punta del nord e' rossa: si trova a colpo d'occhio sulla mappa.
        self.assertIn(".biv-nord__punta { font-size: 11px; color: #C62828; }", self.html)

    def test_i_comandi_hanno_lo_stile_per_il_dito(self) -> None:
        self.assertIn("min-height: 44px", self.html)

    def test_la_pagina_mappa_usa_tutta_la_larghezza(self) -> None:
        sorgente = (ROOT / "pages" / "1_Mappa.py").read_text(encoding="utf-8")

        self.assertIn("use_container_width=True", sorgente)


if __name__ == "__main__":
    unittest.main()
