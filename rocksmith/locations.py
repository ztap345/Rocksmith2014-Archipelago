"""Fixed generic checks; client-side arrangement assignment happens after joining."""

from BaseClasses import Location

from .items import GAME

MAX_SONG_CHECKS = 50
LOCATION_NAME_TO_ID = {
    f"Song Check {index:02d}": 0x52530100 + index
    for index in range(1, MAX_SONG_CHECKS + 1)
}


class RocksmithLocation(Location):
    game = GAME
