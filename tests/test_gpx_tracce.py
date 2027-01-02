import types
import unittest
from unittest.mock import patch

import folium

from db import gpx, queries
from db.map_view import build_map

TRACCIA = """<?xml version="1.0" encoding="UTF-8"?>
<gpx xmlns="http://www.topografix.com/GPX/1/1" version="1.1" creator="test">
 <trk>
  <name>prova</name>
  <trkseg>
   <trkpt lat="46.000000" lon="9.000000"><ele>1000.0</ele></trkpt>
   <trkpt lat="46.001000" lon="9.000000"><ele>1060.0</ele></trkpt>
   <trkpt lat="46.002000" lon="9.000000"><ele>1030.0</ele></trkpt>
   <trkpt lat="46.003000" lon="9.000000"><ele>1090.0</ele></trkpt>
  </trkseg>
 </trk>
</gpx>
"""


def _bivacchi():
    return [{"id": 1, "nome": "Bivacco Test", "lat": 46.003, "lon": 9.0}]


def _parcheggi():
    return [{"id": 10, "nome": "Parcheggio Test", "lat": 46.0, "lon": 9.0}]


def _link(**extra):
    link = {
        "bivacco_id": 1,
        "parcheggio_id": 10,
        "sviluppo_km": 0.33,
        "dislivello_m": 120,
        "tempo_percorrenza_min": 20,
    }
    link.update(extra)
    return link


class TracciaTests(unittest.TestCase):
    def test_legge_punti_sviluppo_e_dislivello(self) -> None:
        dati = gpx.leggi_traccia(TRACCIA)

        self.assertEqual(dati["punti_n"], 4)
        self.assertAlmostEqual(dati["sviluppo_km"], 0.33, places=2)
        # Salite: +60 e +60; il tratto in discesa non conta.
        self.assertEqual(dati["dislivello_m"], 120)
        self.assertEqual(dati["quota_min"], 1000)
        self.assertEqual(dati["quota_max"], 1090)

    def test_traccia_vuota_o_illeggibile(self) -> None:
        for testo in ("", "   ", None, "<gpx><trk></gpx>"):
            with self.assertRaises(gpx.TracciaError):
                gpx.leggi_traccia(testo)
        self.assertEqual(gpx.punti_traccia("non un gpx"), [])
        self.assertEqual(gpx.riassunto_traccia("non un gpx"), "")

    def test_mappa_disegna_il_sentiero_della_traccia(self) -> None:
        map_obj = build_map(
            _bivacchi(),
            _parcheggi(),
            None,
            parking_links=[_link()],
            show_associated_parking_links=True,
            tracce={(1, 10): TRACCIA},
            mostra_tracce=True,
        )

        linee = [
            child
            for child in map_obj._children.values()
            if isinstance(child, folium.PolyLine)
        ]
        self.assertEqual(len(linee), 1)
        self.assertEqual(len(linee[0].locations), 4)
        self.assertIsNone(linee[0].options.get("dashArray"))
        html = map_obj.get_root().render()
        self.assertIn("Traccia GPX: 4 punti", html)

    def test_senza_traccia_resta_la_linea_tratteggiata(self) -> None:
        map_obj = build_map(
            _bivacchi(),
            _parcheggi(),
            None,
            parking_links=[_link()],
            show_associated_parking_links=True,
            tracce={},
            mostra_tracce=True,
        )

        linee = [
            child
            for child in map_obj._children.values()
            if isinstance(child, folium.PolyLine)
        ]
        self.assertEqual(len(linee), 1)
        self.assertEqual(len(linee[0].locations), 2)
        self.assertEqual(linee[0].options.get("dashArray"), "6")


class _FakeQuery:
    """Finto builder di supabase-py: registra insert e delete."""

    def __init__(self, registro: list) -> None:
        self.registro = registro

    def delete(self):
        self.registro.append(("delete", None))
        return self

    def insert(self, righe):
        self.registro.append(("insert", righe))
        return self

    def eq(self, *_args):
        return self

    def execute(self):
        return types.SimpleNamespace(data=[])


class _FakeClient:
    def __init__(self, registro: list) -> None:
        self.registro = registro

    def table(self, _nome):
        return _FakeQuery(self.registro)


class CollegamentiTests(unittest.TestCase):
    def test_salvare_la_scheda_non_perde_la_traccia(self) -> None:
        registro: list = []
        with (
            patch.object(queries, "get_client", lambda: _FakeClient(registro)),
            patch.object(queries, "fetch_links", lambda: [_link()]),
            patch.object(queries, "fetch_tracce_bivacco", lambda _id: {10: TRACCIA}),
            patch.object(queries, "invalidate_caches", lambda: None),
        ):
            queries.set_bivacco_parcheggi(
                1,
                [10],
                {10: {"sviluppo_km": "0,33", "tempo_percorrenza_min": "20"}},
            )

        inserite = [righe for azione, righe in registro if azione == "insert"]
        self.assertEqual(len(inserite), 1)
        riga = inserite[0][0]
        self.assertEqual(riga["traccia_gpx"], TRACCIA)
        self.assertEqual(riga["dislivello_m"], 120)
        self.assertAlmostEqual(riga["sviluppo_km"], 0.33)
        self.assertEqual(riga["tempo_percorrenza_min"], 20)

    def test_traccia_vuota_cancella_e_dislivello_esplicito_vince(self) -> None:
        registro: list = []
        with (
            patch.object(queries, "get_client", lambda: _FakeClient(registro)),
            patch.object(queries, "fetch_links", lambda: [_link()]),
            patch.object(queries, "fetch_tracce_bivacco", lambda _id: {10: TRACCIA}),
            patch.object(queries, "invalidate_caches", lambda: None),
        ):
            queries.set_bivacco_parcheggi(
                1,
                [10],
                {10: {"dislivello_m": "150", "traccia_gpx": ""}},
            )

        riga = [righe for azione, righe in registro if azione == "insert"][0][0]
        self.assertIsNone(riga["traccia_gpx"])
        self.assertEqual(riga["dislivello_m"], 150)


if __name__ == "__main__":
    unittest.main()
