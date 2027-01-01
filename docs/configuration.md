# YAML configuration

Version 0.11.0 adds opt-in DeathLink. Version 0.10.0 introduced support for 1,000 songs
with the [new ID layout](id-layout.md). Rooms before 0.10.0 need regeneration; no ID
migration is provided. Existing schema-10 rooms keep DeathLink disabled. Generate a
new room with `death_link: true` to opt in.
Version 0.9.1 consolidated path selection into `path_unlock_mode` and grouped exported
template options. These settings apply when generating a new room; editing a YAML
does not change an existing room or its saved assignments.

Start with the [basic example](../examples/Rocksmith.yaml), or the
[40-song progressive example](../examples/progressive/Rocksmith.yaml). The latter
starts with three songs, selects ten fixed goal songs and adds three accuracy stars.
The examples share a player name; copy only the profile you want into your player folder.

## DeathLink

`death_link` defaults to `false`. When enabled:

- A received linked death invalidates the current eligible attempt, including while
  paused. That attempt earns no new checks, stars, goal evidence or re-roll points.
- Rocksmith keeps playing. Restart or launch a fresh attempt to restore eligibility.
- Deaths in menus are ignored rather than carried into the next song. Accepted
  results and previously earned checks are never revoked.
- An otherwise eligible completion strictly below the lowest configured accuracy-star
  threshold sends a death and earns no new checks or goal evidence. Equal accuracy
  passes. This adds an accuracy requirement to completion while DeathLink is enabled,
  even if the goal does not require accuracy stars.
- Stars disabled means receive-only. With one star, the minimum is its single high
  threshold. With a 0% minimum, no valid accuracy can fall below it.
- Missing/unusable final accuracy cannot pass an enabled minimum, but never sends
  a death. Restart, RR, abandonment, invalid attempts and received deaths do not send
  deaths. This prevents echo loops.

Ordering follows processing in the client: an invalidation committed before a result
blocks it; an accepted result stays accepted. Native/AP clocks are not compared to
infer ordering across separate connections. Death notifications are transient: a newly
failed result sends once when connected to the same room, and is not retried after
reconnect, result replay or client restart. A crash/disconnection can lose delivery;
the failed result remains durable. No separate accuracy or outgoing-mode option is added.

See the [combined test](deathlink-test.md). The existing native HUD displays incoming
DeathLink invalidation when attempt status is enabled; no RSMods update is required.

## Song counts and goals

| Option | Default | Meaning |
| --- | --- | --- |
| `song_check_count` | `10` | Assigned songs, 1–1,000, plus the separate Encore location. |
| `starting_song_count` | `2` | Initially open songs; capped to the selected song count. |
| `goal_song_count` | `0` | Zero means all songs; a positive count chooses that many fixed random goal songs, revealed from the start. Cannot exceed song count. |
| `goal_requires_all_accuracy_stars` | `false` | Require completion plus every configured star on each goal song. No effect when stars are disabled. |

Goals require eligible gameplay evidence and AP confirmation. AP-collected checks
remain completed and deliver rewards, but cannot satisfy gameplay goals alone.
The goal set is fixed, rather than any N songs. Playing every arrangement is never
required. Generation logs the effective starting count and goal/star rule.

Song count and starting count support up to 1,000; goal count supports 0–1,000 and
cannot exceed song count. Defaults are unchanged. The fixed ceiling avoids custom
generation-dependent name registration. Large-room UI responsiveness still needs
separate profiling; numeric capacity is not a performance guarantee.

## Paths and arrangements

| Option | Default | Meaning |
| --- | --- | --- |
| `path_unlock_mode` | `single_chart` | `single_chart`, `separate` or `progressive`; see below. |
| `allowed_paths` | `[lead]` | Nonempty subset of Lead, Rhythm and Bass eligible throughout the room. |
| `starting_paths` | `[lead]` | Paths initially available whenever a song opens in Separate/Progressive mode. Must be a subset of allowed paths. Ignored in Single Chart mode. |
| `allow_alternates` | `true` | Accept identified alternate charts alongside primary charts. Bonus and unknown variants remain excluded. |

