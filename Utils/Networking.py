"""Length-prefixed packet framing used by the Brawl Stars client protocol."""

HEADER_SIZE = 7
DEFAULT_MAX_PACKET_SIZE = 1 << 20  # 1 MiB


class ConnectionClosed(ConnectionError):
    """Raised when the peer closes the connection in the middle of a packet."""


class PacketTooLarge(ValueError):
    """Raised when a announced packet length exceeds the allowed maximum."""


def recv_exact(sock, length):
    """Receive exactly ``length`` bytes from ``sock``.

    Unlike calling ``recv(length)`` repeatedly, this always asks for the
    remaining number of bytes, so it can never consume the beginning of the
    next packet.
    """
    if length < 0:
        raise ValueError("length must not be negative")
    data = bytearray()
    while len(data) < length:
        chunk = sock.recv(length - len(data))
        if not chunk:
            raise ConnectionClosed(
                f"Connection closed after {len(data)} of {length} bytes"
            )
        data.extend(chunk)
    return bytes(data)


def parse_header(header):
    """Decode a 7-byte packet header into ``(packet_id, length, version)``."""
    if len(header) != HEADER_SIZE:
        raise ValueError(f"Header must be {HEADER_SIZE} bytes, got {len(header)}")
    packet_id = int.from_bytes(header[:2], "big")
    length = int.from_bytes(header[2:5], "big")
    version = int.from_bytes(header[5:7], "big")
    return packet_id, length, version


def read_packet(sock, max_size=DEFAULT_MAX_PACKET_SIZE):
    """Read one packet and return ``(packet_id, version, payload)``."""
    packet_id, length, version = parse_header(recv_exact(sock, HEADER_SIZE))
    if length > max_size:
        raise PacketTooLarge(
            f"Packet {packet_id} announces {length} bytes, limit is {max_size}"
        )
    payload = recv_exact(sock, length) if length else b""
    return packet_id, version, payload
