import json


class Fingerprint:
    """Helpers for reading the game asset fingerprint file."""

    @staticmethod
    def loadFinger(path):
        """Return the fingerprint ``sha`` value or None when it cannot be read."""
        try:
            with open(path, "r", encoding="utf-8") as finger_file:
                finger_content = json.load(finger_file)
            return finger_content["sha"]
        except (OSError, json.JSONDecodeError, KeyError, TypeError) as error:
            print(f"Could not load fingerprint: {error}")
            return None

    @staticmethod
    def loadFinger_full(path):
        """Return the fingerprint JSON document as a string or None on failure."""
        try:
            with open(path, "r", encoding="utf-8") as finger_file:
                finger_content = json.load(finger_file)
            return json.dumps(finger_content)
        except (OSError, json.JSONDecodeError, TypeError) as error:
            print(f"Could not load fingerprint: {error}")
            return None
