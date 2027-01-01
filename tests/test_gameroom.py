import unittest
from types import SimpleNamespace
from unittest import mock

from tinydb import TinyDB

from Database.DatabaseManager import DataBase
from Files.CsvLogic.Cards import Cards
from Files.CsvLogic.Characters import Characters
from Logic.EventSlots import EventSlots
from Packets.Messages.Client.Gameroom.TeamChangeMemberSettingsMessage import (
    TeamChangeMemberSettingsMessage,
)
from Packets.Messages.Client.Gameroom.TeamCreateMessage import TeamCreateMessage
from Packets.Messages.Client.Gameroom.TeamLeaveMessage import TeamLeaveMessage
from Packets.Messages.Client.Gameroom.TeamSetLocationMessage import (
    TeamSetLocationMessage,
)
from Packets.Messages.Client.Gameroom.TeamSetRankedLocationMessage import (
    TeamSetRankedLocationMessage,
)
from Packets.Messages.Client.Gameroom.TeamUseGadgetMessage import TeamUseGadgetMessage
from Packets.Messages.Server.Gameroom.TeamGameroomDataMessage import TeamGameroomDataMessage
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

    def add_guest(self, guest_id=222, guest_name="Bob", brawler_id=1):
        db = TinyDB("Database/Gameroom/gameroom.db")
        row = db.all()[0]
        row["info"]["PlayerCount"] = 2
        row["info"][str(guest_id)] = {
            "host": 0,
            "lowID": guest_id,
            "name": guest_name,
            "Team": 1,
            "Ready": 0,
            "brawlerID": brawler_id,
            "starpower": 0,
            "gadget": 0,
            "profileIcon": 0,
            "namecolor": 0,
        }
        db.update({"info": row["info"]}, doc_ids=[row.doc_id])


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

    def test_room_payload_lists_every_member(self):
        player = self.make_room_player()
        self.add_guest()
        socket = RecordingSocket()

        TeamGameroomDataMessage(socket, player).send()

        payload = socket.sent[0]
        self.assertIn(b"Alice", payload)
        self.assertIn(b"Bob", payload)

    def test_member_view_uses_each_members_own_brawler_state(self):
        player = self.make_room_player()
        for brawler_id, trophies, rank, level, star_power in (
            ("0", 11, 3, 5, 0),
            ("1", 22, 4, 6, 1),
        ):
            player.brawlers_trophies[brawler_id] = trophies
            player.brawlers_trophies_in_rank[brawler_id] = rank
            player.Brawler_level[brawler_id] = level
            player.Brawler_starPower[brawler_id] = star_power
        self.add_guest()
        message = TeamGameroomDataMessage(RecordingSocket(), player)
        DataBase.loadGameroom(message)

        host = message._member_view(message.playersdata["123456789"])
        guest = message._member_view(message.playersdata["222"])

        self.assertEqual(
            host,
            {"brawlerID": 0, "trophies": 11, "trophiesForRank": 3, "level": 6},
        )
        self.assertEqual(
            guest,
            {"brawlerID": 1, "trophies": 22, "trophiesForRank": 4, "level": 8},
        )


def create_payload(map_slot, map_id, room_type=0):
    writer = Writer(None)
    writer.writeVint(map_slot)
    writer.writeVint(map_id)
    writer.writeVint(room_type)
    return writer.buffer


def vints(*values):
    writer = Writer(None)
    for value in values:
        writer.writeVint(value)
    return writer.buffer


class TeamCreateTests(GameroomTestCase):
    def make_message(self, player, map_slot=1, map_id=-64, socket=None):
        socket = socket or RecordingSocket()
        message = TeamCreateMessage(socket, player, create_payload(map_slot, map_id))
        message.decode()
        return message, socket

    def test_known_slot_uses_the_event_map(self):
        player = self.make_player(token="test-token-alice", name="Alice")
        message, socket = self.make_message(player, map_slot=2, map_id=0)
        message.process()

        self.assertEqual(player.map_id, EventSlots.maps[1]["ID"])
        self.assertEqual(socket.ids(), [24124])

    def test_random_map_request_is_stored_as_the_default_map(self):
        player = self.make_player(token="test-token-alice", name="Alice")
        message, _socket = self.make_message(player, map_slot=3, map_id=-64)
        message.process()

        self.assertEqual(player.map_id, 7)
        reader = SimpleNamespace(player=SimpleNamespace(room_id=player.room_id))
        DataBase.loadGameroom(reader)
        self.assertEqual(reader.mapID, 7)

    def test_unknown_slot_falls_back_to_the_default_map(self):
        for slot in (0, -1, 999):
            with self.subTest(slot=slot):
                player = self.make_player(token="test-token-alice", name="Alice")
                message, _socket = self.make_message(player, map_slot=slot, map_id=-64)
                message.process()
                self.assertEqual(player.map_id, 7)

    def test_creating_a_second_room_replaces_the_first_one(self):
        player = self.make_player(token="test-token-alice", name="Alice")
        DataBase.createAccount(self.holder(player))
        with mock.patch(
            "Packets.Messages.Client.Gameroom.TeamCreateMessage.random.randint",
            side_effect=[111, 222],
        ):
            first, _ = self.make_message(player, socket=RecordingSocket())
            first.process()
            second, _ = self.make_message(player, socket=RecordingSocket())
            second.process()

        rooms = TinyDB("Database/Gameroom/gameroom.db").all()
        self.assertEqual([room["room_id"] for room in rooms], [222])
        self.assertEqual(player.room_id, 222)
        reloaded = self.make_player(token="test-token-alice")
        DataBase.loadAccount(self.holder(reloaded))
        self.assertEqual(reloaded.room_id, 222)


