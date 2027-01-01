"""Generation and lazy launcher registration; gameplay networking stays in the client."""

import logging

from BaseClasses import ItemClassification
from worlds.AutoWorld import World, WebWorld

from . import items, regions, rules
from .locations import LOCATION_NAME_TO_ID
from .options import RocksmithOptions, PathUnlockMode, OPTION_GROUPS
from . import components as components
from .progression import SONG_UNLOCK_IDS, ENCORE_LOCATION_NAME, song_unlock_name
from .accuracy import thresholds, percent_text
from .paths import path_item_name, validate_paths
from .rerolls import FIELDS as REROLL_FIELDS, validate_rerolls
from .progressive import item_name as progressive_name, PROGRESSIVE_ITEM_IDS
from .ids import SLOT_DATA_SCHEMA


class RocksmithWebWorld(WebWorld):
    option_groups = OPTION_GROUPS


class RocksmithWorld(World):
    """Play locally assigned Rocksmith 2014 arrangements to unlock further song checks."""

    game = items.GAME
    options_dataclass = RocksmithOptions
    options: RocksmithOptions
    web = RocksmithWebWorld()
    item_name_to_id = items.ITEM_NAME_TO_ID
    location_name_to_id = LOCATION_NAME_TO_ID

    def generate_early(self) -> None:
        # Draw once; repeated slot-data requests must not change assignment inputs.
        self.assignment_seed = f"{self.random.getrandbits(128):032x}"
        count = self.options.song_check_count.value
        indices = list(range(1, count + 1))
        self.starting_songs = set(self.random.sample(indices, min(count, self.options.starting_song_count.value)))
        required = self.options.goal_song_count.value or count
        if required > count:
            raise ValueError("Goal Song Count cannot exceed Song Check Count.")
        self.goal_songs = sorted(indices if required == count else self.random.sample(indices, required))
        self.accuracy_thresholds = thresholds(self.options.accuracy_stars.value,
                                             self.options.accuracy_low_percent.value,
                                             self.options.accuracy_high_percent.value)
        mode = self.options.path_unlock_mode.value
        self.path_unlocks = mode != PathUnlockMode.option_single_chart
        self.progressive_path_unlocks = mode == PathUnlockMode.option_progressive
        self.starting_paths = (self.options.starting_paths.value if self.path_unlocks
                               else self.options.allowed_paths.value)
        self.path_items = (sorted(self.options.allowed_paths.value - self.starting_paths)
                           if self.path_unlocks else [])
        # Validate before generating locations/items; the pool must remain balanced.
        validate_paths(self.fill_slot_data())
        validate_rerolls(self.fill_slot_data())
        logging.info(self.configuration_summary())

    def configuration_summary(self) -> str:
        count = self.options.song_check_count.value
        stars = ', '.join(percent_text(value) for value in self.accuracy_thresholds) or 'disabled'
        starting = ', '.join(sorted(self.starting_paths))
        filler = len(self.starting_songs) + count * (len(self.accuracy_thresholds) - len(self.path_items))
        goal = 'completion + all configured stars' if (self.options.goal_requires_all_accuracy_stars
                                                      and self.accuracy_thresholds) else 'completion only'
        paths = (f'; initial paths [{starting}]' if self.path_unlocks else '; one assigned chart per song')
        return (f'Rocksmith configuration (player {self.player}): {count} songs; '
                f'{len(self.starting_songs)} starting (requested {self.options.starting_song_count.value}); '
                f'{len(self.goal_songs)} fixed goal songs, gameplay {goal}; stars {stars}; '
                f'mode {self.options.path_unlock_mode.current_key}{paths}; '
                f'tuning {self.options.tuning_filter.current_key}; {filler} Practice Tokens.')

    def create_regions(self) -> None:
        regions.create_regions(self)

    def create_items(self) -> None:
        count = self.options.song_check_count.value
        if self.progressive_path_unlocks:
            for song in range(1, count + 1):
                # The first copy opens a locked song; later copies are optional path access.
                copies = 1 + len(self.path_items) - int(song in self.starting_songs)
                for copy in range(copies):
                    item = self.create_item(progressive_name(song))
                    if song in self.starting_songs or copy > 0:
                        item.classification = ItemClassification.useful
                    self.multiworld.itempool.append(item)
        else:
            self.multiworld.itempool.extend(self.create_item(song_unlock_name(index))
                                       for index in range(1, count + 1) if index not in self.starting_songs)
            self.multiworld.itempool.extend(self.create_item(path_item_name(song, path))
                                       for song in range(1, count + 1) for path in self.path_items)
        filler = len(self.starting_songs) + count * (len(self.accuracy_thresholds) - len(self.path_items))
        self.multiworld.itempool.extend(self.create_item('Practice Token') for _ in range(filler))
        self.multiworld.get_location(ENCORE_LOCATION_NAME, self.player).place_locked_item(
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
            "schema_version": SLOT_DATA_SCHEMA,
            "death_link": bool(self.options.death_link.value),
            "progressive_path_unlocks": self.progressive_path_unlocks,
            **{field: getattr(self.options, field).value for field in REROLL_FIELDS},
            "accuracy_thresholds_bps": list(self.accuracy_thresholds),
            "goal_song_count": len(self.goal_songs),
            "goal_requires_all_accuracy_stars": bool(self.options.goal_requires_all_accuracy_stars.value),
            "goal_locations": [LOCATION_NAME_TO_ID[f"Song Check {index:02d}"] for index in self.goal_songs],
            "tuning_filter": self.options.tuning_filter.current_key,
            "allowed_paths": sorted(self.options.allowed_paths.value),
            "allow_alternates": bool(self.options.allow_alternates.value),
            "path_unlocks": self.path_unlocks,
            "starting_paths": sorted(self.starting_paths),
            "assignment_seed": self.assignment_seed,
            "excluded_song_keys": sorted(self.options.excluded_song_keys.value),
            "excluded_arrangement_ids": sorted(self.options.excluded_arrangement_ids.value),
            "checks": [
                {"location_id": LOCATION_NAME_TO_ID[f"Song Check {index:02d}"],
                 "name": f"Song Check {index:02d}", "type": "completion",
                 "required_item_id": None if index in self.starting_songs else (
                     PROGRESSIVE_ITEM_IDS[index] if self.progressive_path_unlocks else SONG_UNLOCK_IDS[index])}
                for index in range(1, count + 1)
            ],
            "goal_location_id": LOCATION_NAME_TO_ID[ENCORE_LOCATION_NAME],
            "rr_invalidates_attempt": True,
        }
