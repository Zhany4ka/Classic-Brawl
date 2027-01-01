import unittest
from contextlib import ExitStack
from unittest import mock

import Packets.Commands.Server.LogicBoxDataCommand as box_module
from Database.DatabaseManager import DataBase
from Files.CsvLogic.Cards import Cards
from Logic.Shop import Shop
from Packets.Commands.Client.LogicPurchaseBoxCommand import LogicPurchaseBoxCommand
from Packets.Commands.Client.LogicPurchaseBoxCommand2 import LogicPurchaseBoxCommand2
from Packets.Commands.Client.LogicPurchaseOfferCommand import LogicPurchaseOfferCommand
from Packets.Commands.Client.LogicPurchaseHeroLvlUpMaterialCommand import (
    LogicPurchaseHeroLvlUpMaterialCommand,
)
from Packets.Commands.Client.LogicSetPlayerNameColorCommand import (
    LogicSetPlayerNameColorCommand,
)
from Packets.Commands.Client.LogicSelectSkinCommand import LogicSelectSkinCommand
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

    def ids(self):
        return [int.from_bytes(frame[:2], "big") for frame in self.sent]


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


class GoldPurchaseTests(CommandHandlerTestCase):
    def make_message(self, player, pack_index):
        socket = RecordingSocket()
        message = LogicPurchaseHeroLvlUpMaterialCommand(
            socket, player, command_payload(0, 0, 0, 0, pack_index)
        )
        message.decode()
        return message, socket

    def test_known_pack_adds_gold_and_spends_gems(self):
        player = self.make_account()
        player.gold = 100
        player.gems = 50
        DataBase.replaceValue(self.holder(player), "gold", 100)
        DataBase.replaceValue(self.holder(player), "gems", 50)

        message, _socket = self.make_message(player, 0)
        message.process()

        self.assertEqual(player.gold, 100 + Shop.gold[0]["Amount"])
        self.assertEqual(player.gems, 50 - Shop.gold[0]["Cost"])
        loaded = self.reload()
        self.assertEqual(loaded.gold, player.gold)
        self.assertEqual(loaded.gems, player.gems)

    def test_unknown_pack_index_changes_nothing(self):
        player = self.make_account()
        player.gold = 100
        player.gems = 50
        DataBase.replaceValue(self.holder(player), "gold", 100)
        DataBase.replaceValue(self.holder(player), "gems", 50)

        for pack_index in (len(Shop.gold), -1, 999):
            with self.subTest(pack_index=pack_index):
                message, socket = self.make_message(player, pack_index)
                message.process()
                self.assertEqual((player.gold, player.gems), (100, 50))
                self.assertEqual(socket.sent, [])

        loaded = self.reload()
        self.assertEqual((loaded.gold, loaded.gems), (100, 50))


class OfferPurchaseTests(CommandHandlerTestCase):
    def make_message(self, player, offer_index):
        socket = RecordingSocket()
        message = LogicPurchaseOfferCommand(
            socket, player, command_payload(0, 0, 0, 0, offer_index)
        )
        message.decode()
        return message, socket

    def test_unknown_offer_is_reported_without_charging(self):
        player = self.make_account()
        player.gems = 500
        player.star_points = 500
        DataBase.replaceValue(self.holder(player), "gems", 500)
        DataBase.replaceValue(self.holder(player), "starpoints", 500)

        for offer_index in (len(Shop.offers), -1, 999):
            with self.subTest(offer_index=offer_index):
                message, socket = self.make_message(player, offer_index)
                message.process()
                self.assertEqual(
                    [int.from_bytes(frame[:2], "big") for frame in socket.sent],
                    [24104],
                )
                self.assertEqual((player.gems, player.star_points), (500, 500))

        loaded = self.reload()
        self.assertEqual((loaded.gems, loaded.star_points), (500, 500))


