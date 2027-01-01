"""Test dell'interruttore dei sopralluoghi e della colonna posti_letto."""

import unittest

import folium

from db import queries
from db.map_view import BORDO_STANDARD, COLORE_STANDARD, build_map

RIEPILOGO = {
    1: {
        "numero": 1,
        "ultima": "2026-11-28",
        "utenti": {7},
        "nomi": ["Gioele"],
    }
}

BIVACCHI = [
    {
        "id": 1,
        "nome": "Bivacco visitato",
        "lat": 46.0,
        "lon": 9.0,
        "quota": 1200,
        "posti_letto": 12,
    },
    {
        "id": 2,
        "nome": "Bivacco mai visitato",
        "lat": 46.1,
        "lon": 9.1,
        "quota": 1500,
        "posti_letto": None,
    },
]


def _markers(map_obj: folium.Map) -> list[folium.CircleMarker]:
    return [
        child
        for child in map_obj._children.values()
        if isinstance(child, folium.CircleMarker)
    ]


def _fill_colors(map_obj: folium.Map) -> list[str]:
    return [marker.options["fillColor"] for marker in _markers(map_obj)]


class ToggleSopralluoghiTest(unittest.TestCase):
    def test_spento_riporta_tutti_i_marker_al_colore_standard(self) -> None:
        map_obj = build_map(
            BIVACCHI,
            [],
            None,
            riepilogo_sopralluoghi=RIEPILOGO,
            mostra_sopralluoghi=False,
            utente_filtrato=7,
        )
        self.assertEqual(_fill_colors(map_obj), [COLORE_STANDARD, COLORE_STANDARD])
        self.assertEqual(
            [marker.options["color"] for marker in _markers(map_obj)],
            [BORDO_STANDARD, BORDO_STANDARD],
        )

    def test_spento_ignora_i_colori_scelti(self) -> None:
        map_obj = build_map(
            BIVACCHI,
            [],
            None,
            riepilogo_sopralluoghi=RIEPILOGO,
            mostra_sopralluoghi=False,
            colore_con_sopralluogo="#00ff00",
            colore_senza_sopralluogo="#111111",
            colore_partecipante="#ff00ff",
            utente_filtrato=7,
        )
        self.assertNotIn("#00ff00", _fill_colors(map_obj))
        self.assertNotIn("#111111", _fill_colors(map_obj))
        self.assertNotIn("#ff00ff", _fill_colors(map_obj))

    def test_acceso_colora_visitati_partecipante_e_non_visitati(self) -> None:
        map_obj = build_map(
            BIVACCHI,
            [],
            None,
            riepilogo_sopralluoghi=RIEPILOGO,
            mostra_sopralluoghi=True,
            colore_con_sopralluogo="#43a047",
            colore_senza_sopralluogo="#9e9e9e",
            utente_filtrato=7,
            colore_partecipante="#1e88e5",
        )
        self.assertEqual(_fill_colors(map_obj), ["#1e88e5", "#9e9e9e"])

    def test_acceso_senza_partecipante_usa_il_colore_con_sopralluogo(self) -> None:
        map_obj = build_map(
            BIVACCHI,
            [],
            None,
            riepilogo_sopralluoghi=RIEPILOGO,
            mostra_sopralluoghi=True,
            colore_con_sopralluogo="#43a047",
            colore_senza_sopralluogo="#9e9e9e",
        )
        self.assertEqual(_fill_colors(map_obj), ["#43a047", "#9e9e9e"])


class PostiLettoMappaTest(unittest.TestCase):
    def test_tooltip_mostra_i_posti_letto(self) -> None:
        map_obj = build_map(BIVACCHI, [], None)
        html = map_obj.get_root().render()
        self.assertIn("Posti letto: 12", html)
        self.assertIn("Posti letto: —", html)


class PostiLettoValidazioneTest(unittest.TestCase):
    def _payload(self, posti_letto: object) -> dict:
        return {
            "nome": "Bivacco Test",
            "lat": "46.0",
            "lon": "9.0",
            "quota": "1200",
            "posti_letto": posti_letto,
        }

    def test_numero_valido(self) -> None:
        self.assertEqual(queries.normalize_bivacco(self._payload("12"))["posti_letto"], 12)
        self.assertEqual(queries.normalize_bivacco(self._payload(8))["posti_letto"], 8)

    def test_vuoto_diventa_none(self) -> None:
        self.assertIsNone(queries.normalize_bivacco(self._payload(""))["posti_letto"])
        self.assertIsNone(queries.normalize_bivacco(self._payload(None))["posti_letto"])

    def test_negativo_rifiutato(self) -> None:
        with self.assertRaises(ValueError):
            queries.normalize_bivacco(self._payload("-3"))

    def test_testo_non_numerico_rifiutato(self) -> None:
        with self.assertRaises(ValueError):
            queries.normalize_bivacco(self._payload("dodici"))


if __name__ == "__main__":
    unittest.main()
