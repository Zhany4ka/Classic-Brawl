import zlib

from io import BufferedReader, BytesIO


MAX_VARINT_BYTES = 5


class BSMessageReader(BufferedReader):
    def __init__(self, initial_bytes):
        super().__init__(BytesIO(initial_bytes))

    def read_exact(self, length: int) -> bytes:
        """Read exactly ``length`` bytes or raise EOFError on truncated input."""
        data = self.read(length)
        if len(data) != length:
            raise EOFError(
                f"Unexpected end of message: expected {length} byte(s), got {len(data)}"
            )
        return data

    def read_byte(self):
        return int.from_bytes(self.read_exact(1), "big")

    def read_Vint(self):
        n = self._read_varint(True)
        return (n >> 1) ^ (-(n & 1))

    def read_short(self, length=2):
        return int.from_bytes(self.read_exact(length), "big")

    def read_int(self, length=4):
        return int.from_bytes(self.read_exact(length), "big")

    def _read_varint(self, rotate: bool = True):
        result = 0
        shift = 0
        while True:
            if shift >= MAX_VARINT_BYTES * 7:
                raise ValueError("Variable-length integer is too long")
            byte = self.read_byte()
            if rotate and shift == 0:
                seventh = (byte & 0x40) >> 6  # save 7th bit
                msb = (byte & 0x80) >> 7  # save msb
                n = byte << 1  # rotate to the left
                n = n & ~0x181  # clear 8th and 1st bit and 9th if any
                byte = n | (msb << 7) | seventh  # insert msb and 6th back in
            result |= (byte & 0x7f) << shift
            shift += 7
            if not (byte & 0x80):
                break
        return result

    def read_rrsint32(self):
        n = self._read_varint(True)
        return (n >> 1) ^ (-(n & 1))

    def read_string(self):
        length = self.read_int()
        if length == pow(2, 32) - 1:
            return b""
        try:
            decoded = self.read_exact(length)
        except MemoryError:
            raise IndexError("String out of range.")
        return decoded.decode('utf-8')

    def peek_int(self, length=4):
        data = self.peek(length)
        if len(data) < length:
            raise EOFError(
                f"Unexpected end of message: expected {length} byte(s), got {len(data)}"
            )
        return int.from_bytes(data[:length], "big")

    
