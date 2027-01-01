"""Test della logica dei sopralluoghi (funzioni pure, senza database)."""

import unittest

from db import sopralluoghi


SOPRALLUOGHI = [
    {"id": 1, "data": "2026-12-20", "bivacco_id": 10},
    {"id": 2, "data": "2026-12-28", "bivacco_id": 10},
    {"id": 3, "data": "2026-11-05", "bivacco_id": 20},
]

PARTECIPANTI = [
    {"sopralluogo_id": 1, "utente_id": 1},
    {"sopralluogo_id": 2, "utente_id": 1},
    {"sopralluogo_id": 2, "utente_id": 2},
    {"sopralluogo_id": 3, "utente_id": 2},
]

UTENTI = [{"id": 1, "nome": "Gioele"}, {"id": 2, "nome": "Fede"}]


class RiepilogoTest(unittest.TestCase):
    def setUp(self):
        self.riepilogo = sopralluoghi.riepilogo_per_bivacco(
            SOPRALLUOGHI, PARTECIPANTI, UTENTI
        )

    def test_conta_i_sopralluoghi_per_bivacco(self):
        self.assertEqual(self.riepilogo[10]["numero"], 2)
        self.assertEqual(self.riepilogo[20]["numero"], 1)

    def test_tiene_la_data_piu_recente(self):
        self.assertEqual(self.riepilogo[10]["ultima"], "2026-12-28")

    def test_raccoglie_i_nomi_dei_partecipanti(self):
        self.assertEqual(self.riepilogo[10]["nomi"], ["Fede", "Gioele"])
        self.assertEqual(self.riepilogo[20]["nomi"], ["Fede"])

    def test_bivacchi_visitati_senza_filtro(self):
        self.assertEqual(sopralluoghi.bivacchi_visitati(self.riepilogo), {10, 20})

    def test_bivacchi_visitati_da_un_utente(self):
        self.assertEqual(sopralluoghi.bivacchi_visitati(self.riepilogo, 1), {10})
        self.assertEqual(sopralluoghi.bivacchi_visitati(self.riepilogo, 2), {10, 20})

    def test_utente_senza_sopralluoghi(self):
        self.assertEqual(sopralluoghi.bivacchi_visitati(self.riepilogo, 99), set())

    def test_voce_di_un_bivacco_mai_visitato(self):
        voce = sopralluoghi.voce_bivacco(self.riepilogo, 30)
        self.assertEqual(voce["numero"], 0)
        self.assertEqual(voce["nomi"], [])

    def test_descrizione_senza_sopralluoghi(self):
        voce = sopralluoghi.voce_bivacco(self.riepilogo, 30)
        self.assertEqual(
            sopralluoghi.descrizione_sopralluoghi(voce),
            "Nessun sopralluogo registrato",
        )

    def test_descrizione_al_singolare_e_plurale(self):
        singolo = sopralluoghi.descrizione_sopralluoghi(self.riepilogo[20])
        doppio = sopralluoghi.descrizione_sopralluoghi(self.riepilogo[10])
        self.assertIn("1 sopralluogo ", singolo + " ")
        self.assertIn("2 sopralluoghi", doppio)
        self.assertIn("28/12/2026", doppio)


class DataItalianaTest(unittest.TestCase):
    def test_converte_iso(self):
        self.assertEqual(sopralluoghi.data_italiana("2026-12-28"), "28/12/2026")

    def test_tollera_valori_vuoti(self):
        self.assertEqual(sopralluoghi.data_italiana(None), "")
        self.assertEqual(sopralluoghi.data_italiana(""), "")


class RiepilogoVuotoTest(unittest.TestCase):
    def test_nessun_dato(self):
        riepilogo = sopralluoghi.riepilogo_per_bivacco([], [], [])
        self.assertEqual(riepilogo, {})
        self.assertEqual(sopralluoghi.bivacchi_visitati(riepilogo), set())


if __name__ == "__main__":
    unittest.main()
