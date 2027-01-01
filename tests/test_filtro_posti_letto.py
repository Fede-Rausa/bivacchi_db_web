"""Test del filtro «Intervallo posti letto» della mappa."""

from __future__ import annotations

import unittest

import pandas as pd

from db.filters import _range_mask, filter_bivacchi


def _bivacchi() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"id": 1, "nome": "Uno", "quota": 1500, "posti_letto": 4, "stufa_presente": True},
            {"id": 2, "nome": "Due", "quota": 2000, "posti_letto": 12, "stufa_presente": False},
            {"id": 3, "nome": "Tre", "quota": 2500, "posti_letto": 30, "stufa_presente": False},
            {
                "id": 4,
                "nome": "Senza dato",
                "quota": 1800,
                "posti_letto": None,
                "stufa_presente": False,
            },
        ]
    )


class PostiLettoFilterTest(unittest.TestCase):
    """L'intervallo stringe i bivacchi per posti letto, le celle vuote restano."""

    def test_intervallo_pieno_tiene_anche_chi_non_ha_il_dato(self) -> None:
        filtrati = filter_bivacchi(_bivacchi(), posti_letto_range=(4, 30))
        self.assertEqual(sorted(filtrati["id"]), [1, 2, 3, 4])

    def test_intervallo_stretto_esclude_chi_non_ha_il_dato(self) -> None:
        filtrati = filter_bivacchi(_bivacchi(), posti_letto_range=(10, 20))
        self.assertEqual(list(filtrati["id"]), [2])

    def test_estremo_superiore_pieno_ma_inferiore_stretto(self) -> None:
        filtrati = filter_bivacchi(_bivacchi(), posti_letto_range=(12, 30))
        self.assertEqual(sorted(filtrati["id"]), [2, 3])

    def test_intervallo_senza_bivacchi(self) -> None:
        self.assertTrue(filter_bivacchi(_bivacchi(), posti_letto_range=(5, 8)).empty)

    def test_si_combina_con_il_filtro_quota(self) -> None:
        filtrati = filter_bivacchi(
            _bivacchi(), quota_range=(1900, 3000), posti_letto_range=(10, 30)
        )
        self.assertEqual(sorted(filtrati["id"]), [2, 3])

    def test_colonna_assente_non_rompe(self) -> None:
        dati = _bivacchi().drop(columns=["posti_letto"])
        filtrati = filter_bivacchi(dati, posti_letto_range=(10, 20))
        self.assertEqual(len(filtrati), 4)

    def test_cella_vuota_non_vale_zero(self) -> None:
        # Una cella vuota non deve mai cadere dentro un intervallo stretto,
        # nemmeno quando l'intervallo parte da zero.
        mask = _range_mask(pd.Series([0, None, 5]), (0, 5))
        self.assertEqual(list(mask), [True, True, True])
        mask = _range_mask(pd.Series([0, None, 5]), (1, 5))
        self.assertEqual(list(mask), [False, False, True])


if __name__ == "__main__":
    unittest.main()
