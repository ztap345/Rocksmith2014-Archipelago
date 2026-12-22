# Song re-roll test

Candidate **0.8.0**, slot-data schema **8**. Install the new APWorld; use the existing
telemetry-enabled RSMods DLL. **No native rebuild or deployment is needed.**

Prepared seed **12369**, room **88178973727380592445**, slot **RerollTest**, no password.
One starting Lead song, equivalent alternates enabled, two diagnostic stars at **0% and
100%**, both required for the goal. Re-roll currency starts at **5**, earns **2** per first
native-earned check, costs **2** untouched and **4** partially cleared.

The isolated catalog contains All I Wanna Do, 18 And Life and South Park Theme. Expected
purchase order is **All I Wanna Do → 18 And Life → South Park Theme**. The normal cached
catalog is untouched. This sequence uses a quiet full 18 And Life playthrough and a short
South Park Theme replay; the thresholds deliberately leave a star available for re-rolls.

## Install and start

1. Close old clients, servers and Rocksmith. Use Archipelago Launcher's **Install APWorld**:

   ```text
   C:\Users\Admin\Documents\RocksmithArchipelago\Rocksmith2014-Archipelago\dist\rocksmith.apworld
   ```

   Restart the launcher. The installed candidate should report version 0.8.0.
2. Start the fresh server in Git Bash:

   ```bash
   cd /c/Users/Admin/Documents/RocksmithArchipelago/Rocksmith2014-Archipelago
   py -3.13 tools/dev.py --apworld dist/rocksmith.apworld server build/rerolls/output/AP_88178973727380592445.zip --host 127.0.0.1 --port 38281
   ```

3. Enter in the **server console**, before joining:

   ```text
   /option release_mode disabled
   /option collect_mode disabled
   ```

4. Start the installed client in another Git Bash terminal:

   ```bash
   "C:/ProgramData/Archipelago/ArchipelagoLauncher.exe" "Rocksmith 2014 Client" -- \
     --catalog "C:/Users/Admin/Documents/RocksmithArchipelago/Rocksmith2014-Archipelago/build/rerolls/catalog.json" \
     --connect 127.0.0.1:38281 --slot RerollTest \
     --gameplay-store "C:/Users/Admin/Documents/RocksmithArchipelago/Rocksmith2014-Archipelago/build/rerolls/manual-gameplay.sqlite3"
   ```

   Add `--telemetry-port YOUR_PORT` if RSMods uses a port other than 53513. Use the explicit
   test catalog from the start. The room and ledger are fresh; do not reuse an old test save.
5. Launch Rocksmith through Steam **with the guitar connected**. Wait about five seconds
   at Song Options for connected telemetry and assignment readiness before each attempt.

## Untouched purchase and old attempt

1. In the **client terminal**, enter `/reroll`. Expect 5 points and Song 01 costing 2.
2. Start All I Wanna Do on Lead briefly. Confirm the client tracks an eligible attempt;
   pause without finishing. Enter `/reroll 1` in the client. Expect cost 2, balance 5,
   zero carried-over checks. The song and points must remain unchanged after preview.
3. Enter `/reroll 1 confirm`. Expect **18 And Life**, balance **3**, unchanged song number,
   unlocked Lead, empty completion/stars and unchanged goal designation. The old attempt
   becomes invalid; returning to it must not re-arm it. Exit that old attempt normally.
4. Enter `/reroll 1 confirm` again. Expect a missing/changed-preview message, with no charge.

## Earn, replace a partially cleared song and replay

1. Select 18 And Life Lead in Rocksmith, wait for readiness, and start a fresh attempt.
   Let the entire song reach results with quiet strings. Audio/chart must advance normally;
   do not use RR, restart or abandon. Aim below 100% accuracy.
2. After AP confirmation, expect completion plus the 0% star, with the 100% star empty.
   `/reroll` should show **7 points**: 3 remaining plus two newly earned checks × 2.
   The goal remains incomplete because the second star is required.
3. Enter `/reroll 1`. Expect cost **4** and **2 carried-over checks**. Confirm with
   `/reroll 1 confirm`. Expect **South Park Theme**, balance **3**, completion and the
   first star still filled, Lead still unlocked and the same goal requirement.
4. Select South Park Theme Lead in Rocksmith, wait for readiness, and launch a fresh full
   attempt. Let it finish with quiet strings. Expect no duplicate checks/items or points;
   `/reroll` must still show **3 points**, with the 100% star empty.
5. Preview and confirm again. Partial cost is 4, so expect **not enough points**, with no
   replacement or charge.

## Reconnect, server restart and AP-collected check

1. Close the client and exit Rocksmith. Stop the server cleanly with `/exit` so it saves.
   Restart the server using the same command and save; keep collection/release disabled.
2. Restart the client with the same explicit catalog and ledger. Expect South Park Theme,
   two carried-over checks, the unearned 100% star, unlocked Lead and balance **3**.
3. To exercise collection without earning currency, enter in the **server console**:

   ```text
   /send_location RerollTest Song 01 — Accuracy Star 2
   ```

   This is the only manual check grant in this test. Expect the last star, Encore and goal
   reporting, with balance still **3**. `/reroll 1` must now reject the fully cleared song.
4. Close the client, server and launcher. Report the balances, purchase order, carried-over
   icons, attempt invalidation and recovery result. If anything differs, preserve the room
   save, explicit ledger, client log and `RSMods_debug.txt`; do not reset or repeat the room.

Automated tests cover concurrent purchases, lost replies, pending target checks, receipt
replay, other-song preservation and exhausted replacement pools. Real-game validation of
this guide remains **unverified** until the tester reports the outcome.
