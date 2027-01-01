import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from Database.DatabaseManager import DataBase
from Logic.Device import Device
from Logic.Player import Players


class DatabaseTestCase(unittest.TestCase):
    """Run TinyDB-backed tests inside an isolated working directory."""

    def setUp(self):
        self._old_cwd = os.getcwd()
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        for relative in ("Database/Player", "Database/Club", "Database/Gameroom"):
            (self.tmp / relative).mkdir(parents=True, exist_ok=True)
        os.chdir(self.tmp)

    def tearDown(self):
        os.chdir(self._old_cwd)
        self._tmp.cleanup()

    def make_player(self, token="test-token-alice", name="Alice", low_id=123456789):
        player = Players(Device(None))
        player.token = token
        player.name = name
        player.low_id = low_id
        return player

    def holder(self, player):
        return SimpleNamespace(player=player)


class AccountPersistenceTests(DatabaseTestCase):
    def test_create_account_persists_fields(self):
        player = self.make_player()
        player.gems = 77
        player.gold = 88
        player.brawlers_trophies["0"] = 11
        DataBase.createAccount(self.holder(player))

        loaded = self.make_player()
        DataBase.loadAccount(self.holder(loaded))

        self.assertEqual(loaded.name, "Alice")
        self.assertEqual(loaded.low_id, 123456789)
        self.assertEqual(loaded.gems, 77)
        self.assertEqual(loaded.gold, 88)
        self.assertEqual(loaded.trophies, 11)
        self.assertEqual(loaded.highest_trophies, 11)

    def test_load_account_with_unknown_token_changes_nothing(self):
        player = self.make_player(token="unknown-token", name="Guest")
        player.gems = 5
        DataBase.loadAccount(self.holder(player))
        self.assertEqual(player.name, "Guest")
        self.assertEqual(player.gems, 5)

    def test_replace_value_updates_only_that_account(self):
        first = self.make_player()
        DataBase.createAccount(self.holder(first))
        DataBase.replaceValue(self.holder(first), "gems", 1234)

        loaded = self.make_player()
        DataBase.loadAccount(self.holder(loaded))
        self.assertEqual(loaded.gems, 1234)

    def test_get_all_players_returns_profile_maps(self):
        DataBase.createAccount(self.holder(self.make_player()))
        DataBase.createAccount(
            self.holder(self.make_player(token="test-token-bob", name="Bob", low_id=222))
        )
        profiles = DataBase.getAllPlayers(DataBase())
        self.assertEqual(sorted(profile["name"] for profile in profiles), ["Alice", "Bob"])

    def test_get_specified_value_reads_a_stored_field(self):
        player = self.make_player()
        player.gems = 321
        DataBase.createAccount(self.holder(player))
        holder = self.holder(self.make_player())
        DataBase.getSpecifiedValue(holder, "gems")
        self.assertEqual(holder.requested_val, 321)

    def test_database_files_are_created_lazily_in_working_directory(self):
        DataBase.createAccount(self.holder(self.make_player()))
        self.assertTrue((self.tmp / "Database/Player/data.db").exists())


if __name__ == "__main__":
    unittest.main()
