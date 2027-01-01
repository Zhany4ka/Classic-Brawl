from Utils.Writer import Writer
from Database.DatabaseManager import DataBase

class TeamGameroomDataMessage(Writer):

    def __init__(self, client, player):
        super().__init__(client)
        self.id = 24124
        self.player = player
        self.playerCount = 1

    def _member_view(self, member):
        """Return the brawler state shown in the lobby for one member."""
        brawler_id = member.get("brawlerID", 0)
        key = str(brawler_id)
        star_power = self.player.Brawler_starPower.get(key, 0)
        level = self.player.Brawler_level.get(key, 0) + (2 if star_power >= 1 else 1)
        return {
            "brawlerID": brawler_id,
            "trophies": self.player.brawlers_trophies.get(key, 0),
            "trophiesForRank": self.player.brawlers_trophies_in_rank.get(key, 0),
            "level": level,
        }

    def encode(self):
        DataBase.loadGameroom(self)
        if self.player.room_id != 0:
            self.writeVint(1) #mode
            self.writeVint(0)
            self.writeVint(1)
            self.writeVint(0)
            self.writeVint(0)
            self.writeVint(0)
            self.writeVint(0)


            self.writeInt(self.player.room_id)

            self.writeVint(1557129593)
            self.writeVint(0)
            self.writeVint(0)
            self.writeVint(self.player.slot_index)

            self.writeScId(15, self.mapID)               # MapID

            for player,values in self.playersdata.items():
                view = self._member_view(values)
                # Player
                self.writeVint(self.playerCount)
                self.writeVint(self.playersdata[player]["IsHost"])       # Gameroom owner boolean
                self.writeInt(0)                                      # HighID
                self.writeInt(int(self.playersdata[player]["LowID"]))         # LowID

                self.writeScId(16, view["brawlerID"])
                self.writeScId(29, self.player.skin_id)
                self.writeVint(view["trophies"])
                self.writeVint(view["trophiesForRank"])
                self.writeVint(view["level"])

                self.writeVint(3)                                   # Player State | 11: Events, 10: Brawlers, 9: Writing..., 8: Training, 7: Spectactor, 6: Offline, 5: End Combat Screen, 4: Searching, 3: Not Ready, 2: AFK, 1: In Combat, 0: OffLine
                self.writeVint(self.playersdata[player]["Ready"])    # Is ready
                self.writeVint(self.playersdata[player]["Team"])     # Team | 0: Blue, 1: Red
                self.writeVint(0)
                self.writeVint(2)

                self.writeString(self.playersdata[player]["name"])                  # Player name
                self.writeVint(100)
                self.writeVint(28000000 + self.playersdata[player]["profileIcon"])  # Player icon
                self.writeVint(43000000 + self.playersdata[player]["namecolor"])    # Player name color
                
                if self.useGadget:
                    self.writeScId(23, self.playersdata[player]["starpower"])       # Starpower
                    self.writeScId(23, self.playersdata[player]["gadget"])          # Gadget
                else:
                    self.writeScId(23, self.playersdata[player]["starpower"])       # Starpower
                    self.writeVint(0)                                            # Gadget

            self.writeVint(0)
            self.writeVint(0)
            self.writeVint(0)
            if self.useGadget:
                self.writeVint(6)
            else:
                self.writeVint(2)
