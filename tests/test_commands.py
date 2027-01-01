import contextlib
import io
import unittest

from Packets.LogicCommandManager import EndClientTurn
from Utils.Writer import Writer


def end_turn_payload(command_id):
    writer = Writer(None)
    for _ in range(4):
        writer.writeVint(0)
    writer.writeVint(command_id)
    return writer.buffer


class EndClientTurnTests(unittest.TestCase):
    def test_unknown_command_is_reported_without_crashing(self):
        message = EndClientTurn(None, object(), end_turn_payload(999))
        message.decode()
        self.assertEqual(message.commandID, 999)
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            message.process()
        self.assertIn("999 Is not handled!", output.getvalue())

    def test_decode_reads_the_last_vint_as_command_id(self):
        message = EndClientTurn(None, object(), end_turn_payload(527))
        message.decode()
        self.assertEqual(message.commandID, 527)

    def test_negative_command_id_is_ignored_silently(self):
        message = EndClientTurn(None, object(), end_turn_payload(-1))
        message.decode()
        self.assertEqual(message.commandID, -1)
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            message.process()
        self.assertEqual(output.getvalue(), "")


if __name__ == "__main__":
    unittest.main()
