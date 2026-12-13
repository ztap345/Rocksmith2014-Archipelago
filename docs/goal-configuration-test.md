# Goal configuration test

Candidate **0.6.0**, slot-data schema **6**. No RSMods rebuild or deployment is needed.
Use the existing telemetry-enabled DLL and matching TCP port. The prepared room uses
South Park Theme by Primus, primary Lead, about 38 seconds. Diagnostic star thresholds
are **0%, 1%, 2%**, not recommended difficulty settings.

The two-slot room is seed 12365, archive `AP_48444895313526358691.zip`:

- `CompletionOnly`: one song, `goal_song_count: 0` (all), star goal requirement off.
- `StarGoal`: one song, `goal_song_count: 1` (equal counts means all), star goal requirement on.

Positive subset selection, invalid counts, disabled-star fallback and old-room compatibility
are covered by automated tests. This manual test focuses on real gameplay and goal reporting.

## Install and start the server

1. Close the client, launcher and old test servers. Install this checkout's
   `dist/rocksmith.apworld` using the stock Archipelago Launcher's Install APWorld action,
   then restart the launcher. Verify version 0.6.0 if inspecting installed world metadata.
2. In Git Bash:

   ```bash
   cd /c/Users/Admin/Documents/RocksmithArchipelago/Rocksmith2014-Archipelago
   py -3.13 tools/dev.py --apworld dist/rocksmith.apworld server build/goal-configuration/output/AP_48444895313526358691.zip --host 127.0.0.1 --port 38281
   ```

3. Before connecting either slot, enter these in the **server console**:

   ```text
   /option release_mode disabled
   /option collect_mode disabled
   ```

   This prevents server auto-clear from masking the partial-star test. Do not use
   `/send`, `/send_location`, release or collect commands during this gameplay sequence.

## Completion-only control

1. Start the installed client from another Git Bash terminal:

   ```bash
   "C:/ProgramData/Archipelago/ArchipelagoLauncher.exe" "Rocksmith 2014 Client" -- \
     --catalog "C:/Users/Admin/Documents/RocksmithArchipelago/Rocksmith2014-Archipelago/build/goal-configuration/catalog.json" \
     --connect 127.0.0.1:38281 --slot CompletionOnly \
     --gameplay-store "C:/Users/Admin/Documents/RocksmithArchipelago/Rocksmith2014-Archipelago/build/goal-configuration/manual-gameplay.sqlite3"
   ```

   No password. If RSMods uses a port other than 53513, add `--telemetry-port YOUR_PORT`.
   The explicit catalog prevents an unrelated full-library assignment. The separate ledger
   leaves normal gameplay history unchanged.
2. Confirm one unlocked South Park Theme row, three stars left of the completion icon,
   Goal 0/1 and **Goal requirement: Completion only**.
3. Launch Rocksmith through Steam with the guitar connected. At Song Options, wait for
   assignment readiness and connected telemetry for about five seconds, then start a fresh
   full-song attempt. Confirm the client tracks an eligible attempt. Avoid Riff Repeater.
4. Let the full chart and audio advance to results while keeping strings quiet, aiming for
   0% accuracy. Expect completion, the 0% star (if valid judged-note counters exist),
   Goal 1/1, Encore Clear and goal reporting even with higher stars missing.
5. Record the final accuracy/counters and client goal status. Return to Song Options,
   then close only the client. Leave the server running.

## Star-required goal

1. Run the same client command with `--slot StarGoal` instead of `CompletionOnly`.
2. Confirm the same song, Goal 0/1 and **Completion + all accuracy stars (highest: 2%)**.
   Wait at Song Options for readiness/telemetry for five seconds before a new attempt.
3. Complete another full attempt with quiet strings. With valid 0% accuracy, completion
   and Star 1 clear, but **Goal remains 0/1**, Encore is not awarded and no goal is reported.
   Completion and goal progress are intentionally different here.
4. Capture the results screen and client status. If stray notes earned all stars, this did
   not exercise the partial case; report that rather than treating it as a failed gate.
5. Disconnect/reconnect the client. Confirm the same assignment and partial stars restore,
   with Goal still 0/1. Return to Song Options and wait for readiness before replaying.
6. Play normally through a fresh full attempt, aiming above 2% accuracy. Expect remaining
   stars to clear, Goal 1/1, Encore Clear and goal reporting. The previously completed base
   check and first star must not award duplicate items.

## Persistence

1. Close Rocksmith and the client. Stop the server normally so it saves, then restart it
   using the same command and room ZIP; do not delete its save.
2. Reopen the client as StarGoal. Confirm the same arrangement, all stars, Goal 1/1 and
   completed goal restore without duplicate item delivery. CompletionOnly should also
   remain completed when reconnected.
3. Close the client, server, Rocksmith and launcher. Report whether both goal behaviors,
   partial-star replay and reconnect/server-restart recovery matched, including any
   accuracy/counter warnings.

## Recorded result

**Runtime-verified, tester-confirmed — December 13, 2026:** the developer reported
following this sequence exactly. Both goal rules, partial-star reconnect, replay and
server-restart recovery worked. Rocksmith, the client, server and launcher were closed.
This completes the real-game validation gate for version 0.6.0's goal configuration.
This record reflects the tester's confirmation; no separate runtime log/ledger audit
was performed for this documentation update. The previously passing 230 packaged tests
apply to unchanged implementation.

The subsequent test audit removed four redundant/framework-only tests and consolidated
test organization. All 226 remaining packaged tests passed, including the nine native
Release bridge tests. Production code and the tested APWorld binary were unchanged, so
the tester-confirmed result above continues to apply without repeating the game sequence.
