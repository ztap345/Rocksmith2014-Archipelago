# Configurable accuracy stars test

Candidate: **0.5.0**, slot-data schema 5. No RSMods rebuild/deployment is needed; the
existing DLL already sends final counters. Runtime checks remain deferred and goals
still require only song completion. This room uses South Park Theme by Primus, primary
Lead, about 38 seconds (PersistentID 86B6B5773BD33AB14A73C584C1A320CA).

The diagnostic thresholds are deliberately easy: **0%, 1%, 2%**. Two completed attempts
should demonstrate partial awards, goal without all stars, replay and remaining awards.
These are test settings, not recommended difficulty. Seed: 12361; room:
53397439122564364978; slot: AccuracyTest.

## Install, start and connect

1. Close Rocksmith, clients, launcher and old servers. Install `dist/rocksmith.apworld`
   using Archipelago Launcher's Install APWorld action, then restart the launcher.
2. In Git Bash, start the prepared server:

   ```bash
   cd /c/Users/Admin/Documents/RocksmithArchipelago/Rocksmith2014-Archipelago
   py -3.13 tools/dev.py --apworld dist/rocksmith.apworld server build/accuracy-stars/output/AP_53397439122564364978.zip --host 127.0.0.1 --port 38281
   ```

3. Before connecting, enter both commands in the **server console**:

   ```text
   /option release_mode disabled
   /option collect_mode disabled
   ```

   These are diagnostic room settings. Normal auto-release/collection may clear optional
   stars when the unchanged completion-based goal finishes. Disable those here to verify
   replay. Do not change the goal or use send/send_location during this test.
4. Start the installed client from a second Git Bash terminal:

   ```bash
   "C:/ProgramData/Archipelago/ArchipelagoLauncher.exe" "Rocksmith 2014 Client" -- \
     --catalog "C:/Users/Admin/Documents/RocksmithArchipelago/Rocksmith2014-Archipelago/build/accuracy-stars/catalog.json" \
     --connect 127.0.0.1:38281 \
     --slot AccuracyTest \
     --gameplay-store "C:/Users/Admin/Documents/RocksmithArchipelago/Rocksmith2014-Archipelago/build/accuracy-stars/manual-gameplay.sqlite3"
   ```

   No password. The explicit catalog prevents assignment from the full cache. The
   separate persistent test ledger leaves the normal ledger untouched. If your RSMods
   port differs from 53513, add the matching `--telemetry-port`.
5. Confirm one unlocked primary Lead South Park Theme row, three outline stars immediately
   left of the completion circle, and row details listing 0%, 1%, 2% thresholds.
6. Launch Rocksmith through Steam with your guitar connected. At the main menu/Song
   Options, wait for confirmed assignment and connected telemetry for about five seconds.
   Start a fresh attempt; confirm Tracking eligible attempt. Avoid RR.

## First completion and partial stars

1. Let the entire song play with strings quiet to aim for 0% accuracy. Music and chart
   must advance normally. Do not open RR or abandon the song. Zero judged notes cannot
   earn accuracy stars, even though a valid completion can still clear its base check.
2. At results, capture a screenshot and note the client's final accuracy log (hits/total).
   Expected at 0% with valid counters:
   - Completion clears and Star 1 fills; Stars 2 and 3 remain outlines.
   - Goal is reported and Encore Clear arrives despite outstanding stars.
   - The song remains eligible for a new attempt because stars remain.
3. Thresholds use exact hit/total ratios, not the rounded results-screen percentage.
   Stray hits may earn further tiers. If completion succeeds but the client reports
   accuracy unavailable, stop and report that message/screenshot rather than repeating
   attempts without usable counters.
4. The Incomplete filter should still show the song while stars remain, even with a
   filled completion checkmark. Row details should show the remaining percentages.

## Restart recovery and replay

1. Return Rocksmith to its main menu. Close the client and stop the server with `/exit`.
   Restart the same server command and re-enter both disabled release/collect options
   before reconnecting. Run the same client command, preserving its test ledger.
2. Confirm the same assignment, goal and tier statuses restore. Wait for readiness
   outside gameplay, then launch a fresh primary Lead attempt. Do not resume an attempt
   that began before reconnect/readiness.
3. Play normally to results, aiming comfortably above 2%. The remaining reached stars
   should fill together without another completion/Encore reward. If the first attempt
   earned only Star 1, this attempt should send Star 2 and Star 3.
4. Capture the results screenshot and compare the client accuracy log with awarded tiers.
   Filled stars represent AP check clearance, not a separate personal-achievement record.
5. Close/reopen the client with the same command. All three stars, completion and goal
   should persist without more rewards. Once all checks clear, further attempts do not
   need to arm; that is expected.
6. Close Rocksmith, client, launcher and server. Report both accuracies, tier awards,
   goal/replay/recovery results and any unexpected behavior.

## Configuration and compatibility

```yaml
Rocksmith 2014:
  accuracy_stars: 3
  accuracy_low_percent: 60
  accuracy_high_percent: 90
```

This gives 60%, 75%, 90%. Zero stars disables checks (the default); one uses the high
threshold. Up to five stars are supported. Endpoints are whole percentages in 0–100,
with low below high for multiple stars. Intermediate thresholds round half up to hundredths
of a percent. Settings are fixed at generation. Accuracy does not require maximum difficulty.
Old rooms (schemas 1–4) keep their behavior and do not gain stars; old clients reject
schema-5 rooms. Normal AP auto-release/collection can clear optional stars after goal.

The gameplay ledger upgrades schema 1 to 2 while preserving receipts/checks. Earlier
clients reject the upgraded ledger. This test uses its own store; normal 0.5.0 use upgrades
the default store when opened.

## Recorded validation

All 221 packaged tests passed in 69.816 seconds, including the Release bridge harness.
Coverage includes 0/1/5 tiers, stable IDs, item/location balance, multiplayer fill,
threshold boundaries, invalid/stale/zero counters, atomic rollback, ledger upgrade,
replay after completion, offline/lost-ACK recovery, schema-4 rooms and goals without
stars. Standard AP auto-release behavior is separately verified.

Stock AP 0.6.8 generated this room. Development and frozen stock-0.6.8 GUI/server/telemetry
checks passed using simulated final counters: partial/full awards, stars before the checkmark,
details/filters, narrow layout, legal reconnect replay and no duplicate items.

**Live run substituted for this diagnostic sequence — December 8, 2026:** the developer
reported the 40-song live run completed successfully, using three starting songs and
60%/75%/90% tiers. Read-only client-log/ledger inspection found 31 accepted results, all
with usable fresh accuracy, and 93 unique native awards (26 completions, 67 stars).
Reconstructing all batches from frozen claims and hit/total ratios found no discrepancies.
Replays awarded remaining tiers, and the client reported the goal once. This validates
real-game stars at the observed accuracies; it does not claim the two-attempt 0%/1%/2%
sequence above, exact threshold equalities or network-fault cases were manually exercised.
Those edge cases retain their recorded automated coverage. No source/configuration change
was made during the audit.
