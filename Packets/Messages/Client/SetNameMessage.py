from Packets.Commands.Server.LogicChangeAvatarNameCommand import LogicChangeAvatarNameCommand
from Packets.Messages.Server.Home.AvatarNameChangeFailedMessage import AvatarNameChangeFailedMessage

from Utils.Reader import BSMessageReader


class SetNameMessage(BSMessageReader):
    def __init__(self, client, player, initial_bytes):
        super().__init__(initial_bytes)
        self.player = player
        self.client = client

    def decode(self):
        self.username = self.read_string()
        self.state = self.read_Vint()

    def _is_valid_name(self):
        if not isinstance(self.username, str):
            return False
        if not 2 <= len(self.username) <= 20:
            return False
        if not self.username.strip():
            return False
        if any(ord(character) < 32 or ord(character) == 127 for character in self.username):
            return False
        return True

    def process(self):
        if self._is_valid_name():
            self.player.name = self.username
            LogicChangeAvatarNameCommand(self.client, self.player, self.state).send()
        else:
            AvatarNameChangeFailedMessage(self.client, self.player).send()
