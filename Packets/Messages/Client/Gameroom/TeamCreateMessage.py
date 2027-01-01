from Packets.Messages.Server.Gameroom.TeamGameroomDataMessage import TeamGameroomDataMessage
from Logic.EventSlots import EventSlots
from Database.DatabaseManager import DataBase
import random

from Utils.Reader import BSMessageReader


class TeamCreateMessage(BSMessageReader):
    def __init__(self, client, player, initial_bytes):
        super().__init__(initial_bytes)
        self.player = player
        self.client = client

    def decode(self):
        self.mapSlot = self.read_Vint()
        self.player.map_id = self.read_Vint()
        self.roomType = self.read_Vint()

        if self.player.map_id == -64 or not 1 <= self.mapSlot <= len(EventSlots.maps):
            # -64 asks for a random map; an unknown slot also falls back to the
            # default map instead of indexing every map or wrapping to the last.
            self.mapSlot = 0
            self.player.map_id = 7
        else:
            self.player.map_id = EventSlots.maps[self.mapSlot - 1]['ID']

    def process(self):
        if self.player.room_id != 0:
            DataBase.replaceGameroomValue(
                self, str(self.player.room_id), self.player.low_id, "removePlayer"
            )
        self.player.room_id = random.randint(0, 2147483647)
        DataBase.replaceValue(self, 'roomID', self.player.room_id)

        DataBase.createGameroomDB(self)
        TeamGameroomDataMessage(self.client, self.player).send()
