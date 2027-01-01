from Database.DatabaseManager import DataBase

from Utils.Reader import BSMessageReader
from Files.CsvLogic.Cards import Cards

class LogicSelectSkinCommand(BSMessageReader):
    def __init__(self, client, player, initial_bytes):
        super().__init__(initial_bytes)
        self.player = player
        self.client = client

    def decode(self):
        self.read_Vint()
        self.read_Vint()
        self.read_Vint()
        self.read_Vint()
        self.read_Vint()
        self.skin_id = self.read_Vint()
        self.read_Vint()
        self.read_Vint()
        self.read_Vint()
        self.read_Vint()
        self.read_Vint()
        self.read_Vint()
        self.brawler_id = self.read_Vint()


    def process(self):
        key = str(self.brawler_id)
        if key not in self.player.brawlers_skins:
            return

        self.player.skin_id = self.skin_id
        self.player.brawler_id = self.brawler_id
        DataBase.replaceValue(self, 'skinID', self.player.skin_id)
        self.player.brawlers_skins[key] = self.player.skin_id
        DataBase.replaceValue(self, 'brawlersSkins', self.player.brawlers_skins)

        starpower = Cards.get_spg_by_brawler_id(self, self.player.brawler_id, 4)
        gadget = Cards.get_spg_by_brawler_id(self, self.player.brawler_id, 5)
        if starpower is not None:
            self.player.starpower = starpower
            DataBase.replaceValue(self, 'starpower', self.player.starpower)
        if gadget is not None:
            self.player.gadget = gadget
            DataBase.replaceValue(self, 'gadget', self.player.gadget)

        DataBase.replaceValue(self, 'brawlerID', self.player.brawler_id)
