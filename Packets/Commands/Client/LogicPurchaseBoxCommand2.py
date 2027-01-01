from Database.DatabaseManager import DataBase
from Packets.Commands.Server.LogicBoxDataCommand import LogicBoxDataCommand
from Packets.Messages.Server.OutOfSyncMessage import OutOfSyncMessage

from Utils.Reader import BSMessageReader

class LogicPurchaseBoxCommand2(BSMessageReader):
    def __init__(self, client, player, initial_bytes):
        super().__init__(initial_bytes)
        self.player = player
        self.client = client

    def decode(self):
        self.read_Vint()
        self.read_Vint()
        self.read_Vint()
        self.read_Vint()
        self.player.box_id = self.read_Vint()


    def process(self):
        """Charge for the selected box once, then let the encoder roll rewards."""
        box_id = self.player.box_id
        if box_id == 5:
            self.player.brawl_boxes -= 100
            DataBase.replaceValue(self, 'brawlBoxes', self.player.brawl_boxes)
        elif box_id == 4:
            self.player.big_boxes -= 10
            DataBase.replaceValue(self, 'bigBoxes', self.player.big_boxes)
        elif box_id == 3:
            self.player.gems -= 80
            DataBase.replaceValue(self, 'gems', self.player.gems)
        elif box_id in (1, 2):
            self.player.gems -= 30
            DataBase.replaceValue(self, 'gems', self.player.gems)
        elif box_id == 6:
            self.player.trophy_road += 1
            DataBase.replaceValue(self, 'leagueReward', self.player.trophy_road)
        else:
            OutOfSyncMessage(self.client, self.player, 'Unknown box id').send()
            return

        LogicBoxDataCommand(self.client, self.player).send()
