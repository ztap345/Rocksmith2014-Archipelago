# Combined gameplay-goal, Songs layout and tuning test

Candidate **0.8.1**, slot-data schema **8**, existing telemetry-enabled DLL.
**No RSMods rebuild/deployment is needed.** Use this fresh room; updating a client cannot
undo the goal/release already recorded in the previous real run.

Seed **12373**, room **20232059295480813888**, slots **GameplayGoal** and **StarGoal**,
no password. Both use South Park Theme by Primus, primary Lead, about 38 seconds.
Each has three diagnostic stars at **0%, 1%, 2%**, five initial re-roll points, one
starting goal song and the same explicit one-song catalog. GameplayGoal requires actual
completion only; StarGoal also requires all stars to be earned through gameplay.
Lead starts unlocked; Rhythm and Bass have per-song unlock items. The catalog contains
all three real parts. This fresh combined room replaces the earlier goal-only test room.

## Install and start

1. Close old test clients/servers and Rocksmith. Install through Archipelago Launcher:

   ```text
   C:\Users\Admin\Documents\RocksmithArchipelago\Rocksmith2014-Archipelago\dist\rocksmith.apworld
   ```

   Restart the launcher. Candidate version: 0.8.1.
2. Start the server in Git Bash:

   ```bash
   cd /c/Users/Admin/Documents/RocksmithArchipelago/Rocksmith2014-Archipelago
   py -3.13 tools/dev.py --apworld dist/rocksmith.apworld server build/compact-songs/output/AP_20232059295480813888.zip --host 127.0.0.1 --port 38281
   ```

3. In the **server console**, before connecting:

   ```text
   /option release_mode disabled
   /option collect_mode disabled
   ```

4. Start the first installed client in another Git Bash terminal:

   ```bash
   "C:/ProgramData/Archipelago/ArchipelagoLauncher.exe" "Rocksmith 2014 Client" -- \
     --catalog "C:/Users/Admin/Documents/RocksmithArchipelago/Rocksmith2014-Archipelago/build/compact-songs/catalog.json" \
     --connect 127.0.0.1:38281 --slot GameplayGoal \
     --gameplay-store "C:/Users/Admin/Documents/RocksmithArchipelago/Rocksmith2014-Archipelago/build/compact-songs/completion-gameplay.sqlite3"
   ```

   Add `--telemetry-port YOUR_PORT` if RSMods is not using 53513. Keep this explicit
   catalog loaded; the normal cache is unchanged.

## Compact footer and path icons

1. Open Songs. Check at a normal window size and a narrower size (about 820 × 640):
   summary and legend should sit tightly below the table, with no large empty text bands
   or clipped text. They should wrap only when necessary. Search, filters and row details
   should behave as before. The full goal requirement remains available in Diagnostics.
2. In Arrangement, expect a green open lock next to Lead and closed locks next to Rhythm
   and Bass. Song access on the left and completion/stars on the right remain independent.
3. In the **server console**, grant one path item for the UI test:

   ```text
   /send GameplayGoal Song 01 Rhythm Unlock
   ```

4. Rhythm should change to an open lock while Bass stays locked. Click the row to confirm
   full text status and chart details remain available. This deliberate item grant is
   separate from the gameplay rewards checked below. A later duplicate of the same path
   item is harmless. Unavailable parts use a minus-circle icon; this song has all parts,
   so none should be unavailable in this fixture.
5. Each part should show its tuning on the same line. For this South Park Theme catalog,
   expect **Lead · E Standard**, **Rhythm · E Standard** and **Bass · E Standard**.
   Check at normal and narrow widths; long labels may shorten, with full text in details.
6. Search for `e standard`: the song should remain visible. Search for `drop d`: expect
   no matches in this one-song fixture. Clear the search to restore the row. Click the
   row and confirm each exact chart has its tuning listed. There are no new tuning filter
   or sort controls. Other catalog songs with differently tuned alternates list all distinct
   tunings for the path; unavailable parts show no tuning text, retaining just name/icon.

## Completion-only goal after AP collection

1. In the **server console**, simulate AP collection:

   ```text
   /send_location GameplayGoal Song Check 01
   /send_location GameplayGoal Song 01 — Accuracy Star 1
   /send_location GameplayGoal Song 01 — Accuracy Star 2
   /send_location GameplayGoal Song 01 — Accuracy Star 3
   ```

2. Expect completion and all stars filled in Songs, but **Goal 0/1**, no Encore and no
   goal announcement. `/reroll` should show **5 points**. The goal requirement should
   explicitly say gameplay required.
3. Launch Rocksmith through Steam with the guitar connected and telemetry enabled. At
   Song Options, wait about five seconds, then start South Park Theme Lead fresh.
   Confirm the client tracks the attempt despite its AP-completed icon. Let the entire
   song reach results with quiet strings. Avoid RR, restart and abandonment.
4. Expect **Goal 1/1**, Encore Clear and the goal announcement. No second completion/star
   rewards should appear. `/reroll` should still show **5 points**.
5. Close the client, stop the server cleanly with `/exit`, then restart it with the same
   command and save. Restart the same client command. Confirm Goal 1/1 is restored with
   no duplicated Encore/rewards. Close that client before switching slots.

## Star-required goal after AP collection

1. Start the client with the same command, replacing `--slot GameplayGoal` with
   `--slot StarGoal` and the ledger filename with `stars-gameplay.sqlite3`.
2. In the **server console**:

   ```text
   /send_location StarGoal Song Check 01
   /send_location StarGoal Song 01 — Accuracy Star 1
   /send_location StarGoal Song 01 — Accuracy Star 2
   /send_location StarGoal Song 01 — Accuracy Star 3
   ```

3. Expect all AP icons filled but **Goal 0/1**, no Encore and five points.
4. Wait at Song Options for readiness, then complete a fresh full-song attempt with quiet
   strings, aiming for **0% accuracy**. Expect Goal 0/1: gameplay completion and the 0%
   star have been earned, but the 1%/2% requirements have not. Filled AP icons stay filled.
5. Launch a fresh full-song attempt and play enough notes to earn **at least 2% accuracy**.
   Expect Goal 1/1, Encore and goal reporting after results. Re-roll points remain five;
   the AP-collected locations do not pay again. If the previous attempt legitimately
   reached 2%, an earlier goal at its results is expected.
6. Close Rocksmith, the client, server and launcher. Report both goal counters, five-point
   balances, successful tracking after collection and reconnect recovery. Preserve logs,
   room save and the two explicit ledgers if anything differs.

The automated regression uses the actual other-player goal/auto-collection handler;
manual `/send_location` grants reproduce the resulting AP check state without requiring
a second player to finish a game. The developer reported the condensed combined run
working; confirmation is **runtime-verified, tester-confirmed**, without an independent
log/ledger audit. The condensed run omitted the separate quiet StarGoal attempt, which
remains covered by automated tests.
