# -*- coding: utf-8 -*-
"""Convert in-game player tags back into numeric ids."""

import sys

from Utils.Id2Tag import TAG_CHARS


def _parse_tag(Hashtag):
    if not isinstance(Hashtag, str):
        raise TypeError("Hashtag must be a string")
    if not Hashtag.startswith('#'):
        raise ValueError("Wrong Hashtag: it must start with '#'")
    characters = Hashtag[1:].upper()
    if not characters:
        raise ValueError("Wrong Hashtag: the tag is empty")

    player_id = 0
    for character in characters:
        try:
            char_index = TAG_CHARS.index(character)
        except ValueError:
            raise ValueError(
                "Wrong Hashtag: only " + ', '.join(repr(c) for c in TAG_CHARS) + " are allowed"
            ) from None
        player_id = player_id * len(TAG_CHARS) + char_index
    return player_id


def getId(Hashtag):
    """Return the numeric id for a tag such as ``#PLVC``."""
    return _parse_tag(Hashtag)


def getHLid(Hashtag):
    """Return ``[low byte, high byte]`` for a tag."""
    player_id = _parse_tag(Hashtag)
    low = player_id & 0xFF
    high = (player_id - low) >> 8
    return [low, high]


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    hashtag = argv[0] if argv else input('Enter your hashtag \n>>')
    try:
        player_id = getId(hashtag)
        high_low = getHLid(hashtag)
    except (TypeError, ValueError) as error:
        print(error)
        return 2
    print('Id = {}'.format(player_id))
    print('HighLowId = {}-{}'.format(high_low[0], high_low[1]))
    return 0


if __name__ == '__main__':
    sys.exit(main())