- **Single Chart:** assigns one chart from the allowed paths to each song. An alternate
  may be selected instead of the primary. The song unlock opens that assigned chart.
- **Separate:** the song unlock opens its starting paths. Named path items open remaining
  allowed paths, once that song itself is open.
- **Progressive:** repeated per-song unlock items open the entire starting set first,
  then one remaining allowed path at a time in Lead → Rhythm → Bass order. Starting
  songs already own stage one. A Bass start gives Bass → Lead → Rhythm.

Separate/Progressive group charts by package/song; accepted alternates share their
path's access and the song's checks. Assignment needs an eligible primary chart in
at least one starting path. Missing other parts remain unavailable, and progressive
stages do not skip missing charts. Unlocks apply to fresh attempts.

Path items replace Practice Tokens without adding locations. The filler budget is
`effective starting songs + songs × (stars − additional paths)`. Generation rejects
a negative budget: add accuracy stars, expand the starting set, restrict allowed paths
or use Single Chart. Starting songs do not start with every path automatically.

### Updating older YAMLs

Remove both old toggle keys and use the corresponding mode:

| Old `path_unlocks` | Old `progressive_path_unlocks` | New `path_unlock_mode` |
| --- | --- | --- |
| `false` | `false` or omitted | `single_chart` |
| `true` | `false` or omitted | `separate` |
| `true` | `true` | `progressive` |

Explicit old keys fail with migration guidance, even if set to false. They are hidden
from exported templates. To retain the old broad assignment pool explicitly set
`allowed_paths: [lead, rhythm, bass]` and `tuning_filter: all`.
The mode-to-wire flags remain unchanged. Version 0.10.0 separately changes network
IDs and emits slot-data schema 10; earlier generated rooms need regeneration.

## Accuracy stars

| Option | Default | Meaning |
| --- | --- | --- |
| `accuracy_stars` | `0` | 0 disables stars; otherwise 1–5 checks per song. |
| `accuracy_low_percent` | `60` | Lowest threshold when there are multiple stars. Ignored for zero or one star. |
| `accuracy_high_percent` | `90` | Highest threshold, or the only threshold with one star. |

Intermediate tiers are evenly spaced to hundredths of a percent. Multiple stars
require low < high. Three default tiers are 60%, 75%, 90%; an eligible performance
earns every tier it reaches. Accuracy uses judged notes at the played difficulty;
maximum difficulty and 100% accuracy are not implicitly required.
Even stars optional for your goal can hold progression items for other players.

## Catalog eligibility

| Option | Default | Meaning |
| --- | --- | --- |
| `tuning_filter` | `standard_and_drop_only` | Also accepts `all` or `standard_only`. Includes shifted families such as Eb Standard and Drop C. Restrictive modes exclude unknown/custom patterns. |
| `excluded_song_keys` | `[]` | Exact case-sensitive song keys, excluding every chart of that song. |
| `excluded_arrangement_ids` | `[]` | Individual 32-hex-digit chart PersistentIDs. |

All eligibility filters intersect before first-join assignment. Tuning uses string
offsets, not pitch calibration. Too few eligible songs fails without saving a partial
assignment. Existing mappings are not automatically replaced when your catalog changes.

## Re-roll economy

| Option | Default | Meaning |
| --- | --- | --- |
| `reroll_starting_points` | `5` | Initial currency, independent of AP hint points. |
| `reroll_points_per_check` | `1` | Awarded once per first native-earned completion/star check. AP collection does not earn points. |
| `reroll_cost` | `5` | Cost for a song with no AP-cleared checks. Zero allows free purchases. |
| `reroll_partial_cost` | `10` | Cost with some AP-cleared checks; cannot be below normal cost. |

Fully AP-cleared songs cannot be re-rolled, even if they still need gameplay goal
evidence. This cleanup preserves that eligibility rule. To prevent purchases, set
starting points and earnings to zero and keep both costs positive. Re-rolls preserve
the song number's checks/rewards, unlock stages, goals and thresholds.
