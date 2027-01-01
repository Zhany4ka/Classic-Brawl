# Architecture

Classic-Brawl is a small TCP server that speaks the legacy Brawl Stars v26
protocol. The client is a modified game build; the server has no graphical
interface.

## Startup

`main.py` parses `--host` / `--port`, creates a `Server` and calls `start()`.
On first start `config.json` is generated from `Utils/Settings.py`. The server
sets `SO_REUSEADDR`, binds, calls `listen()` once and accepts connections.

Each accepted socket gets a daemon `ClientThread`. The thread:

1. creates a `Device` wrapper around the socket and a `Players` instance for
   that connection;
2. applies the 10-second idle timeout to the socket;
3. reads one packet with `Utils.Networking.read_packet` and looks the id up in
   `Packets.LogicMessageFactory.packets`;
4. instantiates the client message handler with `(client, player, payload)`,
   calls `decode()` and then `process()`;
5. after the login packet (`10101`), registers the socket in
   `Server.Clients["Clients"]` and gives the player a reference to that
   registry for club broadcasts.

Unknown packet ids are logged and skipped. Oversized announcements, malformed
frames, timeouts and handler exceptions close only that client connection, not
the listening socket. `KeyboardInterrupt` stops the accept loop and closes the
listening socket.

## Packet flow

Client messages live under `Packets/Messages/Client` (and `Packets/Commands` for
home commands). A handler extends `Utils.Reader.BSMessageReader`, which reads
from the raw payload, and implements:

- `decode()` — read fields from the payload (bounds-checked);
- `process()` — update server state, load/save the account and send replies.

Server messages live under `Packets/Messages/Server`. They extend
`Utils.Writer.Writer`, implement `encode()` to append their fields and call
`send()` to frame and transmit the packet. `Writer` is also used for one-off
server commands sent in response to `EndClientTurn`.

`Packets/LogicCommandManager.py` handles the `EndClientTurn` (14102) message:
it reads the command id and dispatches to the matching handler under
`Packets/Commands/Client`. Those handlers update the account, persist it and
respond with packets or `Packets/Commands/Server` side effects.

## Player state

`Logic/Player.py` defines `Players`. Its class attributes are templates for a
fresh account. `Players.__init__` copies every mutable template (brawler maps,
unlock map, client registry, skill maps) so that two connections never share
lists or dictionaries.

The persisted account fields are read and written by
`Database/DatabaseManager.py`:

- `Database/Player/data.db` — one document per session token with an `info`
  object;
- `Database/Club/club.db` — clubs and members;
- `Database/Club/chat.db` — club chat messages;
- `Database/Gameroom/gameroom.db` — friendly battle rooms.

The database files are relative to the working directory and are created on
demand by TinyDB. Because they are plain JSON documents, back them up before
experimenting with the server and do not run two servers against the same files
at the same time.

## Configuration

All configuration keys and defaults are defined in `Utils/Settings.py`.
`Utils/Config.py` keeps the old `Config.GetValue()` / `Config.create_config()`
API for existing callers. Invalid values are rejected at load time; see
[CONFIGURATION.md](CONFIGURATION.md).

## Static game data

`Files/CsvLogic` reads ids from the CSV files under `GameAssets/csv_logic`:
brawlers from `characters.csv`, skins from `skins.csv`, Star Power/Gadget card
ids from `cards.csv`. `GameAssets/fingerprint.json` supplies the asset
fingerprint advertised in login data. Paths are relative to the working
directory; start the server from the repository root.

`Logic/Shop.py`, `Logic/Boxes.py` and `Logic/EventSlots.py` hold the shop
offers, box reward tables and event slots used by the corresponding packets.

## Wire format

See [PROTOCOL.md](PROTOCOL.md) for the framing and variable-length integer
encoding. `Utils/Networking.py` is responsible for exact reads and framing;
`Utils/Reader.py` and `Utils/Writer.py` implement the payload primitives.

## Tests

The suite under `tests/` uses only the standard library and an in-memory socket
for dispatch tests. See [TESTING.md](TESTING.md).
