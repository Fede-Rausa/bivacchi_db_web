"""Test della visibilità dei gruppi di marker e della colonna posti_letto."""

import unittest

import folium

from db import queries
from db.map_view import build_map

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


class GruppiVisibiliTest(unittest.TestCase):
    def test_con_partecipante_scelto_ogni_gruppo_ha_il_suo_colore(self) -> None:
        map_obj = build_map(
            BIVACCHI, [], None, riepilogo_sopralluoghi=RIEPILOGO, utente_filtrato=7
        )
        self.assertEqual(_fill_colors(map_obj), ["#1e88e5", "#9e9e9e"])

    def test_senza_partecipante_il_visitato_usa_il_colore_con_sopralluogo(self) -> None:
        map_obj = build_map(BIVACCHI, [], None, riepilogo_sopralluoghi=RIEPILOGO)
        self.assertEqual(_fill_colors(map_obj), ["#43a047", "#9e9e9e"])

    def test_gruppo_senza_sopralluogo_nascosto(self) -> None:
        map_obj = build_map(
            BIVACCHI,
            [],
            None,
            riepilogo_sopralluoghi=RIEPILOGO,
            utente_filtrato=7,
            mostra_senza_sopralluogo=False,
        )
        self.assertEqual(_fill_colors(map_obj), ["#1e88e5"])

    def test_gruppo_partecipante_nascosto(self) -> None:
        map_obj = build_map(
            BIVACCHI,
            [],
            None,
            riepilogo_sopralluoghi=RIEPILOGO,
            utente_filtrato=7,
            mostra_partecipante=False,
        )
        self.assertEqual(_fill_colors(map_obj), ["#9e9e9e"])

    def test_gruppo_con_sopralluogo_nascosto(self) -> None:
        map_obj = build_map(
            BIVACCHI,
            [],
            None,
            riepilogo_sopralluoghi=RIEPILOGO,
            mostra_con_sopralluogo=False,
        )
        self.assertEqual(_fill_colors(map_obj), ["#9e9e9e"])

    def test_tutti_i_gruppi_nascosti_nessun_marker(self) -> None:
        map_obj = build_map(
            BIVACCHI,
            [],
            None,
            riepilogo_sopralluoghi=RIEPILOGO,
            mostra_con_sopralluogo=False,
            mostra_senza_sopralluogo=False,
        )
        self.assertEqual(_markers(map_obj), [])

    def test_il_colore_scelto_vale_anche_col_gruppo_nascosto_riacceso(self) -> None:
        map_obj = build_map(
            BIVACCHI,
            [],
            None,
            riepilogo_sopralluoghi=RIEPILOGO,
            colore_con_sopralluogo="#ff5722",
            mostra_senza_sopralluogo=False,
        )
        self.assertEqual(_fill_colors(map_obj), ["#ff5722"])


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
        self.assertEqual(
            queries.normalize_bivacco(self._payload("12"))["posti_letto"], 12
        )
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
