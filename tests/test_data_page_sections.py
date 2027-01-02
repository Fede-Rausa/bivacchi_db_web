import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class DataPageSectionTests(unittest.TestCase):
    def test_section_toggles_default_to_tables_only(self) -> None:
        bivacchi = [
            {
                "id": 1,
                "nome": "Bivacco test",
                "lat": 46.0,
                "lon": 9.0,
                "quota": 1500,
                "stufa_presente": False,
            }
        ]
        parcheggi = [{"id": 2, "nome": "Parcheggio test", "lat": 46.1, "lon": 9.1}]
        accessori = [
            {
                "id": 3,
                "bivacco_id": 1,
                "nome": "Pentola",
                "quantita": 1,
                "categoria": "Cucina",
            }
        ]

        with (
            patch("db.ui_utils.connection_banner", return_value=True),
            patch("db.queries.fetch_bivacchi", return_value=bivacchi),
            patch("db.queries.fetch_parcheggi", return_value=parcheggi),
            patch("db.queries.fetch_oggetti", return_value=accessori),
            patch(
                "db.queries.fetch_links",
                return_value=[
                    {
                        "bivacco_id": 1,
                        "parcheggio_id": 2,
                        "sviluppo_km": 1.2,
                        "dislivello_m": 200,
                        "tempo_percorrenza_min": 30,
                    },
                    {
                        "bivacco_id": 1,
                        "parcheggio_id": 3,
                        "sviluppo_km": 3.8,
                        "dislivello_m": 700,
                        "tempo_percorrenza_min": 90,
                    },
                ],
            ) as fetch_links,
        ):
            app = AppTest.from_file(
                str(PROJECT_ROOT / "Home.py"), default_timeout=10
            ).run()
            app.switch_page("pages/3_Dati.py").run(timeout=10)

            self.assertFalse(app.exception)
            self.assertFalse(app.get_by_key("data_show_kpis").value)
            self.assertFalse(app.get_by_key("data_show_quotas").value)
            self.assertFalse(app.get_by_key("data_show_accessories").value)
            self.assertTrue(app.get_by_key("data_show_tables").value)
            self.assertFalse(app.get_by_key("data_show_parking_statistics").value)
            self.assertEqual(len(app.metric), 0)
            self.assertEqual(len(app.dataframe), 1)
            fetch_links.assert_not_called()

            app.get_by_key("data_show_kpis").set_value(True).run(timeout=10)
            self.assertFalse(app.exception)
            self.assertEqual(len(app.metric), 5)

            app.get_by_key("data_show_tables").set_value(False).run(timeout=10)
            self.assertFalse(app.exception)
            self.assertEqual(len(app.dataframe), 0)

            app.get_by_key("data_show_parking_statistics").set_value(True).run(
                timeout=10
            )
            self.assertFalse(app.exception)
            fetch_links.assert_called()
            self.assertEqual(len(app.dataframe), 1)
            statistics = app.dataframe[0].value
            self.assertEqual(statistics.loc[0, "Minimo"], "1.20")
            self.assertEqual(statistics.loc[0, "Massimo"], "3.80")
            self.assertEqual(statistics.loc[0, "Media"], "2.50")
            self.assertEqual(statistics.loc[0, "Mediana"], "2.50")
            self.assertEqual(statistics.loc[1, "Minimo"], "200")
            self.assertEqual(statistics.loc[1, "Massimo"], "700")
            self.assertEqual(statistics.loc[2, "Minimo"], "30.0")
            self.assertEqual(statistics.loc[2, "Massimo"], "90.0")
            self.assertEqual(statistics.loc[1, "Media"], "450")
            self.assertEqual(statistics.loc[1, "Mediana"], "450")
            self.assertEqual(statistics.loc[2, "Media"], "60.0")
            self.assertEqual(statistics.loc[2, "Mediana"], "60.0")
