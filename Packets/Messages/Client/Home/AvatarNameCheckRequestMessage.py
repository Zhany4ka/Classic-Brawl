from Packets.Messages.Server.Home.AvatarNameCheckResponseMessage import AvatarNameCheckResponseMessage

from Utils.Reader import BSMessageReader


class AvatarNameCheckRequestMessage(BSMessageReader):
    def __init__(self, client, player, initial_bytes):
        super().__init__(initial_bytes)
        self.player = player
        self.client = client

    def decode(self):
        self.requested_name = self.read_string()

    def process(self):
        AvatarNameCheckResponseMessage(self.client, self.player, self.requested_name).send()
