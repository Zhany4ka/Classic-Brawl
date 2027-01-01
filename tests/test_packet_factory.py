import unittest

from Packets.LogicMessageFactory import packets


class PacketFactoryTests(unittest.TestCase):
    def test_all_handlers_are_unique(self):
        self.assertEqual(len(packets), len(set(packets.values())))

    def test_all_handlers_expose_decode_and_process(self):
        for packet_id, handler in packets.items():
            with self.subTest(packet_id=packet_id):
                self.assertTrue(callable(getattr(handler, "decode", None)))
                self.assertTrue(callable(getattr(handler, "process", None)))

    def test_key_protocol_ids_are_mapped(self):
        from Packets.LogicCommandManager import EndClientTurn
        from Packets.Messages.Client.Alliance.Create_Message import Create_Message
        from Packets.Messages.Client.Gameroom.TeamCreateMessage import TeamCreateMessage
        from Packets.Messages.Client.Gameroom.TeamSetLocationMessage import TeamSetLocationMessage
        from Packets.Messages.Client.Gameroom.TeamSetRankedLocationMessage import TeamSetRankedLocationMessage
        from Packets.Messages.Client.Login.ClientHelloMessage import ClientHelloMessage
        from Packets.Messages.Client.Login.LoginMessage import LoginMessage

        expected = {
            10100: ClientHelloMessage,
            10101: LoginMessage,
            14102: EndClientTurn,
            14301: Create_Message,
            14350: TeamCreateMessage,
            14362: TeamSetRankedLocationMessage,
            14363: TeamSetLocationMessage,
        }
        for packet_id, handler in expected.items():
            with self.subTest(packet_id=packet_id):
                self.assertIs(packets.get(packet_id), handler)

    def test_unknown_packet_is_not_registered(self):
        self.assertNotIn(65000, packets)


if __name__ == "__main__":
    unittest.main()
