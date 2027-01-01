# Changelog

All notable changes to this fork are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## Unreleased

### Added

- Validated settings loader with complete defaults and `ConfigError`
  diagnostics for malformed configuration.
- `--host` / `--port` options and `CLASSIC_BRAWL_HOST` /
  `CLASSIC_BRAWL_PORT` / `CLASSIC_BRAWL_CONFIG` environment variables.
- Exact packet framing in `Utils/Networking.py` with a 1 MiB size limit.
- Standard-library test suite covering the reader, writer, framing, server
  dispatch, configuration, tag conversion, helpers, fingerprint loading,
  player state, packet factory, CSV lookups, game data tables and TinyDB
  persistence.
- Documentation: configuration reference, architecture, wire protocol,
  testing guide, contributor guide and security policy.
- Changelog.

### Changed

- `Utils.Writer` shares header/trailer assembly between `send()` and
  `sendWithLowID()`; unused broken broadcast helpers were removed.
- Player tag conversion uses integer arithmetic and raises `ValueError` /
  `TypeError` instead of printing and calling `sys.exit()`.
- CSV lookup helpers read files through context managers and no longer print
  debug output.
- Timers use a month lookup table; session tokens and generated ids use the
  `secrets` module.
- Player mutable maps and the client registry are copied per connection.

### Fixed

- Partial TCP headers/payloads and back-to-back packets no longer corrupt the
  frame stream; oversized or malformed frames close only that client.
- Truncated reads and overlong varints in `BSMessageReader` now raise instead
  of returning zeros.
- First start without `config.json` no longer crashes with a TypeError.
- Missing or partial configuration no longer raises `KeyError` in `Players` or
  `FileNotFoundError` when importing `Writer`.
- `All`, `StarterOnly` and `SpecifiedOnly` brawler unlock modes are respected
  for newly created accounts.
- A missing fingerprint or malformed JSON returns `None` instead of leaking
  file handles.
- The packet factory no longer lists id 14363 twice.
- Rejected logins (outdated version, maintenance, patch mismatch) now stop
  processing after `LoginFailed` instead of falling through to the normal
  login flow.
- Player names must contain visible characters and no ASCII control
  characters; whitespace-only names are rejected.
- `GetMemberData` always initialises the bot fallback, including for unknown
  or malformed member ids.
- Disconnected client threads remove their socket from the shared registry and
  refresh its client count.
- The null string sentinel decodes to an empty `str` consistently.

### Security / privacy

- Runtime TinyDB files (`Database/**/*.db`) are no longer tracked; the
  previously committed files contained a session token and a player profile.
- Unknown configuration values, malformed packet lengths and unexpected packet
  handler exceptions are handled without taking down the listener.
- Added a security policy documenting the unauthenticated legacy protocol.
