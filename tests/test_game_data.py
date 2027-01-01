import unittest

from Logic.Boxes import Boxes
from Logic.EventSlots import EventSlots
from Logic.Shop import Shop
from Utils.Reader import BSMessageReader
from Utils.Writer import Writer


class ShopDataTests(unittest.TestCase):
    REQUIRED_OFFER_KEYS = {
        "ID",
        "OfferTitle",
        "Cost",
        "Multiplier",
        "BrawlerID",
        "SkinID",
        "ShopType",
        "ShopDisplay",
        "Timer",
    }

    def test_every_offer_has_all_fields(self):
        self.assertTrue(Shop.offers)
        for offer in Shop.offers:
            with self.subTest(title=offer.get("OfferTitle")):
                self.assertTrue(self.REQUIRED_OFFER_KEYS <= set(offer))
                self.assertGreater(offer["Cost"], 0)
                self.assertGreater(offer["Timer"], 0)
                self.assertTrue(offer["OfferTitle"])

    def test_gold_tiers_are_ordered(self):
        costs = [tier["Cost"] for tier in Shop.gold]
        amounts = [tier["Amount"] for tier in Shop.gold]
        self.assertEqual(costs, sorted(costs))
        self.assertEqual(amounts, sorted(amounts))
        self.assertEqual(len(costs), len(set(costs)))

    def test_box_offers_have_positive_cost_and_multiplier(self):
        self.assertTrue(Shop.boxes)
        for box in Shop.boxes:
            with self.subTest(name=box["Name"]):
                self.assertGreater(box["Cost"], 0)
                self.assertGreater(box["Multiplier"], 0)

    def test_token_doubler_definition(self):
        self.assertGreater(Shop.token_doubler["Cost"], 0)
        self.assertGreater(Shop.token_doubler["Amount"], 0)

    def test_shop_encoder_starts_with_offer_count(self):
        writer = Writer(None)
        Shop.EncodeShopOffers(writer)
        reader = BSMessageReader(writer.buffer)
        self.assertEqual(reader.read_Vint(), len(Shop.offers))


class BoxesDataTests(unittest.TestCase):
    REWARD_KEYS = {
        "Name",
        "NewCharPosition",
        "MaxUpgradePoints",
        "Coins",
        "UpgradePoints",
        "Gems",
        "Tickets",
        "TokensDoubler",
    }

    def test_every_box_has_required_reward_ranges(self):
        self.assertTrue(Boxes.boxes)
        for box in Boxes.boxes:
            with self.subTest(name=box["Name"]):
                self.assertTrue(self.REWARD_KEYS <= set(box))
                for key in ("Coins", "UpgradePoints", "Gems", "Tickets", "TokensDoubler"):
                    values = box[key]
                    self.assertTrue(values)
                    self.assertEqual(values, sorted(values))
                self.assertGreater(box["MaxUpgradePoints"], 0)

    def test_shop_boxes_declare_a_positive_price(self):
        priced = [box for box in Boxes.boxes if box["Name"] in ("Shop Big Box", "Mega Box")]
        self.assertEqual(len(priced), 2)
        for box in priced:
            self.assertGreater(box["Price"], 0)

    def test_reward_ids_are_complete_and_unique(self):
        ids = [entry["ID"] for entry in Boxes.reward_id]
        self.assertEqual(ids, list(range(1, 11)))
        self.assertEqual(len(ids), len(set(entry["Name"] for entry in Boxes.reward_id)))


class EventSlotsDataTests(unittest.TestCase):
    def test_timer_is_positive(self):
        self.assertGreater(EventSlots.Timer, 0)

    def test_maps_have_unique_ids_and_required_fields(self):
        ids = [slot["ID"] for slot in EventSlots.maps]
        self.assertEqual(len(ids), len(set(ids)))
        for slot in EventSlots.maps:
            with self.subTest(id=slot["ID"]):
                self.assertEqual(
                    set(slot), {"ID", "Status", "Ended", "Modifier", "Tokens"}
                )
                self.assertIsInstance(slot["Ended"], bool)
                self.assertGreater(slot["Tokens"], 0)
                self.assertIn(slot["Status"], (1, 2, 3))


if __name__ == "__main__":
    unittest.main()
