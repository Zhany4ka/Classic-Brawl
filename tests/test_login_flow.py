import string
import unittest
from types import SimpleNamespace

from tinydb import TinyDB

from Packets.Messages.Client.Login.LoginMessage import LoginMessage
from Utils.Writer import Writer
from tests.test_database import DatabaseTestCase


class FakeSocket:
    def __init__(self):
        self.sent = []

    def send(self, data):
        self.sent.append(data)
        return len(data)

    def ids(self):
        return [int.from_bytes(frame[:2], "big") for frame in self.sent]


def login_payload(low_id, token, fingerprint="test-sha", major=26):
    writer = Writer(None)
    writer.writeInt(0)  # high id
    writer.writeInt(low_id)
    writer.writeString(token)
    writer.writeInt(major)
    writer.writeInt(1)  # minor
    writer.writeInt(0)  # build
    writer.writeString(fingerprint)
    writer.writeInt(0)  # unknown
    return writer.buffer


def stored_accounts():
    return TinyDB("Database/Player/data.db").all()


class NewPlayerLoginTests(DatabaseTestCase):
    def make_new_player(self):
        player = self.make_player(token="None", name="Guest", low_id=0)
        player.patch_sha = "test-sha"
        return player

    def test_new_player_gets_an_id_token_and_account(self):
        player = self.make_new_player()
        socket = FakeSocket()
        message = LoginMessage(socket, player, login_payload(0, ""))
        message.decode()
        message.process()

        self.assertEqual(socket.ids()[0], 20104)
        self.assertIn(24101, socket.ids())

        self.assertGreaterEqual(player.low_id, 100_000_000)
        self.assertLess(player.low_id, 1_000_000_000)
        self.assertEqual(len(player.token), 40)
        self.assertTrue(set(player.token) <= set(string.ascii_letters + string.digits))

        accounts = stored_accounts()
        self.assertEqual(len(accounts), 1)
        self.assertEqual(accounts[0]["token"], player.token)
        self.assertEqual(accounts[0]["info"]["lowID"], player.low_id)

    def test_new_player_login_does_not_touch_existing_accounts(self):
        from Database.DatabaseManager import DataBase

        saved = self.make_player(token="test-token-alice", name="Alice", low_id=123456789)
        DataBase.createAccount(self.holder(saved))

        player = self.make_new_player()
        socket = FakeSocket()
        message = LoginMessage(socket, player, login_payload(0, ""))
        message.decode()
        message.process()

        accounts = stored_accounts()
        self.assertEqual(len(accounts), 2)
        self.assertIn("test-token-alice", [row["token"] for row in accounts])
        self.assertNotIn(player.token, ["test-token-alice"])


