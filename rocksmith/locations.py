"""Fixed generic checks; client-side arrangement assignment happens after joining."""

from BaseClasses import Location

from .items import GAME
from .progression import MAX_SONGS, ENCORE_LOCATION_ID, ENCORE_LOCATION_NAME
from .accuracy import STAR_LOCATION_IDS, star_name
from .ids import SONG_LOCATION_IDS

MAX_SONG_CHECKS = MAX_SONGS
LOCATION_NAME_TO_ID = {
    f"Song Check {index:02d}": code for index, code in SONG_LOCATION_IDS.items()
}
LOCATION_NAME_TO_ID[ENCORE_LOCATION_NAME] = ENCORE_LOCATION_ID
LOCATION_NAME_TO_ID.update({star_name(song, tier): code for (song, tier), code in STAR_LOCATION_IDS.items()})


class RocksmithLocation(Location):
    game = GAME
