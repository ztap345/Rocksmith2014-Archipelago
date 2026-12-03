"""Generation options contain identifiers, never local archive paths or metadata."""

from dataclasses import dataclass
import re

from Options import OptionSet, PerGameCommonOptions, Range

from .locations import MAX_SONG_CHECKS


class SongCheckCount(Range):
    """Number of arrangement completion checks, including the final encore check."""

    display_name = "Song Check Count"
    range_start = 1
    range_end = MAX_SONG_CHECKS
    default = 10


class ExcludedSongKeys(OptionSet):
    """Exclude every arrangement with one of these exact, case-sensitive song keys."""

    display_name = "Excluded Song Keys"

    def __init__(self, value, random_str=None):
        super().__init__(value, random_str)
        if any(not isinstance(key, str) or not key or key.strip() != key for key in self.value):
            raise ValueError("Excluded song keys must be nonempty strings without surrounding whitespace.")


class ExcludedArrangementIds(OptionSet):
    """Exclude individual arrangements by 32 hexadecimal digit PersistentID."""

    display_name = "Excluded Arrangement IDs"

    def __init__(self, value, random_str=None):
        super().__init__(value, random_str)
        if any(not isinstance(key, str) or not re.fullmatch(r"[0-9a-fA-F]{32}", key) for key in self.value):
            raise ValueError("Excluded arrangement IDs must contain exactly 32 hexadecimal digits.")
        self.value = {key.upper() for key in self.value}


@dataclass
class RocksmithOptions(PerGameCommonOptions):
    song_check_count: SongCheckCount
    excluded_song_keys: ExcludedSongKeys
    excluded_arrangement_ids: ExcludedArrangementIds
