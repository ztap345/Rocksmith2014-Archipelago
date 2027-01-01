"""Generation options contain identifiers, never local archive paths or metadata."""

from dataclasses import dataclass
import re

from Options import Choice, OptionGroup, OptionSet, PerGameCommonOptions, Range, Removed, Toggle

from .locations import MAX_SONG_CHECKS
from .policies import PATHS, validate_selection
from .accuracy import MAX_STARS


class SongCheckCount(Range):
    """Number of assigned song completion checks, excluding the separate Encore location."""

    display_name = "Song Check Count"
    range_start = 1
    range_end = MAX_SONG_CHECKS
    default = 10


class StartingSongCount(Range):
    """Number of initially unlocked songs, capped at Song Check Count."""

    display_name = "Starting Song Count"
    range_start = 1
    range_end = MAX_SONG_CHECKS
    default = 2


class GoalSongCount(Range):
    """Number of fixed random goal songs, revealed from the start. Zero means all songs.

    A positive count must not exceed Song Check Count. Equal counts also mean all songs.
    Requires eligible gameplay completions; AP collection alone does not count.
    This is not 'any N songs'.
    """

    display_name = "Goal Song Count"
    range_start = 0
    range_end = MAX_SONG_CHECKS
    default = 0


class GoalRequiresAllAccuracyStars(Toggle):
    """Require completion and every configured accuracy star on each goal song.

    The highest configured threshold need not be 100%. With accuracy stars disabled,
    goals require completion only. Optional songs' stars never gate the goal.
    Required stars must be earned in eligible gameplay; AP collection alone does not count.
    """

    display_name = "Goal Requires All Accuracy Stars"


class AccuracyStars(Range):
    """Accuracy checks per assigned song. Zero disables them.

    Final eligible performances earn all reached tiers. Accuracy reflects judged notes
    at the played difficulty; it does not require maximum difficulty.
    Star locations can contain progression items even when stars are not required for the goal.
    """

    display_name = 'Accuracy Stars'
    range_start = 0
    range_end = MAX_STARS
    default = 0


class DeathLink(Toggle):
    """Linked deaths invalidate the current song attempt, including paused attempts.

    An eligible completion below the lowest configured accuracy-star threshold sends
    a death and earns no new checks or goal progress. Equal accuracy passes. With stars
    disabled this only receives deaths. Unusable accuracy cannot pass the threshold
    but never sends a death. Invalid attempts never send deaths or echo received ones.
    Rocksmith keeps playing. Start a fresh attempt to restore eligibility. Menus do
    not carry penalties forward, and previously earned checks stay earned.
    """

    display_name = 'DeathLink'


class AccuracyLowPercent(Range):
    """Lowest star threshold. Intermediate tiers are evenly spaced to hundredths of a percent.

    Must be below the high threshold for multiple stars; ignored for zero or one star.
    """

    display_name = 'Accuracy Low Percent'
    range_start = 0
    range_end = 100
    default = 60


class AccuracyHighPercent(Range):
    """Highest star threshold, and the single threshold when Accuracy Stars is one."""

    display_name = 'Accuracy High Percent'
    range_start = 0
    range_end = 100
    default = 90


class TuningFilter(Choice):
    """Tunings eligible for first-join arrangement assignment.

    Standard includes uniformly shifted standard tunings (E, Eb, D, etc.). Drop
    lowers the lowest string two more semitones. Restrictive modes exclude other
    and unknown tunings. Bass uses its four active strings. Does not filter pitch
    calibration (CentOffset). Rescan older catalogs to collect tuning metadata.
    """

    display_name = "Tuning Filter"
    option_all = 0
    option_standard_only = 1
    option_standard_and_drop_only = 2
    default = 2


class AllowedPaths(OptionSet):
    """Eligible paths: lead, rhythm, bass. Use [lead] to force Lead arrangements.

    Choose at least one. Combined with alternate, tuning, and exclusion filters before
    first-join assignment; requires a newly generated room to change. Single Chart assigns
    one chart from these paths; Separate and Progressive group accepted charts per song.
    """

    display_name = "Allowed Paths"
    valid_keys = PATHS
    valid_keys_casefold = True
    default = frozenset({'lead'})

    def __init__(self, value, random_str=None):
        normalized = [item.casefold() if isinstance(item, str) else item for item in value]
        selected = set(normalized) if random_str else set(validate_selection(normalized, PATHS, "allowed_paths"))
        super().__init__(selected, random_str)

    def verify(self, world, player_name, plando_options):
        super().verify(world, player_name, plando_options)
        validate_selection(self.value, PATHS, "allowed_paths")


