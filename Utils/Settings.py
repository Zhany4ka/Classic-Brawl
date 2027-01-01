"""Loading, defaults and validation for ``config.json``.

The server reads its configuration from several modules at import time.  This
module keeps the defaults in one place so a missing or partial file cannot
crash the process and the generated file contains every key the packets need.
"""

import json
import os
from pathlib import Path

UNLOCK_OPTIONS = ("All", "SpecifiedOnly", "StarterOnly", "Off")
CONFIG_ENV_VAR = "CLASSIC_BRAWL_CONFIG"

DEFAULT_SETTINGS = {
    "Gems": 99999,
    "Gold": 99999,
    "Tickets": 99999,
    "Starpoints": 99999,
    "BrawlBoxTokens": 5000,
    "BigBoxTokens": 5000,
    "ExperiencePoints": 0,
    "MaximumExperience": 145630,
    "Trophies": 5000,
    "ShowPacketsInLog": False,
    "ThemeID": 0,
    "Region": "RO",
    "SupportedContentCreator": "Classic Brawl",
    "TutorialState": 2,
    "DoubleTokenEvent": "true",
    "CoinShowerEvent": "true",
    "Maintenance": False,
    "MaintenanceTime": 3600,
    "Patch": False,
    "PatchUrl": "https://classicbrawl.000webhostapp.com/",
    "UpdateUrl": "https://github.com/PhoenixFire6879/Classic-Brawl",
    "BrawlerTrophies": 500,
    "BrawlerTrophiesForRank": 500,
    "BrawlerPowerLevel": 8,
    "BrawlerUpgradePoints": 0,
    "UnlockedBrawlersOption": "Off",
    "UnlockedBrawler": [
        {
            "shelly": 1,
            "colt": 0,
            "bull": 0,
            "brock": 0,
            "rico": 0,
            "spike": 0,
            "barley": 0,
            "jessie": 0,
            "nita": 0,
            "dynamike": 0,
            "primo": 0,
            "mortis": 0,
            "crow": 0,
            "poco": 0,
            "bo": 0,
            "piper": 0,
            "pam": 0,
            "tara": 0,
            "darryl": 0,
            "penny": 0,
            "frank": 0,
            "gene": 0,
            "tick": 0,
            "leon": 0,
            "rosa": 0,
            "carl": 0,
            "bibi": 0,
            "8bit": 0,
            "sandy": 0,
            "bea": 0,
            "emz": 0,
            "mr.p": 0,
            "max": 0,
            "jacky": 0,
            "sprout": 0,
        }
    ],
}

_INTEGER_SETTINGS = (
    "Gems",
    "Gold",
    "Tickets",
    "Starpoints",
    "BrawlBoxTokens",
    "BigBoxTokens",
    "ExperiencePoints",
    "MaximumExperience",
    "Trophies",
    "ThemeID",
    "MaintenanceTime",
    "BrawlerTrophies",
    "BrawlerTrophiesForRank",
    "BrawlerPowerLevel",
    "BrawlerUpgradePoints",
    "TutorialState",
)

_BOOLEAN_SETTINGS = ("ShowPacketsInLog", "Maintenance", "Patch")
_STRING_SETTINGS = ("Region", "SupportedContentCreator", "PatchUrl", "UpdateUrl")


class ConfigError(ValueError):
    """Raised when the configuration cannot be read or fails validation."""


def resolve_path(path=None) -> Path:
    """Return the configuration path, honouring the environment override."""
    if path is not None:
        return Path(path)
    return Path(os.environ.get(CONFIG_ENV_VAR, "config.json"))


def load_settings(path=None) -> dict:
    """Load settings, merging the user file over complete defaults.

    A missing file yields the defaults so the server can still start (the
    entry point creates the file on first launch).  Invalid JSON or values of
    the wrong type raise :class:`ConfigError`.
    """

    config_path = resolve_path(path)
    if not config_path.exists():
        return dict(DEFAULT_SETTINGS)

    try:
        with config_path.open("r", encoding="utf-8") as config_file:
            raw = json.load(config_file)
    except (OSError, json.JSONDecodeError) as error:
        raise ConfigError(f"Could not read configuration {config_path}: {error}") from error

    if not isinstance(raw, dict):
        raise ConfigError("Configuration root must be a JSON object")

    settings = dict(DEFAULT_SETTINGS)
    settings.update(raw)
    errors = validate_settings(settings)
    if errors:
        raise ConfigError("Invalid configuration: " + "; ".join(errors))
    return settings


def create_config(path=None, overwrite=False) -> Path:
    """Write the default settings to disk and return the resulting path."""
    config_path = resolve_path(path)
    if config_path.exists() and not overwrite:
        return config_path
    config_path.parent.mkdir(parents=True, exist_ok=True)
    with config_path.open("w", encoding="utf-8") as config_file:
        json.dump(DEFAULT_SETTINGS, config_file, indent=4)
    return config_path


def validate_settings(settings: dict) -> list:
    """Return a list of human-readable validation errors (empty when valid)."""
    errors = []
    for key in _INTEGER_SETTINGS:
        value = settings.get(key)
        if isinstance(value, bool) or not isinstance(value, int):
            errors.append(f"{key} must be an integer")
        elif value < 0:
            errors.append(f"{key} must not be negative")
    for key in _BOOLEAN_SETTINGS:
        if not isinstance(settings.get(key), bool):
            errors.append(f"{key} must be true or false")
    for key in _STRING_SETTINGS:
        if not isinstance(settings.get(key), str):
            errors.append(f"{key} must be a string")
    if settings.get("UnlockedBrawlersOption") not in UNLOCK_OPTIONS:
        errors.append(
            "UnlockedBrawlersOption must be one of " + ", ".join(UNLOCK_OPTIONS)
        )
    unlocked = settings.get("UnlockedBrawler")
    if not isinstance(unlocked, list) or not unlocked or not isinstance(unlocked[0], dict):
        errors.append("UnlockedBrawler must be a non-empty list containing a brawler map")
    return errors
