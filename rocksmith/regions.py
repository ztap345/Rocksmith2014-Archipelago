from BaseClasses import Region

from .locations import LOCATION_NAME_TO_ID, RocksmithLocation
from .progression import ENCORE_LOCATION_NAME


def create_regions(world) -> None:
    menu = Region("Menu", world.player, world.multiworld)
    songs = Region("Songs", world.player, world.multiworld)
    world.multiworld.regions.extend([menu, songs])
    menu.connect(songs)
    for name in list(LOCATION_NAME_TO_ID)[:world.options.song_check_count.value]:
        songs.locations.append(RocksmithLocation(world.player, name, LOCATION_NAME_TO_ID[name], songs))
    songs.locations.append(RocksmithLocation(world.player, ENCORE_LOCATION_NAME,
                                           LOCATION_NAME_TO_ID[ENCORE_LOCATION_NAME], songs))
