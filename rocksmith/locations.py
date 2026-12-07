"""Fixed generic checks; client-side arrangement assignment happens after joining."""

from BaseClasses import Location

from .items import GAME
from .progression import MAX_SONGS, ENCORE_LOCATION_ID, ENCORE_LOCATION_NAME

MAX_SONG_CHECKS = MAX_SONGS
LOCATION_NAME_TO_ID = {
    f"Song Check {index:02d}": 0x52530100 + index
    for index in range(1, MAX_SONG_CHECKS + 1)
}
LOCATION_NAME_TO_ID[ENCORE_LOCATION_NAME] = ENCORE_LOCATION_ID


class RocksmithLocation(Location):
    game = GAME
