# 1,000-song limit and ID-layout smoke test

**Runtime-verified, tester-confirmed:** the developer reported following this sequence
exactly with all expected results, then closing Rocksmith, the client, server and
launcher. This confirms the short-room gameplay/recovery checks below; maximum-size
performance remains unverified. No independent log/ledger audit was performed.

Candidate **0.10.0**, schema **10**. Install the new APWorld/client and generate fresh
rooms. No RSMods rebuild or deployment is needed. Automated tests already cover
1,000-song generation, all unlock modes, assignment, Song 1000 access and reconnect.
The isolated stock 0.6.8 client also passed assignment, unlock/reconnect and filtered
Song 1000 display. You do not need to play 1,000 songs.

The manual test uses South Park Theme by Primus. Its three real paths are in the
explicit fixture catalog. Song 01 starts on Lead; progressive copies add Rhythm,
then Bass. Three diagnostic stars use 0/1/2%; the goal requires completion only.

## Install and start

1. Close earlier clients/servers and Rocksmith. Use Archipelago Launcher → Install
   APWorld and select:

   ```text
   C:\Users\Admin\Documents\RocksmithArchipelago\Rocksmith2014-Archipelago\dist\rocksmith.apworld
   ```

   Restart the launcher and confirm version 0.10.0. Do not reuse an older room/save.

2. Start the fresh server in Git Bash:

   ```bash
   cd /c/Users/Admin/Documents/RocksmithArchipelago/Rocksmith2014-Archipelago
   py -3.13 tools/dev.py --apworld dist/rocksmith.apworld server build/song-capacity/gameplay/output/AP_28115055158225765471.zip --host 127.0.0.1 --port 38281
   ```

3. In the server console:

   ```text
   /option release_mode disabled
   /option collect_mode disabled
   ```

4. Start the installed client from another Git Bash terminal:

   ```bash
   "C:/ProgramData/Archipelago/ArchipelagoLauncher.exe" "Rocksmith 2014 Client" -- \
     --catalog "C:/Users/Admin/Documents/RocksmithArchipelago/Rocksmith2014-Archipelago/build/song-capacity/gameplay/catalog.json" \
     --connect 127.0.0.1:38281 --slot CapacityPlay \
     --gameplay-store "C:/Users/Admin/Documents/RocksmithArchipelago/Rocksmith2014-Archipelago/build/song-capacity/gameplay/manual.sqlite3"
   ```

   There is no room password. Append `--telemetry-port YOUR_PORT` if using a nondefault
   port. Keep the explicit catalog; do not scan/reload your normal catalog for this room.

## Short sequence

1. Confirm Song 01 is South Park Theme, unlocked on Lead. Rhythm/Bass should be locked.
2. In the server console, send one copy:

   ```text
   /send CapacityPlay Song 01 Progressive Unlock
   ```

   Confirm Rhythm opens while Bass stays locked. Repeat the same command once and
   confirm Bass opens. Do this before starting gameplay.
3. Launch Rocksmith with existing telemetry enabled. Wait for the client to connect,
   then play South Park Theme on Lead from the beginning through results. The attempt
   must arm and remain eligible. Avoid Restart/Riff Repeater for this short ID test.
4. Confirm Song 01 completes, reached accuracy stars clear, and Encore/goal is reported.
   The goal does not require all stars; 0% accuracy can earn only the first diagnostic
   tier when valid final judged-note counters are available.
5. Disconnect/reconnect the client. Confirm the same song, all three open paths,
   completion, earned stars and goal remain. Close everything and report the outcome.

The maximum-size fixture under `build/song-capacity/maximum/` contains synthetic
catalog entries. It is for automated capacity/UI tests, not native gameplay.
Full unfiltered 1,000-row responsiveness and sustained maximum-size gameplay overhead
remain separate profiling work.
