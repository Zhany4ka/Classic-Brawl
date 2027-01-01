from Packets.Messages.Server.Alliance.Events.AllianceRoleChangedOKMessage import AllianceRoleChangedOKMessage
from Packets.Messages.Server.OutOfSyncMessage import OutOfSyncMessage
from Utils.Helpers import Helpers
from Database.DatabaseManager import DataBase
from random import choice
from string import ascii_uppercase
import json

from Utils.Reader import BSMessageReader


class Promote_Alliance_Member_Message(BSMessageReader):
    def __init__(self, client, player, initial_bytes):
        super().__init__(initial_bytes)
        self.player = player
        self.client = client

    def decode(self):
        self.TargetHighID = self.read_int()
        self.TargetLowID = self.read_int()
        self.TargetedRole = self.read_Vint()

    def process(self):
        if self.player.club_low_id == 0:
            return
        if not DataBase.loadClub(self, self.player.club_low_id):
            return
        if self.TargetLowID not in self.plrids:
            OutOfSyncMessage(self.client, self.player, 'Player is not in this club').send()
            return
        if self.TargetedRole not in (1, 2, 3, 4):
            OutOfSyncMessage(self.client, self.player, 'Unknown club role').send()
            return

        # Replacing value
        if not DataBase.replaceOtherValue(self, self.TargetLowID, 'clubRole', self.TargetedRole):
            OutOfSyncMessage(self.client, self.player, 'Player account not found').send()
            return
        
        # Sending confirmation and updated data
        AllianceRoleChangedOKMessage(self.client, self.player).send()
