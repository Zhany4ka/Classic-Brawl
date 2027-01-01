import json
import os
import tempfile
import unittest
from pathlib import Path

from Utils.Settings import (
    CONFIG_ENV_VAR,
    DEFAULT_SETTINGS,
    ConfigError,
    create_config,
    load_settings,
    resolve_path,
    validate_settings,
)


class SettingsTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self._old_env = os.environ.pop(CONFIG_ENV_VAR, None)

    def tearDown(self):
        self._tmp.cleanup()
        if self._old_env is not None:
            os.environ[CONFIG_ENV_VAR] = self._old_env
        else:
            os.environ.pop(CONFIG_ENV_VAR, None)

    def test_defaults_are_complete_and_valid(self):
        self.assertEqual(validate_settings(DEFAULT_SETTINGS), [])
        for key in (
            "Gems",
            "Gold",
            "BrawlBoxTokens",
            "MaximumExperience",
            "TutorialState",
            "UnlockedBrawlersOption",
            "UnlockedBrawler",
            "Region",
        ):
            self.assertIn(key, DEFAULT_SETTINGS)

    def test_missing_file_returns_defaults(self):
        settings = load_settings(self.tmp / "missing.json")
        self.assertEqual(settings["Gems"], DEFAULT_SETTINGS["Gems"])
        self.assertEqual(settings["UnlockedBrawlersOption"], "Off")

    def test_partial_file_is_merged_with_defaults(self):
        path = self.tmp / "config.json"
        path.write_text(json.dumps({"Gems": 7}), encoding="utf-8")
        settings = load_settings(path)
        self.assertEqual(settings["Gems"], 7)
        self.assertEqual(settings["Gold"], DEFAULT_SETTINGS["Gold"])
        self.assertEqual(settings["Region"], DEFAULT_SETTINGS["Region"])

    def test_unknown_extra_keys_are_preserved(self):
        path = self.tmp / "config.json"
        path.write_text(json.dumps({"CustomFlag": True}), encoding="utf-8")
        self.assertTrue(load_settings(path)["CustomFlag"])

    def test_invalid_json_raises_config_error(self):
        path = self.tmp / "config.json"
        path.write_text("{ not json", encoding="utf-8")
        with self.assertRaises(ConfigError):
            load_settings(path)

    def test_non_object_root_raises_config_error(self):
        path = self.tmp / "config.json"
        path.write_text(json.dumps([1, 2, 3]), encoding="utf-8")
        with self.assertRaises(ConfigError):
            load_settings(path)

    def test_invalid_values_are_reported(self):
        errors = validate_settings(
            {
                **DEFAULT_SETTINGS,
                "Gems": "many",
                "Gold": -5,
                "Maintenance": "yes",
                "UnlockedBrawlersOption": "Sometimes",
                "UnlockedBrawler": [],
            }
        )
        joined = "\n".join(errors)
        self.assertIn("Gems", joined)
        self.assertIn("Gold", joined)
        self.assertIn("Maintenance", joined)
        self.assertIn("UnlockedBrawlersOption", joined)
        self.assertIn("UnlockedBrawler", joined)

    def test_invalid_file_value_raises_on_load(self):
        path = self.tmp / "config.json"
        path.write_text(json.dumps({"Gems": "many"}), encoding="utf-8")
        with self.assertRaises(ConfigError):
            load_settings(path)

    def test_create_config_writes_loadable_defaults(self):
        path = create_config(self.tmp / "new.json")
        self.assertTrue(path.exists())
        written = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(written["Gems"], DEFAULT_SETTINGS["Gems"])
        self.assertEqual(load_settings(path)["UnlockedBrawlersOption"], "Off")

    def test_create_config_does_not_overwrite_without_flag(self):
        path = self.tmp / "config.json"
        path.write_text(json.dumps({"Gems": 123}), encoding="utf-8")
        create_config(path)
        self.assertEqual(json.loads(path.read_text(encoding="utf-8"))["Gems"], 123)
        create_config(path, overwrite=True)
        self.assertEqual(
            json.loads(path.read_text(encoding="utf-8"))["Gems"],
            DEFAULT_SETTINGS["Gems"],
        )

    def test_create_config_creates_parent_directories(self):
        path = create_config(self.tmp / "nested" / "deeper" / "config.json")
        self.assertTrue(path.exists())
        self.assertEqual(load_settings(path)["Gems"], DEFAULT_SETTINGS["Gems"])

    def test_validation_reports_non_string_text_fields(self):
        errors = validate_settings(
            {**DEFAULT_SETTINGS, "Region": 5, "PatchUrl": None, "UpdateUrl": 1}
        )
        joined = "\n".join(errors)
        self.assertIn("Region", joined)
        self.assertIn("PatchUrl", joined)
        self.assertIn("UpdateUrl", joined)

    def test_environment_override_is_used(self):
        path = self.tmp / "custom.json"
        path.write_text(json.dumps({"Gems": 42}), encoding="utf-8")
        os.environ[CONFIG_ENV_VAR] = str(path)
        self.assertEqual(resolve_path(), path)
        self.assertEqual(load_settings()["Gems"], 42)


if __name__ == "__main__":
    unittest.main()
