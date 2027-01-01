from Logic.Player import Players, build_brawlers_unlocked_state
from tinydb import TinyDB, Query


# Stored field name -> attribute on the player instance. Keeping the mapping in
# one place lets newly added fields load from older accounts (missing keys keep
# the current value instead of raising KeyError).
ACCOUNT_FIELDS = (
    ("name", "name"),
    ("lowID", "low_id"),
    ("isFBLinked", "IsFacebookLinked"),
    ("facebookID", "FacebookID"),
    ("clubID", "club_low_id"),
    ("clubRole", "club_role"),
    ("tutorial", "tutorial"),
    ("leagueReward", "trophy_road"),
    ("playerExp", "player_experience"),
    ("cappedExp", "collected_experience"),
    ("soloWins", "solo_wins"),
    ("duoWins", "duo_wins"),
    ("3vs3Wins", "ThreeVSThree_wins"),
    ("gems", "gems"),
    ("gold", "gold"),
    ("starpoints", "star_points"),
    ("tickets", "tickets"),
    ("tokensdoubler", "tokensdoubler"),
    ("availableTokens", "battle_tokens"),
    ("brawlerID", "brawler_id"),
    ("skinID", "skin_id"),
    ("profileIcon", "profile_icon"),
    ("brawlBoxes", "brawl_boxes"),
    ("bigBoxes", "big_boxes"),
    ("brawlersSkins", "brawlers_skins"),
    ("namecolor", "name_color"),
    ("gadget", "gadget"),
    ("starpower", "starpower"),
    ("DoNotDistrub", "DoNotDistrubMessage"),
    ("roomID", "room_id"),
    ("brawlersTrophiesForRank", "brawlers_trophies_in_rank"),
    ("brawlersUpgradePoints", "brawlers_upgradium"),
    ("brawlerPowerLevel", "Brawler_level"),
    ("brawlerStarPower", "Brawler_starPower"),
    ("brawlerNewTag", "Brawler_newTag"),
    ("brawlersTrophies", "brawlers_trophies"),
)


