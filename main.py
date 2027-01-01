import argparse
import os
import socket
from threading import Lock, Thread

from Logic.Device import Device
from Logic.Player import Players
from Packets.LogicMessageFactory import packets
from Utils.Config import Config
from Utils.Networking import ConnectionClosed, PacketTooLarge, read_packet

DEFAULT_HOST = '0.0.0.0'
DEFAULT_PORT = 9339
IDLE_TIMEOUT_SECONDS = 10
MAX_PACKET_SIZE = 1 << 20


def _(*args):
	print('[INFO]', end=' ')
	for arg in args:
		print(arg, end=' ')
	print()


def build_parser():
	parser = argparse.ArgumentParser(description='Classic-Brawl game server')
	parser.add_argument(
		'--host',
		default=os.environ.get('CLASSIC_BRAWL_HOST', DEFAULT_HOST),
		help='address to listen on (default: %(default)s)',
	)
	parser.add_argument(
		'--port',
		type=int,
		default=os.environ.get('CLASSIC_BRAWL_PORT', str(DEFAULT_PORT)),
		help='port to listen on (default: %(default)s)',
	)
	return parser


class Server:
	Clients = {"ClientCounts": 0, "Clients": {}}
	ThreadCount = 0
	_thread_lock = Lock()

	def __init__(self, ip: str, port: int):
		if not 0 < port <= 65535:
			raise ValueError(f'Port must be between 1 and 65535, got {port}')
		self.server = socket.socket()
		self.port = port
		self.ip = ip
		self._running = False

	def start(self):
		if not os.path.exists('./config.json'):
			print("Creating config.json...")
			Config.create_config()

		try:
			self.server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
			self.server.bind((self.ip, self.port))
			self.server.listen()
		except OSError:
			self.server.close()
			raise
		self._running = True
		_(f'Server started! Ip: {self.ip}, Port: {self.port}')
		try:
			while self._running:
				client, address = self.server.accept()
				_(f'New connection! Ip: {address[0]}')
				ClientThread(client, address).start()
				with Server._thread_lock:
					Server.ThreadCount += 1
		except KeyboardInterrupt:
			_('Shutting down...')
		except OSError as error:
			if self._running:
				raise
			_(f'Server socket closed: {error}')
		finally:
			self.close()

	def close(self):
		self._running = False
		try:
			self.server.close()
		except OSError:
			pass


class ClientThread(Thread):
	def __init__(self, client, address, idle_timeout=IDLE_TIMEOUT_SECONDS):
		super().__init__(daemon=True)
		self.client = client
		self.address = address
		self.idle_timeout = idle_timeout
		self.device = Device(self.client)
		self.player = Players(self.device)

	def run(self):
		client_ip = self.address[0]
		try:
			self.client.settimeout(self.idle_timeout)
			while True:
				packet_id, _version, data = read_packet(self.client, MAX_PACKET_SIZE)
				_(f'Received packet! Id: {packet_id}')
				if packet_id not in packets:
					_(f'Packet not handled! Id: {packet_id}')
					continue

				message = packets[packet_id](self.client, self.player, data)
				message.decode()
				message.process()

				if packet_id == 10101:
					Server.Clients["Clients"][str(self.player.low_id)] = {"SocketInfo": self.client}
					Server.Clients["ClientCounts"] = Server.ThreadCount
					self.player.ClientDict = Server.Clients
		except PacketTooLarge as error:
			_(f'Closing client {client_ip}: {error}')
		except ConnectionClosed as error:
			_(f'Client {client_ip} disconnected: {error}')
		except TimeoutError:
			_(f'Client {client_ip} timed out after {self.idle_timeout} seconds of inactivity')
		except OSError as error:
			_(f'Client {client_ip} disconnected: {error}')
		except Exception as error:
			_(f'Error while handling client {client_ip}: {error!r}')
		finally:
			with Server._thread_lock:
				Server.Clients["Clients"].pop(str(self.player.low_id), None)
				Server.Clients["ClientCounts"] = len(Server.Clients["Clients"])
			try:
				self.client.close()
			except OSError:
				pass


def main(argv=None):
	args = build_parser().parse_args(argv)
	try:
		server = Server(args.host, args.port)
	except ValueError as error:
		print(f'[ERROR] {error}')
		return 2
	try:
		server.start()
	except OSError as error:
		server.close()
		print(f'[ERROR] Could not listen on {args.host}:{args.port}: {error}')
		return 1
	return 0


if __name__ == '__main__':
	raise SystemExit(main())
