# Security policy

Classic-Brawl is a learning/development server emulator for an old game
version. It is not hardened for public exposure.

## Threat model

- The TCP listener has no TLS, authentication or rate limiting. Anyone who can
  reach the port can send arbitrary packets.
- The default `--host 0.0.0.0` listens on every interface so that a phone on the
  same LAN can connect. For local-only testing use `--host 127.0.0.1`.
- Do not expose port 9339 to the internet or run the server on an untrusted
  network.
- Packet frames are capped at 1 MiB and malformed/oversized frames close only
  the offending connection. Account, club and chat data is stored in
  unencrypted TinyDB JSON files under `Database/`; anyone with file access can
  read it.

## Reporting

Please report vulnerabilities or leaked personal data privately through
GitHub's security advisory / private vulnerability reporting for this
repository, or contact the repository owner. Do not include real session
tokens, player data, passwords or other personal information in a public issue.

## Keeping data out of the repository

- Runtime databases (`Database/**/*.db`) are ignored and must not be committed.
- Tests and documentation use synthetic accounts and documentation IP ranges
  only (`127.0.0.1`, `192.0.2.x`, `198.51.100.x`).
- Configuration contains no secrets. Passwords are not part of the protocol.
- Server console logs contain client addresses and packet activity; review them
  before sharing logs publicly.

## Supported versions

Only the `main` branch of this fork receives fixes.