def select_skin_payload(skin_id, brawler_id):
    return command_payload(0, 0, 0, 0, 0, skin_id, 0, 0, 0, 0, 0, 0, brawler_id)


class SelectSkinTests(CommandHandlerTestCase):
    def make_message(self, player, skin_id=29, brawler_id=1):
        socket = RecordingSocket()
        message = LogicSelectSkinCommand(
            socket, player, select_skin_payload(skin_id, brawler_id)
        )
        message.decode()
        return message, socket

    def patch_cards(self, values):
        return mock.patch.object(
            Cards,
            "get_spg_by_brawler_id",
            side_effect=lambda _reader, brawler_id, kind: values.get((brawler_id, kind)),
        )

    def test_selected_skin_and_brawler_cards_are_persisted(self):
        player = self.make_account()

        message, _socket = self.make_message(player, skin_id=29, brawler_id=1)
        with self.patch_cards({(1, 4): 77, (1, 5): 273}):
            message.process()

        self.assertEqual(player.skin_id, 29)
        self.assertEqual(player.brawler_id, 1)
        self.assertEqual(player.brawlers_skins["1"], 29)
        self.assertEqual(player.starpower, 77)
        self.assertEqual(player.gadget, 273)

        loaded = self.reload()
        self.assertEqual(loaded.skin_id, 29)
        self.assertEqual(loaded.brawler_id, 1)
        self.assertEqual(loaded.brawlers_skins["1"], 29)
        self.assertEqual(loaded.starpower, 77)
        self.assertEqual(loaded.gadget, 273)

    def test_unknown_brawler_leaves_the_selection_unchanged(self):
        player = self.make_account()
        before_skins = dict(player.brawlers_skins)

        message, _socket = self.make_message(player, skin_id=7, brawler_id=999)
        with self.patch_cards({}):
            message.process()

        self.assertEqual(player.brawler_id, 0)
        self.assertEqual(player.skin_id, 0)
        self.assertEqual(player.brawlers_skins, before_skins)
        self.assertEqual(self.reload().brawlers_skins, before_skins)

    def test_missing_card_lookup_keeps_the_previous_selection(self):
        player = self.make_account()
        player.starpower = 5
        player.gadget = 6
        DataBase.replaceValue(self.holder(player), "starpower", 5)
        DataBase.replaceValue(self.holder(player), "gadget", 6)

        message, _socket = self.make_message(player, skin_id=29, brawler_id=1)
        with self.patch_cards({}):
            message.process()

        self.assertEqual(player.brawler_id, 1)
        self.assertEqual(player.starpower, 5)
        self.assertEqual(player.gadget, 6)
        loaded = self.reload()
        self.assertEqual((loaded.starpower, loaded.gadget), (5, 6))