class AllowAlternates(Toggle):
    """Accept alternate charts as well as primary charts. Bonus and unknown variants are excluded.

    Single Chart may select an alternate instead of a primary chart. Separate and
    Progressive accept assigned alternate charts on the same path with shared song checks.
    """

    display_name = 'Allow Alternates'
    default = 1


class PathUnlockMode(Choice):
    """Single Chart assigns one eligible chart per song, opened by its song unlock.

    Separate uses song unlocks plus named unlocks for additional paths. Progressive uses
    repeated per-song items: first opens Starting Paths, then remaining allowed paths in
    Lead, Rhythm, Bass order. Starting songs already own the first stage. Both path modes
    need enough filler slots; add stars or starting paths if generation rejects the budget.
    Missing charts remain unavailable; Progressive does not skip their fixed stage.
    """
    display_name = 'Path Unlock Mode'
    option_single_chart = 0
    option_separate = 1
    option_progressive = 2
    default = 0


class RemovedPathUnlocks(Removed):
    """Migration guard, hidden from templates; never interpret old toggles as a default mode."""
    def __init__(self, value):
        if value:
            raise ValueError('Remove path_unlocks and progressive_path_unlocks. Use path_unlock_mode: '
                             'single_chart (old false/false), separate (true/false), or progressive (true/true).')
        super().__init__(value)


class RemovedProgressivePathUnlocks(RemovedPathUnlocks):
    pass


class StartingPaths(AllowedPaths):
    """Paths available when each song opens. Must be a subset of Allowed Paths.

    Used only in Separate/Progressive mode; Single Chart uses Allowed Paths instead.
    Progressive opens this whole set at stage one. Assignment requires an eligible primary
    chart in at least one starting path; missing other paths do not exclude the song.
    """

    display_name = 'Starting Paths'
    default = frozenset({'lead'})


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


class RerollStartingPoints(Range):
    """Initial re-roll currency, separate from AP hint points.

    Set starting points and points per check to zero, with positive costs, to prevent purchases.
    """
    display_name = 'Re-roll Starting Points'
    range_start = 0
    range_end = 10000
    default = 5


class RerollPointsPerCheck(RerollStartingPoints):
    """Points per first native-earned completion or accuracy-star check. AP collection earns none."""
    display_name = 'Re-roll Points Per Check'
    default = 1


class RerollCost(RerollStartingPoints):
    """Cost to replace a song with no cleared checks. Zero allows free re-rolls."""
    display_name = 'Re-roll Cost'
    default = 5


class RerollPartialCost(RerollStartingPoints):
    """Cost with some AP checks cleared; cannot be lower than Re-roll Cost.

    Cleared checks stay cleared. Fully AP-cleared songs cannot be re-rolled, even if they
    still need gameplay goal evidence. This option does not change that eligibility rule.
    """
    display_name = 'Partial Re-roll Cost'
    default = 10


@dataclass
class RocksmithOptions(PerGameCommonOptions):
    death_link: DeathLink
    song_check_count: SongCheckCount
    starting_song_count: StartingSongCount
    goal_song_count: GoalSongCount
    goal_requires_all_accuracy_stars: GoalRequiresAllAccuracyStars
    accuracy_stars: AccuracyStars
    accuracy_low_percent: AccuracyLowPercent
    accuracy_high_percent: AccuracyHighPercent
    tuning_filter: TuningFilter
    allowed_paths: AllowedPaths
    allow_alternates: AllowAlternates
    path_unlock_mode: PathUnlockMode
    starting_paths: StartingPaths
    excluded_song_keys: ExcludedSongKeys
    excluded_arrangement_ids: ExcludedArrangementIds
    reroll_starting_points: RerollStartingPoints
    reroll_points_per_check: RerollPointsPerCheck
    reroll_cost: RerollCost
    reroll_partial_cost: RerollPartialCost
    # Reject obsolete keys explicitly, including false, without exporting them as options.
    path_unlocks: RemovedPathUnlocks
    progressive_path_unlocks: RemovedProgressivePathUnlocks


OPTION_GROUPS = [
    OptionGroup('Linked Events', [DeathLink]),
    OptionGroup('Songs and Goals', [SongCheckCount, StartingSongCount, GoalSongCount, GoalRequiresAllAccuracyStars]),
    OptionGroup('Paths and Arrangements', [PathUnlockMode, AllowedPaths, StartingPaths, AllowAlternates]),
    OptionGroup('Accuracy Stars', [AccuracyStars, AccuracyLowPercent, AccuracyHighPercent]),
    OptionGroup('Catalog Eligibility', [TuningFilter, ExcludedSongKeys, ExcludedArrangementIds]),
    OptionGroup('Re-roll Economy', [RerollStartingPoints, RerollPointsPerCheck, RerollCost, RerollPartialCost]),
]
