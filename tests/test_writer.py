import unittest
from types import SimpleNamespace
from contextlib import redirect_stdout
from io import StringIO
from unittest import mock

import Utils.Writer as writer_module
from Utils.Writer import Writer
from Utils.Reader import BSMessageReader


class FakeSocket:
    def __init__(self):
        self.sent = []

    def send(self, data):
        self.sent.append(data)
        return len(data)


class TestWriter(Writer):
    def __init__(self, packet_id=24101, version=0, payload=b""):
        super().__init__(None)
        self.id = packet_id
        self.version = version
        self.payload = payload

    def encode(self):
        self.buffer += self.payload


class WriterEncodingTests(unittest.TestCase):
    def test_fixed_width_big_endian_values(self):
        writer = Writer(None)
        writer.writeByte(0xAB)
        writer.writeInt16(0xCDEF)
        writer.writeInt(0x01020304)
        writer.writeUInteger(0x7F, 1)
        self.assertEqual(writer.buffer, b"\xab\xcd\xef\x01\x02\x03\x04\x7f")

    def test_boolean_encoding(self):
        writer = Writer(None)
        writer.writeBoolean(True)
        writer.writeBoolean(False)
        writer.writeBoolean(1)
        writer.writeBoolean(0)
        self.assertEqual(writer.buffer, b"\x01\x00\x01\x00")

    def test_unsigned_write_rejects_out_of_range_values(self):
        writer = Writer(None)
        with self.assertRaises(OverflowError):
            writer.writeUInteger(256, 1)
        with self.assertRaises(OverflowError):
            writer.writeUInteger(-1, 1)

    def test_vint_known_vectors(self):
        cases = {
            0: "00",
            1: "01",
            -1: "40",
            2: "02",
            -2: "41",
            63: "3f",
            64: "8001",
            8191: "bf7f",
            8192: "808001",
            -8192: "ff7f",
            123456: "80890f",
            2**31 - 1: "bfffffff0f",
            -(2**31): "ffffffff0f",
        }
        for value, expected in cases.items():
            with self.subTest(value=value):
                writer = Writer(None)
                writer.writeVint(value)
                self.assertEqual(writer.buffer.hex(), expected)

    def test_vint_without_rotation_matches_reader_raw_varint(self):
        writer = Writer(None)
        writer.writeVint(64, rotate=False)
        self.assertEqual(writer.buffer, b"\x80\x01")
        self.assertEqual(BSMessageReader(b"\x80\x01")._read_varint(rotate=False), 128)

    def test_write_array_vint(self):
        writer = Writer(None)
        writer.writeArrayVint([1, 2, -1])
        self.assertEqual(writer.buffer, b"\x01\x02\x40")

    def test_string_encoding(self):
        writer = Writer(None)
        writer.writeString("hello")
        self.assertEqual(writer.buffer, b"\x00\x00\x00\x05hello")

    def test_null_string_uses_max_uint32_sentinel(self):
        writer = Writer(None)
        writer.writeString(None)
        self.assertEqual(writer.buffer, b"\xff\xff\xff\xff")

    def test_utf8_string_length_is_in_bytes(self):
        writer = Writer(None)
        writer.writeString("héllo")
        self.assertEqual(writer.buffer, b"\x00\x00\x00\x06" + "héllo".encode("utf-8"))

    def test_string_reference_layout(self):
        writer = Writer(None)
        writer.write_string_reference("Shop")
        self.assertEqual(writer.buffer, b"\x00\x00" + b"\x04" + b"Shop")

    def test_hex_writer_accepts_prefix_spaces_and_dashes(self):
        writer = Writer(None)
        writer.writeHexa("0xAB-CD 01")
        self.assertEqual(writer.buffer, b"\xab\xcd\x01")

    def test_hex_writer_rejects_malformed_input(self):
        writer = Writer(None)
        for invalid in ["abc", "zz"]:
            with self.subTest(value=invalid):
                with self.assertRaises(ValueError):
                    writer.writeHexa(invalid)

    def test_sc_id_is_two_varints(self):
        writer = Writer(None)
        writer.writeScId(16, 5)
        self.assertEqual(writer.buffer, b"\x10\x05")


class WriterFramingTests(unittest.TestCase):
    def test_send_frames_packet_with_header_and_trailer(self):
        payload = b"\x01\x02\x03"
        packet = TestWriter(packet_id=24101, version=7, payload=payload)
        socket = FakeSocket()
        packet.client = socket

        packet.send()

        expected = (
            (24101).to_bytes(2, "big", signed=True)
            + len(payload).to_bytes(3, "big")
            + (7).to_bytes(2, "big")
            + payload
            + b"\xff\xff\x00\x00\x00\x00\x00"
        )
        self.assertEqual(socket.sent, [expected])

    def test_send_defaults_version_to_zero(self):
        packet = TestWriter(packet_id=20108, version=0, payload=b"")
        socket = FakeSocket()
        packet.client = socket

        packet.send()

        self.assertEqual(
            socket.sent[0],
            (20108).to_bytes(2, "big") + b"\x00\x00\x00" + b"\x00\x00" + b"\xff\xff\x00\x00\x00\x00\x00",
        )

    def test_send_with_low_id_delivers_to_registered_socket(self):
        target = FakeSocket()
        packet = TestWriter(packet_id=24312, version=0, payload=b"hi")
        packet.player = SimpleNamespace(
            ClientDict={"Clients": {"123": {"SocketInfo": target}}, "ClientCounts": 1},
            LowID=1,
            ClubID=0,
        )

        packet.sendWithLowID(123)

        self.assertEqual(len(target.sent), 1)
        self.assertTrue(target.sent[0].endswith(b"hi\xff\xff\x00\x00\x00\x00\x00"))

    def test_send_with_low_id_ignores_unknown_client(self):
        packet = TestWriter(packet_id=24312, version=0, payload=b"hi")
        packet.player = SimpleNamespace(ClientDict={"Clients": {}, "ClientCounts": 0}, LowID=1, ClubID=0)
        packet.sendWithLowID(999)

    def test_reader_accepts_writer_varint_output(self):
        writer = Writer(None)
        values = [0, 1, -1, 63, 64, 123456, -(2**31)]
        for value in values:
            writer.writeVint(value)
        reader = BSMessageReader(writer.buffer)
        self.assertEqual([reader.read_Vint() for _ in values], values)

    def test_packet_logging_follows_the_show_packets_setting(self):
        packet = TestWriter(packet_id=24101, version=0, payload=b"x")
        packet.client = FakeSocket()

        output = StringIO()
        with mock.patch.object(writer_module, "_packet_settings", {"ShowPacketsInLog": False}):
            with redirect_stdout(output):
                packet.send()
        self.assertEqual(output.getvalue(), "")

        packet.client = FakeSocket()
        output = StringIO()
        with mock.patch.object(writer_module, "_packet_settings", {"ShowPacketsInLog": True}):
            with redirect_stdout(output):
                packet.send()
        self.assertIn("24101 TestWriter", output.getvalue())


if __name__ == "__main__":
    unittest.main()
