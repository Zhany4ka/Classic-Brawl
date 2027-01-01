import unittest

from Logic.Device import Device
from Logic.Player import Players
from Utils.Settings import DEFAULT_SETTINGS


class PlayerStateTests(unittest.TestCase):
    def test_mutable_state_is_not_shared_between_players(self):
        first = Players(Device(None))
        second = Players(Device(None))

        first.brawlers_trophies["0"] = 999
        first.brawlers_skins["0"] = 7
        first.Brawler_level["0"] = 9
        first.brawlers_spg_unlock["0"] = 1
        first.ClientDict["Clients"] = {"x": object()}

        self.assertNotEqual(second.brawlers_trophies.get("0"), 999)
        self.assertNotEqual(second.brawlers_skins.get("0"), 7)
        self.assertNotEqual(second.Brawler_level.get("0"), 9)
        self.assertEqual(second.brawlers_spg_unlock, {})
        self.assertEqual(second.ClientDict, {})

    def test_unlocked_brawlers_are_copied_per_player(self):
        first = Players(Device(None))
        second = Players(Device(None))
        first.BrawlersUnlockedState["custom"] = 1
        self.assertNotIn("custom", second.BrawlersUnlockedState)

    def test_defaults_are_used_when_config_lacks_optional_values(self):
        player = Players(Device(None))
        self.assertEqual(player.gems, Players.settings["Gems"])
        self.assertEqual(player.gold, Players.settings["Gold"])
        self.assertEqual(player.region, Players.settings["Region"])

    def test_create_new_brawlers_list_unlocks_only_the_tutorial_brawler(self):
        state = Players.CreateNewBrawlersList()
        self.assertEqual(state.get("0"), 1)
        self.assertTrue(all(value == 0 for key, value in state.items() if key != "0"))


if __name__ == "__main__":
    unittest.main()
