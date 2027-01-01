# Configuration reference

The server reads `config.json` from the working directory. You can point to a
different file with the `CLASSIC_BRAWL_CONFIG` environment variable. A missing
file is replaced by the defaults below on the next server start; a partial file
is merged with the defaults.

Loading goes through `Utils/Settings.py`:

- invalid JSON, a non-object root or values of the wrong type raise
  `ConfigError` and the server does not start;
- integer options must be non-negative integers (booleans are rejected);
- `ShowPacketsInLog`, `Maintenance` and `Patch` must be JSON booleans;
- `UnlockedBrawlersOption` must be one of `All`, `SpecifiedOnly`,
  `StarterOnly`, `Off`;
- `UnlockedBrawler` must be a non-empty list whose first element is an object.

Unknown extra keys are preserved, so a newer configuration can be used with an
older server.

## Resource and progression defaults

These values seed a new account. Existing accounts keep the values stored in
`Database/Player/data.db`.

| Key | Type | Default | Meaning |
| --- | --- | ---: | --- |
| `Gems` | integer | `99999` | Starting gems |
| `Gold` | integer | `99999` | Starting gold |
| `Tickets` | integer | `99999` | Starting tickets |
| `Starpoints` | integer | `99999` | Starting Star Points |
| `BrawlBoxTokens` | integer | `5000` | Brawl Box token count |
| `BigBoxTokens` | integer | `5000` | Big Box token count |
| `ExperiencePoints` | integer | `0` | Starting XP |
| `MaximumExperience` | integer | `145630` | XP cap advertised to the client |
| `Trophies` | integer | `5000` | Starting trophy count |
| `TutorialState` | integer | `2` | Tutorial progress stored on the account |

## Brawler defaults

| Key | Type | Default | Meaning |
| --- | --- | ---: | --- |
| `BrawlerTrophies` | integer | `500` | Trophy value used for brawler entries |
| `BrawlerTrophiesForRank` | integer | `500` | Trophy marks used for rank display |
| `BrawlerPowerLevel` | integer | `8` | Starting power level for every brawler |
| `BrawlerUpgradePoints` | integer | `0` | Starting upgrade points |
| `UnlockedBrawlersOption` | string | `Off` | How brawlers are unlocked for new accounts |

`UnlockedBrawlersOption` values:

- `All` — every brawler from `characters.csv` is unlocked;
- `SpecifiedOnly` — use the `UnlockedBrawler[0]` name-to-`0/1` map;
- `StarterOnly` — unlock the starter brawler ids only;
- `Off` — unlock state is stored per account and brawlers are obtained from
  boxes, offers or club bots.

`UnlockedBrawler` is a single-element list holding a map of lowercase brawler
names to `1` (unlocked) or `0` (locked), for example:

```json
"UnlockedBrawler": [{"shelly": 1, "colt": 0}]
```

## Display and events

| Key | Type | Default | Meaning |
| --- | --- | --- | --- |
| `ThemeID` | integer | `0` | Theme id added to `41000000` in home data |
| `Region` | string | `"RO"` | Region code sent to the client |
| `SupportedContentCreator` | string | `"Classic Brawl"` | Content creator label |
| `DoubleTokenEvent` | string | `"true"` | `"true"` enables double tokens in battle results |
| `CoinShowerEvent` | string | `"true"` | `"true"` enables the coin shower event |

`DoubleTokenEvent` and `CoinShowerEvent` are compared with the literal string
`"true"` by the battle result messages.

## Login screen and maintenance

| Key | Type | Default | Meaning |
| --- | --- | --- | --- |
| `Maintenance` | boolean | `false` | Reject logins with maintenance error |
| `MaintenanceTime` | integer | `3600` | Maintenance duration sent to the client |
| `Patch` | boolean | `false` | Ask the client to download a patch |
| `PatchUrl` | string | legacy patch URL | URL advertised when `Patch` is true |
| `UpdateUrl` | string | fork URL | Update URL advertised in login data |

## Logging

| Key | Type | Default | Meaning |
| --- | --- | --- | --- |
| `ShowPacketsInLog` | boolean | `false` | Print packet id and class name when sending |

Packet-log settings are read on the first send and cached for the lifetime of
the process.

## Changing listen address

Listen options are not part of `config.json`:

```sh
python main.py --host 127.0.0.1 --port 9339
```

`--host` defaults to `CLASSIC_BRAWL_HOST` or `0.0.0.0`; `--port` defaults to
`CLASSIC_BRAWL_PORT` or `9339`. Ports must be between 1 and 65535.
