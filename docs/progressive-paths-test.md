# Progressive per-song unlock test

Candidate **0.9.0**, slot-data schema **9**. Install the new APWorld/client; keep the
existing telemetry DLL. **No RSMods rebuild or deployment is needed.** New progressive
rooms require the updated client; old schemas 1–8 keep their original unlock rules.

Fresh seed **12375**, room **19070228054675684505**, no password. Two slots:

- **BassFirst:** Song 01 = 18 And Life, initially locked; Song 02 = South Park Theme,
  initially open on Bass. Stages are Bass → Lead → Rhythm. Three diagnostic stars at
  0/1/2%, all songs required for a completion-only goal.
- **MultiStart:** Song 01 = South Park Theme, initially open on Lead+Bass together.
  One progressive copy adds Rhythm. No full playthrough is needed for this slot.

The explicit catalog contains these songs' real Lead/Rhythm/Bass charts, including
18 And Life's alternate Lead/Rhythm. Copies are independent per song; alternate charts
share their path's access. The sequence uses one full 38-second South Park playthrough.

## Install and start

1. Close old test clients/servers and Rocksmith. In Archipelago Launcher, Install APWorld:

   ```text
   C:\Users\Admin\Documents\RocksmithArchipelago\Rocksmith2014-Archipelago\dist\rocksmith.apworld
   ```

   Restart the launcher. Candidate version: 0.9.0.
2. Start the server in Git Bash:

   ```bash
   cd /c/Users/Admin/Documents/RocksmithArchipelago/Rocksmith2014-Archipelago
   py -3.13 tools/dev.py --apworld dist/rocksmith.apworld server build/progressive/output/AP_19070228054675684505.zip --host 127.0.0.1 --port 38281
   ```

3. In the **server console**, before joining:

   ```text
   /option release_mode disabled
   /option collect_mode disabled
   ```

4. In another Git Bash terminal, start BassFirst:

   ```bash
   "C:/ProgramData/Archipelago/ArchipelagoLauncher.exe" "Rocksmith 2014 Client" -- \
     --catalog "C:/Users/Admin/Documents/RocksmithArchipelago/Rocksmith2014-Archipelago/build/progressive/catalog.json" \
     --connect 127.0.0.1:38281 --slot BassFirst \
     --gameplay-store "C:/Users/Admin/Documents/RocksmithArchipelago/Rocksmith2014-Archipelago/build/progressive/bass-first.sqlite3"
   ```

   Append `--telemetry-port YOUR_PORT` if not using 53513. Keep the explicit catalog.

## Starting-stage credit and per-song isolation

1. Check initial state: Song 01 locked, all its parts locked; Song 02 unlocked on Bass
   only. Row details should show Song 01 at 0/3 and Song 02 at 1/3, with next stages
   Bass and Lead respectively.
2. In the **server console**, run these **one at a time**, checking after each:

   ```text
   /send BassFirst Song 02 Progressive Unlock
   /send BassFirst Song 02 Progressive Unlock
   /send BassFirst Song 02 Progressive Unlock
   ```

   First: Lead+Bass open (2/3). Second: all three open (3/3). Third: remains 3/3; no
   extra stage. Song 01 must stay locked throughout. Starting songs need only two
   actual copies to finish three stages because the first stage is already open.

## First copy opens the song; mid-attempt upgrades wait for a fresh attempt

1. In the **server console**:

   ```text
   /send BassFirst Song 01 Progressive Unlock
   ```

   Song 01 must immediately open on Bass (1/3), without a separate song item.
2. Launch Rocksmith through Steam with the guitar connected and telemetry enabled.
   Select **18 And Life, Lead**, wait about five seconds at Song Options, and start
   briefly while its Lead path is still locked in AP. The client must not arm it.
3. Pause that attempt. In the **server console**:

   ```text
   /send BassFirst Song 01 Progressive Unlock
   ```

   Song 01 should now show Lead+Bass open, Rhythm locked (2/3). Resume the old attempt
   briefly: it must remain unarmed/ineligible. Exit to Song Options without completing it.
4. In the **server console**:

   ```text
   /send BassFirst Song 01 Progressive Unlock
   ```

   Rhythm must open (3/3). No completion/star checks should have been earned yet.

## Multiple starting paths

Before completing any song, close the BassFirst client and start MultiStart:

```bash
"C:/ProgramData/Archipelago/ArchipelagoLauncher.exe" "Rocksmith 2014 Client" -- \
  --catalog "C:/Users/Admin/Documents/RocksmithArchipelago/Rocksmith2014-Archipelago/build/progressive/catalog.json" \
  --connect 127.0.0.1:38281 --slot MultiStart \
  --gameplay-store "C:/Users/Admin/Documents/RocksmithArchipelago/Rocksmith2014-Archipelago/build/progressive/multi-start.sqlite3"
```

Expect Lead+Bass already open together (1/2), Rhythm locked. In the **server console**:

```text
/send MultiStart Song 01 Progressive Unlock
```

Expect all three paths open (2/2). Close this client. Do this check before the full
playthrough below, because randomized rewards could otherwise deliver this item early.

## One full playthrough and recovery

1. Reopen BassFirst using its original command and ledger. Both songs should still be
   3/3. In Rocksmith select **South Park Theme, Lead**, wait about five seconds at Song
   Options for readiness, and start a fresh attempt.
2. Confirm the client tracks it. Let the full 38-second song reach results with quiet
   strings; avoid RR/restart/abandonment. Expect Song 02 completion and whichever stars
   the final counters earn (at 0%, completion plus the first star). Song 01 remains
   uncompleted. Goal progress should be 1/2, with no Encore. Randomized reward items may
   include more progressive copies; stages remain capped.
3. Close Rocksmith and the client, stop the server cleanly with `/exit`, then restart the
   same ZIP/save with the same command. Disable collection/release again before joining.
4. Reopen BassFirst with its same explicit catalog and ledger. Confirm stages remain 3/3
   for both songs, Song 02's progress is retained, and no duplicate rewards appear.
5. Close the client/server/launcher. Report the stage order, combined starting set,
   mid-attempt rejection, fresh eligible play and recovery. Preserve logs/save/ledgers if
   anything differs.

**Runtime-verified, tester-confirmed:** the developer reported following this sequence
exactly with all expected results, and confirmed Rocksmith, client, server and launcher
were closed afterwards. No independent log/ledger audit accompanied that confirmation.

Automated tests cover other starting/allowed sets, useful/progression item flags, actual
AP history replay, alternates sharing rewards, missing-chart stages, re-roll carry-over,
server-save recovery and old schema-8 access. Missing charts retain their configured stage
and display Unavailable; custom/reverse ordering and catalog-informed item generation
remain deferred.
