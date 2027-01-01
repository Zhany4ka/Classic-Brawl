# Testing

The test suite uses only the Python standard library (`unittest`, `unittest.mock`,
`tempfile`) and needs no game client or open network port.

## Run everything

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -t .
```

Run the commands from the repository root: player and CSV loading resolve
`config.json` and `GameAssets/` relative to the working directory.

Single modules or tests:

```sh
python -m unittest tests.test_reader -v
python -m unittest tests.test_writer.WriterEncodingTests.test_vint_known_vectors
```

## What is covered

| Module | Focus |
| --- | --- |
| `tests/test_reader.py` | big-endian reads, UTF-8 strings, null-string sentinel, truncation, varint limits |
| `tests/test_writer.py` | fixed-width writers, varint vectors, string/reference layout, hex input, packet framing and delivery |
| `tests/test_networking.py` | short reads, exact framing, back-to-back packets, size limits, truncated payloads |
| `tests/test_settings.py` | defaults, merge, validation, environment override, config creation |
| `tests/test_tag.py` | player tag/id round-trips, byte split, invalid input, CLI exit codes |
| `tests/test_helpers.py` | token/ID generation and both timers |
| `tests/test_fingerprint.py` | valid, missing and malformed fingerprint files |
| `tests/test_player.py` | per-instance mutable state and default values |
| `tests/test_packet_factory.py` | handler uniqueness, `decode`/`process` API, key protocol ids |
| `tests/test_server.py` | port validation, CLI/env defaults, keep-alive dispatch, unknown packets, idle close, oversize close |

## How the tests avoid a real network

`tests/test_networking.py` defines a small `FakeSocket` that returns data in
configurable chunks. `tests/test_server.py` feeds framed packets through it to
`ClientThread.run()` and inspects the bytes written by the server. No port is
bound; only `Server` construction/close and argument parsing are exercised for
the listener.

Configuration tests use `tempfile.TemporaryDirectory` and point the loader at
temporary files (or set `CLASSIC_BRAWL_CONFIG`), so the repository's
`config.json` is never modified.

## Adding a test

- Put it in `tests/test_<area>.py` and inherit from `unittest.TestCase`.
- Import production modules from the repository root (`from Utils.Reader import ...`).
- For packet handlers, build a payload with `Utils.Writer.Writer` or raw bytes
  and pass it as the third `initial_bytes` argument to the handler.
- For socket code, reuse the `FakeSocket` pattern; never open a real port or
  make an outbound connection in tests.
- Use only synthetic data: `example.com`, `127.0.0.1`, `Alice`/`Bob` and fake
  passphrases.

## Not covered yet

- Full login/battle flow against a real game client.
- TinyDB persistence round-trips for players, clubs, chat and rooms.
- CSV lookup helpers under `Files/CsvLogic` (they are exercised indirectly by
  importing `Logic.Player`).
