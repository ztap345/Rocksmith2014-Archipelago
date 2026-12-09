from BaseClasses import Region

from .locations import LOCATION_NAME_TO_ID, RocksmithLocation
from .progression import ENCORE_LOCATION_NAME
from .accuracy import star_name


def create_regions(world) -> None:
    menu = Region("Menu", world.player, world.multiworld)
    songs = Region("Songs", world.player, world.multiworld)
    world.multiworld.regions.extend([menu, songs])
    menu.connect(songs)
    for song in range(1, world.options.song_check_count.value + 1):
        name = f'Song Check {song:02d}'
        songs.locations.append(RocksmithLocation(world.player, name, LOCATION_NAME_TO_ID[name], songs))
        for tier in range(1, len(world.accuracy_thresholds) + 1):
            name = star_name(song, tier)
            songs.locations.append(RocksmithLocation(world.player, name, LOCATION_NAME_TO_ID[name], songs))
    songs.locations.append(RocksmithLocation(world.player, ENCORE_LOCATION_NAME,
                                           LOCATION_NAME_TO_ID[ENCORE_LOCATION_NAME], songs))
