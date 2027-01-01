<h1 align="center">Classic-Brawl 👋</h1>

<p align="center">
  Open source Brawl Stars server emulator for version 26 of the game.
</p>

> This repository is a maintained fork of
> [PhoenixFire6879/Classic-Brawl](https://github.com/PhoenixFire6879/Classic-Brawl)
> focused on correctness, testability and documentation. The original
> developers and contributors are credited below.

## Features

- **Battles**
  - Trophies in offline battles
- **Home**
  - Unlimited resources
  - Brawlers from boxes
  - All skins unlocked
  - Gadgets and Star Powers
- **Shop**
  - Special offers
  - Boxes
  - Gold and other resources
- **Club**
  - Join, leave and chat
  - Update settings
  - Bot commands

## Requirements

- Python 3.10 or newer (the test suite and server are verified on Python 3.14)
- [tinydb](https://github.com/msiemens/tinydb) 4.x (installed from
  [`requirements.txt`](requirements.txt))

## Install

```sh
python -m pip install -r requirements.txt
```

## Run the server

```sh
python main.py
```

On first launch the server creates `config.json` in the working directory from
the defaults in [`Utils/Settings.py`](Utils/Settings.py). The default listen
address is `0.0.0.0:9339` so that a phone on the same network can reach it.
Both values can be changed:

```sh
python main.py --host 127.0.0.1 --port 9339
```

Environment variables `CLASSIC_BRAWL_HOST` and `CLASSIC_BRAWL_PORT` provide the
same defaults, and `CLASSIC_BRAWL_CONFIG` points to a different configuration
file.

> **Security note:** the listening socket is unauthenticated and the protocol
> is the legacy game protocol. Only run the server on a trusted local network
> and do not expose port 9339 to the internet.

## Configuration

`config.json` is validated when it is loaded. Missing keys are filled from the
defaults; invalid JSON or a value of the wrong type stops startup with a clear
error. See [`docs/CONFIGURATION.md`](docs/CONFIGURATION.md) for every option.

## Connect a client

A custom client is required. Replace the redirect IP in the client's Frida
gadget configuration / patch with the IPv4 address of the machine running the
server; use `127.0.0.1` if the client and server are on the same device.

## Tests

The server logic is covered by standard-library `unittest` tests and needs no
game client:

```sh
python -m unittest discover -s tests -t .
```

What is covered and how to add tests is described in
[`docs/TESTING.md`](docs/TESTING.md).

## Project layout

| Path | Purpose |
| --- | --- |
| `main.py` | TCP server, client threads and packet dispatch |
| `Logic/` | Player, device, shop, box and event data models |
| `Packets/` | Client messages, server messages and command handlers |
| `Database/` | TinyDB persistence for players, clubs, chat and rooms |
| `Utils/` | Configuration, packet reader/writer, framing, helpers |
| `Files/CsvLogic/` | CSV-backed game data lookups |
| `GameAssets/` | Game CSV data and fingerprint used by packets |
| `tests/` | Unit and dispatch tests |

More detail: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md),
[`docs/PROTOCOL.md`](docs/PROTOCOL.md),
[`docs/OPERATIONS.md`](docs/OPERATIONS.md) and
[`CHANGELOG.md`](CHANGELOG.md).

## Authors and credits

- **PhoenixFire** — main developer of the original Classic-Brawl server
  ([@PhoenixFire6879](https://github.com/PhoenixFire6879))
- **Crazor** ([@CrazorCLB](https://github.com/CrazorCLB))
- [VitalikObject](https://github.com/VitalikObject)
- [Rostik](https://github.com/RostikDevv) and
  [Vorono4ka](https://github.com/Vorono4ka) for
  [scdocs](https://github.com/RostikDevv/scdocs)

## License

See [`LICENSE`](LICENSE).
