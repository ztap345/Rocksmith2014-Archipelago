"""Network ID allocation, independent of the selected song count and local catalog.

Each numbered family occupies a separate 0x10000 block. Completion checks begin
after Encore within its block. This layout starts with slot-data schema 10.
"""

MAX_SONGS = 1000
MAX_STARS = 5
SLOT_DATA_SCHEMA = 10

LEGACY_UNLOCK_ID = 0x52530000
ENCORE_ITEM_ID = 0x52530001
PRACTICE_ITEM_ID = 0x52530002
ENCORE_LOCATION_ID = 0x52530100

SONG_LOCATION_IDS = {song: ENCORE_LOCATION_ID + song for song in range(1, MAX_SONGS + 1)}
SONG_UNLOCK_IDS = {song: 0x52540000 + song for song in range(1, MAX_SONGS + 1)}
PROGRESSIVE_ITEM_IDS = {song: 0x52550000 + song for song in range(1, MAX_SONGS + 1)}
PATH_ITEM_IDS = {(song, path): base + song
                 for path, base in (('lead', 0x52560000), ('rhythm', 0x52570000), ('bass', 0x52580000))
                 for song in range(1, MAX_SONGS + 1)}
STAR_LOCATION_IDS = {(song, tier): 0x52590000 + (tier - 1) * 0x10000 + song
                     for tier in range(1, MAX_STARS + 1) for song in range(1, MAX_SONGS + 1)}
