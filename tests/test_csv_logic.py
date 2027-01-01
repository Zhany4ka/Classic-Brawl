import contextlib
import io
import unittest

from Files.CsvLogic.Cards import Cards
from Files.CsvLogic.Characters import Characters
from Files.CsvLogic.Skins import Skins


class CsvLogicTests(unittest.TestCase):
    def test_brawler_ids_are_sorted_unique_integers(self):
        ids = Characters.get_brawlers_id()
        self.assertTrue(ids)
        self.assertTrue(all(isinstance(value, int) for value in ids))
        self.assertEqual(ids, sorted(ids))
        self.assertEqual(len(ids), len(set(ids)))
        self.assertIn(0, ids)
        self.assertIn(37, ids)

    def test_brawler_names_match_id_count(self):
        ids = Characters.get_brawlers_id()
        names = Characters.get_brawler_csv_name()
        self.assertEqual(len(names), len(ids))
        self.assertTrue(all(isinstance(name, str) and name for name in names))

    def test_skin_ids_are_contiguous(self):
        ids = Skins.get_skins_id()
        self.assertEqual(ids, list(range(len(ids))))
        self.assertGreater(len(ids), 0)

    def test_skill_ids_are_non_empty_unique_lists(self):
        for getter in (Cards.get_spg_id, Cards.get_brawler_unlock):
            with self.subTest(getter=getter.__name__):
                values = getter()
                self.assertTrue(values)
                self.assertTrue(all(isinstance(value, int) for value in values))
                self.assertEqual(len(values), len(set(values)))

    def test_brawler_lookup_by_skin(self):
        self.assertEqual(Characters.get_brawler_by_skin_id(None, 0), 0)
        self.assertEqual(Characters.get_brawler_by_skin_id(None, 1), 1)
        self.assertEqual(Characters.get_brawler_by_skin_id(None, 5), 3)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertIsNone(Characters.get_brawler_by_skin_id(None, 100000))

    def test_starpower_and_gadget_lookup(self):
        self.assertEqual(Cards.get_spg_by_brawler_id(None, 0, 4), 76)
        self.assertEqual(Cards.get_spg_by_brawler_id(None, 0, 5), 255)
        self.assertEqual(Cards.get_spg_by_brawler_id(None, 1, 4), 77)
        self.assertIsNone(Cards.get_spg_by_brawler_id(None, 0, 3))

    def test_every_brawler_has_starpower_and_gadget_cards(self):
        for brawler_id in Characters.get_brawlers_id():
            with self.subTest(brawler_id=brawler_id):
                self.assertIsNotNone(Cards.get_spg_by_brawler_id(None, brawler_id, 4))
                self.assertIsNotNone(Cards.get_spg_by_brawler_id(None, brawler_id, 5))

    def test_unlocked_skill_ids_for_shelly(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            values = Cards.get_unlocked_spg(None, 0)
        self.assertEqual(values, [76, 135, 255])


if __name__ == "__main__":
    unittest.main()
