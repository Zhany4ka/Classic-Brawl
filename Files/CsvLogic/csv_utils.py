"""Small helpers shared by the CSV-backed game data lookups."""

import csv


def read_rows(path):
    """Read a CSV file fully and close it, returning a list of rows."""
    with open(path, "r", encoding="utf-8-sig", newline="") as csv_file:
        return list(csv.reader(csv_file, delimiter=","))
