# Contributing

Thanks for helping improve Classic-Brawl. The project is a legacy game server
emulator; correctness, small safe changes and tests are more valuable than
large rewrites.

## Development setup

```sh
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -t .
```

Run commands from the repository root: `config.json`, `GameAssets/` and the
database directories are resolved relative to the working directory.

## What to work on

- packet handlers and home commands (`Packets/`)
- protocol reader/writer and framing (`Utils/`)
- account, club, chat and room persistence (`Database/`)
- unit and dispatch tests (`tests/`)
- documentation that describes real behaviour (`README.md`, `docs/`)

Before changing a handler, read the corresponding client/server message pair
and the current tests. Add a failing test first when a bug is reproducible
without a game client.

## Style

- Keep the existing public packet ids and wire format; mention intentional
  protocol changes in the commit message.
- Prefer standard-library solutions; `tinydb` is the only runtime dependency.
- Close files with context managers and avoid bare `except`.
- Do not print debug output from library code.
- Keep changes focused; do not reformat unrelated files in the same commit.

## Privacy and secrets

This repository is public. Never commit:

- real player names, session tokens, chat messages or database files created at
  runtime (they are ignored now);
- personal email addresses, phone numbers, addresses or screenshots of private
  conversations;
- API keys, passwords, cookies or access tokens;
- machine-specific absolute paths.

Use synthetic values (`Alice`, `Bob`, `test-token-alice`, `127.0.0.1`,
`example.com`, `192.0.2.x` documentation addresses) in tests and examples.
If you find leaked personal data, do not copy it into an issue or commit;
report it privately to the repository owner.

## Submitting changes

1. Create a branch from `main`.
2. Make one coherent change per commit and explain the why in the body.
3. Run the full test suite.
4. Keep the pull request description short: what changed, how it was verified,
   what remains open.
