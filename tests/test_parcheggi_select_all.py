"""Regressione: il multiselect "Parcheggi collegati" non deve offrire "Select all".

Con Streamlit >= 1.69 il multiselect mostra di default una voce "Select all" /
"Select N matches" in cima alla tendina: un clic solo collega tutti i parcheggi
al bivacco. La pagina deve passare ``select_all=False`` e continuare a salvare
solo i collegamenti scelti a mano.
"""

import os
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PAGE = PROJECT_ROOT / "pages" / "4_Inserisci_Modifica.py"

BIVACCHI = [
    {
        "id": 1,
        "nome": "Bivacco Test",
        "lat": 46.0,
        "lon": 9.0,
        "quota": 1500,
        "stufa_presente": False,
    }
]
PARCHEGGI = [
    {"id": 10, "nome": "Parcheggio Uno", "lat": 46.01, "lon": 9.0},
    {"id": 11, "nome": "Parcheggio Due", "lat": 46.02, "lon": 9.0},
    {"id": 12, "nome": "Parcheggio Tre", "lat": 46.03, "lon": 9.0},
]


class _FakeLinks:
    """Piccolo sostituto di db.queries per i soli collegamenti bivacco-parcheggio."""

    def __init__(self) -> None:
        self.links = [
            {
                "bivacco_id": 1,
                "parcheggio_id": 10,
                "sviluppo_km": 1.2,
                "tempo_percorrenza_min": 30,
            }
        ]
        self.calls: list[tuple[int, list[int], dict]] = []

    def fetch_links(self) -> list[dict]:
        return [dict(link) for link in self.links]

    def set_bivacco_parcheggi(self, bivacco_id: int, ids, details) -> None:
        ids = [int(pid) for pid in ids]
        self.calls.append((int(bivacco_id), ids, dict(details)))
        self.links = [link for link in self.links if link["bivacco_id"] != bivacco_id]
        for pid in ids:
            dettagli = details.get(pid, {})
            self.links.append(
                {
                    "bivacco_id": int(bivacco_id),
                    "parcheggio_id": pid,
                    "sviluppo_km": dettagli.get("sviluppo_km") or None,
                    "tempo_percorrenza_min": dettagli.get("tempo_percorrenza_min") or None,
                }
            )


class ParcheggiSelectAllTests(unittest.TestCase):
    def _patches(self, fake: _FakeLinks):
        from contextlib import ExitStack

        stack = ExitStack()
        for target, kwargs in [
            (patch.dict(os.environ, {"ADMIN_PASSWORD": "password-di-prova"}), None),
            (patch("db.intro.bootstrap"), None),
            (patch("db.ui_utils.connection_banner", return_value=True), None),
            (patch("db.queries.fetch_bivacchi", return_value=BIVACCHI), None),
            (patch("db.queries.fetch_parcheggi", return_value=PARCHEGGI), None),
            (patch("db.queries.fetch_links", side_effect=fake.fetch_links), None),
            (patch("db.queries.fetch_tracce_bivacco", return_value={}), None),
            (
                patch(
                    "db.queries.set_bivacco_parcheggi",
                    side_effect=fake.set_bivacco_parcheggi,
                ),
                None,
            ),
            (patch("db.queries.fetch_oggetti", return_value=[]), None),
            (patch("db.queries.fetch_utenti", return_value=[]), None),
            (patch("db.queries.fetch_sopralluoghi", return_value=[]), None),
            (patch("db.queries.fetch_sopralluogo_utenti", return_value=[]), None),
            (patch("db.queries.link_counts", return_value={}), None),
        ]:
            stack.enter_context(target)
        return stack

    def _run_page(self, fake: _FakeLinks) -> AppTest:
        app = AppTest.from_file(str(PAGE), default_timeout=20)
        app.session_state["admin_authenticated"] = True
        app.run()
        self.assertEqual(list(app.exception), [])
        return app

    @staticmethod
    def _parcheggi_multiselect(app: AppTest):
        trovati = [ms for ms in app.multiselect if ms.label == "Parcheggi collegati"]
        assert len(trovati) == 1, [ms.label for ms in app.multiselect]
        return trovati[0]

    def test_multiselect_parcheggi_non_offre_select_all(self) -> None:
        fake = _FakeLinks()
        with self._patches(fake):
            app = self._run_page(fake)
            widget = self._parcheggi_multiselect(app)
            # 0 = mai mostrare "Select all" / "Select N matches".
            self.assertEqual(widget.proto.select_all, 0)

    def test_scelta_a_uno_a_uno_resta_l_unico_modo_di_collegare(self) -> None:
        fake = _FakeLinks()
        with self._patches(fake):
            app = self._run_page(fake)

            widget = self._parcheggi_multiselect(app)
            widget.set_value([10, 12])
            app.run()

            distanza = next(
                ti
                for ti in app.text_input
                if ti.label == "Sviluppo per Parcheggio Tre (km)"
            )
            distanza.set_value("2.50")
            tempo = next(
                ti
                for ti in app.text_input
                if ti.label == "Tempo per Parcheggio Tre (min)"
            )
            tempo.set_value("50")
            app.run()

            salva = next(b for b in app.button if b.label == "💾 Salva collegamenti")
            salva.click().run()

            self.assertEqual(list(app.exception), [])
            self.assertEqual(len(fake.calls), 1)
            bivacco_id, ids, dettagli = fake.calls[0]
            self.assertEqual(bivacco_id, 1)
            self.assertEqual(ids, [10, 12])
            self.assertEqual(dettagli[12]["sviluppo_km"], "2.50")
            self.assertEqual(dettagli[12]["tempo_percorrenza_min"], "50")

            # Dopo il salvataggio la selezione resta quella scelta, non tutti i parcheggi.
            self.assertEqual(self._parcheggi_multiselect(app).value, [10, 12])
            self.assertEqual(
                sorted(link["parcheggio_id"] for link in fake.links), [10, 12]
            )


if __name__ == "__main__":
    unittest.main()
