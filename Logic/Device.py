class Device:
	"""Connection-scoped metadata about the remote client."""

	def __init__(self, socket):
		self.socket = socket
		self.AndroidID = None
		self.DeviveModel = None
		self.OpenUDID = None
		self.OSVersion = None
		self.isAndroid = False
		self.Language = None

	def SendData(self, data):
		self.socket.send(data)
