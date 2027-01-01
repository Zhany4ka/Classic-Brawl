# Adding a packet handler

Client messages are registered by numeric id in
`Packets/LogicMessageFactory.py`. Each handler is a small class with two
methods:

- `decode()` reads fields from the payload (extends `BSMessageReader`);
- `process()` mutates player/server state and sends one or more responses.

## Skeleton

```python
# Packets/Messages/Client/Home/ExampleMessage.py
from Packets.Messages.Server.Home.ExampleResponseMessage import ExampleResponseMessage
from Utils.Reader import BSMessageReader


class ExampleMessage(BSMessageReader):
    def __init__(self, client, player, initial_bytes):
        super().__init__(initial_bytes)
        self.client = client
        self.player = player

    def decode(self):
        self.value = self.read_Vint()

    def process(self):
        ExampleResponseMessage(self.client, self.player, self.value).send()
```

```python
# Packets/Messages/Server/Home/ExampleResponseMessage.py
from Utils.Writer import Writer


class ExampleResponseMessage(Writer):
    def __init__(self, client, player, value):
        super().__init__(client)
        self.id = 29999
        self.player = player
        self.value = value

    def encode(self):
        self.writeVint(self.value)
```

Register it in `Packets/LogicMessageFactory.py`:

```python
from Packets.Messages.Client.Home.ExampleMessage import ExampleMessage

packets = {
    # ...
    14999: ExampleMessage,
}
```

## Rules

- `decode()` must not touch the database or send packets. Read every field the
  client sent before acting.
- `process()` must tolerate missing database rows: lookups such as
  `DataBase.loadAccount` leave defaults when an account is absent. Use
  `DataBase.GetMemberData` defaults for unknown club members.
- Validate input before mutating state. Names reject whitespace-only and
  control characters; ids and lengths are bounded by the reader.
- Persistent changes go through `DataBase` helpers, not by opening TinyDB
  directly.
- Never log session tokens, passwords or raw packet payloads. Console logging
  is opt-in for outgoing packets only (`ShowPacketsInLog`).
- Keep the wire layout compatible: server responses use big-endian fixed-width
  values and the varint encoding described in [PROTOCOL.md](PROTOCOL.md).

## Testing a handler

Build a payload with `Utils.Writer`, pass a fake socket and a real `Players`
instance, then call `decode()`/`process()` and inspect the framed bytes:

```python
writer = Writer(None)
writer.writeVint(42)
socket = FakeSocket()
message = ExampleMessage(socket, player, writer.buffer)
message.decode()
message.process()
assert int.from_bytes(socket.sent[0][:2], "big") == 29999
```

See `tests/test_messages.py` for working examples (`SetNameMessage`,
`LoginMessage`, `ClientHelloMessage`, `AvatarNameCheckRequestMessage`). Tests
that touch TinyDB should use the `DatabaseTestCase` helper from
`tests/test_database.py` so the working directory is temporary.

## Checklist for a pull request

1. Handler registered and unit-tested.
2. `python -m unittest discover -s tests -t .` passes.
3. Docs updated if a new option or packet id is introduced.
4. No personal data, tokens or local paths in the diff.
