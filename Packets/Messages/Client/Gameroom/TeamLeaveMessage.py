from Database.DatabaseManager import DataBase
from Packets.Messages.Server.Gameroom.TeamLeftMessage import TeamLeftMessage

from Utils.Reader import BSMessageReader


class TeamLeaveMessage(BSMessageReader):
    def __init__(self, client, player, initial_bytes):
        super().__init__(initial_bytes)
        self.player = player
        self.client = client

    def decode(self):
        pass

    def process(self):
        if self.player.room_id == 0:
            return

        TeamLeftMessage(self.client, self.player).sendWithLowID(self.player.low_id)
        DataBase.replaceGameroomValue(self, str(self.player.room_id), self.player.low_id, "removePlayer")
        self.player.room_id = 0
        DataBase.replaceValue(self, 'roomID', 0)
