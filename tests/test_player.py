import unittest

from Logic.Device import Device
from Logic.Player import Players, build_brawlers_unlocked_state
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

    def test_account_loaded_flag_starts_false_for_each_connection(self):
        self.assertFalse(Players(Device(None)).account_loaded)

    def test_do_not_disturb_flag_defaults_to_off(self):
        self.assertEqual(Players(Device(None)).DoNotDistrubMessage, 0)

    def test_create_new_brawlers_list_unlocks_only_the_tutorial_brawler(self):
        state = Players.CreateNewBrawlersList()
        self.assertEqual(state.get("0"), 1)
        self.assertTrue(all(value == 0 for key, value in state.items() if key != "0"))

    def test_all_mode_unlocks_every_known_brawler(self):
        state = build_brawlers_unlocked_state("All", {"shelly": 1}, [0, 1, 2])
        self.assertEqual(state, {"0": 1, "1": 1, "2": 1})

    def test_starter_mode_only_unlocks_starter_ids(self):
        state = build_brawlers_unlocked_state("StarterOnly", {"shelly": 1}, [0, 1, 4, 7])
        self.assertEqual(state, {"0": 1, "1": 1, "4": 0, "7": 1})

    def test_specified_mode_uses_the_name_map(self):
        state = build_brawlers_unlocked_state("SpecifiedOnly", {"shelly": 1, "colt": 0}, [0, 1])
        self.assertEqual(state, {"0": 1, "1": 0})

    def test_specified_mode_skips_index_29_to_match_the_game_id_layout(self):
        names = {f"brawler{i}": 1 for i in range(32)}
        state = build_brawlers_unlocked_state("SpecifiedOnly", names, [])
        self.assertIn("28", state)
        self.assertNotIn("29", state)
        self.assertIn("30", state)
        self.assertIn("32", state)
        self.assertNotIn("33", state)
        self.assertEqual(len(state), 32)

    def test_off_mode_starts_with_an_empty_map(self):
        self.assertEqual(build_brawlers_unlocked_state("Off", {"shelly": 1}, [0, 1]), {})


if __name__ == "__main__":
    unittest.main()
