import unittest
from types import SimpleNamespace

from tinydb import TinyDB

from Database.DatabaseManager import DataBase
from Packets.Messages.Client.Alliance.Alliance_Chat_Message import AllianceChatMessage
from Packets.Messages.Client.Alliance.Chat_Message import Chat_Message
from Packets.Messages.Server.Alliance.Alliance_Chat_Server_Message import (
    AllianceChatServerMessage,
)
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


def chat_payload(message):
    writer = Writer(None)
    writer.writeString(message)
    return writer.buffer


class ClubChatTests(DatabaseTestCase):
    CLUB_ID = 555

    def setUp(self):
        super().setUp()
        self.player = self.make_player(token="test-token-alice", name="Alice")
        DataBase.createAccount(self.holder(self.player))
        holder = SimpleNamespace(
            player=self.player,
            clubName="Test Club",
            clubdescription="A club for tests",
            clubbadgeID=1,
            clubtype=1,
            clubtrophiesneeded=0,
            clubfriendlyfamily=0,
        )
        DataBase.createClub(holder, self.CLUB_ID)
        self.player.club_low_id = self.CLUB_ID
        self.player.club_role = 2

    def send_chat(self, text, handler=AllianceChatMessage, player=None):
        player = player or self.player
        socket = RecordingSocket()
        player.ClientDict = {
            "Clients": {str(player.low_id): {"SocketInfo": socket}}
        }
        message = handler(socket, player, chat_payload(text))
        message.decode()
        message.process()
        return socket

    def chat_info(self):
        return TinyDB("Database/Club/chat.db").all()[0]["info"]

    def stored_account(self):
        loaded = self.make_player(token="test-token-alice")
        DataBase.loadAccount(self.holder(loaded))
        return loaded

    def test_message_is_stored_and_broadcast(self):
        socket = self.send_chat("Hello club")

        self.assertEqual(socket.ids(), [24312])
        self.assertIn(b"Hello club", socket.sent[0])
        info = self.chat_info()
        self.assertEqual(info["Total"], 2)
        self.assertEqual(info["2"]["Message"], "Hello club")
        self.assertEqual(info["2"]["PlayerName"], "Alice")

    def test_legacy_handler_alias_uses_the_same_implementation(self):
        self.assertTrue(issubclass(Chat_Message, AllianceChatMessage))
        socket = self.send_chat("Hello from the alias", handler=Chat_Message)
        self.assertEqual(socket.ids(), [24312])
        self.assertEqual(self.chat_info()["2"]["Message"], "Hello from the alias")

    def test_chat_without_a_club_is_ignored(self):
        self.player.club_low_id = 0
        socket = self.send_chat("Nobody hears this")
        self.assertEqual(socket.sent, [])
        self.assertEqual(self.chat_info()["Total"], 1)

    def test_help_command_answers_with_the_club_bot(self):
        socket = self.send_chat("/help")
        self.assertEqual(socket.ids(), [24312])
        self.assertIn(b"Club Commands", socket.sent[0])
        self.assertEqual(self.chat_info()["Total"], 1)

    def test_currency_command_updates_the_account_and_requests_resync(self):
        socket = self.send_chat("/gems 777")

        self.assertEqual(socket.ids(), [24104])
        self.assertEqual(self.stored_account().gems, 777)
        self.assertEqual(self.chat_info()["Total"], 1)

    def test_currency_command_with_non_numeric_amount_is_chat(self):
        socket = self.send_chat("/gold lots")
        self.assertEqual(socket.ids(), [24312])
        self.assertIn(b"/gold lots", socket.sent[0])
        self.assertEqual(self.chat_info()["Total"], 2)

    def test_reset_command_sets_resources(self):
        socket = self.send_chat("/reset")

        self.assertEqual(socket.ids(), [24104])
        loaded = self.stored_account()
        self.assertEqual((loaded.gold, loaded.gems, loaded.tickets), (99999, 99999, 99999))

    def test_chat_encoder_without_a_chat_row_sends_an_empty_payload(self):
        socket = RecordingSocket()
        player = SimpleNamespace(club_low_id=999999999)
        AllianceChatServerMessage(socket, player, "ignored").send()
        self.assertEqual(socket.ids(), [24312])
        self.assertEqual(len(socket.sent[0]), 7 + 0 + 7)


if __name__ == "__main__":
    unittest.main()
