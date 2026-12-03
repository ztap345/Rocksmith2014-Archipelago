"""Prototype network item IDs. Keep IDs stable independently of local libraries."""

from BaseClasses import Item, ItemClassification

GAME = "Rocksmith 2014"
ITEM_NAME_TO_ID = {
    "Song Unlock": 0x52530000,
    "Encore Clear": 0x52530001,
    "Practice Token": 0x52530002,
}


class RocksmithItem(Item):
    game = GAME


def create_item(name: str, player: int) -> RocksmithItem:
    classification = (ItemClassification.filler if name == "Practice Token"
                      else ItemClassification.progression)
    return RocksmithItem(name, classification, ITEM_NAME_TO_ID[name], player)
