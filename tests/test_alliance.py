import unittest

from tinydb import TinyDB

from Database.DatabaseManager import DataBase
from Packets.Messages.Client.Alliance.Create_Message import Create_Message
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


if __name__ == "__main__":
    unittest.main()
