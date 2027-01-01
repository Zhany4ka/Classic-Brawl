import unittest
import random

from Utils.Networking import (
    ConnectionClosed,
    HEADER_SIZE,
    PacketTooLarge,
    parse_header,
    read_packet,
    recv_exact,
)


class FakeSocket:
    """In-memory socket that can return arbitrary short reads."""

    def __init__(self, data=b"", max_chunk=None, chunk_sizes=None):
        self.data = bytearray(data)
        self.max_chunk = max_chunk
        self.chunk_sizes = list(chunk_sizes or [])
        self.requests = []

    def recv(self, size):
        self.requests.append(size)
        if not self.data:
            return b""
        take = min(size, len(self.data))
        if self.max_chunk is not None:
            take = min(take, self.max_chunk)
        if self.chunk_sizes:
            take = min(take, self.chunk_sizes.pop(0))
        chunk = bytes(self.data[:take])
        del self.data[:take]
        return chunk


def frame(packet_id, payload, version=0):
    return (
        packet_id.to_bytes(2, "big")
        + len(payload).to_bytes(3, "big")
        + version.to_bytes(2, "big")
        + payload
    )


class NetworkingTests(unittest.TestCase):
    def test_recv_exact_reassembles_short_reads(self):
        sock = FakeSocket(b"hello", max_chunk=1)
        self.assertEqual(recv_exact(sock, 5), b"hello")
        self.assertEqual(sock.requests, [5, 4, 3, 2, 1])

    def test_recv_exact_never_asks_for_more_than_remaining(self):
        sock = FakeSocket(b"abcdef")
        self.assertEqual(recv_exact(sock, 4), b"abcd")
        self.assertEqual(sock.requests, [4])
        self.assertEqual(bytes(sock.data), b"ef")

    def test_recv_exact_raises_on_eof(self):
        sock = FakeSocket(b"ab")
        with self.assertRaises(ConnectionClosed):
            recv_exact(sock, 5)

    def test_recv_exact_zero_length(self):
        sock = FakeSocket()
        self.assertEqual(recv_exact(sock, 0), b"")
        self.assertEqual(sock.requests, [])

    def test_recv_exact_rejects_negative_length(self):
        with self.assertRaises(ValueError):
            recv_exact(FakeSocket(), -1)

    def test_parse_header(self):
        header = (24101).to_bytes(2, "big") + (5).to_bytes(3, "big") + (7).to_bytes(2, "big")
        self.assertEqual(parse_header(header), (24101, 5, 7))
        self.assertEqual(len(header), HEADER_SIZE)

    def test_parse_header_rejects_wrong_size(self):
        with self.assertRaises(ValueError):
            parse_header(b"\x00\x01")

    def test_read_packet_decodes_id_version_and_payload(self):
        sock = FakeSocket(frame(24101, b"\x01\x02", version=3))
        self.assertEqual(read_packet(sock), (24101, 3, b"\x01\x02"))

    def test_back_to_back_packets_are_not_merged(self):
        # A single large TCP-style read contains both packets. The old
        # recv(length) loop could consume bytes belonging to the next packet.
        stream = frame(10100, b"first") + frame(10101, b"second")
        sock = FakeSocket(stream)
        self.assertEqual(read_packet(sock), (10100, 0, b"first"))
        self.assertEqual(read_packet(sock), (10101, 0, b"second"))
        self.assertEqual(bytes(sock.data), b"")

    def test_empty_payload_packet(self):
        sock = FakeSocket(frame(10108, b""))
        self.assertEqual(read_packet(sock), (10108, 0, b""))

    def test_oversized_packet_is_rejected_before_payload_is_read(self):
        payload = b"x" * 16
        sock = FakeSocket(frame(10101, payload))
        with self.assertRaises(PacketTooLarge):
            read_packet(sock, max_size=8)
        self.assertEqual(bytes(sock.data), payload)

    def test_truncated_payload_raises_connection_closed(self):
        sock = FakeSocket(frame(10101, b"abc")[:-1])
        with self.assertRaises(ConnectionClosed):
            read_packet(sock)

    def test_arbitrary_chunk_boundaries_preserve_packets(self):
        rng = random.Random(1234)
        for length in (0, 1, 5, 17, 64):
            with self.subTest(length=length):
                payload = bytes(rng.randrange(256) for _ in range(length))
                chunk_sizes = [rng.randint(1, 9) for _ in range(200)]
                sock = FakeSocket(
                    frame(24101, payload, version=2) + frame(10108, b""),
                    chunk_sizes=chunk_sizes,
                )
                self.assertEqual(read_packet(sock), (24101, 2, payload))
                self.assertEqual(read_packet(sock), (10108, 0, b""))
                self.assertEqual(bytes(sock.data), b"")


if __name__ == "__main__":
    unittest.main()