class ReturningPlayerLoginTests(DatabaseTestCase):
    def login(self, player, low_id, token):
        player.patch_sha = "test-sha"
        socket = FakeSocket()
        message = LoginMessage(socket, player, login_payload(low_id, token))
        message.decode()
        message.process()
        return socket

    def test_returning_player_named_guest_keeps_a_single_account(self):
        from Database.DatabaseManager import DataBase

        saved = self.make_player(token="test-token-guest", name="Guest", low_id=123456789)
        DataBase.createAccount(self.holder(saved))

        player = self.make_player(token="test-token-guest", name="Guest", low_id=123456789)
        socket = self.login(player, 123456789, "test-token-guest")

        self.assertEqual(socket.ids()[0], 20104)
        self.assertIn(24101, socket.ids())
        self.assertEqual(len(stored_accounts()), 1)
        self.assertTrue(player.account_loaded)

    def test_returning_player_restores_the_saved_profile(self):
        from Database.DatabaseManager import DataBase

        saved = self.make_player(token="test-token-bob", name="Bob", low_id=222333444)
        saved.gems = 321
        saved.gold = 654
        DataBase.createAccount(self.holder(saved))

        player = self.make_player(token="test-token-bob", name="Guest", low_id=222333444)
        socket = self.login(player, 222333444, "test-token-bob")

        self.assertEqual(player.name, "Bob")
        self.assertEqual(player.gems, 321)
        self.assertEqual(player.gold, 654)
        self.assertEqual(len(stored_accounts()), 1)
        self.assertIn(24101, socket.ids())

    def test_saved_do_not_disturb_state_is_confirmed_after_login(self):
        from Database.DatabaseManager import DataBase

        saved = self.make_player(token="test-token-dnd", name="Alice", low_id=333444555)
        DataBase.createAccount(self.holder(saved))
        DataBase.replaceValue(self.holder(saved), "DoNotDistrub", 1)

        player = self.make_player(token="test-token-dnd", name="Guest", low_id=333444555)
        socket = self.login(player, 333444555, "test-token-dnd")

        self.assertEqual(player.DoNotDistrubMessage, 1)
        self.assertIn(24111, socket.ids())

    def test_login_clears_membership_of_a_disbanded_club(self):
        from Database.DatabaseManager import DataBase

        saved = self.make_player(token="test-token-gone", name="Alice", low_id=444555666)
        DataBase.createAccount(self.holder(saved))
        DataBase.replaceValue(self.holder(saved), "clubID", 555)
        DataBase.replaceValue(self.holder(saved), "clubRole", 2)

        player = self.make_player(token="test-token-gone", name="Guest", low_id=444555666)
        socket = self.login(player, 444555666, "test-token-gone")

        self.assertEqual(socket.ids(), [20104, 24101, 24399, 24311])
        self.assertEqual(player.club_low_id, 0)
        self.assertEqual(player.club_role, 0)
        reloaded = self.make_player(token="test-token-gone")
        DataBase.loadAccount(self.holder(reloaded))
        self.assertEqual(reloaded.club_low_id, 0)
        self.assertEqual(reloaded.club_role, 0)

    def test_login_with_a_live_club_loads_its_data(self):
        from Database.DatabaseManager import DataBase

        saved = self.make_player(token="test-token-club", name="Alice", low_id=444555666)
        DataBase.createAccount(self.holder(saved))
        holder = SimpleNamespace(
            player=saved,
            clubName="Test Club",
            clubdescription="A club for tests",
            clubbadgeID=1,
            clubtype=1,
            clubtrophiesneeded=0,
            clubfriendlyfamily=0,
        )
        DataBase.createClub(holder, 555)
        DataBase.replaceValue(self.holder(saved), "clubID", 555)
        DataBase.replaceValue(self.holder(saved), "clubRole", 2)

        player = self.make_player(token="test-token-club", name="Guest", low_id=444555666)
        socket = self.login(player, 444555666, "test-token-club")

        self.assertEqual(socket.ids(), [20104, 24101, 24399, 24311])
        self.assertIn(b"Test Club", socket.sent[2])

    def test_login_recovers_a_stale_room_reference(self):
        from Database.DatabaseManager import DataBase

        saved = self.make_player(token="test-token-room", name="Alice", low_id=444555666)
        DataBase.createAccount(self.holder(saved))
        DataBase.replaceValue(self.holder(saved), "roomID", 777)

        player = self.make_player(token="test-token-room", name="Guest", low_id=444555666)
        socket = self.login(player, 444555666, "test-token-room")

        self.assertEqual(socket.ids(), [20104, 24101, 24399, 24311])
        self.assertEqual(player.room_id, 0)
        reloaded = self.make_player(token="test-token-room")
        DataBase.loadAccount(self.holder(reloaded))
        self.assertEqual(reloaded.room_id, 0)

    def test_login_restores_a_live_room(self):
        from Database.DatabaseManager import DataBase

        saved = self.make_player(token="test-token-room", name="Alice", low_id=444555666)
        DataBase.createAccount(self.holder(saved))
        saved.room_id = 777
        DataBase.replaceValue(self.holder(saved), "roomID", 777)
        DataBase.createGameroomDB(self.holder(saved))

        player = self.make_player(token="test-token-room", name="Guest", low_id=444555666)
        socket = self.login(player, 444555666, "test-token-room")

        self.assertIn(24124, socket.ids())
        self.assertEqual(player.room_id, 777)
        reloaded = self.make_player(token="test-token-room")
        DataBase.loadAccount(self.holder(reloaded))
        self.assertEqual(reloaded.room_id, 777)


if __name__ == "__main__":
    unittest.main()
