import unittest

from Database.DatabaseManager import DataBase
from Packets.Commands.Client.LogicSetPlayerNameColorCommand import (
    LogicSetPlayerNameColorCommand,
)
from Packets.Commands.Client.LogicRemoveNewTagBrawler import LogicRemoveNewTagBrawler
from Packets.Commands.Client.LogicUpgradeBrawler import Upgrade_Brawler
from Utils.Writer import Writer
from tests.test_database import DatabaseTestCase


class RecordingSocket:
    def __init__(self):
        self.sent = []

    def send(self, data):
        self.sent.append(data)
        return len(data)


def command_payload(*values):
    """Payload layout shared by simple home commands: 5 header vints + value."""
    writer = Writer(None)
    for value in values:
        writer.writeVint(value)
    return writer.buffer


class CommandHandlerTestCase(DatabaseTestCase):
    def make_account(self):
        player = self.make_player(token="test-token-alice", name="Alice")
        DataBase.createAccount(self.holder(player))
        return player

    def reload(self):
        player = self.make_player(token="test-token-alice")
        DataBase.loadAccount(self.holder(player))
        return player


class UpgradeBrawlerTests(CommandHandlerTestCase):
    def make_message(self, player, brawler_id):
        socket = RecordingSocket()
        message = Upgrade_Brawler(
            socket, player, command_payload(0, 0, 0, 0, 0, brawler_id)
        )
        message.decode()
        return message, socket

    def test_known_brawler_level_is_incremented_and_persisted(self):
        player = self.make_account()
        player.Brawler_level["0"] = 3

        message, _socket = self.make_message(player, 0)
        message.process()

        self.assertEqual(player.Brawler_level["0"], 4)
        self.assertEqual(self.reload().Brawler_level["0"], 4)

    def test_unknown_brawler_is_ignored(self):
        player = self.make_account()
        before = dict(player.Brawler_level)

        for brawler_id in (999, -1):
            with self.subTest(brawler_id=brawler_id):
                message, _socket = self.make_message(player, brawler_id)
                message.process()

        self.assertEqual(player.Brawler_level, before)
        self.assertEqual(self.reload().Brawler_level, before)


class RemoveNewTagTests(CommandHandlerTestCase):
    def make_message(self, player, brawler_id):
        socket = RecordingSocket()
        message = LogicRemoveNewTagBrawler(
            socket, player, command_payload(0, 0, 0, 0, 0, brawler_id)
        )
        message.decode()
        return message, socket

    def test_new_tag_of_a_known_brawler_is_cleared(self):
        player = self.make_account()
        player.Brawler_newTag["0"] = 1

        message, _socket = self.make_message(player, 0)
        message.process()

        self.assertEqual(player.Brawler_newTag["0"], 0)
        self.assertEqual(self.reload().Brawler_newTag["0"], 0)

    def test_unknown_brawler_is_ignored(self):
        player = self.make_account()
        before = dict(player.Brawler_newTag)

        for brawler_id in (999, -1):
            with self.subTest(brawler_id=brawler_id):
                message, _socket = self.make_message(player, brawler_id)
                message.process()

        self.assertEqual(player.Brawler_newTag, before)
        self.assertEqual(self.reload().Brawler_newTag, before)

    def test_already_cleared_tag_stays_cleared(self):
        player = self.make_account()
        player.Brawler_newTag["0"] = 0
        DataBase.replaceValue(self.holder(player), "brawlerNewTag", player.Brawler_newTag)

        message, _socket = self.make_message(player, 0)
        message.process()

        self.assertEqual(player.Brawler_newTag["0"], 0)
        self.assertEqual(self.reload().Brawler_newTag["0"], 0)


class NameColorCommandTests(CommandHandlerTestCase):
    def test_name_color_is_applied_and_persisted(self):
        player = self.make_account()
        socket = RecordingSocket()
        message = LogicSetPlayerNameColorCommand(
            socket, player, command_payload(0, 0, 0, 0, 0, 5)
        )
        message.decode()
        message.process()

        self.assertEqual(player.name_color, 5)
        self.assertEqual(self.reload().name_color, 5)
        self.assertEqual(socket.sent, [])


if __name__ == "__main__":
    unittest.main()
