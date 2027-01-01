import unittest
from types import SimpleNamespace

from tinydb import TinyDB

from Database.DatabaseManager import DataBase
from Packets.Messages.Client.Alliance.Ask_For_Alliance_Data_Message import (
    AskForAllianceDataMessage,
)
from Packets.Messages.Client.Alliance.Create_Message import Create_Message
from Packets.Messages.Client.Alliance.Edit_Settings_Message import Edit_Settings_Message
from Packets.Messages.Client.Alliance.Join_Message import Join_Message
from Packets.Messages.Client.Alliance.Leave_Message import Leave_Message
from Packets.Messages.Client.Alliance.Promote_Alliance_Member_Message import (
    Promote_Alliance_Member_Message,
)
from Packets.Messages.Server.Alliance.AllianceStreamMessage import AllianceStreamMessage
from Packets.Messages.Server.Alliance.My_Alliance_Message import MyAllianceMessage
from Utils.Writer import Writer
from tests.test_database import DatabaseTestCase


class RecordingSocket:
    def __init__(self):
        self.sent = []

    def send(self, data):
        self.sent.append(data)
        return len(data)

    def ids(self):
        return [int.from_bytes(frame[:2], "big") for frame in self.sent]


def create_club_payload(
    name="Test Club",
    description="A club for tests",
    badge=1,
    club_type=1,
    required=0,
    family=1,
):
    writer = Writer(None)
    writer.writeString(name)
    writer.writeString(description)
    for value in (0, badge, 0, 1, club_type, required, family):
        writer.writeVint(value)
    return writer.buffer


def join_club_payload(club_id, high_id=0):
    writer = Writer(None)
    writer.writeInt(high_id)
    writer.writeInt(club_id)
    return writer.buffer


def alliance_data_payload(club_id, high_id=0):
    writer = Writer(None)
    writer.writeInt(high_id)
    writer.writeInt(club_id)
    return writer.buffer


def edit_club_payload(
    description="New description",
    badge=7,
    club_type=2,
    required=500,
    family=1,
):
    writer = Writer(None)
    writer.writeString(description)
    for value in (0, badge, 0, 1, club_type, required, family):
        writer.writeVint(value)
    return writer.buffer


def promote_payload(low_id, role, high_id=0):
    writer = Writer(None)
    writer.writeInt(high_id)
    writer.writeInt(low_id)
    writer.writeVint(role)
    return writer.buffer


def join_club(player, club_id):
    socket = RecordingSocket()
    message = Join_Message(socket, player, join_club_payload(club_id))
    message.decode()
    message.process()
    return socket


class AllianceTestCase(DatabaseTestCase):
    def make_account(self):
        player = self.make_player(token="test-token-alice", name="Alice")
        DataBase.createAccount(self.holder(player))
        return player

    def reload(self):
        player = self.make_player(token="test-token-alice")
        DataBase.loadAccount(self.holder(player))
        return player

    def make_club(self, player, name="Test Club"):
        socket = RecordingSocket()
        message = Create_Message(socket, player, create_club_payload(name=name))
        message.decode()
        message.process()
        return socket

    def club_rows(self):
        return TinyDB("Database/Club/club.db").all()

    def chat_rows(self):
        return TinyDB("Database/Club/chat.db").all()


