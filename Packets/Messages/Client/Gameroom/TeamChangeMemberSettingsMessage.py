from Packets.Messages.Server.Gameroom.TeamGameroomDataMessage import TeamGameroomDataMessage
from Database.DatabaseManager import DataBase
from Files.CsvLogic.Characters import Characters
from Files.CsvLogic.Cards import Cards

from Utils.Reader import BSMessageReader


class TeamChangeMemberSettingsMessage(BSMessageReader):
    def __init__(self, client, player, initial_bytes):
        super().__init__(initial_bytes)
        self.player = player
        self.client = client

    def decode(self):
        self.csv_id = self.read_Vint()
        if self.csv_id == 23:
            self.StarpowerID = self.read_Vint()
        else:
            self.csv_id = self.read_Vint()
            self.BrawlerSkinId = self.read_Vint()

    def process(self):
        if self.player.room_id == 0:
            return
        if self.csv_id == 29:
            brawler_id = Characters.get_brawler_by_skin_id(self, self.BrawlerSkinId)
            if brawler_id is None:
                return
            self.player.brawler_id = brawler_id
            starpower = Cards.get_spg_by_brawler_id(self, self.player.brawler_id, 4)
            gadget = Cards.get_spg_by_brawler_id(self, self.player.brawler_id, 5)
        elif hasattr(self, "StarpowerID"):
            starpower = self.StarpowerID
            gadget = Cards.get_spg_by_brawler_id(self, self.player.brawler_id, 5)
        else:
            return

        if starpower is not None:
            self.player.starpower = starpower
        if gadget is not None:
            self.player.gadget = gadget
        
        DataBase.replaceValue(self, 'starpower', self.player.starpower)
        DataBase.replaceValue(self, 'gadget', self.player.gadget)

        DataBase.UpdateGameroomPlayerInfo(self, self.player.low_id)

        TeamGameroomDataMessage(self.client, self.player).send()
