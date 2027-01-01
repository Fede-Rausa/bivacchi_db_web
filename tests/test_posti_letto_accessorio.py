"""Test dell'accessorio «Posti letto» nella scheda Accessori.

La quantita' e' lo specchio di ``bivacchi.posti_letto``: si cambia dal form
del bivacco, mentre descrizione, nome e categoria restano modificabili dalla
scheda Accessori.
"""

from __future__ import annotations

import unittest

from db.queries import is_posti_letto, lock_posti_letto_campi


class IsPostiLettoTests(unittest.TestCase):
    def test_riconosce_il_nome_con_maiuscole_e_spazi(self):
        for nome in ("Posti letto", " posti letto ", "POSTI LETTO", "Posti Letto"):
            self.assertTrue(is_posti_letto(nome), nome)

    def test_non_confonde_altri_accessori(self):
        for nome in ("Posti auto", "Coperte", "Posti letto in più", "", None):
            self.assertFalse(is_posti_letto(nome), nome)


class LockQuantitaTests(unittest.TestCase):
    def test_quantita_resta_quella_del_bivacco(self):
        data = {"nome": "Posti letto", "quantita": 99, "note": "nuova nota"}
        lock_posti_letto_campi(data, {"nome": "Posti letto", "quantita": 12})
        self.assertEqual(data["quantita"], 12)

    def test_descrizione_e_categoria_restano_modificabili(self):
        data = {
            "nome": "Posti letto",
            "quantita": 99,
            "note": "nuova nota",
            "categoria": "Posti letto",
        }
        lock_posti_letto_campi(data, {"nome": "Posti letto", "quantita": 12})
        self.assertEqual(data["note"], "nuova nota")
        self.assertEqual(data["categoria"], "Posti letto")

    def test_nome_non_si_puo_rinominare(self):
        data = {"nome": "Materassi", "quantita": 3}
        lock_posti_letto_campi(data, {"nome": "Posti letto", "quantita": 12})
        self.assertEqual(data["nome"], "Posti letto")

    def test_nome_di_altri_accessori_non_viene_toccato(self):
        data = {"nome": "Coperte", "quantita": 4}
        lock_posti_letto_campi(data, {"nome": "Coperte", "quantita": 2})
        self.assertEqual(data["nome"], "Coperte")

    def test_quantita_nulla_del_bivacco_resta_nulla(self):
        data = {"nome": "Posti letto", "quantita": 5}
        lock_posti_letto_campi(data, {"nome": "Posti letto", "quantita": None})
        self.assertIsNone(data["quantita"])

    def test_altri_accessori_non_vengono_toccati(self):
        data = {"nome": "Coperte", "quantita": 4}
        lock_posti_letto_campi(data, {"nome": "Coperte", "quantita": 2})
        self.assertEqual(data["quantita"], 4)

    def test_accessorio_nuovo_non_viene_toccato(self):
        data = {"nome": "Posti letto", "quantita": 7}
        lock_posti_letto_campi(data, None)
        self.assertEqual(data["quantita"], 7)


if __name__ == "__main__":
    unittest.main()
