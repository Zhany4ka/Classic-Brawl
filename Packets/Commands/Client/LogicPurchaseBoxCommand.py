from Database.DatabaseManager import DataBase
from Packets.Commands.Client.LogicPurchaseBoxCommand2 import LogicPurchaseBoxCommand2

from Utils.Reader import BSMessageReader

class LogicPurchaseBoxCommand(BSMessageReader):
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
        # Both box-purchase commands share the same payload and price table.
        LogicPurchaseBoxCommand2.process(self)
