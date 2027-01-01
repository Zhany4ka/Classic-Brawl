from Files.CsvLogic.csv_utils import read_rows

CHARACTERS_PATH = "GameAssets/csv_logic/characters.csv"
CARDS_PATH = "GameAssets/csv_logic/cards.csv"


def _skill_type(row):
    return row[5].lower()


def _find_character_name(brawler_id):
    characters_rows = read_rows(CHARACTERS_PATH)
    row_index = brawler_id + 2
    if row_index >= len(characters_rows):
        return None
    return characters_rows[row_index][0]


class Cards:

    def get_spg_id():
        card_skills_id = []
        rows = read_rows(CARDS_PATH)
        for index in range(2, len(rows)):
            if _skill_type(rows[index]) in ("4", "5"):
                card_skills_id.append(index - 2)
        return card_skills_id

    def get_spg_by_brawler_id(self, brawler_id, type):
        """Return the card index for a brawler's star power (4) or gadget (5)."""
        name = _find_character_name(brawler_id)
        if name is None:
            return None
        if type not in (4, 5):
            return None
        wanted = str(type)
        rows = read_rows(CARDS_PATH)
        for index in range(2, len(rows)):
            row = rows[index]
            if _skill_type(row) == wanted and row[3] == name:
                return index - 2
        return None

    def get_unlocked_spg(self, brawler_id):
        """Return card indexes of the brawler's unlocked star powers and gadgets."""
        name = _find_character_name(brawler_id)
        if name is None:
            return None
        ids = []
        rows = read_rows(CARDS_PATH)
        for index in range(2, len(rows)):
            row = rows[index]
            skill_type = _skill_type(row)
            if row[3] != name or row[4] == "true":
                continue
            if skill_type in ("4", "5"):
                ids.append(index - 2)
        return ids

    def get_brawler_unlock():
        card_unlock_id = []
        rows = read_rows(CARDS_PATH)
        for index in range(2, len(rows)):
            row = rows[index]
            if _skill_type(row) == "0" and row[3].lower() not in (
                "homer",
                "blower",
                "controller",
            ):
                card_unlock_id.append(index - 2)
        return card_unlock_id