class DataBase:


    def loadAccount(self):
        db = TinyDB('Database/Player/data.db')
        query = Query()
        user_data = db.search(query.token == str(self.player.token))
        if not user_data:
            return
        info = user_data[0].get("info")
        if not isinstance(info, dict):
            return

        self.player.account_loaded = True
        for stored_name, attribute in ACCOUNT_FIELDS:
            if stored_name in info:
                setattr(self.player, attribute, info[stored_name])

        if self.player.UnlockType == "Off" and "UnlockedBrawlers" in info:
            self.player.BrawlersUnlockedState = info["UnlockedBrawlers"]

        self.player.trophies = sum(self.player.brawlers_trophies.values())
        DataBase.replaceValue(self, 'trophies', self.player.trophies)

        stored_highest = info.get("highesttrophies", 0)
        self.player.highest_trophies = max(stored_highest, self.player.trophies)
        DataBase.replaceValue(self, 'highesttrophies', self.player.highest_trophies)

    def createAccount(self):
        if self.player.UnlockType == "Off":
            self.player.BrawlersUnlockedState = Players.CreateNewBrawlersList()
        else:
            self.player.BrawlersUnlockedState = build_brawlers_unlocked_state(
                Players.UnlockType, Players.BrawlersDict, Players.brawlers_id
            )
        db = TinyDB('Database/Player/data.db')

        data = {
            "token": str(self.player.token),

            "info":
                {
                    "name": self.player.name,
                    "lowID": self.player.low_id,
                    "clubID": 0,
                    "clubRole": 0,
                    "isFBLinked": 0,
                    "facebookID": self.player.FacebookID,
                    "tutorial": self.player.tutorial,
                    "leagueReward": self.player.trophy_road,
                    "playerExp": self.player.player_experience,
                    "cappedExp": self.player.collected_experience,
                    "soloWins": self.player.solo_wins,
                    "duoWins": self.player.duo_wins,
                    "3vs3Wins": self.player.ThreeVSThree_wins,
                    "gems": self.player.gems,
                    "gold": self.player.gold,
                    "starpoints": self.player.star_points,
                    "tokensdoubler": self.player.tokensdoubler,
                    "availableTokens": self.player.battle_tokens,
                    "tickets": self.player.tickets,
                    "brawlerID": 0,
                    "skinID": 0,
                    "trophies": self.player.trophies,
                    "highesttrophies": self.player.trophies,
                    "profileIcon": 0,
                    "namecolor": self.player.name_color,
                    "brawlBoxes": self.player.brawl_boxes,
                    "bigBoxes": self.player.big_boxes,
                    "gadget": 255,
                    "starpower": 76,
                    "DoNotDistrub": 0,
                    "roomID": 0,
                    "brawlersSkins": self.player.brawlers_skins,
                    "brawlersTrophies": self.player.brawlers_trophies,
                    "brawlersTrophiesForRank": self.player.brawlers_trophies_in_rank,
                    "brawlersUpgradePoints": self.player.brawlers_upgradium,
                    "brawlerPowerLevel": self.player.Brawler_level,
                    "brawlerStarPower": self.player.Brawler_starPower,
                    "brawlerNewTag": self.player.Brawler_newTag,
                    "UnlockedBrawlers": self.player.BrawlersUnlockedState
                }
        }

        db.insert(data)
        self.player.account_loaded = True

    def getAllPlayers(self):
        db = TinyDB('Database/Player/data.db')
        return [
            account["info"]
            for account in db.all()
            if isinstance(account.get("info"), dict)
        ]

    def getSpecifiedValue(self, value_name):
        db = TinyDB('Database/Player/data.db')
        query = Query()

        data = db.search(query.token == str(self.player.token))
        if not data or not isinstance(data[0].get('info'), dict):
            self.requested_val = None
        else:
            self.requested_val = data[0]['info'].get(value_name)


    def replaceValue(self, value_name, new_value):
        db = TinyDB('Database/Player/data.db')
        query = Query()
        data = db.search(query.token == str(self.player.token))
        if not data or not isinstance(data[0].get('info'), dict):
            return False
        user_data = data[0]
        user_data["info"][str(value_name)] = new_value
        db.update(user_data, query.token == str(self.player.token))
        return True

    def replaceOtherValue(self, low_id, value_name, new_value):
        """Update a stored field on another account selected by its low id."""
        try:
            wanted_id = int(low_id)
        except (TypeError, ValueError):
            return False
        db = TinyDB('Database/Player/data.db')
        query = Query()
        for user_data in db.all():
            info = user_data.get("info")
            if isinstance(info, dict) and info.get("lowID") == wanted_id:
                info[str(value_name)] = new_value
                db.update(user_data, query.info.lowID == wanted_id)
                return True
        return False


    # Gameroom
    def createGameroomDB(self):
        db = TinyDB('Database/Gameroom/gameroom.db')
        data = { 
            "room_id": self.player.room_id,
            "info": {
                "mapID": self.player.map_id,
                "useGadget": 1,
                "PlayerCount": 1,
                self.player.low_id: {
                    "host": 1,
                    "lowID": self.player.low_id,
                    "name": self.player.name,
                    "Team": self.player.team,
                    "Ready": self.player.isReady,
                    "brawlerID": self.player.brawler_id,
                    "starpower": self.player.starpower,
                    "gadget": self.player.gadget,
                    "profileIcon": self.player.profile_icon,
                    "namecolor": self.player.name_color
                }
            }
        }
        db.insert(data)

    def loadGameroom(self):
        db = TinyDB('Database/Gameroom/gameroom.db')
        query = Query()
        gameroom_data = db.search(query.room_id == self.player.room_id)

        self.playersdata = {}
        if gameroom_data:
            self.mapID = gameroom_data[0]["info"]["mapID"]
            self.useGadget = gameroom_data[0]["info"]["useGadget"]
            self.playerCount = gameroom_data[0]["info"]["PlayerCount"]
            for Players,info in gameroom_data[0]["info"].items():
                if Players != "PlayerCount" and Players != "mapID" and Players != "useGadget":
                    self.playersdata[Players] = {}
                    self.playersdata[Players]["IsHost"] = info["host"]
                    self.playersdata[Players]["name"] = info["name"]
                    self.playersdata[Players]["Team"] = info["Team"]
                    self.playersdata[Players]["Ready"] = info["Ready"]
                    self.playersdata[Players]["LowID"] = Players
                    self.playersdata[Players]["profileIcon"] = info["profileIcon"]
                    self.playersdata[Players]["namecolor"] = info["namecolor"]
                    self.playersdata[Players]["brawlerID"] = info["brawlerID"]
                    self.playersdata[Players]["starpower"] = info["starpower"]
                    self.playersdata[Players]["gadget"] = info["gadget"]
        else:
            self.player.room_id = 0
            playerdb = TinyDB('Database/Player/data.db')
            query = Query()
            data = playerdb.search(query.token == str(self.player.token))
            if data and isinstance(data[0].get("info"), dict):
                user_data = data[0]
                user_data["info"]["roomID"] = 0
                playerdb.update(user_data, query.token == str(self.player.token))

    def replaceGameroomValue(self, value_name, new_value, type):
        db = TinyDB('Database/Gameroom/gameroom.db')
        query = Query()
        data = db.search(query.room_id == self.player.room_id)
        if not data:
            return False
        gameroom_data = data[0]
        info = gameroom_data.get("info")
        if not isinstance(info, dict):
            return False

        if type in ("room", "player"):
            info[str(value_name)] = new_value
            db.update(gameroom_data, query.room_id == self.player.room_id)
            return True

        if type == "removePlayer":
            member = info.get(str(new_value))
            if not isinstance(member, dict):
                return False
            if member.get("host") == 1 or info.get("PlayerCount", 1) <= 1:
                db.remove(query.room_id == self.player.room_id)
            else:
                info.pop(str(new_value), None)
                info["PlayerCount"] = max(1, info.get("PlayerCount", 2) - 1)
                db.update(gameroom_data, query.room_id == self.player.room_id)
            return True

        db.remove(query.room_id == self.player.room_id)
        return True
    
    def UpdateGameroomPlayerInfo(self, low_id):
        db = TinyDB('Database/Gameroom/gameroom.db')
        query = Query()
        data = db.search(query.room_id == self.player.room_id)
        if not data or not isinstance(data[0].get("info"), dict):
            return False
        gameroom_data = data[0]
        member = gameroom_data["info"].get(str(low_id))
        if not isinstance(member, dict):
            return False

        member["Team"] = self.player.team
        member["Ready"] = self.player.isReady
        member["brawlerID"] = self.player.brawler_id
        member["starpower"] = self.player.starpower
        member["gadget"] = self.player.gadget
        member["profileIcon"] = self.player.profile_icon
        member["namecolor"] = self.player.name_color

        db.update(gameroom_data, query.room_id == self.player.room_id)
        return True


    def createClub(self, clubid):
        clubdb = TinyDB('Database/Club/club.db')
        chatdb = TinyDB('Database/Club/chat.db')

        data = {
            "clubID": clubid,
            "info": {
                "clubID": clubid,
                "name": self.clubName,                          
                "description": self.clubdescription,
                "region": "RO",
                "badgeID": self.clubbadgeID,
                "type": self.clubtype,
                "trophiesneeded": self.clubtrophiesneeded,
                "friendlyfamily": self.clubfriendlyfamily,
                "trophies": self.player.trophies,
                "members": {
                    "totalmembers": 1,
                    str(self.player.low_id): self.player.name
                }
            }
        }
        clubdb.insert(data)
        msgData = {
            "clubID": clubid,
            "info": {
                "Total": 1,
                "1": {
                    "Event": 2,
                    "Tick": 1,
                    "PlayerID": self.player.low_id,
                    "PlayerName": self.player.name,
                    "PlayerRole": 2,
                    "Message": "Welcome to your new club!"
                }
            }
        }
        chatdb.insert(msgData)

    def CountClub(self, minMembers, maxMembers, clubType, maxListLength):
        db = TinyDB('Database/Club/club.db')
        query = Query()
        self.club_list = []
        self.club_data = []

        self.AllianceCount = 0
        for club in db.all():
            if self.AllianceCount != maxListLength:
                club_id = club['clubID']
                clubInfo = db.search(query.clubID == club_id)[0]['info']
                if clubInfo['members']['totalmembers'] >= minMembers and clubInfo['members']['totalmembers'] < maxMembers and clubInfo['type'] <= clubType:
                    self.club_list.append(club_id)
                    self.club_data.append(clubInfo)
                    self.AllianceCount += 1
            else:
                break
            #if info["members"]["totalmembers"] >= minMembers and info["members"]["totalmembers"] < maxMembers and info["type"] <= clubType and self.AllianceCount <= maxListLength:
            
    
    def loadClub(self, clubid):
        db = TinyDB('Database/Club/club.db')
        query = Query()
        data = db.search(query.clubID == clubid)
        if not data:
            return False
        club_data = data[0]
        self.plrids = []
        self.clubName = club_data["info"]["name"]
        self.clubdescription = club_data["info"]["description"]
        self.clubregion = club_data["info"]["region"]
        self.clubbadgeID = club_data["info"]["badgeID"]
        self.clubtype = club_data["info"]["type"]
        self.clubtrophiesneeded = club_data["info"]["trophiesneeded"]
        self.clubfriendlyfamily = club_data["info"]["friendlyfamily"]
        self.clubtrophies = club_data["info"]["trophies"]
        self.clubmembercount = club_data["info"]["members"]["totalmembers"]
        for plridentifier, data in club_data["info"]["members"].items():
            if plridentifier != "totalmembers":
                self.plrids.append(int(plridentifier))
        return True

    def AddMember(self, AllianceID, PlayerID, PlayerName, Action):
        db = TinyDB('Database/Club/club.db')
        chatdb = TinyDB('Database/Club/chat.db')
        query = Query()
        data = db.search(query.clubID == self.player.club_low_id)
        if not data:
            return False
        data = data[0]

        if Action == 0:
            db.remove(query.clubID == self.player.club_low_id)

            chatdb.remove(query.clubID == self.player.club_low_id)

        elif Action == 1:
            data['info']['members']['totalmembers'] += 1
            data['info']['members'][str(PlayerID)] = PlayerName

            db.update(data, query.clubID == self.player.club_low_id)

        elif Action == 2:
            try:
                data['info']['members']['totalmembers'] -= 1
                data['info']['members'].pop(str(PlayerID))

                db.update(data, query.clubID == self.player.club_low_id)
            except (KeyError, ValueError):
                pass
        return True

    def GetMemberData(self, Low_id):
        # Fall back to a bot profile when the member has no stored account.
        self.lowplrid = 1
        self.plrrole = 2
        self.plrtrophies = 0
        self.plrname = "Bot"
        self.plricon = 1
        self.plrnamecolor = 2
        self.plrexperience = 0
        try:
            wanted_id = int(Low_id)
        except (TypeError, ValueError):
            return
        self.players = DataBase.getAllPlayers(self)
        for profile in self.players:
            if profile['lowID'] == wanted_id:
                self.lowplrid = profile['lowID']
                self.plrrole = profile["clubRole"]
                self.plrtrophies = profile["trophies"]
                self.plrname = profile["name"]
                self.plricon = profile["profileIcon"]
                self.plrnamecolor = profile["namecolor"]
                self.plrexperience = profile["playerExp"]
                break

    def replaceClubValue(self, target, inf1, inf2, inf3, inf4, inf5):
        db = TinyDB('Database/Club/club.db')
        query = Query()
        data = db.search(query.clubID == self.player.club_low_id)
        if not data or not isinstance(data[0].get("info"), dict):
            return False
        club_data = data[0]

        club_data["info"]['description'] = inf1
        club_data["info"]['badgeID'] = inf2
        club_data["info"]['type'] = inf3
        club_data["info"]['trophiesneeded'] = inf4
        club_data["info"]['friendlyfamily'] = inf5

        db.update(club_data, query.clubID == self.player.club_low_id)
        return True

    def GetmsgCount(self, clubID):
        db = TinyDB('Database/Club/chat.db')
        query = Query()
        data = db.search(query.clubID == clubID)
        if not data or not isinstance(data[0].get('info'), dict):
            self.MessageCount = 0
            return 0
        self.MessageCount = data[0]['info'].get('Total', 0)
        return self.MessageCount

    def Addmsg(self, clubID, event, tick, Low_id, name, role, msg):
        db = TinyDB('Database/Club/chat.db')
        query = Query()
        data = db.search(query.clubID == clubID)
        if not data or not isinstance(data[0].get('info'), dict):
            return False
        data = data[0]
        info = data['info']
        total = info.get('Total', 0)
        if total < 1 or str(total) not in info:
            return False

        new_message = {
            "Event": event,
            "Tick": info[str(total)]['Tick'] + 1,
            "PlayerID": Low_id,
            "PlayerName": name,
            "PlayerRole": role,
            "Message": msg,
        }
        info[str(total + 1)] = new_message
        info['Total'] = total + 1
        self.player.message_tick = new_message['Tick']
        db.update(data, query.clubID == clubID)
        return True