class LobbyUpdateGuardTests(GameroomTestCase):
    def test_handlers_ignore_updates_when_no_room_is_joined(self):
        cases = (
            (TeamUseGadgetMessage, (1,)),
            (TeamSetLocationMessage, (0, 9)),
            (TeamSetRankedLocationMessage, (15,)),
            (TeamChangeMemberSettingsMessage, (23, 0)),
        )
        for handler, payload_values in cases:
            with self.subTest(handler=handler.__name__):
                player = self.make_player(token="test-token-alice", name="Alice")
                DataBase.createAccount(self.holder(player))
                socket = RecordingSocket()
                message = handler(socket, player, vints(*payload_values))
                message.decode()
                message.process()

                self.assertEqual(socket.sent, [])
                self.assertEqual(player.room_id, 0)
                self.assertEqual(TinyDB("Database/Gameroom/gameroom.db").all(), [])


class TeamChangeMemberSettingsTests(GameroomTestCase):
    def skin_lookup(self, _reader, skin_id):
        return {1: 1, 29: 0}.get(skin_id)

    def card_lookup(self, _reader, brawler_id, kind):
        return {
            (0, 4): 76,
            (0, 5): 255,
            (1, 4): 77,
            (1, 5): 273,
        }.get((brawler_id, kind))

    def patched(self):
        from contextlib import ExitStack

        stack = ExitStack()
        stack.enter_context(
            mock.patch.object(
                Characters, "get_brawler_by_skin_id", side_effect=self.skin_lookup
            )
        )
        stack.enter_context(
            mock.patch.object(
                Cards, "get_spg_by_brawler_id", side_effect=self.card_lookup
            )
        )
        return stack

    def make_message(self, player, socket, *payload_values):
        message = TeamChangeMemberSettingsMessage(
            socket, player, vints(*payload_values)
        )
        message.decode()
        return message

    def test_selecting_a_skin_updates_the_brawler_and_its_cards(self):
        player = self.make_room_player()
        socket = RecordingSocket()

        message = self.make_message(player, socket, 16, 29, 1)
        with self.patched():
            message.process()

        self.assertEqual(player.brawler_id, 1)
        self.assertEqual(player.starpower, 77)
        self.assertEqual(player.gadget, 273)
        self.assertEqual(socket.ids(), [24124])

        reader = SimpleNamespace(player=SimpleNamespace(room_id=self.ROOM_ID))
        DataBase.loadGameroom(reader)
        saved = reader.playersdata["123456789"]
        self.assertEqual(saved["brawlerID"], 1)
        self.assertEqual(saved["starpower"], 77)
        self.assertEqual(saved["gadget"], 273)

    def test_unknown_setting_type_or_skin_changes_nothing(self):
        for payload_values in ((16, 16, 0), (16, 29, 99999)):
            with self.subTest(payload=payload_values):
                player = self.make_room_player()
                socket = RecordingSocket()

                message = self.make_message(player, socket, *payload_values)
                with self.patched():
                    message.process()

                self.assertEqual(player.brawler_id, 0)
                self.assertEqual(player.starpower, 0)
                self.assertEqual(player.gadget, 0)
                self.assertEqual(socket.sent, [])

    def test_starpower_setting_keeps_the_selected_brawler(self):
        player = self.make_room_player()
        socket = RecordingSocket()

        message = self.make_message(player, socket, 23, 77)
        with self.patched():
            message.process()

        self.assertEqual(player.brawler_id, 0)
        self.assertEqual(player.starpower, 77)
        self.assertEqual(player.gadget, 255)
        self.assertEqual(socket.ids(), [24124])


if __name__ == "__main__":
    unittest.main()
