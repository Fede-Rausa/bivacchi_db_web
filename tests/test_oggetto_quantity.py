import unittest

from db.queries import normalize_oggetto


class OggettoQuantityTests(unittest.TestCase):
    def _payload(self, quantita):
        return {
            "bivacco_id": 1,
            "nome": "Coperte",
            "quantita": quantita,
        }

    def test_zero_quantity_is_preserved(self):
        self.assertEqual(normalize_oggetto(self._payload("0"))["quantita"], 0)

    def test_quantity_greater_than_one_is_preserved(self):
        self.assertEqual(normalize_oggetto(self._payload("3"))["quantita"], 3)

    def test_blank_quantity_keeps_default_one(self):
        self.assertEqual(normalize_oggetto(self._payload(""))["quantita"], 1)


if __name__ == "__main__":
    unittest.main()