class BoxPurchaseTests(CommandHandlerTestCase):
    def deterministic_reward(self, reward="Nothing"):
        """Force a power-point-only reward so balance checks are exact."""
        stack = ExitStack()
        stack.enter_context(
            mock.patch.object(box_module, "choices", return_value=[reward])
        )
        stack.enter_context(
            mock.patch.object(
                box_module, "choice", side_effect=lambda values: values[0]
            )
        )
        stack.enter_context(mock.patch.object(box_module, "randint", return_value=10))
        return stack

    def make_rich_account(self):
        player = self.make_account()
        values = {
            "gems": ("gems", 500),
            "brawlBoxes": ("brawl_boxes", 250),
            "bigBoxes": ("big_boxes", 20),
            "leagueReward": ("trophy_road", 96),
            "gold": ("gold", 100),
        }
        for field, (attribute, value) in values.items():
            setattr(player, attribute, value)
            DataBase.replaceValue(self.holder(player), field, value)
        return player

    def open_box(self, handler, player, box_id):
        socket = RecordingSocket()
        message = handler(socket, player, command_payload(0, 0, 0, 0, box_id))
        message.decode()
        with self.deterministic_reward():
            message.process()
        return socket

    def test_each_known_box_charges_exactly_once(self):
        cases = (
            (LogicPurchaseBoxCommand2, 5, "brawl_boxes", 150),
            (LogicPurchaseBoxCommand2, 4, "big_boxes", 10),
            (LogicPurchaseBoxCommand2, 3, "gems", 420),
            (LogicPurchaseBoxCommand2, 2, "gems", 470),
            (LogicPurchaseBoxCommand2, 1, "gems", 470),
            (LogicPurchaseBoxCommand, 3, "gems", 420),
        )
        for handler, box_id, attribute, expected in cases:
            with self.subTest(handler=handler.__name__, box_id=box_id):
                player = self.make_rich_account()
                socket = self.open_box(handler, player, box_id)

                self.assertEqual(getattr(player, attribute), expected)
                self.assertEqual(socket.ids(), [24111])
                self.assertEqual(getattr(self.reload(), attribute), expected)

    def test_trophy_road_box_advances_the_reward_tier(self):
        player = self.make_rich_account()

        socket = self.open_box(LogicPurchaseBoxCommand2, player, 6)

        self.assertEqual(player.trophy_road, 97)
        self.assertEqual(socket.ids(), [24111])
        self.assertEqual(self.reload().trophy_road, 97)

    def test_unknown_box_is_rejected_without_charging(self):
        for box_id in (0, 9, -1):
            with self.subTest(box_id=box_id):
                player = self.make_rich_account()
                socket = self.open_box(LogicPurchaseBoxCommand2, player, box_id)

                self.assertEqual(socket.ids(), [24104])
                self.assertEqual(
                    (
                        player.gems,
                        player.brawl_boxes,
                        player.big_boxes,
                        player.trophy_road,
                    ),
                    (500, 250, 20, 96),
                )

    def test_shop_mega_box_offer_charges_only_the_offer_price(self):
        player = self.make_rich_account()
        socket = RecordingSocket()
        message = LogicPurchaseOfferCommand(
            socket, player, command_payload(0, 0, 0, 0, 1)
        )
        message.decode()
        with self.deterministic_reward():
            message.process()

        self.assertEqual(player.gems, 480)
        self.assertEqual(socket.ids(), [24111])
        self.assertEqual(self.reload().gems, 480)

    def test_gold_rewards_accumulate_between_boxes(self):
        player = self.make_rich_account()

        for _ in range(2):
            socket = RecordingSocket()
            message = LogicPurchaseBoxCommand2(
                socket, player, command_payload(0, 0, 0, 0, 5)
            )
            message.decode()
            with self.deterministic_reward():
                message.process()

        self.assertEqual(player.gold, 120)
        self.assertEqual(self.reload().gold, 120)

    def test_opening_a_box_with_no_upgradable_brawlers_still_works(self):
        player = self.make_rich_account()
        player.BrawlersUnlockedState = {
            key: 1 for key in player.BrawlersUnlockedState
        }
        player.Brawler_level = {key: 8 for key in player.Brawler_level}

        socket = self.open_box(LogicPurchaseBoxCommand2, player, 5)

        self.assertEqual(socket.ids(), [24111])
        self.assertEqual(player.gold, 110)

    def test_opening_a_box_with_only_locked_brawlers_unlocks_one(self):
        player = self.make_rich_account()
        player.BrawlersUnlockedState = {
            key: 0 for key in player.BrawlersUnlockedState
        }
        socket = RecordingSocket()
        message = LogicPurchaseBoxCommand2(
            socket, player, command_payload(0, 0, 0, 0, 5)
        )
        message.decode()
        with self.deterministic_reward("Brawler"):
            message.process()

        self.assertEqual(socket.ids(), [24111])
        self.assertEqual(player.BrawlersUnlockedState["0"], 1)
        self.assertEqual(self.reload().BrawlersUnlockedState["0"], 1)


if __name__ == "__main__":
    unittest.main()
