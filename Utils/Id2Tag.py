# -*- coding: utf-8 -*-
"""Convert a numeric account id into the in-game player tag."""

TAG_CHARS = ("0", "2", "8", "9", "P", "Y", "L", "Q", "G", "R", "J", "C", "U", "V")


def getIdFromHl():
    """Read low and high id bytes from stdin and combine them into an id."""
    low = int(input('>>'))
    high = int(input('>>'))
    if not 0 <= low < 256:
        raise ValueError("Low id byte must be between 0 and 255")
    if high < 0:
        raise ValueError("High id byte must not be negative")
    return (high << 8) + low


def getHashtagfromId(Id=None):
    """Return the player tag (without '#') for a non-negative integer id."""
    if Id is None:
        Id = getIdFromHl()
    if isinstance(Id, bool) or not isinstance(Id, int):
        raise TypeError("Player id must be an integer")
    if Id < 0:
        raise ValueError("Player id must not be negative")
    if Id == 0:
        return TAG_CHARS[0]

    tag = []
    while Id > 0:
        char_index = Id % len(TAG_CHARS)
        tag.insert(0, TAG_CHARS[char_index])
        Id = (Id - char_index) // len(TAG_CHARS)

    return ''.join(tag)


if __name__ == '__main__':
    print('#' + getHashtagfromId())
