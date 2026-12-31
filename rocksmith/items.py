"""Prototype network item IDs. Keep IDs stable independently of local libraries."""

from BaseClasses import Item, ItemClassification
from .progression import SONG_UNLOCK_IDS, song_unlock_name
from .paths import PATH_ITEM_IDS, path_item_name
from .progressive import PROGRESSIVE_ITEM_IDS, item_name as progressive_name
from .ids import LEGACY_UNLOCK_ID, ENCORE_ITEM_ID, PRACTICE_ITEM_ID

GAME = "Rocksmith 2014"
PATH_ITEM_NAMES = frozenset(path_item_name(song, path) for song, path in PATH_ITEM_IDS)
ITEM_NAME_TO_ID = {
    "Song Unlock": LEGACY_UNLOCK_ID,
    "Encore Clear": ENCORE_ITEM_ID,
    "Practice Token": PRACTICE_ITEM_ID,
    **{song_unlock_name(index): code for index, code in SONG_UNLOCK_IDS.items()},
    **{path_item_name(song, path): code for (song, path), code in PATH_ITEM_IDS.items()},
    **{progressive_name(song): code for song, code in PROGRESSIVE_ITEM_IDS.items()},
}


class RocksmithItem(Item):
    game = GAME


def create_item(name: str, player: int) -> RocksmithItem:
    classification = (ItemClassification.filler if name == "Practice Token" else
                      ItemClassification.useful if name in PATH_ITEM_NAMES
                      else ItemClassification.progression)
    return RocksmithItem(name, classification, ITEM_NAME_TO_ID[name], player)
