import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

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

    def test_replace_value_ignores_unknown_tokens(self):
        stored = self.make_player(token="test-token-alice", name="Alice", low_id=111)
        DataBase.createAccount(self.holder(stored))

        holder = self.holder(self.make_player(token="unknown-token"))
        self.assertFalse(DataBase.replaceValue(holder, "gems", 1234))

        loaded = self.make_player(token="test-token-alice")
        DataBase.loadAccount(self.holder(loaded))
        self.assertEqual(loaded.gems, stored.gems)

    def test_get_specified_value_returns_none_for_unknown_tokens(self):
        holder = self.holder(self.make_player(token="unknown-token"))
        holder.requested_val = "unchanged"
        DataBase.getSpecifiedValue(holder, "gems")
        self.assertIsNone(holder.requested_val)

    def test_replace_other_value_updates_the_target_account(self):
        alice = self.make_player(token="test-token-alice", name="Alice", low_id=111)
        bob = self.make_player(token="test-token-bob", name="Bob", low_id=222)
        DataBase.createAccount(self.holder(alice))
        DataBase.createAccount(self.holder(bob))

        self.assertTrue(DataBase.replaceOtherValue(DataBase(), 222, "clubRole", 2))

        loaded = self.make_player(token="test-token-bob")
        DataBase.loadAccount(self.holder(loaded))
        self.assertEqual(loaded.club_role, 2)
        alice_loaded = self.make_player(token="test-token-alice")
        DataBase.loadAccount(self.holder(alice_loaded))
        self.assertEqual(alice_loaded.club_role, 0)

    def test_replace_other_value_ignores_unknown_or_malformed_ids(self):
        DataBase.createAccount(self.holder(self.make_player()))
        for low_id in (999, "not-a-number", None):
            with self.subTest(low_id=low_id):
                self.assertFalse(DataBase.replaceOtherValue(DataBase(), low_id, "clubRole", 2))

    def test_load_account_keeps_defaults_for_fields_missing_from_older_rows(self):
        from tinydb import TinyDB

        player = self.make_player()
        player.gems = 77
        player.gold = 88
        DataBase.createAccount(self.holder(player))

        db = TinyDB("Database/Player/data.db")
        row = db.all()[0]
        info = row["info"]
        for field in ("gems", "tutorial", "brawlersTrophies", "UnlockedBrawlers"):
            del info[field]
        db.update({"info": info}, doc_ids=[row.doc_id])

        loaded = self.make_player(token="test-token-alice", name="Guest", low_id=0)
        loaded.gems = 5
        loaded.tutorial = 2
        unlocked_before = dict(loaded.BrawlersUnlockedState)
        DataBase.loadAccount(self.holder(loaded))

        self.assertEqual(loaded.gold, 88)
        self.assertEqual(loaded.gems, 5)
        self.assertEqual(loaded.tutorial, 2)
        self.assertEqual(loaded.BrawlersUnlockedState, unlocked_before)
        self.assertEqual(loaded.name, "Alice")

    def test_load_account_ignores_a_corrupt_info_value(self):
        from tinydb import TinyDB

        DataBase.createAccount(self.holder(self.make_player()))
        db = TinyDB("Database/Player/data.db")
        row = db.all()[0]
        db.update({"info": "not-a-mapping"}, doc_ids=[row.doc_id])

        player = self.make_player(token="test-token-alice", name="Guest", low_id=0)
        player.gems = 5
        DataBase.loadAccount(self.holder(player))
        self.assertEqual(player.name, "Guest")
        self.assertEqual(player.gems, 5)

    def test_get_all_players_returns_profile_maps(self):
        DataBase.createAccount(self.holder(self.make_player()))
        DataBase.createAccount(
            self.holder(self.make_player(token="test-token-bob", name="Bob", low_id=222))
        )
        profiles = DataBase.getAllPlayers(DataBase())
        self.assertEqual(sorted(profile["name"] for profile in profiles), ["Alice", "Bob"])

    def test_get_all_players_skips_rows_without_an_info_map(self):
        from tinydb import TinyDB

        DataBase.createAccount(self.holder(self.make_player()))
        db = TinyDB("Database/Player/data.db")
        db.insert({"token": "test-token-broken", "info": None})

        profiles = DataBase.getAllPlayers(DataBase())
        self.assertEqual([profile["name"] for profile in profiles], ["Alice"])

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

    def test_all_unlock_mode_is_persisted_for_new_accounts(self):
        player = self.make_player()
        with mock.patch.object(Players, "UnlockType", "All"):
            DataBase.createAccount(self.holder(player))

        expected = {str(brawler_id): 1 for brawler_id in Players.brawlers_id}
        self.assertEqual(player.BrawlersUnlockedState, expected)

        reloaded = self.make_player()
        DataBase.loadAccount(self.holder(reloaded))
        self.assertEqual(reloaded.BrawlersUnlockedState, expected)


