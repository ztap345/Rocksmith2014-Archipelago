# Path unlocks and alternate charts test

Candidate **0.7.0**, slot-data schema **7**. Install the new APWorld; no RSMods rebuild
or deployment is needed. Use the existing telemetry-enabled DLL and matching TCP port.

The prepared room uses **18 and Life by Skid Row** (about four minutes), which has
primary/alternate Lead, primary/alternate Rhythm and primary Bass. Two full playthroughs
exercise free Alternate Lead, a naturally received Rhythm unlock, shared stars and goal.
The preliminary locked-path check is brief; automated tests cover full rejected results.

Seed 12368, room **87932441729533384247**, slot **PathTest**, no password. One starting
song, Lead initially available, Rhythm/Bass locked, alternates enabled. Three diagnostic
accuracy stars at **0%, 1%, 2%**; all are required for the goal. These are test thresholds.

Verified generated placement:

| Check | Item |
| --- | --- |
| Song completion | Song 01 Rhythm Unlock |
| Accuracy Star 1 (0%) | Practice Token |
| Accuracy Star 2 (1%) | Song 01 Bass Unlock |
| Accuracy Star 3 (2%) | Practice Token |
| Encore | Encore Clear |

## Install and start

1. Close Rocksmith, clients, launchers and old servers. Use the stock Archipelago
   Launcher's Install APWorld action to install:

   ```text
   C:\Users\Admin\Documents\RocksmithArchipelago\Rocksmith2014-Archipelago\dist\rocksmith.apworld
   ```

   Restart the launcher after installation. The candidate version is 0.7.0.
2. In Git Bash, start the server:

   ```bash
   cd /c/Users/Admin/Documents/RocksmithArchipelago/Rocksmith2014-Archipelago
   py -3.13 tools/dev.py --apworld dist/rocksmith.apworld server build/path-unlocks/output/AP_87932441729533384247.zip --host 127.0.0.1 --port 38281
   ```

3. Before connecting, enter in the **server console**:

   ```text
   /option release_mode disabled
   /option collect_mode disabled
   ```

   Do not use send/send_location or collect/release commands during this test; the room
   naturally delivers the needed path items from the checks above.
4. Start the installed client from another Git Bash terminal:

   ```bash
   "C:/ProgramData/Archipelago/ArchipelagoLauncher.exe" "Rocksmith 2014 Client" -- \
     --catalog "C:/Users/Admin/Documents/RocksmithArchipelago/Rocksmith2014-Archipelago/build/path-unlocks/catalog.json" \
     --connect 127.0.0.1:38281 --slot PathTest \
     --gameplay-store "C:/Users/Admin/Documents/RocksmithArchipelago/Rocksmith2014-Archipelago/build/path-unlocks/manual-gameplay.sqlite3"
   ```

   Add `--telemetry-port YOUR_PORT` if RSMods is not using 53513. The explicit catalog
   contains only this song's five eligible charts; the normal cached catalog is untouched.
5. Confirm one song row, Lead Unlocked, Rhythm/Bass Locked, three empty stars, Goal 0/1,
   and the all-stars goal requirement. Row details should list all five chart IDs, with
   both Lead charts sharing Lead access and both Rhythm charts sharing Rhythm access.
6. Launch Rocksmith through Steam with the guitar connected. At Song Options, wait about
   five seconds for confirmed assignment and connected telemetry before each new attempt.

## Locked path and free alternate

1. Start the song on **primary Rhythm** while it is locked. Play briefly and inspect the
   client. It should not track an eligible AP attempt; the generic "not armed" status is
   expected for this locked path. Return to Song Options without completing it. No checks
   or items should have been awarded.
2. Wait for readiness, select **Alternate Lead**, and start a fresh full-song attempt.
   Confirm Tracking eligible attempt without receiving any Lead/alternate unlock item.
3. Let the entire song reach results with quiet strings, aiming for 0% accuracy. Chart
   and audio must advance normally; do not enter RR, restart or abandon this attempt.
4. With valid 0% counters, expect completion and Star 1, Song 01 Rhythm Unlock plus one
   Practice Token, Rhythm Unlocked, Bass still Locked, and Goal still 0/1. Capture the
   results screen and client status. If stray notes earned higher tiers, report that;
   it did not exercise the intended partial-star case.

## Shared stars on another path

1. Return to Song Options. Disconnect/reconnect the client as PathTest. Confirm the same
   assignment and five chart IDs, Rhythm access, completion/Star 1 and Goal 0/1 restore.
2. Wait for readiness, then start a fresh full attempt on **Alternate Rhythm**. Confirm
   it is eligible using the same Rhythm unlock; there is no separate alternate item.
3. Play normally above 2% accuracy and let the full song reach results. Expect only the
   two remaining star checks, Bass Unlock and one Practice Token, Goal 1/1 and Encore
   Clear. Completion and Star 1 must not award their items again. Bass should show Unlocked.
4. Once all checks are cleared, further plays need not arm: there are no remaining rewards.

## Save/restart recovery

1. Close Rocksmith and the client. Enter `/exit` in the server console so it saves.
2. Restart the same room with the same command, preserving its save. Reopen the client
   with the same explicit catalog/ledger command.
3. Confirm identical assignment/chart IDs, Rhythm/Bass access, completed checks and goal,
   with no duplicate item delivery. Close the client, server and launcher afterwards.
4. Report both path states, Alternate Lead/Rhythm behavior, shared rewards, recovery and
   any accuracy/counter warnings.

## Recorded result

**Runtime-verified, tester-confirmed — December 13, 2026:** the developer reported
following this sequence exactly. Locked-path rejection, Alternate Lead/Rhythm access,
shared rewards and recovery all worked. Rocksmith, the client, server and launcher were
closed. This completes real-game validation for the version-0.7.0 path-unlock increment.
The record reflects the tester's confirmation, without an independent log/ledger audit.
The passing 244-test packaged suite applies to unchanged implementation.
