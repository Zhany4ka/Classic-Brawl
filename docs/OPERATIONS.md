# Running and operating the server

## Start

```sh
python -m pip install -r requirements.txt
python main.py --host 127.0.0.1 --port 9339
```

Use `--host 0.0.0.0` only when a phone on the same local network must connect.
The server prints `Server started! Ip: ..., Port: ...` once it is listening.
Press Ctrl+C to stop; the listening socket is closed in a `finally` block.

## Verify from the same machine

On Windows PowerShell:

```powershell
Test-NetConnection 127.0.0.1 -Port 9339
```

On Linux/macOS:

```sh
nc -vz 127.0.0.1 9339
```

If the port is already in use, startup prints `Could not listen on ...` and
exits with code 1. Pick another port with `--port`.

## Data directory

Runtime state is stored in TinyDB JSON files:

| File | Contents |
| --- | --- |
| `Database/Player/data.db` | accounts keyed by session token |
| `Database/Club/club.db` | clubs and member lists |
| `Database/Club/chat.db` | club chat messages |
| `Database/Gameroom/gameroom.db` | friendly battle rooms |

The files are created on demand and are ignored by git. Each file is a plain
JSON document; inspect it with any text editor before copying.

## Backup and restore

Stop the server, copy the `Database/` directory somewhere safe, and copy it
back to restore. Only back up data you are allowed to keep: the files contain
player names, session tokens and chat messages.

To start from a clean state, stop the server and delete the specific `.db`
files (or the whole `Database/` directory). The next login creates a fresh
account. Keep the `.gitkeep` files if you want the directories to remain in
git.

## Configuration errors

A malformed `config.json` raises `ConfigError` with the key or JSON position
that failed validation. Fix the file or delete it to regenerate defaults. See
[CONFIGURATION.md](CONFIGURATION.md) for every option.

Useful checks:

```sh
python -c "from Utils.Settings import load_settings; print(load_settings()['Gems'])"
```

## Client cannot connect

1. Confirm the server is listening and the client redirect points at the
   server's IPv4 address (the same machine: `127.0.0.1`; another LAN device:
   the server's LAN address).
2. Allow Python through the operating system firewall for port 9339.
3. Confirm the client version is version 26; other majors are rejected by
   `LoginMessage`.
4. Check the console for `New connection!` and `Received packet!` lines. If the
   client connects but no packet is handled, the client build is not speaking
   the expected protocol.

## Logs

Console logging shows accepted connections, handled packet ids and disconnect
reasons. Client IP addresses are printed in connection messages; review logs
before sharing them publicly. `ShowPacketsInLog` in `config.json` adds the id
and class name of each outgoing packet.

## Upgrading from the old tree

- Runtime database files are no longer tracked; if you have an existing
  checkout with local `.db` files, keep them or remove them to start clean.
- `sendToAll` and `sendToOthers` were removed from `Utils.Writer` because they
  referenced missing helpers and were never called.
- The Python requirement is 3.10+; the suite is verified on 3.14.