class GameroomPersistenceTests(DatabaseTestCase):
    def make_room_player(self, room_id=777):
        player = self.make_player()
        player.room_id = room_id
        player.map_id = 7
        player.team = 0
        player.isReady = 1
        player.brawler_id = 0
        player.starpower = 0
        player.gadget = 0
        player.profile_icon = 0
        player.name_color = 0
        return player

    def test_create_and_load_gameroom(self):
        player = self.make_room_player()
        DataBase.createGameroomDB(self.holder(player))

        reader = SimpleNamespace(player=SimpleNamespace(room_id=777))
        DataBase.loadGameroom(reader)

        self.assertEqual(reader.mapID, 7)
        self.assertEqual(reader.useGadget, 1)
        self.assertEqual(reader.playerCount, 1)
        self.assertEqual(reader.playersdata["123456789"]["name"], "Alice")
        self.assertEqual(reader.playersdata["123456789"]["LowID"], "123456789")
        self.assertEqual(reader.playersdata["123456789"]["IsHost"], 1)

    def test_replace_room_value(self):
        player = self.make_room_player()
        DataBase.createGameroomDB(self.holder(player))
        DataBase.replaceGameroomValue(self.holder(player), "mapID", 9, "room")

        reader = SimpleNamespace(player=SimpleNamespace(room_id=777))
        DataBase.loadGameroom(reader)
        self.assertEqual(reader.mapID, 9)

    def test_missing_gameroom_clears_player_room_id(self):
        account = self.make_player()
        DataBase.createAccount(self.holder(account))

        player = self.make_room_player(room_id=999)
        DataBase.loadGameroom(self.holder(player))
        self.assertEqual(player.room_id, 0)

        reloaded = self.make_player()
        DataBase.loadAccount(self.holder(reloaded))
        self.assertEqual(reloaded.room_id, 0)

    def test_update_member_settings_in_gameroom(self):
        player = self.make_room_player()
        DataBase.createGameroomDB(self.holder(player))
        player.team = 2
        player.isReady = 0
        player.brawler_id = 5
        player.profile_icon = 3
        DataBase.UpdateGameroomPlayerInfo(self.holder(player), player.low_id)

        reader = SimpleNamespace(player=SimpleNamespace(room_id=777))
        DataBase.loadGameroom(reader)
        saved = reader.playersdata["123456789"]
        self.assertEqual(saved["Team"], 2)
        self.assertEqual(saved["Ready"], 0)
        self.assertEqual(saved["brawlerID"], 5)
        self.assertEqual(saved["profileIcon"], 3)

    def add_guest(self, guest_id=222, guest_name="Bob"):
        from tinydb import TinyDB

        db = TinyDB("Database/Gameroom/gameroom.db")
        row = db.all()[0]
        row["info"]["PlayerCount"] = 2
        row["info"][str(guest_id)] = {
            "host": 0,
            "lowID": guest_id,
            "name": guest_name,
            "Team": 1,
            "Ready": 0,
            "brawlerID": 0,
            "starpower": 0,
            "gadget": 0,
            "profileIcon": 0,
            "namecolor": 0,
        }
        db.update({"info": row["info"]}, doc_ids=[row.doc_id])

    def test_removing_a_guest_keeps_the_room_and_the_host(self):
        host = self.make_room_player()
        DataBase.createGameroomDB(self.holder(host))
        self.add_guest()

        reader = SimpleNamespace(player=SimpleNamespace(room_id=777))
        self.assertTrue(DataBase.replaceGameroomValue(reader, "777", 222, "removePlayer"))

        DataBase.loadGameroom(reader)
        self.assertEqual(list(reader.playersdata), ["123456789"])
        self.assertEqual(reader.mapID, 7)
        self.assertEqual(reader.playerCount, 1)

    def test_removing_the_host_removes_the_room(self):
        host = self.make_room_player()
        DataBase.createGameroomDB(self.holder(host))
        self.add_guest()

        reader = SimpleNamespace(
            player=SimpleNamespace(room_id=777, token="test-token-alice")
        )
        self.assertTrue(
            DataBase.replaceGameroomValue(reader, "777", 123456789, "removePlayer")
        )

        from tinydb import TinyDB

        self.assertEqual(TinyDB("Database/Gameroom/gameroom.db").all(), [])
        DataBase.loadGameroom(reader)
        self.assertEqual(reader.playersdata, {})
        self.assertEqual(reader.player.room_id, 0)

    def test_removing_an_unknown_member_leaves_the_room_alone(self):
        host = self.make_room_player()
        DataBase.createGameroomDB(self.holder(host))

        reader = SimpleNamespace(player=SimpleNamespace(room_id=777))
        self.assertFalse(DataBase.replaceGameroomValue(reader, "777", 999, "removePlayer"))

        DataBase.loadGameroom(reader)
        self.assertIn("123456789", reader.playersdata)

    def test_updates_for_missing_rooms_are_ignored(self):
        reader = SimpleNamespace(player=SimpleNamespace(room_id=999))
        self.assertFalse(DataBase.replaceGameroomValue(reader, "mapID", 9, "room"))

        player = self.make_room_player(room_id=999)
        self.assertFalse(DataBase.UpdateGameroomPlayerInfo(self.holder(player), player.low_id))

        from tinydb import TinyDB

        self.assertEqual(TinyDB("Database/Gameroom/gameroom.db").all(), [])

    def test_update_member_info_ignores_unknown_members(self):
        host = self.make_room_player()
        DataBase.createGameroomDB(self.holder(host))

        self.assertFalse(DataBase.UpdateGameroomPlayerInfo(self.holder(host), 999))

        reader = SimpleNamespace(player=SimpleNamespace(room_id=777))
        DataBase.loadGameroom(reader)
        self.assertEqual(list(reader.playersdata), ["123456789"])

    def test_missing_gameroom_with_no_stored_account_is_ignored(self):
        player = self.make_room_player(room_id=999)
        player.token = "unknown-token"
        DataBase.loadGameroom(self.holder(player))
        self.assertEqual(player.room_id, 0)


