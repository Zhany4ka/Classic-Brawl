import unittest

from Utils.Reader import BSMessageReader


class ReaderTests(unittest.TestCase):
    def test_reads_big_endian_integers(self):
        reader = BSMessageReader(b"\x12\x34\x56\x78\x00\xff")
        self.assertEqual(reader.read_int(), 0x12345678)
        self.assertEqual(reader.read_short(), 0x00FF)

    def test_reads_utf8_string(self):
        payload = (5).to_bytes(4, "big") + "héllo".encode("utf-8")[:5]
        reader = BSMessageReader(payload)
        self.assertEqual(reader.read_string(), "héll")

    def test_null_string_sentinel_returns_empty_string(self):
        reader = BSMessageReader(b"\xff\xff\xff\xff")
        self.assertEqual(reader.read_string(), "")

    def test_truncated_integer_raises_eof(self):
        cases = {
            "read_byte": (b"", lambda reader: reader.read_byte()),
            "read_short": (b"\x01\x02", lambda reader: reader.read_short(4)),
            "read_int": (b"\x01\x02", lambda reader: reader.read_int()),
        }
        for method, (payload, operation) in cases.items():
            with self.subTest(method=method):
                reader = BSMessageReader(payload)
                with self.assertRaises(EOFError):
                    operation(reader)

    def test_truncated_string_raises_eof(self):
        reader = BSMessageReader((10).to_bytes(4, "big") + b"abc")
        with self.assertRaises(EOFError):
            reader.read_string()

    def test_empty_string_decodes_to_empty_string(self):
        reader = BSMessageReader(b"\x00\x00\x00\x00")
        self.assertEqual(reader.read_string(), "")

    def test_invalid_utf8_string_raises_unicode_error(self):
        reader = BSMessageReader(b"\x00\x00\x00\x02\xff\xfe")
        with self.assertRaises(UnicodeDecodeError):
            reader.read_string()

    def test_varint_round_trips_signed_values(self):
        from Utils.Writer import Writer

        for value in (0, 1, -1, 2, -2, 63, 64, 8191, 8192, -8192, 2**31 - 1, -(2**31)):
            with self.subTest(value=value):
                writer = Writer(None)
                writer.writeVint(value)
                self.assertEqual(BSMessageReader(writer.buffer).read_Vint(), value)

    def test_overlong_varint_is_rejected(self):
        reader = BSMessageReader(b"\x80" * 8)
        with self.assertRaises(ValueError):
            reader.read_Vint()

    def test_peek_int_does_not_advance(self):
        reader = BSMessageReader(b"\xde\xad\xbe\xef")
        self.assertEqual(reader.peek_int(), 0xDEADBEEF)
        self.assertEqual(reader.read_int(), 0xDEADBEEF)

    def test_peek_int_rejects_short_buffer(self):
        reader = BSMessageReader(b"\xde\xad")
        with self.assertRaises(EOFError):
            reader.peek_int()


if __name__ == "__main__":
    unittest.main()