class CreateClubTests(AllianceTestCase):
    def test_creating_a_club_persists_membership_and_welcome_message(self):
        player = self.make_account()

        socket = self.make_club(player)

        self.assertEqual(socket.ids(), [24333, 24399])
        self.assertNotEqual(player.club_low_id, 0)
        self.assertEqual(player.club_role, 2)

        rows = self.club_rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["clubID"], player.club_low_id)
        self.assertEqual(rows[0]["info"]["name"], "Test Club")
        self.assertEqual(rows[0]["info"]["members"]["totalmembers"], 1)
        self.assertEqual(rows[0]["info"]["members"][str(player.low_id)], "Alice")
        self.assertEqual(len(self.chat_rows()), 1)

        loaded = self.reload()
        self.assertEqual(loaded.club_low_id, player.club_low_id)
        self.assertEqual(loaded.club_role, 2)

    def test_creating_a_club_while_already_in_one_is_ignored(self):
        player = self.make_account()
        self.make_club(player, name="First Club")
        club_id = player.club_low_id

        socket = RecordingSocket()
        message = Create_Message(socket, player, create_club_payload(name="Second Club"))
        message.decode()
        message.process()

        self.assertEqual(player.club_low_id, club_id)
        self.assertEqual(len(self.club_rows()), 1)
        self.assertEqual(self.club_rows()[0]["info"]["name"], "First Club")
        self.assertEqual(socket.sent, [])

    def test_club_with_blank_name_is_rejected(self):
        player = self.make_account()

        for name in ("", "   "):
            with self.subTest(name=name):
                socket = RecordingSocket()
                message = Create_Message(socket, player, create_club_payload(name=name))
                message.decode()
                message.process()

                self.assertEqual(player.club_low_id, 0)
                self.assertEqual(socket.sent, [])

        self.assertEqual(self.club_rows(), [])
        self.assertEqual(self.reload().club_low_id, 0)


class JoinClubTests(AllianceTestCase):
    def make_other_player(self, name="Bob", low_id=222333444):
        player = self.make_player(
            token="test-token-" + name.lower(), name=name, low_id=low_id
        )
        DataBase.createAccount(self.holder(player))
        return player

    def join(self, player, club_id):
        socket = RecordingSocket()
        message = Join_Message(socket, player, join_club_payload(club_id))
        message.decode()
        message.process()
        return socket

    def reload_other(self, name="Bob"):
        player = self.make_player(token="test-token-" + name.lower())
        DataBase.loadAccount(self.holder(player))
        return player

    def test_joining_an_existing_club_adds_the_member(self):
        alice = self.make_account()
        self.make_club(alice)
        bob = self.make_other_player()

        socket = self.join(bob, alice.club_low_id)

        self.assertEqual(socket.ids()[:3], [24333, 24399, 24311])
        self.assertEqual(bob.club_low_id, alice.club_low_id)
        self.assertEqual(bob.club_role, 1)
        row = self.club_rows()[0]
        self.assertEqual(row["info"]["members"]["totalmembers"], 2)
        self.assertIn(str(bob.low_id), row["info"]["members"])
        loaded = self.reload_other()
        self.assertEqual(loaded.club_low_id, alice.club_low_id)
        self.assertEqual(loaded.club_role, 1)

    def test_joining_a_missing_club_changes_nothing(self):
        bob = self.make_other_player()

        socket = self.join(bob, 999999999)

        self.assertEqual(bob.club_low_id, 0)
        self.assertEqual(socket.sent, [])
        self.assertEqual(self.club_rows(), [])
        self.assertEqual(self.reload_other().club_low_id, 0)

    def test_joining_while_already_in_a_club_is_ignored(self):
        alice = self.make_account()
        self.make_club(alice)
        bob = self.make_other_player()
        self.join(bob, alice.club_low_id)

        carol = self.make_other_player(name="Carol", low_id=333444555)
        self.make_club(carol, name="Other Club")
        socket = self.join(bob, carol.club_low_id)

        self.assertEqual(bob.club_low_id, alice.club_low_id)
        self.assertEqual(socket.sent, [])
        rows = {row["clubID"]: row for row in self.club_rows()}
        self.assertEqual(rows[carol.club_low_id]["info"]["members"]["totalmembers"], 1)
        self.assertNotIn(str(bob.low_id), rows[carol.club_low_id]["info"]["members"])
        self.assertEqual(rows[alice.club_low_id]["info"]["members"]["totalmembers"], 2)


