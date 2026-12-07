"""Prototype network item IDs. Keep IDs stable independently of local libraries."""

from BaseClasses import Item, ItemClassification
from .progression import SONG_UNLOCK_IDS, song_unlock_name

GAME = "Rocksmith 2014"
ITEM_NAME_TO_ID = {
    "Song Unlock": 0x52530000,
    "Encore Clear": 0x52530001,
    "Practice Token": 0x52530002,
    **{song_unlock_name(index): code for index, code in SONG_UNLOCK_IDS.items()},
}


class RocksmithItem(Item):
    game = GAME


def create_item(name: str, player: int) -> RocksmithItem:
    classification = (ItemClassification.filler if name == "Practice Token"
                      else ItemClassification.progression)
    return RocksmithItem(name, classification, ITEM_NAME_TO_ID[name], player)
