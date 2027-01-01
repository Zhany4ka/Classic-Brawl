import unittest

from Database.DatabaseManager import DataBase
from Logic.Player import Players
from Packets.Messages.Client.Login.ClientHelloMessage import ClientHelloMessage
from Packets.Messages.Client.SetNameMessage import SetNameMessage
from Utils.Writer import Writer
from tests.test_database import DatabaseTestCase


class FakeSocket:
    def __init__(self):
        self.sent = []

    def send(self, data):
        self.sent.append(data)
        return len(data)


def name_payload(name, state=0):
    writer = Writer(None)
    writer.writeString(name)
    writer.writeVint(state)
    return writer.buffer


def response_id(socket):
    return int.from_bytes(socket.sent[0][:2], "big")


class SetNameMessageTests(DatabaseTestCase):
    def make_message(self, player, name, state=0):
        socket = FakeSocket()
        message = SetNameMessage(socket, player, name_payload(name, state))
        message.decode()
        return message, socket

    def test_valid_name_is_applied_and_persisted(self):
        player = self.make_player(token="test-token-alice", name="Guest")
        DataBase.createAccount(self.holder(player))

        message, socket = self.make_message(player, "Alice", state=3)
        message.process()

        self.assertEqual(player.name, "Alice")
        self.assertEqual(len(socket.sent), 1)
        self.assertEqual(response_id(socket), 24111)

        reloaded = self.make_player(token="test-token-alice", name="Guest")
        DataBase.loadAccount(self.holder(reloaded))
        self.assertEqual(reloaded.name, "Alice")

    def test_short_name_is_rejected(self):
        player = self.make_player()
        player.name = "Guest"
        message, socket = self.make_message(player, "A")
        message.process()
        self.assertEqual(player.name, "Guest")
        self.assertEqual(response_id(socket), 20205)

    def test_long_name_is_rejected(self):
        player = self.make_player()
        player.name = "Guest"
        message, socket = self.make_message(player, "x" * 21)
        message.process()
        self.assertEqual(player.name, "Guest")
        self.assertEqual(response_id(socket), 20205)

    def test_empty_name_is_rejected(self):
        player = self.make_player()
        player.name = "Guest"
        message, socket = self.make_message(player, "")
        message.process()
        self.assertEqual(player.name, "Guest")
        self.assertEqual(response_id(socket), 20205)

    def test_whitespace_only_name_is_rejected(self):
        player = self.make_player()
        player.name = "Guest"
        message, socket = self.make_message(player, "   ")
        message.process()
        self.assertEqual(player.name, "Guest")
        self.assertEqual(response_id(socket), 20205)

    def test_control_characters_are_rejected(self):
        player = self.make_player()
        player.name = "Guest"
        message, socket = self.make_message(player, "Al\nice")
        message.process()
        self.assertEqual(player.name, "Guest")
        self.assertEqual(response_id(socket), 20205)

    def test_name_with_internal_space_is_accepted(self):
        player = self.make_player(token="test-token-space", name="Guest")
        DataBase.createAccount(self.holder(player))
        message, socket = self.make_message(player, "Al Ice")
        message.process()
        self.assertEqual(player.name, "Al Ice")
        self.assertEqual(response_id(socket), 24111)

    def test_minimum_and_maximum_lengths_are_accepted(self):
        for name in ("Al", "x" * 20):
            with self.subTest(length=len(name)):
                player = self.make_player(
                    token="test-token-" + str(len(name)), name="Guest"
                )
                DataBase.createAccount(self.holder(player))
                message, socket = self.make_message(player, name)
                message.process()
                self.assertEqual(player.name, name)
                self.assertEqual(response_id(socket), 24111)


class ClientHelloTests(unittest.TestCase):
    def test_unsupported_client_gets_login_failed(self):
        from Logic.Device import Device

        player = Players(Device(None))
        socket = FakeSocket()
        message = ClientHelloMessage(socket, player, b"")
        message.decode()
        message.process()

        self.assertEqual(player.err_code, 8)
        self.assertEqual(len(socket.sent), 1)
        self.assertEqual(response_id(socket), 20103)


if __name__ == "__main__":
    unittest.main()