class LeaveClubTests(AllianceTestCase):
    def leave(self, player):
        socket = RecordingSocket()
        message = Leave_Message(socket, player, b"")
        message.decode()
        message.process()
        return socket

    def make_member(self, name="Bob", low_id=222333444):
        player = self.make_player(
            token="test-token-" + name.lower(), name=name, low_id=low_id
        )
        DataBase.createAccount(self.holder(player))
        return player

    def test_member_leaving_keeps_the_club_for_the_host(self):
        alice = self.make_account()
        self.make_club(alice)
        bob = self.make_member()
        join_club(bob, alice.club_low_id)

        socket = self.leave(bob)

        self.assertEqual(socket.ids(), [24333, 24399])
        self.assertEqual(bob.club_low_id, 0)
        self.assertEqual(bob.club_role, 0)
        rows = self.club_rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["info"]["members"]["totalmembers"], 1)
        self.assertNotIn(str(bob.low_id), rows[0]["info"]["members"])

        reloaded = self.make_player(token="test-token-bob")
        DataBase.loadAccount(self.holder(reloaded))
        self.assertEqual(reloaded.club_low_id, 0)
        self.assertEqual(reloaded.club_role, 0)

    def test_last_member_leaving_disbands_the_club(self):
        alice = self.make_account()
        self.make_club(alice)

        socket = self.leave(alice)

        self.assertEqual(socket.ids(), [24333, 24399])
        self.assertEqual(alice.club_low_id, 0)
        self.assertEqual(self.club_rows(), [])
        self.assertEqual(self.chat_rows(), [])
        loaded = self.reload()
        self.assertEqual(loaded.club_low_id, 0)
        self.assertEqual(loaded.club_role, 0)

    def test_leaving_without_a_club_does_nothing(self):
        alice = self.make_account()
        socket = self.leave(alice)
        self.assertEqual(socket.sent, [])

    def test_stale_membership_is_cleared_when_the_club_is_gone(self):
        alice = self.make_account()
        DataBase.replaceValue(self.holder(alice), "clubID", 555)
        DataBase.replaceValue(self.holder(alice), "clubRole", 2)
        alice.club_low_id = 555
        alice.club_role = 2

        socket = self.leave(alice)

        self.assertEqual(socket.ids(), [24399])
        self.assertEqual(alice.club_low_id, 0)
        self.assertEqual(alice.club_role, 0)
        loaded = self.reload()
        self.assertEqual(loaded.club_low_id, 0)
        self.assertEqual(loaded.club_role, 0)


class AllianceDataTests(AllianceTestCase):
    def ask(self, player, club_id):
        socket = RecordingSocket()
        message = AskForAllianceDataMessage(
            socket, player, alliance_data_payload(club_id)
        )
        message.decode()
        message.process()
        return socket

    def make_visitor(self):
        player = self.make_player(
            token="test-token-bob", name="Bob", low_id=222333444
        )
        DataBase.createAccount(self.holder(player))
        return player

    def test_known_club_returns_its_data(self):
        alice = self.make_account()
        self.make_club(alice, name="Test Club")
        bob = self.make_visitor()

        socket = self.ask(bob, alice.club_low_id)

        self.assertEqual(socket.ids(), [24301])
        self.assertIn(b"Test Club", socket.sent[0])
        self.assertIn(b"Alice", socket.sent[0])

    def test_unknown_club_gets_an_out_of_sync_response(self):
        alice = self.make_account()
        for club_id in (999999999, 0):
            with self.subTest(club_id=club_id):
                socket = self.ask(alice, club_id)
                self.assertEqual(socket.ids(), [24104])


