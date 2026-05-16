import json
from pathlib import Path


CATALOG_PATH = Path("data/catalog.json")


def load_catalog():
    with open(CATALOG_PATH, "r", encoding="utf-8") as file:
        return json.load(file)