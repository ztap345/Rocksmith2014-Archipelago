# DeathLink combined test

**Runtime-verified, tester-confirmed:** the developer reported following this sequence
exactly with all expected results, then closing Rocksmith, client, server, launcher and
peer. This is tester confirmation without an independent log/ledger audit. The optional
additional successful accuracy-slot run is not claimed as separately performed.

Candidate **0.11.0**, schema **11**. Install the APWorld/client; keep the existing
RSMods DLL. No native rebuild/deployment is needed. The existing attempt-status HUD
can display `DeathLink received` when enabled. This test needs three short South Park
Theme playthroughs and a local test peer, without another game or player.

Room seed 12380, ZIP `AP_50099443553929396725.zip`, no password:

- `DeathReceive`: one starting South Park Theme Lead chart, stars disabled, DeathLink on.
  Incoming deaths apply; outgoing accuracy deaths are disabled.
- `DeathAccuracy`: same chart, stars 60/75/90%, DeathLink on, completion-only goal.
  Below 60% fails the attempt and sends a death; exactly 60% passes. Minimum accuracy
  applies even though the goal does not require stars.
- `DeathPeer`: a test-tool slot. The local helper subscribes to linked events, prints
  received deaths and sends one when you type `death`. It does not play songs.

## Install and launch

1. Close earlier clients, servers, launcher and Rocksmith. In Archipelago Launcher,
   Install APWorld, selecting:

   ```text
   C:\Users\Admin\Documents\RocksmithArchipelago\Rocksmith2014-Archipelago\dist\rocksmith.apworld
   ```

   Restart the launcher and confirm version 0.11.0.
2. In Git Bash, start the fresh server:

   ```bash
   cd /c/Users/Admin/Documents/RocksmithArchipelago/Rocksmith2014-Archipelago
   py -3.13 tools/dev.py --apworld dist/rocksmith.apworld server build/deathlink/output/AP_50099443553929396725.zip --host 127.0.0.1 --port 38281
   ```

   In the server console:

   ```text
   /option release_mode disabled
   /option collect_mode disabled
   ```

3. In a second Git Bash terminal, start the verified local test peer:

   ```bash
   cd /c/Users/Admin/Documents/RocksmithArchipelago/Rocksmith2014-Archipelago
   .dev/venv/Scripts/python.exe build/deathlink/peer.py
   ```

   Wait for `READY`. Leave it running; `death` sends one event, `quit` closes it.
   This is an ignored development fixture, not an extra player dependency.
4. In a third terminal, launch the installed client:

   ```bash
   "C:/ProgramData/Archipelago/ArchipelagoLauncher.exe" "Rocksmith 2014 Client" -- \
     --catalog "C:/Users/Admin/Documents/RocksmithArchipelago/Rocksmith2014-Archipelago/build/deathlink/catalog.json" \
     --connect 127.0.0.1:38281 --slot DeathReceive \
     --gameplay-store "C:/Users/Admin/Documents/RocksmithArchipelago/Rocksmith2014-Archipelago/build/deathlink/manual-receive.sqlite3"
   ```

   Append `--telemetry-port YOUR_PORT` if needed. Keep the explicit fixture catalog.

## A. Incoming death, pause, fresh attempt and stars-disabled behavior

1. In Diagnostics, confirm DeathLink is `receive only (stars disabled)`. With Rocksmith
   at the main menu, type `death` in the peer terminal. It must not penalize the next song.
2. Start South Park Theme on Lead. Confirm the attempt becomes eligible. Pause normally
   after several seconds, then type `death` in the peer terminal.
3. Confirm the client reports DeathLink invalidation; with the native attempt HUD enabled,
   it should show `AP Invalid` / `DeathLink received`. Rocksmith must remain paused.
4. Resume and finish the song. The HUD should remain invalid during play. Song completion,
   goal evidence and re-roll points must not be earned from this attempt. No outgoing
   death should appear in the peer terminal.
5. Return to song options, let the client observe that state, then start a fresh attempt.
   Play through without another death. Accuracy has no minimum in this stars-disabled
   slot. Confirm completion and Encore/goal, with no outgoing death in the peer terminal.
6. Disconnect/reconnect the client. Confirm completion and goal remain.

## B. Below-minimum outgoing death and replay protection

1. Return Rocksmith to the main menu and close the client. Keep server and peer running.
2. Launch the accuracy slot with its separate fresh ledger:

   ```bash
   "C:/ProgramData/Archipelago/ArchipelagoLauncher.exe" "Rocksmith 2014 Client" -- \
     --catalog "C:/Users/Admin/Documents/RocksmithArchipelago/Rocksmith2014-Archipelago/build/deathlink/catalog.json" \
     --connect 127.0.0.1:38281 --slot DeathAccuracy \
     --gameplay-store "C:/Users/Admin/Documents/RocksmithArchipelago/Rocksmith2014-Archipelago/build/deathlink/manual-accuracy.sqlite3"
   ```

   Append your telemetry-port override if needed. Diagnostics should say `receive + send
   below 60%`.
3. Keep your normal working input setup. Start South Park Theme Lead and confirm eligible
   tracking. Deliberately allow enough notes to pass unplayed to finish below 60%.
   Let the entire song reach results; avoid RR, restart or abandonment.
4. Confirm the peer prints one `RECEIVED DEATH` from `DeathAccuracy`, with a below-60%
   cause. The client should report `Accuracy below DeathLink minimum`, without new
   completion, stars, goal evidence or re-roll points. No echo loop should occur.
5. Close and reopen this client with the same command/ledger while Rocksmith remains at
   results or the main menu. The failed result must remain failed and must not send
   another death merely because of reconnect/replay.
6. Close Rocksmith/client/server/launcher and type `quit` in the peer terminal. Report
   the results and any deviations. Passing at exactly 60% and success after the failed
   attempt are covered automatically; an additional successful native run is optional.

## Evidence boundaries

301 packaged tests passed, including twelve native harness tests. Stock AP 0.6.8 passed
incoming pause, durable reconnect, no echo, 59% failure/send, exactly-60% pass, replay
deduplication and stars-disabled completion, using simulated telemetry. The manual
peer was tested against a temporary unsaved room. The developer subsequently confirmed
this native sequence passed. Death notifications have no delivery acknowledgment:
they are not retried after a lost connection or process crash; failed results stay stored.
