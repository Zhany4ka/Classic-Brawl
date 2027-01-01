import string
import time
import unittest
from unittest import mock

from Utils.Helpers import Helpers


class HelpersTests(unittest.TestCase):
    def setUp(self):
        self.helpers = Helpers()

    def test_random_string_defaults_to_forty_alphanumeric_characters(self):
        token = self.helpers.randomStringDigits()
        self.assertEqual(len(token), 40)
        self.assertTrue(set(token) <= set(string.ascii_letters + string.digits))

    def test_random_string_honours_requested_length(self):
        self.assertEqual(len(self.helpers.randomStringDigits(8)), 8)
        self.assertEqual(self.helpers.randomStringDigits(0), "")

    def test_helpers_are_usable_without_an_instance(self):
        self.assertEqual(len(Helpers.randomStringDigits(8)), 8)
        for value in (Helpers.randomID(), Helpers.randomClubID()):
            self.assertGreaterEqual(value, 100_000_000)
            self.assertLess(value, 1_000_000_000)
        self.assertIsInstance(Helpers.LeaderboardTimer(), int)
        self.assertIsInstance(Helpers.EventTimer(), int)

    def test_random_strings_are_not_identical(self):
        self.assertNotEqual(
            self.helpers.randomStringDigits(40), self.helpers.randomStringDigits(40)
        )

    def test_generated_ids_always_have_nine_digits(self):
        for _ in range(100):
            for value in (self.helpers.randomID(), self.helpers.randomClubID()):
                self.assertGreaterEqual(value, 100_000_000)
                self.assertLess(value, 1_000_000_000)
                self.assertEqual(len(str(value)), 9)

    def _leaderboard_timer_for(self, month, day, hour=0, minute=0, second=0):
        struct = time.struct_time((2027, month, day, hour, minute, second, 0, 1, 0))
        with mock.patch("Utils.Helpers.time.localtime", return_value=struct):
            with mock.patch("Utils.Helpers.time.time", return_value=0):
                return self.helpers.LeaderboardTimer()

    def test_leaderboard_timer_january_first(self):
        self.assertEqual(self._leaderboard_timer_for(1, 1), 2764800 - 86400)

    def test_leaderboard_timer_february_first(self):
        self.assertEqual(self._leaderboard_timer_for(2, 1), 2505600 - 86400)

    def test_leaderboard_timer_mid_month_and_time_of_day(self):
        expected = 2764800 - ((15 * 86400) + (12 * 3600) + (30 * 60) + 45)
        self.assertEqual(self._leaderboard_timer_for(1, 15, 12, 30, 45), expected)

    def test_leaderboard_timer_keeps_every_month_value(self):
        expected = {
            1: 2764800,
            2: 2505600,
            3: 2764800,
            4: 2678400,
            5: 2764800,
            6: 2678400,
            7: 2764800,
            8: 2764800,
            9: 2678400,
            10: 2764800,
            11: 2678400,
            12: 2764800,
        }
        for month, total in expected.items():
            with self.subTest(month=month):
                self.assertEqual(self._leaderboard_timer_for(month, 1), total - 86400)

    def test_event_timer_counts_seconds_until_midnight(self):
        struct = time.struct_time((2027, 1, 1, 13, 30, 0, 0, 1, 0))
        with mock.patch("Utils.Helpers.time.localtime", return_value=struct):
            self.assertEqual(self.helpers.EventTimer(), 86400 - (13 * 3600 + 30 * 60))


if __name__ == "__main__":
    unittest.main()
