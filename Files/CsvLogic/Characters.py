from Files.CsvLogic.csv_utils import read_rows

CHARACTERS_PATH = "GameAssets/csv_logic/characters.csv"
SKINS_PATH = "GameAssets/csv_logic/skins.csv"
SKIN_CONFS_PATH = "GameAssets/csv_logic/skin_confs.csv"


def _is_playable_hero(row):
    return row[20] == "Hero" and row[2].lower() != "true" and row[1].lower() != "true"


class Characters:

    def get_brawlers_id():
        brawlers_id = []
        rows = read_rows(CHARACTERS_PATH)
        for index in range(2, len(rows)):
            if _is_playable_hero(rows[index]):
                brawlers_id.append(index - 2)
        return brawlers_id

    def get_brawler_csv_name():
        names = []
        rows = read_rows(CHARACTERS_PATH)
        for index in range(2, len(rows)):
            if _is_playable_hero(rows[index]):
                names.append(rows[index][0])
        return names

    def get_brawler_by_skin_id(self, skin_id):
        """Return the brawler index owning ``skin_id``, or None if unknown."""
        skins_rows = read_rows(SKINS_PATH)
        row_index = skin_id + 2
        if row_index >= len(skins_rows):
            return None
        conf_name = skins_rows[row_index][1]

        brawler_name = None
        for row in read_rows(SKIN_CONFS_PATH):
            if row and row[0] == conf_name:
                brawler_name = row[1]
                break
        if brawler_name is None:
            return None

        characters_rows = read_rows(CHARACTERS_PATH)
        for index in range(2, len(characters_rows)):
            if characters_rows[index][0] == brawler_name:
                return index - 2
        return None
