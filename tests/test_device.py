import unittest

from Logic.Device import Device


class FakeSocket:
    def __init__(self):
        self.sent = []

    def send(self, data):
        self.sent.append(data)
        return len(data)


class DeviceTests(unittest.TestCase):
    def test_metadata_is_per_connection(self):
        first = Device(None)
        second = Device(None)
        first.AndroidID = "test-android-id"
        first.isAndroid = True
        first.Language = "en"
        self.assertIsNone(second.AndroidID)
        self.assertFalse(second.isAndroid)
        self.assertIsNone(second.Language)

    def test_send_data_delegates_to_socket(self):
        socket = FakeSocket()
        Device(socket).SendData(b"payload")
        self.assertEqual(socket.sent, [b"payload"])


if __name__ == "__main__":
    unittest.main()