class ClubPersistenceTests(DatabaseTestCase):
    CLUB_ID = 555

    def club_holder(self, **overrides):
        player = self.make_player()
        player.club_low_id = self.CLUB_ID
        holder = SimpleNamespace(
            player=player,
            clubName="Test Club",
            clubdescription="Test description",
            clubbadgeID=1,
            clubtype=0,
            clubtrophiesneeded=0,
            clubfriendlyfamily=0,
        )
        for key, value in overrides.items():
            setattr(holder, key, value)
        return holder

    def test_create_and_load_club(self):
        DataBase.createClub(self.club_holder(), self.CLUB_ID)

        reader = SimpleNamespace()
        DataBase.loadClub(reader, self.CLUB_ID)

        self.assertEqual(reader.clubName, "Test Club")
        self.assertEqual(reader.clubdescription, "Test description")
        self.assertEqual(reader.clubmembercount, 1)
        self.assertEqual(reader.plrids, [123456789])

    def test_welcome_chat_message_and_new_messages(self):
        DataBase.createClub(self.club_holder(), self.CLUB_ID)
        reader = SimpleNamespace(player=SimpleNamespace(club_low_id=self.CLUB_ID))

        DataBase.GetmsgCount(reader, self.CLUB_ID)
        self.assertEqual(reader.MessageCount, 1)

        DataBase.Addmsg(reader, self.CLUB_ID, 2, 1, 123456789, "Alice", 2, "Hello club")
        DataBase.GetmsgCount(reader, self.CLUB_ID)
        self.assertEqual(reader.MessageCount, 2)
        self.assertEqual(reader.player.message_tick, 2)

    def test_add_and_remove_member(self):
        DataBase.createClub(self.club_holder(), self.CLUB_ID)
        reader = SimpleNamespace(player=SimpleNamespace(club_low_id=self.CLUB_ID))

        DataBase.AddMember(reader, self.CLUB_ID, 456, "Bob", 1)
        reader_after_add = SimpleNamespace()
        DataBase.loadClub(reader_after_add, self.CLUB_ID)
        self.assertEqual(reader_after_add.clubmembercount, 2)
        self.assertEqual(sorted(reader_after_add.plrids), [456, 123456789])

        DataBase.AddMember(reader, self.CLUB_ID, 456, "Bob", 2)
        reader_after_remove = SimpleNamespace()
        DataBase.loadClub(reader_after_remove, self.CLUB_ID)
        self.assertEqual(reader_after_remove.clubmembercount, 1)
        self.assertEqual(reader_after_remove.plrids, [123456789])

    def test_disband_removes_club_and_chat(self):
        DataBase.createClub(self.club_holder(), self.CLUB_ID)
        reader = SimpleNamespace(player=SimpleNamespace(club_low_id=self.CLUB_ID))

        DataBase.AddMember(reader, self.CLUB_ID, 123456789, "Alice", 0)

        self.assertFalse(DataBase.loadClub(SimpleNamespace(), self.CLUB_ID))
        from tinydb import TinyDB

        self.assertEqual(TinyDB("Database/Club/club.db").all(), [])
        self.assertEqual(TinyDB("Database/Club/chat.db").all(), [])

    def test_loading_an_unknown_club_reports_false(self):
        for club_id in (123456, 0):
            with self.subTest(club_id=club_id):
                self.assertFalse(DataBase.loadClub(SimpleNamespace(), club_id))

    def test_adding_a_member_to_an_unknown_club_is_ignored(self):
        from tinydb import TinyDB

        reader = SimpleNamespace(player=SimpleNamespace(club_low_id=999))
        self.assertFalse(DataBase.AddMember(reader, 999, 123456789, "Alice", 1))
        self.assertEqual(TinyDB("Database/Club/club.db").all(), [])

    def test_replace_club_settings(self):
        DataBase.createClub(self.club_holder(), self.CLUB_ID)
        reader = SimpleNamespace(player=SimpleNamespace(club_low_id=self.CLUB_ID))
        DataBase.replaceClubValue(reader, 0, "New description", 7, 1, 500, 1)

        loaded = SimpleNamespace()
        DataBase.loadClub(loaded, self.CLUB_ID)
        self.assertEqual(loaded.clubdescription, "New description")
        self.assertEqual(loaded.clubbadgeID, 7)
        self.assertEqual(loaded.clubtype, 1)
        self.assertEqual(loaded.clubtrophiesneeded, 500)
        self.assertEqual(loaded.clubfriendlyfamily, 1)

    def _add_club(self, club_id, club_type, extra_members=0):
        holder = self.club_holder(clubtype=club_type)
        holder.player.club_low_id = club_id
        DataBase.createClub(holder, club_id)
        for index in range(extra_members):
            DataBase.AddMember(holder, club_id, 900 + index, f"Bot{index}", 1)
        return holder

    def test_count_club_filters_by_members_and_type(self):
        self._add_club(100, 0)
        self._add_club(200, 2, extra_members=1)
        self._add_club(300, 3)

        reader = SimpleNamespace()
        DataBase.CountClub(reader, 1, 100, 2, 30)
        self.assertEqual(set(reader.club_list), {100, 200})
        self.assertEqual(reader.AllianceCount, 2)

        DataBase.CountClub(reader, 2, 100, 2, 30)
        self.assertEqual(reader.club_list, [200])

        DataBase.CountClub(reader, 1, 100, 2, 1)
        self.assertEqual(len(reader.club_list), 1)
        self.assertEqual(reader.AllianceCount, 1)

    def test_get_member_data_reads_account_fields(self):
        player = self.make_player()
        DataBase.createAccount(self.holder(player))
        for field, value in (
            ("clubRole", 2),
            ("trophies", 15),
            ("profileIcon", 3),
            ("namecolor", 5),
            ("playerExp", 42),
        ):
            DataBase.replaceValue(self.holder(player), field, value)

        reader = SimpleNamespace()
        DataBase.GetMemberData(reader, "123456789")
        self.assertEqual(reader.lowplrid, 123456789)
        self.assertEqual(reader.plrname, "Alice")
        self.assertEqual(reader.plrrole, 2)
        self.assertEqual(reader.plrtrophies, 15)
        self.assertEqual(reader.plricon, 3)
        self.assertEqual(reader.plrnamecolor, 5)
        self.assertEqual(reader.plrexperience, 42)

    def test_chat_operations_use_the_requested_club_id(self):
        self._add_club(100, 0)
        self._add_club(200, 0)
        reader = SimpleNamespace(player=SimpleNamespace(club_low_id=100, message_tick=0))

        self.assertTrue(DataBase.Addmsg(reader, 200, 2, 0, 1, "Bob", 1, "Hello"))

        self.assertEqual(DataBase.GetmsgCount(reader, 200), 2)
        self.assertEqual(DataBase.GetmsgCount(reader, 100), 1)
        self.assertEqual(reader.player.message_tick, 2)

    def test_missing_chat_row_reports_zero_and_refuses_new_messages(self):
        reader = SimpleNamespace(player=SimpleNamespace(club_low_id=999, message_tick=0))

        self.assertEqual(DataBase.GetmsgCount(reader, 999), 0)
        self.assertEqual(reader.MessageCount, 0)
        self.assertFalse(DataBase.Addmsg(reader, 999, 2, 0, 1, "Bob", 1, "Hello"))
        self.assertEqual(reader.player.message_tick, 0)

    def test_get_member_data_falls_back_to_bot_for_unknown_member(self):
        DataBase.createAccount(self.holder(self.make_player()))
        for low_id in ("999", "not-a-number"):
            with self.subTest(low_id=low_id):
                reader = SimpleNamespace()
                DataBase.GetMemberData(reader, low_id)
                self.assertEqual(reader.plrname, "Bot")
                self.assertEqual(reader.lowplrid, 1)
                self.assertEqual(reader.plrrole, 2)
                self.assertEqual(reader.plrtrophies, 0)


if __name__ == "__main__":
    unittest.main()
