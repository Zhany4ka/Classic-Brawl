from Files.CsvLogic.csv_utils import read_rows

SKINS_PATH = "GameAssets/csv_logic/skins.csv"


class Skins:

    def get_skins_id():
        rows = read_rows(SKINS_PATH)
        return list(range(max(0, len(rows) - 2)))
