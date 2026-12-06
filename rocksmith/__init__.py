"""Generation and lazy launcher registration; gameplay networking stays in the client."""

from worlds.AutoWorld import World

from . import items, regions, rules
from .locations import LOCATION_NAME_TO_ID
from .options import RocksmithOptions
from . import components as components


class RocksmithWorld(World):
    """Play locally assigned Rocksmith 2014 arrangements to unlock further song checks."""

    game = items.GAME
    options_dataclass = RocksmithOptions
    options: RocksmithOptions
    item_name_to_id = items.ITEM_NAME_TO_ID
    location_name_to_id = LOCATION_NAME_TO_ID

    def generate_early(self) -> None:
        # Draw once; repeated slot-data requests must not change assignment inputs.
        self.assignment_seed = f"{self.random.getrandbits(128):032x}"

    def create_regions(self) -> None:
        regions.create_regions(self)

    def create_items(self) -> None:
        count = self.options.song_check_count.value
        self.multiworld.itempool.extend(self.create_item("Song Unlock") for _ in range(count - 1))
        # This is a real, network-addressed completion check, not a code=None event.
        self.multiworld.get_location(f"Song Check {count:02d}", self.player).place_locked_item(
            self.create_item("Encore Clear"))

    def create_item(self, name: str) -> items.RocksmithItem:
        return items.create_item(name, self.player)

    def get_filler_item_name(self) -> str:
        return "Practice Token"

    def set_rules(self) -> None:
        rules.set_rules(self)

    def fill_slot_data(self) -> dict:
        count = self.options.song_check_count.value
        return {
            "schema_version": 3,
            "tuning_filter": self.options.tuning_filter.current_key,
            "allowed_paths": sorted(self.options.allowed_paths.value),
            "allowed_variants": sorted(self.options.allowed_variants.value),
            "assignment_seed": self.assignment_seed,
            "excluded_song_keys": sorted(self.options.excluded_song_keys.value),
            "excluded_arrangement_ids": sorted(self.options.excluded_arrangement_ids.value),
            "checks": [
                {"location_id": LOCATION_NAME_TO_ID[f"Song Check {index:02d}"],
                 "name": f"Song Check {index:02d}", "type": "completion",
                 "required_song_unlocks": index - 1}
                for index in range(1, count + 1)
            ],
            "goal_location_id": LOCATION_NAME_TO_ID[f"Song Check {count:02d}"],
            "rr_invalidates_attempt": True,
        }
