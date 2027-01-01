import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from Utils.Fingerprint import Fingerprint


class FingerprintTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_loads_sha_from_valid_file(self):
        path = self.tmp / "fingerprint.json"
        path.write_text(json.dumps({"sha": "abc123", "files": []}), encoding="utf-8")
        self.assertEqual(Fingerprint.loadFinger(path), "abc123")

    def test_missing_file_returns_none(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertIsNone(Fingerprint.loadFinger(self.tmp / "missing.json"))

    def test_invalid_json_returns_none(self):
        path = self.tmp / "fingerprint.json"
        path.write_text("{ broken", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertIsNone(Fingerprint.loadFinger(path))

    def test_missing_sha_returns_none(self):
        path = self.tmp / "fingerprint.json"
        path.write_text(json.dumps({"files": []}), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertIsNone(Fingerprint.loadFinger(path))

    def test_full_document_round_trips(self):
        path = self.tmp / "fingerprint.json"
        path.write_text(json.dumps({"sha": "abc123", "files": [1, 2]}), encoding="utf-8")
        document = Fingerprint.loadFinger_full(path)
        self.assertIsNotNone(document)
        self.assertEqual(json.loads(document)["sha"], "abc123")

    def test_full_document_returns_none_for_invalid_file(self):
        path = self.tmp / "fingerprint.json"
        path.write_text("not json", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertIsNone(Fingerprint.loadFinger_full(path))


if __name__ == "__main__":
    unittest.main()
