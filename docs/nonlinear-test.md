# Combined nonlinear progression and goals test

Candidate: APWorld/client **0.4.0**, schema 4. No RSMods rebuild or deployment is needed.
Use the existing enabled telemetry DLL and port. This fresh local room covers both new
goals, individual access items, independent Locked/Completed labels and reconnect.
It needs only two normal 38-second South Park Theme playthroughs. Console commands
deliberately simulate AP-cleared checks and item delivery to keep this diagnostic short.

## Preparation

1. Close Archipelago clients/launcher. Install `dist/rocksmith.apworld` through the
   normal APWorld installation flow and restart the launcher. This installs the candidate;
   the previous room remains usable with this client, but has its original linear rules.
2. From `C:/Users/Admin/Documents/RocksmithArchipelago/Rocksmith2014-Archipelago`
   in Git Bash, start the prepared server:

   ```bash
   py -3.13 tools/dev.py --apworld dist/rocksmith.apworld server build/nonlinear/output/AP_23428265670134949755.zip --host 127.0.0.1 --port 38281
   ```

   Do not use `--disable_save`; reconnect/restart should restore progress. Use this
   fresh room once. Its seed is 12358 and seed name is 23428265670134949755.
3. Open Rocksmith Client from the Archipelago launcher and leave it disconnected.
4. Explicitly load `build/nonlinear/catalog.json` on Catalog **before connecting**.
   Wait for any startup catalog operation to finish first. This three-record
   diagnostic catalog is important: loading the full catalog first would assign
   different songs permanently in this room. Once the small catalog is loaded, connect
   to `127.0.0.1:38281` and answer the slot prompt with **AllSongs**. There is no password.
   Wait for assignment confirmation and verified local availability. Expected primary Lead assignments:

   | Slot | Check 01 | Check 02 | Check 03 | Starting song | Goal |
   | --- | --- | --- | --- | --- | --- |
   | AllSongs | South Park Theme | 18 And Life | All I Wanna Do | 01 | All three |
   | RandomGoals | All I Wanna Do | South Park Theme | 18 And Life | 02 | Only 02 |

## All Songs and independent indicators

1. Confirm AllSongs has 1/3 songs unlocked, 0/3 checks completed and 0/3 goal songs
   completed. Check 01 is Unlocked; 02 and 03 are Locked.
2. In the **server console**, enter:

   ```text
   /send_location AllSongs Song Check 03
   ```

   Check 03 must show **Access: Locked | Check: Completed**. It contains filler in
   this prepared seed, so it cannot grant an access item that obscures this test.
   The goal count becomes 1/3; no goal should be reported.
3. In the server console:

   ```text
   /send AllSongs Song 03 Unlock
   ```

   Check 03 becomes **Unlocked | Completed**. Check 02 stays Locked and Not completed.
   This verifies that a later-numbered unlock does not open earlier songs.
4. In the server console:

   ```text
   /send_location AllSongs Song Check 02
   ```

   Check 02 becomes Locked plus Completed, and goal progress becomes 2/3. There must
   still be no Encore clearance or goal. AP-cleared checks count without unlocking access.
5. Launch Rocksmith. Plug in the guitar, select **South Park Theme — Primus, primary
   Lead**, and wait until the client is ready before starting. Play normally to results
   without RR. Verify music/notes advance. Expect Check 01 Completed, goal progress 3/3,
   one Encore Clear item and goal reported. No accuracy threshold is required.
6. Close the client. Reopen, reconnect as AllSongs, and explicitly load the same small
   catalog if necessary. Confirm the same assignments, access/check states and goal.

## Fixed random subset

1. Close the AllSongs client and reopen Rocksmith Client. Explicitly load the same
   diagnostic catalog while disconnected, then connect to the same room as **RandomGoals**.
2. Confirm Check 02 (South Park Theme) is Unlocked and labelled **Goal song**. Checks
   01 and 03 are Optional. Check 03 may already be Unlocked from the AllSongs playthrough;
   receiving that particular item must not unlock Check 01. Optional checks may also
   show Completed due to normal AP collection after AllSongs finished; that is valid.
3. Start a fresh **South Park Theme primary Lead** attempt after readiness and play
   normally to results. Expect Check 02 Completed, goal progress 1/1, one Encore Clear
   and goal reported. Check 01 is optional and must not be required for the goal.
   Normal AP release after goal may subsequently clear optional checks or deliver keys.
4. Close the client and stop the server with `/exit`. Restart the same server command,
   reconnect as RandomGoals and load the same catalog if needed. Verify the same goal
   song, mapping, progress and finished status, without another Encore reward.
5. Close Rocksmith, the client, launcher and server. Report any unexpected states.

The automated suite separately covers actual AP auto-collection, old-room behavior,
duplicate items, malformed new slot data, gameplay eligibility and native transport.

## Recorded outcome and catalog recovery

On December 6, 2026, the tester confirmed these initial AllSongs observations: an unlock
changed access without completing its check, AP-clearing Check 02 left it locked, and
normal gameplay completed Check 01. Final AllSongs goal reporting was not explicitly
confirmed. Its full flow remains covered by real-server automated tests.

The initial RandomGoals slot was joined before loading the small catalog and therefore
saved non-test assignments. Loading a different catalog does not reroll that mapping.
A separate retry room was prepared without deleting the original save or assignments.
Its seed is 12359, seed name 18843827296143456661, slot RandomGoalsRetry. Required Check
02 is South Park Theme primary Lead and starts unlocked; the two other songs are optional.

From the repository root in Git Bash, its server command is:

```bash
py -3.13 tools/dev.py --apworld dist/rocksmith.apworld server build/nonlinear-retry/output/AP_18843827296143456661.zip --host 127.0.0.1 --port 38281
```

Its installed-client command supplies the catalog explicitly before connection:

```bash
"C:/ProgramData/Archipelago/ArchipelagoLauncher.exe" "Rocksmith 2014 Client" -- \
  --catalog "C:/Users/Admin/Documents/RocksmithArchipelago/Rocksmith2014-Archipelago/build/nonlinear-retry/catalog.json" \
  --connect 127.0.0.1:38281 \
  --slot RandomGoalsRetry
```

Return Rocksmith to the main menu and wait for assignment/catalog/telemetry readiness
before starting a fresh song attempt. An attempt that began before readiness, or uses
an unavailable arrangement, cannot be armed retroactively.

**Tester-confirmed runtime result:** the tester followed the retry sequence exactly,
confirmed South Park Theme armed, the random-subset goal completed and reconnect recovery
worked. The retry sequence included closing the client/server, restarting the same room
and checking restored goal state. Rocksmith, client and server were closed afterward.
No source change, APWorld reinstall or RSMods rebuild was needed for this recovery.
