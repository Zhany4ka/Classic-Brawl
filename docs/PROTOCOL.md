# Wire protocol notes

The server accepts plain TCP connections (default port 9339). There is no TLS
and no authentication at the transport layer.

## Frame layout

Every message starts with a 7-byte header, followed by the payload and, for
server-to-client messages, a fixed 7-byte trailer written by
`Utils.Writer.Writer.send`:

| Offset | Size | Field | Encoding |
| ---: | ---: | --- | --- |
| 0 | 2 | packet id | unsigned big-endian |
| 2 | 3 | payload length | unsigned big-endian |
| 5 | 2 | protocol version | unsigned big-endian (`0` unless a message sets it) |
| 7 | `length` | payload | message-specific |
| 7 + `length` | 7 | trailer | `FF FF 00 00 00 00 00` |

The announced length covers only the payload. The server reads exactly
`length` bytes, so a slow sender that delivers the header in pieces or a sender
that coalesces several packets into one TCP segment is handled correctly.
Packets whose announced length exceeds 1 MiB are rejected and the connection is
closed.

Incoming client packets are parsed as header + payload; the server does not
expect a trailer on them. Frame reading lives in `Utils/Networking.py`.

## Payload primitives

Fixed-width integers are big-endian:

| Method | Width |
| --- | ---: |
| `writeByte` / `read_byte` | 1 |
| `writeInt16` / `read_short` | 2 |
| `writeInt` / `read_int` | 4 |
| `writeVint` / `read_Vint` | variable |

`writeString` writes a four-byte length followed by UTF-8 bytes. A length of
`0xFFFFFFFF` is the null string and `read_string` returns `b""` for it.
`read_string` raises `EOFError` if the announced bytes are missing.

### Variable-length integers

`writeVint(value)` encodes a signed 32-bit integer:

1. zigzag-encode it: `(value << 1) ^ (value >> 31)`;
2. split the result into 7-bit groups, least significant group first;
3. set bit 7 of every group except the last to mark continuation;
4. rotate the first byte: its low bit moves to bit 6 and bit 7 keeps the
   continuation flag.

`read_Vint()` reverses those steps. `_read_varint` refuses encodings longer
than five bytes. The rotation can be disabled on both sides for diagnostics
(`rotate=False`), in which case plain LEB128 is used.

Known vectors (`writeVint`):

| Value | Bytes (hex) |
| ---: | --- |
| `0` | `00` |
| `1` | `01` |
| `-1` | `40` |
| `63` | `3f` |
| `64` | `80 01` |
| `8191` | `bf 7f` |
| `8192` | `80 80 01` |
| `-8192` | `ff 7f` |
| `123456` | `80 89 0f` |
| `2147483647` | `bf ff ff ff 0f` |
| `-2147483648` | `ff ff ff ff 0f` |

Other writers:

- `writeBoolean` writes one byte, `1` or `0`;
- `writeHexa` accepts hex digits with an optional `0x` prefix, spaces and
  dashes;
- `writeScId(x, y)` writes two varints;
- `write_string_reference` writes `uint16(0)`, a varint length and UTF-8 bytes.

## Message ids handled by the server

The authoritative table is `Packets/LogicMessageFactory.py` (40 handlers). The
most important client messages:

| Id | Handler | Purpose |
| ---: | --- | --- |
| 10100 | `ClientHelloMessage` | Protocol hello |
| 10101 | `LoginMessage` | Login and account creation/loading |
| 10107 | `ClientCapabilities` | Capability flags |
| 10108 | `KeepAliveMessage` | Keep-alive (answered with 20108) |
| 10212 | `SetNameMessage` | Change player name |
| 14102 | `EndClientTurn` | Home commands (boxes, skins, upgrades, ...) |
| 14103 | `OnPlay` | Start a battle |
| 14110 | `AskForBattleEndMessage` | Report battle result |
| 14113 | `AskProfileMessage` | Request player profile |
| 14403 | `GetLeaderboardMessage` | Leaderboards |
| 14301 | `Create_Message` | Create a club |
| 14302 | `Ask_For_Alliance_Data_Message` | Club data |
| 14315 | `AllianceChatMessage` | Club chat |
| 14350 | `TeamCreateMessage` | Friendly battle room |
| 14363 | `TeamSetLocationMessage` | Room map |

Unknown ids are logged as not handled. Server replies use ids such as `20104`
(login ok), `20108` (keep-alive ok), `24101` (home data), `24113` (profile) and
`23456` (battle result variants).
