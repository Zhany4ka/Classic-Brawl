import os
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from unittest import mock

import main
from main import ClientThread, Server, build_parser
from tests.test_networking import frame


class FakeSocket:
    def __init__(self, data=b""):
        self.data = bytearray(data)
        self.sent = []
        self.closed = False
        self.timeout = None

    def settimeout(self, timeout):
        self.timeout = timeout

    def recv(self, size):
        if not self.data:
            return b""
        chunk = bytes(self.data[:size])
        del self.data[:size]
        return chunk

    def send(self, data):
        self.sent.append(data)
        return len(data)

    def close(self):
        self.closed = True


class ServerTests(unittest.TestCase):
    def test_port_must_be_in_valid_range(self):
        for port in (0, -1, 65536):
            with self.subTest(port=port):
                with self.assertRaises(ValueError):
                    Server("127.0.0.1", port)

    def test_server_accepts_valid_port_and_can_close(self):
        server = Server("127.0.0.1", 9339)
        try:
            self.assertEqual(server.port, 9339)
        finally:
            server.close()

    def test_parser_defaults_and_overrides(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("CLASSIC_BRAWL_HOST", None)
            os.environ.pop("CLASSIC_BRAWL_PORT", None)
            args = build_parser().parse_args([])
            self.assertEqual(args.host, "0.0.0.0")
            self.assertEqual(args.port, 9339)
        args = build_parser().parse_args(["--host", "127.0.0.1", "--port", "9999"])
        self.assertEqual(args.host, "127.0.0.1")
        self.assertEqual(args.port, 9999)

    def test_parser_reads_environment_defaults(self):
        env = {"CLASSIC_BRAWL_HOST": "127.0.0.1", "CLASSIC_BRAWL_PORT": "9444"}
        with mock.patch.dict(os.environ, env, clear=False):
            args = build_parser().parse_args([])
        self.assertEqual(args.host, "127.0.0.1")
        self.assertEqual(args.port, 9444)

    def test_parser_rejects_malformed_port_environment(self):
        with mock.patch.dict(os.environ, {"CLASSIC_BRAWL_PORT": "not-a-port"}, clear=False):
            with redirect_stderr(StringIO()):
                with self.assertRaises(SystemExit) as raised:
                    build_parser().parse_args([])
        self.assertEqual(raised.exception.code, 2)

    def test_client_thread_dispatches_keepalive_and_closes(self):
        socket = FakeSocket(frame(10108, b"") + frame(10108, b""))
        thread = ClientThread(socket, ("127.0.0.1", 50000))
        thread.run()
        self.assertEqual(socket.timeout, main.IDLE_TIMEOUT_SECONDS)
        self.assertTrue(socket.closed)
        self.assertEqual(len(socket.sent), 2)
        self.assertEqual(int.from_bytes(socket.sent[0][:2], "big"), 20108)

    def test_client_thread_ignores_unknown_packet(self):
        socket = FakeSocket(frame(65000, b"\x00") + frame(10108, b""))
        thread = ClientThread(socket, ("127.0.0.1", 50000))
        thread.run()
        self.assertEqual(len(socket.sent), 1)
        self.assertTrue(socket.closed)

    def test_client_thread_closes_connection_after_silence(self):
        socket = FakeSocket()
        thread = ClientThread(socket, ("127.0.0.1", 50000))
        thread.run()
        self.assertTrue(socket.closed)
        self.assertEqual(socket.sent, [])

    def test_client_thread_rejects_oversized_packet(self):
        socket = FakeSocket(frame(10108, b"x" * 16))
        thread = ClientThread(socket, ("127.0.0.1", 50000))
        with mock.patch.object(main, "MAX_PACKET_SIZE", 8):
            thread.run()
        self.assertTrue(socket.closed)
        self.assertEqual(socket.sent, [])

    def test_login_packet_registers_and_disconnect_unregisters_the_socket(self):
        class LoginStub:
            def __init__(self, client, player, payload):
                self.player = player

            def decode(self):
                pass

            def process(self):
                self.player.low_id = 987654321

        socket = FakeSocket(frame(10101, b""))
        thread = ClientThread(socket, ("127.0.0.1", 50000))
        Server.Clients["Clients"].pop("987654321", None)
        with mock.patch.dict(main.packets, {10101: LoginStub}, clear=True):
            thread.run()

        self.assertIs(thread.player.ClientDict, Server.Clients)
        self.assertNotIn("987654321", Server.Clients["Clients"])
        self.assertEqual(
            Server.Clients["ClientCounts"], len(Server.Clients["Clients"])
        )

    def test_disconnect_unregisters_a_known_client_socket(self):
        Server.Clients["Clients"]["424242"] = {"SocketInfo": FakeSocket()}
        socket = FakeSocket()
        thread = ClientThread(socket, ("127.0.0.1", 50000))
        thread.player.low_id = 424242
        self.addCleanup(Server.Clients["Clients"].pop, "424242", None)
        thread.run()
        self.assertNotIn("424242", Server.Clients["Clients"])

    def test_main_reports_listen_failure(self):
        output = StringIO()
        with mock.patch.object(Server, "start", side_effect=OSError("address in use")):
            with redirect_stdout(output):
                code = main.main(["--host", "127.0.0.1", "--port", "9339"])
        self.assertEqual(code, 1)
        self.assertIn("Could not listen", output.getvalue())

    def test_main_reports_invalid_port(self):
        output = StringIO()
        with redirect_stdout(output):
            code = main.main(["--host", "127.0.0.1", "--port", "0"])
        self.assertEqual(code, 2)
        self.assertIn("Port must be between", output.getvalue())


if __name__ == "__main__":
    unittest.main()
