import unittest
from types import SimpleNamespace

from Database.DatabaseManager import DataBase
from Logic.Device import Device
from Logic.Player import Players
from Packets.Messages.Client.Friend.AskForFriendSuggestionsMessage import (
    AskForFriendSuggestionsMessage,
)
from Packets.Messages.Server.Home.PlayerProfileMessage import PlayerProfileMessage
from tests.test_database import DatabaseTestCase


class RecordingSocket:
    def __init__(self):
        self.sent = []

    def send(self, data):
        self.sent.append(data)
        return len(data)

    def ids(self):
        return [int.from_bytes(frame[:2], "big") for frame in self.sent]


class SocialTestCase(DatabaseTestCase):
    def make_account(self, name="Alice", token="test-token-alice", low_id=123456789):
        player = self.make_player(token=token, name=name, low_id=low_id)
        DataBase.createAccount(self.holder(player))
        return player

    def make_club(self, player, club_id=555, name="Test Club"):
        holder = SimpleNamespace(
            player=player,
            clubName=name,
            clubdescription="A club for tests",
            clubbadgeID=1,
            clubtype=1,
            clubtrophiesneeded=0,
            clubfriendlyfamily=0,
        )
        DataBase.createClub(holder, club_id)


class ProfileTests(SocialTestCase):
    def profile(self, viewer, low_id):
        socket = RecordingSocket()
        players = DataBase.getAllPlayers(DataBase())
        PlayerProfileMessage(socket, viewer, 0, low_id, players).send()
        return socket

    def test_profile_of_a_member_shows_the_club(self):
        alice = self.make_account()
        self.make_club(alice, name="Test Club")
        DataBase.replaceValue(self.holder(alice), "clubID", 555)

        socket = self.profile(Players(Device(None)), alice.low_id)

        self.assertEqual(socket.ids(), [24113])
        self.assertIn(b"Test Club", socket.sent[0])
        self.assertIn(b"Alice", socket.sent[0])

    def test_profile_with_a_stale_club_reference_still_renders(self):
        alice = self.make_account()
        DataBase.replaceValue(self.holder(alice), "clubID", 555)

        socket = self.profile(Players(Device(None)), alice.low_id)

        self.assertEqual(socket.ids(), [24113])
        self.assertIn(b"Alice", socket.sent[0])
        self.assertNotIn(b"Test Club", socket.sent[0])


class FriendSuggestionTests(SocialTestCase):
    def suggestions(self, viewer):
        socket = RecordingSocket()
        message = AskForFriendSuggestionsMessage(socket, viewer, b"")
        message.decode()
        message.process()
        return socket

    def make_viewer(self):
        viewer = self.make_player(token="test-token-bob", name="Bob", low_id=222333444)
        DataBase.createAccount(self.holder(viewer))
        return viewer

    def test_suggestions_render_players_with_stale_club_references(self):
        alice = self.make_account()
        DataBase.replaceValue(self.holder(alice), "clubID", 555)
        viewer = self.make_viewer()

        socket = self.suggestions(viewer)

        self.assertEqual(socket.ids(), [20199])
        self.assertIn(b"Alice", socket.sent[0])
        self.assertIn(b"Bob", socket.sent[0])

    def test_suggestions_include_existing_club_names(self):
        alice = self.make_account()
        self.make_club(alice, name="Test Club")
        DataBase.replaceValue(self.holder(alice), "clubID", 555)
        viewer = self.make_viewer()

        socket = self.suggestions(viewer)

        self.assertEqual(socket.ids(), [20199])
        self.assertIn(b"Test Club", socket.sent[0])


if __name__ == "__main__":
    unittest.main()
