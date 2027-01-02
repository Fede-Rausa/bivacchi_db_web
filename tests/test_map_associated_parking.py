import unittest

import folium


from db.map_view import build_map


class AssociatedParkingTests(unittest.TestCase):
    def test_map_draws_only_saved_links_and_shows_saved_measures(self) -> None:
        bivacchi = [{"id": 1, "nome": "Bivacco Test", "lat": 46, "lon": 9, "quota": 1000}]
        parcheggi = [
            {"id": 10, "nome": "Parcheggio collegato", "lat": 46.01, "lon": 9, "quota": None},
            {"id": 11, "nome": "Parcheggio non collegato", "lat": 46.02, "lon": 9, "quota": None},
        ]
        map_obj = build_map(
            bivacchi,
            parcheggi,
            None,
            object_counts={1: 3},
            parking_counts={1: 2},
            parking_links=[
                {
                    "bivacco_id": 1,
                    "parcheggio_id": 10,
                    "sviluppo_km": 1.23,
                    "dislivello_m": 320,
                    "tempo_percorrenza_min": 45,
                }
            ],
            show_associated_parking_links=True,
        )

        html = map_obj.get_root().render()
        lines = [
            child
            for child in map_obj._children.values()
            if isinstance(child, folium.PolyLine)
        ]

        self.assertEqual(len(lines), 1)
        self.assertIn("Stufa: assente", html)
        self.assertIn("Parcheggi collegati: 2", html)
        self.assertIn("Accessori: 3", html)
        self.assertIn("Bivacco Test", html)
        self.assertIn("Parcheggio collegato", html)
        self.assertIn("Sviluppo registrato: 1.23 km", html)
        self.assertIn("Dislivello: 320 m", html)
        self.assertIn("Tempo di percorrenza: 45 min", html)
        self.assertIn("#f4511e", html)

    def test_map_does_not_infer_links_or_measurements(self) -> None:
        bivacchi = [{"id": 1, "nome": "Bivacco Test", "lat": 46, "lon": 9}]
        parcheggi = [{"id": 10, "nome": "Parcheggio Test", "lat": 46.01, "lon": 9}]
        map_obj = build_map(
            bivacchi,
            parcheggi,
            None,
            parking_links=[],
            show_associated_parking_links=True,
        )

        self.assertFalse(
            any(isinstance(child, folium.PolyLine) for child in map_obj._children.values())
        )

    def test_map_marks_missing_saved_measures_as_unrecorded(self) -> None:
        map_obj = build_map(
            [{"id": 1, "nome": "Bivacco Test", "lat": 46, "lon": 9}],
            [{"id": 10, "nome": "Parcheggio Test", "lat": 46.01, "lon": 9}],
            None,
            parking_links=[
                {
                    "bivacco_id": 1,
                    "parcheggio_id": 10,
                    "sviluppo_km": None,
                    "dislivello_m": None,
                    "tempo_percorrenza_min": None,
                }
            ],
            show_associated_parking_links=True,
        )

        html = map_obj.get_root().render()

        self.assertIn("Sviluppo registrato: non registrata", html)
        self.assertIn("Dislivello: non registrata", html)
        self.assertIn("Tempo di percorrenza: non registrata", html)


if __name__ == "__main__":
    unittest.main()