class EditClubTests(AllianceTestCase):
    def edit(self, player, **kwargs):
        socket = RecordingSocket()
        message = Edit_Settings_Message(socket, player, edit_club_payload(**kwargs))
        message.decode()
        message.process()
        return socket

    def test_settings_update_the_club_and_confirm(self):
        alice = self.make_account()
        self.make_club(alice)

        socket = self.edit(
            alice,
            description="New description",
            badge=7,
            club_type=2,
            required=500,
            family=1,
        )

        self.assertEqual(socket.ids(), [24333, 24399])
        info = self.club_rows()[0]["info"]
        self.assertEqual(info["description"], "New description")
        self.assertEqual(info["badgeID"], 7)
        self.assertEqual(info["type"], 2)
        self.assertEqual(info["trophiesneeded"], 500)
        self.assertEqual(info["friendlyfamily"], 1)

    def test_editing_without_a_club_is_ignored(self):
        alice = self.make_account()
        socket = self.edit(alice)
        self.assertEqual(socket.sent, [])
        self.assertEqual(self.club_rows(), [])


class PromoteMemberTests(AllianceTestCase):
    def promote(self, player, target_low_id, role=3):
        socket = RecordingSocket()
        message = Promote_Alliance_Member_Message(
            socket, player, promote_payload(target_low_id, role)
        )
        message.decode()
        message.process()
        return socket

    def make_member(self, name="Bob", low_id=222333444):
        player = self.make_player(
            token="test-token-" + name.lower(), name=name, low_id=low_id
        )
        DataBase.createAccount(self.holder(player))
        return player

    def test_promoting_a_member_updates_the_account(self):
        alice = self.make_account()
        self.make_club(alice)
        bob = self.make_member()
        join_club(bob, alice.club_low_id)

        socket = self.promote(alice, bob.low_id, role=3)

        self.assertEqual(socket.ids(), [24333])
        loaded = self.make_player(token="test-token-bob")
        DataBase.loadAccount(self.holder(loaded))
        self.assertEqual(loaded.club_role, 3)

    def test_unknown_member_or_role_is_rejected(self):
        alice = self.make_account()
        self.make_club(alice)
        bob = self.make_member()
        join_club(bob, alice.club_low_id)

        for target_low_id, role in ((999, 3), (bob.low_id, 9)):
            with self.subTest(target=target_low_id, role=role):
                socket = self.promote(alice, target_low_id, role)
                self.assertEqual(socket.ids(), [24104])

        loaded = self.make_player(token="test-token-bob")
        DataBase.loadAccount(self.holder(loaded))
        self.assertEqual(loaded.club_role, 1)

    def test_promoting_without_a_club_is_ignored(self):
        alice = self.make_account()
        socket = self.promote(alice, 222333444, role=3)
        self.assertEqual(socket.sent, [])


class ClubStreamTests(AllianceTestCase):
    def make_visitor(self):
        player = self.make_player(
            token="test-token-bob", name="Bob", low_id=222333444
        )
        DataBase.createAccount(self.holder(player))
        return player

    def test_stream_reads_the_requested_clubs_chat(self):
        alice = self.make_account()
        self.make_club(alice)
        bob = self.make_visitor()
        socket = RecordingSocket()

        AllianceStreamMessage(socket, bob, alice.club_low_id, 0).send()

        self.assertEqual(socket.ids(), [24311])
        self.assertIn(b"Welcome to your new club!", socket.sent[0])

    def test_stream_for_a_club_without_chat_is_empty(self):
        bob = self.make_visitor()
        socket = RecordingSocket()

        AllianceStreamMessage(socket, bob, 999999999, 0).send()

        self.assertEqual(socket.ids(), [24311])
        self.assertEqual(len(socket.sent[0]), 7 + 1 + 7)

    def test_my_alliance_for_a_missing_club_sends_empty_counters(self):
        socket = RecordingSocket()
        MyAllianceMessage(socket, SimpleNamespace(club_role=0), 999999999).send()

        self.assertEqual(socket.ids(), [24399])
        payload = socket.sent[0][7:-7]
        self.assertEqual(payload, b"\x00\x00")


if __name__ == "__main__":
    unittest.main()
