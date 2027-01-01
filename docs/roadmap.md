# Rocksmith 2014 Archipelago roadmap

This is the canonical shared plan for the APWorld/client and its RSMods integration.
Use the [README](../README.md) for setup and commands,
and [development history](development-history.md) for investigations and recorded evidence.
Historical pending-work statements do not override the current decisions here.

## Current status

Version **0.11.0** is runtime-verified, tester-confirmed for DeathLink (schema 11,
same ID layout). `death_link`
defaults false. Incoming deaths persistently invalidate the active attempt, including
pause, without controlling Rocksmith. Menus do not bank penalties and accepted results
remain accepted. During implementation the developer also approved outgoing deaths
for eligible completions below the lowest configured star threshold, with no new
checks/goal evidence for that failed attempt. Equal accuracy passes; stars disabled
means receive-only. Invalid attempts never echo a death. Notifications are transient
and not replayed after reconnect. See [configuration](configuration.md#deathlink)
and [manual validation](deathlink-test.md). No native changes or dependencies were added.

**Local runtime-verified:** 301 packaged tests passed, including twelve native harness
tests. Frozen stock AP 0.6.8 passed incoming pause, durable reconnect, no echo,
below-minimum sending, result replay deduplication, equality and stars-disabled behavior.
**Runtime-verified, tester-confirmed:** the developer followed the combined DeathLink
sequence exactly and reported all expected results, then closed all applications.
This confirms menu/pause receiving, persistent invalidation, fresh-attempt recovery,
stars-disabled completion, below-minimum outgoing failure and no resend on reconnect.
The confirmation is tester-attributed, without an independent log/ledger audit.

Version **0.10.0** is runtime-verified, tester-confirmed for the new ID-layout
gameplay smoke test, schema 10. The developer
selected a predefined 1,000-song maximum to keep standard AP name registration.
Encore now begins the completion block; path, progressive and star IDs use separate
blocks. Defaults and progression rules are unchanged. Earlier rooms need regeneration;
no migration was added. See [the allocation](id-layout.md) and
[manual smoke test](song-capacity-test.md). RSMods is unchanged.

**Local runtime-verified:** all 287 packaged tests passed, including eleven native
bridge/HUD tests. Maximum-size fill/accessibility, loaded-world ID collision checks,
grouped first join, Song 1000 unlocks and reconnect passed. **Runtime-verified,
tester-confirmed:** the developer followed the short South Park Theme sequence exactly
and reported all expected results, including native completion, reached accuracy stars,
Encore/goal and reconnect recovery. This is tester-attributed without an independent
log/ledger audit. Full-table maximum-size performance remains unverified.

Version **0.9.1** is the YAML cleanup candidate: one `path_unlock_mode` choice,
Lead-only and standard/drop defaults, grouped templates, explicit migration errors,
generation summaries and [configuration documentation](configuration.md). Schema 9,
existing-room behavior and IDs are unchanged. The 50-song cap is unchanged pending
the separately authorized count/ID investigation. Keep these as separate modifications
and commits.

**Local runtime-verified:** 281 packaged tests passed, including eleven native bridge/HUD
tests. Both example rooms generated successfully; frozen stock AP 0.6.8 passed YAML
parsing, hidden migration guards and grouped template export. In-game testing of this
configuration-only change remains unverified; no native source changed.

Version **0.9.0** adds opt-in progressive per-song unlocks (slot-data schema 9).
Automated/package/stock-client validation passed. **Runtime-verified, tester-confirmed:**
the developer followed [the progressive test](progressive-paths-test.md) exactly and
reported all expected results. This confirmation is tester-attributed, without a new
independent log/ledger audit.

Version **0.8.0** is runtime-verified, tester-confirmed for **Windows Steam Rocksmith
2014 Remastered**, including deliberate point-funded song re-rolls.
Version **0.8.1** changes goals to require gameplay evidence while retaining AP-collected
check indicators, compacts the Songs footer, uses icons for path access and displays
searchable tuning alongside each arrangement. Automated
validation passed. The December 29 RSMods merge smoke test verified a clean
0.8.1 completion, all three stars and Encore on Steam Remastered. The combined
AP-collection, two-goal and UI test has now been reported working by the developer.
This combined-test confirmation is tester-attributed, without a separate log/ledger audit.
The packaged client runs through stock Archipelago 0.6.8. Development uses the pinned
framework revision in [archipelago-dev.json](../archipelago-dev.json), with Python 3.13.
Other executable builds, Wine/Proton and fresh-machine distribution remain unverified.

**Runtime-verified, tester-confirmed:** local/mixed-game/remote-hosted runs, song unlocks,
completion and goal reporting, reconnect/offline/server-save recovery, catalog scan/load,
accuracy stars, configurable goals, path unlocks and equivalent alternate charts. Both
client UIs and native Release opt-in telemetry have passed their recorded manual tests.
The latest candidate packaged suite passed **281 tests**, including eleven native
transport/HUD tests. Stock AP 0.6.8 progressive item/stage/reconnect checks passed for
Bass-first and combined Lead+Bass starting sets.
Individual claims and test conditions are recorded in the history and linked test guides.

## Architecture and settled behavior

- Generation and AP networking live in this standalone Python project. RSMods owns
  read-only native gameplay telemetry, transported over loopback TCP to the client.
  The framework checkout is a pinned development dependency, not a player dependency.
- Songs are assigned from the player's local catalog on first join. Save the immutable
  initial mapping on the AP server; never automatically reassign on reconnect or library
  changes. Schema-8 rooms add explicit, confirmed `/reroll` purchases in an immutable
  server journal. Earlier rooms keep their original behavior.
- Song-specific items unlock songs. Lock state and AP check clearance are independent;
  server-collected checks remain marked completed and deliver their rewards, but no longer
  satisfy goal requirements without eligible gameplay evidence.
- Goals use a fixed required-song set: count 0 or the full song count means all songs;
  a smaller positive count selects a fixed random subset. Requiring all configured
  accuracy stars on those songs is optional. This does not necessarily require 100%.
  Required stars must also be earned through eligible gameplay when that rule is enabled.
  Gameplay proof persists locally before native ACK and is synchronized to the room save.
  AP-collected goal songs remain trackable without duplicate rewards or re-roll currency.
- Path unlocks are optional. Starting paths open with each song; additional permitted
  paths require that song's path items. Accepted alternate charts share path access
  and the song's completion/stars. Bonus/unknown variants are excluded in new rooms.
  **An all-arrangements completion goal is out of scope by the user's decision.**
- Progressive path unlocks are opt-in and require path unlocks. First stage opens the
  starting path set; remaining allowed paths follow Lead → Rhythm → Bass. Starting songs
  begin at stage one. Copies are per song, derived from indexed AP item history and capped
  at the configured stage count. Schemas 1–8 retain their original unlock model.
- Path items replace filler without adding locations. Reject insufficient item budgets
  with configuration guidance. Missing parts are an accepted prototype limitation;
  an unlock cannot create a chart that is absent from the catalog.
- An attempt must be observed and authorized before play, reach results, and exceed
  half the actual chart duration in active playback. Pauses do not accrue active time;
  restarts begin fresh attempts; opening Riff Repeater invalidates the attempt.
- Persist decisions/checks before acknowledging native results. Preserve old-room
  behavior and avoid duplicate awards across paths, replays and reconnects.

## Remaining milestones

**Progressive per-song unlocks (0.9.0): validation complete, tester-confirmed.** The
developer confirmed the first-copy song opening, Bass-first order, combined starting
set, mid-attempt upgrade rejection, normal completion and saved recovery by following
[the explicit sequence](progressive-paths-test.md) exactly.
The item count/filler budget is unchanged from the equivalent named-path configuration.
Missing charts remain unavailable at their fixed stage; their stage is not silently
skipped based on the local catalog. Custom/reverse ordering remains deferred.

**Gameplay-only goals (0.8.1): validation complete, tester-confirmed.** A real run exposed another
player's auto-collection clearing a remaining goal-song location and triggering Encore.
The developer requested actual gameplay requirements while retaining AP check clearance.
The new proof ledger and goal counter are independent of AP-collected icons; existing
native receipts are preserved, including across re-rolls. Follow the fresh
[gameplay-goal test](gameplay-goals-test.md). Updating cannot undo an already reported
server goal or previously released rewards. Slot-data schemas 4–8 use the corrected
client policy without regenerating their mappings; original schema-1–3 rules are retained.

**Song re-roll validation complete, tester-confirmed.** The developer selected this ahead of the
previous later-feature order. Configurable starting points, points per native-earned
check, normal cost and partial cost are implemented. Partially cleared songs cost more
by default; fully cleared songs cannot be replaced. Cleared checks, AP IDs/rewards,
song/path ownership, goals and star thresholds carry over. Active old-song attempts
are invalidated; other songs' claims and pending receipts survive. Points cannot be
farmed through replays or AP collection/release. The developer reported following
[the re-roll sequence](rerolls-test.md) exactly, with all expected results. Broader
real-run validation is next; this confirmation is attributed to the tester.

Stabilize the current song, path, accuracy-star, goal and recovery features before
expanding into new gameplay modes. The later-feature sequence below follows that gate.

1. **1,000-song/ID-layout validation complete; committed and pushed, developer-confirmed.** The YAML cleanup was committed
   separately. Count/ID investigation is complete; the developer approved a 1,000-song
   predefined ceiling and fresh-room allocation. The developer confirmed the native
   smoke test passed and subsequently reported this separate change pushed. Retain larger-room performance as a measured
   follow-up. Re-roll eligibility for fully AP-cleared but gameplay-incomplete goal
   songs remains a separate design question.
2. **DeathLink — validation complete, tester-confirmed; ready to commit.** Incoming deaths
   invalidate the current attempt; outgoing deaths use the lowest configured star
   threshold and award nothing new on failure, as selected by the developer. Default
   off; no outgoing deaths with stars disabled. Use existing CommonClient hooks, durable
   Python claims and the native HUD. Never force Rocksmith to stop, restart or exit.
   Distribution is not a prerequisite. The developer confirmed the [test](deathlink-test.md)
   passed exactly as written. Exact-threshold passing remains automated evidence.
3. **Distribution and compatibility — deferred by the developer.** Another test machine
   is not currently available. Resume native delivery/redistribution review, third-party
   notices and installation/update/rollback validation when this work is brought forward.
   The offline scanner and launcher packaging already work on the recorded machine.
4. **In-game attempt-validity indicator.** **Runtime-verified, tester-confirmed.**
   The developer confirmed the combined HUD and its in-game toggles worked in
   Rocksmith. With telemetry active and attempt status enabled, RSMods groups the
   optional timer and player-one accuracy with AP status in a rounded panel centered
   on the right edge. Turning off attempt status restores the original positions.
   **Source-confirmed, unverified in game.** Split-screen sessions use the default
   RSMods layout for both players. Returning to solo play restores the combined
   panel if it is enabled.
   The Python client and native loopback bridge negotiate
   `attempt_status_v1` on the existing telemetry connection. Status is display only
   and expires after three seconds. An authorized attempt can stay eligible during an
   AP server outage.
5. **Further checks, when selected.** Runtime checks remain deferred until their value
   is agreed alongside existing completion/stars. Mastery, score and other game modes
   require their own source investigation and runtime evidence.

## Recorded feedback for the next design pass

- **Progressive per-song unlocks — implemented in 0.9.0, tester-confirmed working.** When enabled,
  the first unlock opens the song with its configured primary/starting path set
  (`starting_paths`). Each subsequent copy opens one remaining allowed path in the
  fixed priority Lead → Rhythm → Bass, skipping paths already in the starting set or
  excluded from `allowed_paths`. Example: starting Bass gives Bass → Lead → Rhythm;
  starting Lead+Bass gives Lead+Bass → Rhythm. Initial starting songs begin with that
  first stage already open. Alternates continue to share their path's access and the
  song's completion/stars. Custom ordering or a reverse-order flag is deferred.
  Count/model and recovery tests passed. Missing charts keep their fixed stage and
  remain unavailable. Existing rooms retain their original access rules; only newly
  generated schema-9 rooms with progressive mode enabled use the new items.
- **Path unlock icons — implemented in 0.8.1, tester-confirmed working.** Songs uses
  open/closed lock icons for path access and a minus-circle for an unavailable part.
  Text status remains in row details/CLI; song access, completion and stars stay separate.
- **Tuning beside each arrangement/path — implemented in 0.8.1, tester-confirmed working.**
  Show labels such as "Lead · E Standard" and "Bass · Drop D". Existing search includes
  tuning names and equivalent sharp/flat spellings; no tuning filter or sort was added.
  Different accepted alternate tunings are listed separately on the path line; exact
  chart/tuning associations remain in row details. Long labels shorten on one line with
  full values in details. Unavailable parts show no tuning text, as requested; actual
  unknown metadata on an available chart is labelled Unknown tuning. This replaces
  the earlier tuning filter/sort request.
- **Compact Songs summary and legend — implemented in 0.8.1, tester-confirmed working.**
  Replaced fixed text bands with a tightly spaced, content-sized footer. Goal rule stays
  inline; full wording remains in Diagnostics. The 40-row stock GUI fixture measured
  32px total footer height at both 1280×800 and 820×640, versus 92px of prior text bands.

The developer reported the combined [goal/UI test](gameplay-goals-test.md) working.
The remaining entries are recorded design requests; progression rules are unchanged.

## Parallel-work candidates

These are suggestions, not assigned or started tasks. Choose owners before coding.

| Workstream | Suggested boundary | Coordination needed |
| --- | --- | --- |
| Fresh-machine validation | Install and test on the contributor's PC/catalog; improve setup instructions | Record versions, conditions and failures |
| Automatic install discovery | Steam/library discovery helper and Catalog controls, preserving saved choices | Agree before bringing this deferred convenience forward |
| DeathLink | External client events, attempt invalidation and focused regressions | Own the eligibility/ledger behavior as one workstream |
| Path UI polish | Presentation and chart/path details | Review mockups; retain independent lock/check/star states |
| Native indicator research | Existing overlay facilities, placement and proposed status interface | Coordinate with DeathLink before implementing transport changes |

Use separate branches/PRs and agree on file ownership. Slot-data, assignment-map, ledger
and TCP schema changes require a shared design before parallel implementations diverge.
Tasks here do not authorize deployment, dependency additions, commits or pushes.

## Deferred improvements

- Catalog-informed generation: consider per-player library data accompanying/embedded in
  YAML. Capability counts could plan path items; actual identities/metadata plus AP naming
  support would be needed for other players to see song titles instead of Song X labels.
  No export/profile format is approved. YAYARG's library-derived YAML workflow is a precedent,
  documented in the history, rather than a prescribed implementation.
- Automatic install discovery, incremental archive caching, exact tuning include/exclude
  lists, and GitHub Actions using the pinned development environment.
- Further filler changes should provide useful choices; do not introduce extra replay
  gates merely to replace Practice Tokens. A prior disabled/enabled performance spot check
  was accepted; repeat profiling when meaningful changes justify it.

## Validation and maintaining this plan

Label evidence source-confirmed, runtime-verified, or unverified. Attribute manual
confirmations to the tester and distinguish them from independent log/ledger audits.
Keep local paths, catalogs, logs, saves, binaries and captures out of commits. Update this
roadmap when decisions/status change; retain detailed evidence in the history without
turning the current plan into another chronological log.

Current reproduction guides: [Songs UI](songs-ui-test.md), [Catalog UI](catalog-ui-test.md),
[accuracy stars](accuracy-stars-test.md), [goal configuration](goal-configuration-test.md)
and [path unlocks](path-unlocks-test.md). The current candidate uses the
[re-roll guide](rerolls-test.md). Older guides target their recorded rooms/versions.

## Later milestones, in order

After validating re-rolls and stabilizing current features, continue with this order.
The developer explicitly brought song replacement forward; this also supersedes the
earlier decision to keep the catalog exclusion generator as the final roadmap feature.

1. **Catalog exclusion generator.** Add a filterable Catalog table with song checkboxes
   and export a YAML-ready exclusion list to the clipboard and/or a file. Preserve exact
   song keys, leave existing room assignments unchanged, and agree on arrangement-level
   scope, columns and export actions before implementation.
2. **Guitarcade minigame investigation.** Investigate potential AP checks and unlocks
   only after stabilization, re-roll validation and the exclusion generator. Start with existing RSMods
   state/results code: identify the active minigame, fresh attempt boundaries, final
   score versus personal best, retries, abandonment, instrument/difficulty differences,
   and signal lifecycle/version compatibility. Assess configurable score checks and
   minigame unlocks, runtime validation needs, player experience and item/location balance.
   Distinguish AP eligibility unlocks from physical in-game menu restrictions. Produce
   findings labelled source-confirmed/runtime-verified/unverified and a proposed next
   step. This is a deferred investigation, not approval to implement checks, unlocks,
   hooks, offsets, dependencies or game-control behavior.
