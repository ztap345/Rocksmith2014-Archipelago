# Rocksmith 2014 Archipelago roadmap

This is the canonical shared plan for the APWorld/client and its RSMods integration.
Use the [README](../README.md) for setup and commands,
and [development history](development-history.md) for investigations and recorded evidence.
Historical pending-work statements do not override the current decisions here.

## Current status

Version **0.8.0** is runtime-verified, tester-confirmed for **Windows Steam Rocksmith
2014 Remastered**, including deliberate point-funded song re-rolls.
The packaged client runs through stock Archipelago 0.6.8. Development uses the pinned
framework revision in [archipelago-dev.json](../archipelago-dev.json), with Python 3.13.
Other executable builds, Wine/Proton and fresh-machine distribution remain unverified.

**Runtime-verified, tester-confirmed:** local/mixed-game/remote-hosted runs, song unlocks,
completion and goal reporting, reconnect/offline/server-save recovery, catalog scan/load,
accuracy stars, configurable goals, path unlocks and equivalent alternate charts. Both
client UIs and native Release opt-in telemetry have passed their recorded manual tests.
The latest candidate packaged suite passed **257 tests**, including nine Release TCP
bridge tests. Its frozen stock AP 0.6.8 purchase/catalog-reload/reconnect smoke passed.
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
  server-collected checks count as completed, including toward goals.
- Goals use a fixed required-song set: count 0 or the full song count means all songs;
  a smaller positive count selects a fixed random subset. Requiring all configured
  accuracy stars on those songs is optional. This does not necessarily require 100%.
- Path unlocks are optional. Starting paths open with each song; additional permitted
  paths require that song's path items. Accepted alternate charts share path access
  and the song's completion/stars. Bonus/unknown variants are excluded in new rooms.
  **An all-arrangements completion goal is out of scope by the user's decision.**
- Path items replace filler without adding locations. Reject insufficient item budgets
  with configuration guidance. Missing parts are an accepted prototype limitation;
  an unlock cannot create a chart that is absent from the catalog.
- An attempt must be observed and authorized before play, reach results, and exceed
  half the actual chart duration in active playback. Pauses do not accrue active time;
  restarts begin fresh attempts; opening Riff Repeater invalidates the attempt.
- Persist decisions/checks before acknowledging native results. Preserve old-room
  behavior and avoid duplicate awards across paths, replays and reconnects.

## Remaining milestones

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

1. **Broader YAML review.** Discuss the developer's remaining configuration ideas, defaults,
   interactions and accessibility before adding options. Keep the current song, goal,
   star and path rules explicit in examples and error messages.
2. **Distribution and compatibility.** Finish native delivery and redistribution review,
   verify third-party notices, and test installation/update/rollback on another machine.
   The offline scanner and launcher packaging already work on the recorded machine.
3. **DeathLink/death-run design and implementation.** A received death invalidates the
   active attempt until a fresh attempt. Never force Rocksmith to stop, restart or exit.
   Define event sources, ordering against results, reconnect behavior and player feedback.
4. **In-game attempt-validity indicator.** Make AP eligibility and invalidation visible.
   Investigate existing RSMods overlay facilities and agree on the client/native status
   interface first. The current read-only bridge does not accept UI/gameplay commands.
5. **Further checks, when selected.** Runtime checks remain deferred until their value
   is agreed alongside existing completion/stars. Mastery, score and other game modes
   require their own source investigation and runtime evidence.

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
