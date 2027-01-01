import contextlib
import io
import unittest
from unittest import mock

from Utils.Id2Tag import getIdFromHl, getHashtagfromId
from Utils.Tag2id import getId, getHLid, main


class TagTests(unittest.TestCase):
    def test_zero_id_maps_to_zero_digit(self):
        self.assertEqual(getHashtagfromId(0), '0')
        self.assertEqual(getId('#0'), 0)

    def test_known_tag_and_id(self):
        self.assertEqual(getHashtagfromId(12345), 'PLVC')
        self.assertEqual(getId('#PLVC'), 12345)

    def test_tags_round_trip_for_various_ids(self):
        for value in [0, 1, 2, 13, 14, 15, 195, 196, 272, 12345, 999_999_999]:
            with self.subTest(value=value):
                tag = getHashtagfromId(value)
                self.assertEqual(getId('#' + tag), value)

    def test_lowercase_tags_are_accepted(self):
        self.assertEqual(getId('#plvc'), 12345)

    def test_high_low_split_uses_two_bytes(self):
        self.assertEqual(getHLid('#PLVC'), [57, 48])

    def test_invalid_tags_raise_value_error(self):
        for invalid in ['PLVC', '', '#', '#XYZ', '#PL VC']:
            with self.subTest(tag=invalid):
                with self.assertRaises(ValueError):
                    getId(invalid)

    def test_non_string_tag_raises_type_error(self):
        with self.assertRaises(TypeError):
            getId(None)

    def test_negative_id_is_rejected(self):
        with self.assertRaises(ValueError):
            getHashtagfromId(-1)

    def test_non_integer_id_is_rejected(self):
        for invalid in ['5', 1.5, True]:
            with self.subTest(value=invalid):
                with self.assertRaises((TypeError, ValueError)):
                    getHashtagfromId(invalid)

    def test_get_id_from_hl_reads_low_then_high(self):
        with mock.patch('builtins.input', side_effect=['57', '48']):
            self.assertEqual(getIdFromHl(), 12345)

    def test_get_id_from_hl_validates_low_byte(self):
        with mock.patch('builtins.input', side_effect=['300', '1']):
            with self.assertRaises(ValueError):
                getIdFromHl()

    def test_cli_returns_zero_for_valid_tag(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(main(['#PLVC']), 0)
        self.assertIn('12345', output.getvalue())

    def test_cli_returns_error_for_invalid_tag(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(main(['PLVC']), 2)


if __name__ == "__main__":
    unittest.main()
