import unittest

from tinydb import TinyDB

from Database.DatabaseManager import DataBase
from Packets.Messages.Client.Gameroom.TeamLeaveMessage import TeamLeaveMessage
from Packets.Messages.Server.Gameroom.TeamGameroomDataMessage import TeamGameroomDataMessage
from tests.test_database import DatabaseTestCase


class RecordingSocket:
    def __init__(self):
        self.sent = []

    def send(self, data):
        self.sent.append(data)
        return len(data)

    def ids(self):
        return [int.from_bytes(frame[:2], "big") for frame in self.sent]


class GameroomTestCase(DatabaseTestCase):
    ROOM_ID = 777

    def make_room_player(self, name="Alice", low_id=123456789):
        player = self.make_player(
            token="test-token-alice", name=name, low_id=low_id
        )
        player.room_id = self.ROOM_ID
        player.map_id = 7
        player.team = 0
        player.isReady = 0
        player.brawler_id = 0
        player.starpower = 0
        player.gadget = 0
        player.profile_icon = 0
        player.name_color = 0
        DataBase.createAccount(self.holder(player))
        DataBase.createGameroomDB(self.holder(player))
        return player

    def register_socket(self, player, socket):
        player.ClientDict = {
            "Clients": {str(player.low_id): {"SocketInfo": socket}}
        }


class TeamLeaveTests(GameroomTestCase):
    def test_leaving_clears_the_stored_room_id(self):
        player = self.make_room_player()
        socket = RecordingSocket()
        self.register_socket(player, socket)

        message = TeamLeaveMessage(None, player, b"")
        message.decode()
        message.process()

        self.assertEqual(player.room_id, 0)
        self.assertEqual(socket.ids(), [24125])
        self.assertEqual(TinyDB("Database/Gameroom/gameroom.db").all(), [])

        reloaded = self.make_player(token="test-token-alice")
        DataBase.loadAccount(self.holder(reloaded))
        self.assertEqual(reloaded.room_id, 0)

    def test_leaving_without_a_room_does_nothing(self):
        player = self.make_player(token="test-token-alice", name="Alice")
        DataBase.createAccount(self.holder(player))
        socket = RecordingSocket()
        self.register_socket(player, socket)

        message = TeamLeaveMessage(None, player, b"")
        message.decode()
        message.process()

        self.assertEqual(player.room_id, 0)
        self.assertEqual(socket.sent, [])
        reloaded = self.make_player(token="test-token-alice")
        DataBase.loadAccount(self.holder(reloaded))
        self.assertEqual(reloaded.room_id, 0)


class TeamGameroomDataTests(GameroomTestCase):
    def test_room_payload_lists_the_host(self):
        player = self.make_room_player()
        socket = RecordingSocket()

        TeamGameroomDataMessage(socket, player).send()

        self.assertEqual(socket.ids(), [24124])
        payload = socket.sent[0]
        self.assertIn(b"Alice", payload)
        self.assertEqual(int.from_bytes(payload[:2], "big"), 24124)


if __name__ == "__main__":
    unittest.main()
