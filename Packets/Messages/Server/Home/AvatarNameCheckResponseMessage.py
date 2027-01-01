from Utils.Writer import Writer

class AvatarNameCheckResponseMessage(Writer):

    def __init__(self, client, player, name=None):
        super().__init__(client)
        self.id = 20300
        self.player = player
        self.name = player.name if name is None else name

    def encode(self):
        self.writeVint(0)
        self.writeInt(0)
        self.writeString(self.name)
