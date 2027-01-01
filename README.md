# Rocksmith 2014 Archipelago

Standalone APWorld prototype for the Windows Steam version of Rocksmith 2014 Remastered.
This prototype supports seed generation, a read-only local catalog exporter/resolver,
and a diagnostic TCP receiver. The external client can authenticate with an Archipelago
server, receive items, assign local arrangements on first join, and restore the same
assignment from the room save. Eligible observed gameplay completions can now report
AP checks and the final goal. The December 4 South Park Theme test verified abandonment/RR
exclusion, valid completion, offline recovery, reconnect and goal without duplicate rewards.
Broader song/executable compatibility remains unverified.

The [shared roadmap](docs/roadmap.md) is the canonical current plan for this project and
its RSMods integration. The [development history](docs/development-history.md) preserves
investigations, design decisions and validation records. Contributors should start with
the roadmap and the development setup below; local test artifacts are not required.

The [current YAML guide](docs/configuration.md) covers all options and defaults for
**0.11.0**, including opt-in [DeathLink](docs/configuration.md#deathlink),
the consolidated `path_unlock_mode` setting and 1,000-song
limit. Rooms created before 0.10.0 need regeneration; see the [ID layout](docs/id-layout.md)
and [short validation sequence](docs/song-capacity-test.md). The
[basic profile](examples/Rocksmith.yaml) defaults to Lead and standard/drop tunings;
the [progressive profile](examples/progressive/Rocksmith.yaml) uses 40 songs and ten
goal songs. Earlier version records below describe their original validation conditions.

## Repository layout

- `rocksmith/`: generation, APWorld manifest and lazy launcher registration.
- `rocksmith/accuracy.py`: stable accuracy-star IDs, thresholds and final-counter validation.
- `rocksmith/paths.py`: stable per-song path items, access and item-budget validation.
- `rocksmith/client/`: packaged external client runtime and scanner resource.
- `examples/Rocksmith.yaml`: a minimal player configuration.
- `rocksmith/client/catalog.py`: standard-library catalog validation and arrangement ID lookup.
- `rocksmith/client/catalog_scan.py`: asynchronous exporter wrapper with cancellation and validated cache publication.
- `rocksmith/client/catalog_storage.py`: Archipelago cache location, startup-path selection and saved installation folder.
- `rocksmith/client/telemetry.py`: standard-library diagnostic TCP receiver and durable receipts.
- `rocksmith/client/client.py`: CommonClient-based AP connection, slot-data and item status.
- `rocksmith/client/ui.py`: server/status controls using Archipelago's existing UI and terminal prompts.
- `rocksmith/client/catalog_ui.py`: Catalog summary, scan/load controls and advanced path details.
- `rocksmith/client/catalog_view.py`: read-only catalog counts and operation status presentation.
- `rocksmith/client/assignments.py`: deterministic proposals and validation of server-stored arrangement mappings.
- `rocksmith/client/path_assignments.py`: immutable package/chart grouping for path unlocks.
- `rocksmith/client/gameplay.py`: observed-attempt authorization, durable accepted checks and AP goal reporting.
- `rocksmith/client/catalog_reader.py`: bundled Python archive metadata reader.
- `rocksmith/client/scanner_bundle.py`: offline scanner dependency verification and extraction.
- `tests/`: world, catalog, receiver, and optional native transport tests.
- `archipelago-dev.json`: upstream source commit, archive checksum, and development Python version.
- `tools/dev.py`: setup, test, package, and generation commands.
- `tools/dev_environment.py`: pinned source download and isolated environment setup.
- `tools/tests/`: offline tests for dependency integrity and setup failures.
- `docs/roadmap.md`: canonical current plan, decisions and parallel-work candidates.
- `docs/development-history.md`: archived investigations and runtime evidence.

The package imports Archipelago's existing APIs and requires no modifications to
Archipelago core. Development uses upstream Archipelago revision
`8d0b7201c87e333c65cd8d8fe0a1dc69db50cc47` (0.6.9), recorded in
`archipelago-dev.json`. Setup verifies the downloaded source ZIP against its recorded
SHA-256 before extraction. Python 3.13 is required for managed setup; the tested patch
version is 3.13.17. The packaged client also passed generation, launcher startup and
client/server join/rejoin on an isolated stock Archipelago **0.6.8** Windows runtime
(Python 3.13.15). The APWorld minimum is 0.6.8; other core versions remain unverified.

## Prototype generation rules

`song_check_count` selects 1–1,000 song-completion checks (default 10).
`starting_song_count` makes a random set available immediately (default 2, capped to
the song count). Every remaining song has its own item, such as `Song 07 Unlock`.
Receiving that item opens only Song Check 07, independent of other unlocks. The Songs
tab identifies the locally assigned artist/title/arrangement for each numbered item.
Global AP item names remain numbered because assignment happens after generation.

`goal_song_count: 0` (default) requires all assigned songs. A positive count selects that
many specific random goal songs at generation; equal song/goal counts also mean all songs.
Counts above `song_check_count` fail generation. The set is revealed in the client and
persists with the room; this is not an "any N songs" goal. The separate `goal` YAML option
has been removed: replace `goal: all_songs` with `goal_song_count: 0`, or remove
`goal: random_subset` and retain its positive count when updating older YAML files.

`goal_requires_all_accuracy_stars: false` (default) requires completion only. Set it to
`true` to require completion and every configured accuracy star on each goal song.
Optional songs' stars do not gate the goal. With stars disabled it remains completion-only.
All configured stars means the highest configured threshold, not necessarily 100%.
Completion and required stars need eligible gameplay evidence as well as AP confirmation.
AP-collected checks remain filled and deliver rewards, but do not advance the goal alone.

After the required checks are confirmed, the client clears the separate `Encore`
location. Its fixed `Encore Clear` item permits goal reporting. Each song check contains
a randomized item; the pool has one unique unlock per locked song and one `Practice
Token` filler per starting song. This keeps N song checks plus Encore balanced. Accuracy
stars add one location per tier per song and the same number of Practice Tokens to the
shuffled pool. They do not add song assignments; their goal requirement is opt-in.
Optional path items replace that filler without adding checks; see
[path unlocks](#path-unlocks-and-equivalent-alternate-charts).

Logical access is enforced by the client; this prototype does not hide songs inside
Rocksmith. Completion requires an eligible observed attempt reaching results, with Riff
Repeater invalidating that attempt. Configurable final-accuracy stars are optional.
Runtime checks, mastery and score checks remain deferred.

Locations have fixed IDs independent of the installed library. Encore is `0x52530100`;
song completions follow it, while unlock types and star tiers use separate blocks.
See the complete [allocation](docs/id-layout.md). IDs are checked against the locally
loaded worlds, but are not globally reserved.

## Options and slot data

- `excluded_song_keys`: exact, case-sensitive song keys, excluding every arrangement
  of that song. Use identifiers rather than song display names.
- `excluded_arrangement_ids`: individual PersistentIDs, exactly 32 hexadecimal digits;
  normalized to uppercase.

Both default to empty lists. Generation validates identifier syntax without needing a
catalog. Whether identifiers resolve, or leave enough eligible arrangements, must be
checked by the future client before saving an assignment.

New rooms use slot-data schema 5 and APWorld/client 0.5.0. Checks carry their specific
required item ID (null for starting songs), and slot data records the goal mode and fixed
required location set, alongside existing filters and assignment inputs. Accuracy targets
are stored as integer hundredths of a percent. Older clients reject this schema. This
client also supports schemas 1–3 with their original linear rules and schema 4 with its
nonlinear completion-only rules; existing room assignments are not rerolled.

## Development commands

Install Python 3.13 and Git, then run from this repository in Git Bash:

```bash
py -3.13 tools/dev.py setup
py -3.13 tools/dev.py test
py -3.13 tools/dev.py build
py -3.13 tools/dev.py generate
```

On platforms without the Windows `py` launcher, use your Python 3.13 executable in its
place. Setup downloads the pinned upstream source into `.dev/archipelago-<commit>/`
and creates an isolated `.dev/venv/`. It installs Archipelago's declared core and bundled
world requirements, plus the setuptools compatibility dependency used by ModuleUpdate,
then runs `pip check`. Git is needed for a bundled world's Git-based requirement.
The first setup requires network access. Rerunning setup reuses a verified cached source
archive/source tree and checks the environment again; package installation may use the
network. A failed installation leaves the environment marked unready and can be retried.

Test/build/generate automatically relaunch in the managed environment. They never run
setup or download dependencies implicitly. The world is loaded without installing or
copying it into Archipelago; automatic dependency updates and settings saves are disabled
during these commands. Downloaded sources, environments, readiness records, and caches
under `.dev/` are ignored by Git and are not included in the APWorld.

The Archipelago source revision and archive bytes are pinned. Its Python dependencies
follow the requirements at that revision, including any version ranges and transitive
dependencies; this is not a complete lock of every installed wheel. Managed source and
venv directories are disposable development files: do not edit or move them. A deliberate
Archipelago upgrade requires updating the commit and verified checksum in
`archipelago-dev.json` and rerunning setup. A changed pin invalidates old readiness.

Build produces `dist/rocksmith.apworld`, using APWorldContainer for the container-format
metadata. Generate uses the example YAML and seed 12345, writing a seed ZIP and spoiler
under `build/generation/`. Override `--players`, `--seed`, or `--output` after `generate`.
Build outputs and IDE settings are ignored by Git.

Test the actual archive in a fresh process:

```bash
py -3.13 tools/dev.py --apworld dist/rocksmith.apworld test
py -3.13 tools/dev.py --apworld dist/rocksmith.apworld generate --output build/packaged-generation
```

An existing source checkout remains available as an explicit override:

```bash
../Archipelago/.venv/Scripts/python.exe tools/dev.py --archipelago ../Archipelago test
```

With `--archipelago`, the calling interpreter and supplied checkout are used instead of
the managed dependency; its revision is not required to match the pin. Prepare that
environment yourself. Do not use an environment with another Rocksmith APWorld installed.
The dependency-management tests can also run without Archipelago or setup:

```bash
py -3.13 -m unittest discover -s tools/tests -v
```

## Next milestones

See the [shared roadmap](docs/roadmap.md#remaining-milestones) for current priorities,
parallel-work candidates and deferred improvements. Completion, stars, goal configuration
and path unlocks have passed their recorded runtime tests; the remaining work includes
broader YAML review, distribution/clean-machine validation and future DeathLink/indicator
design. The roadmap is authoritative for planning; sections below retain feature details.

### Feature proposals

Track proposed gameplay and progression changes in the [shared roadmap](docs/roadmap.md).
Keep design decisions there so this README does not become a second planning document.

## Installable APWorld and launcher client

`dist/rocksmith.apworld` version **0.11.0** contains both the generation world and
the external client. It adds **Rocksmith 2014 Client** to Archipelago's launcher using
the same lazy component convention as APQuest/SC2. No Archipelago core patches,
separate client executable, development checkout or virtual environment are needed
to run the installed client. The source build remains `py -3.13 tools/dev.py build`.

Install with the stock launcher's **Install APWorld** action and select that archive,
then restart the launcher. Open **Rocksmith 2014 Client**. Standard terminal prompts
still handle slot name/password; room links using `archipelago://` are supported.
The existing `tools/dev.py client` command remains available for development.

Catalog cache location and explicit `--catalog` overrides are unchanged. The default
durable gameplay ledger is now in the OS user-data directory, normally
`%LOCALAPPDATA%\Archipelago\rocksmith\gameplay.sqlite3` on Windows. This survives
APWorld replacement and cache cleanup. Nothing automatically moves/deletes existing
development ledgers; use `--gameplay-store` with an existing ledger when needed.

The native RSMods DLL is still installed separately. The production-support candidate
adds explicit-opt-in Release support; see the Release smoke test below. Packaging the
client did not change the native DLL or require an APWorld update. Catalog scans now
use the bundled offline Python reader and native dependencies; no PowerShell or RSMods
parser DLLs are required. Native RSMods redistribution remains separate work.

Launcher arguments can be passed using its standard separator, for example:

```bash
"C:/ProgramData/Archipelago/ArchipelagoLauncher.exe" "Rocksmith 2014 Client" -- --telemetry-port 53514
```

Automated validation passed all **144 tests** against the APWorld ZIP, including
source-free lazy registration/resource extraction and existing game-to-AP regressions.
An isolated stock 0.6.8 runtime passed generation, client startup, live server join and
assignment restoration after restart. An archive-only Kivy GUI test loaded JSON and
scanned 7,677 records using installed parser DLLs and the temporarily extracted exporter.
The December 5 manual installed-client sequence passed: the developer confirmed APWorld
installation, launcher startup, real song completion and client restart recovery. Installed
archive SHA-256 matches the candidate. Native/client/server logs and the default persistent
ledger corroborate one accepted check, one Encore Clear and unchanged restored assignment.

Prepared manual test (Windows, using the existing installed AP 0.6.8):

1. With the AP launcher/client closed, install `dist/rocksmith.apworld` through the stock
   launcher. Restart it and confirm **Rocksmith 2014 Client** appears and opens normally.
2. In Catalog, load `build/packaging/manual/catalog.json` from this repository **before
   connecting to the room**. Expect exactly one arrangement: South Park Theme, Primus,
   primary Lead. This prevents first join assigning a different song from your full cache.
3. Start the fresh server in Git Bash (adjust the repository path if needed):

   ```bash
   "C:/ProgramData/Archipelago/ArchipelagoServer.exe" \
     "C:/Users/Admin/Documents/RocksmithArchipelago/Rocksmith2014-Archipelago/build/packaging/manual/output/AP_02971130794895653005.zip" \
     --host 127.0.0.1 --port 38281
   ```

4. Connect the launcher-started client to `127.0.0.1:38281`, answering **RocksmithTest**
   at the slot prompt. No password. Confirm South Park Theme Lead is assigned and 0/1
   checks completed, with its first check unlocked.
5. Launch Rocksmith normally through Steam with telemetry enabled on 53513. Confirm the
   client logs a telemetry connection. With your usual working guitar/audio setup, play
   South Park Theme **Lead** normally to results without RR. Expect one check, Encore
   Clear and goal reporting. No accuracy threshold is required.
6. Close/reopen the client through the launcher and reconnect. Confirm the same assignment,
   completed check and goal state, without another item. The full cache may auto-load on
   restart; it must not change the room's already confirmed assignment.
7. Close Rocksmith/client. In the server use `/save`, wait for confirmation, then `/exit`.
   Report launcher startup, catalog controls, completion and reconnect results.

This fixture is one completion check, seed 12352, room `02971130794895653005`, slot
RocksmithTest, Lead PersistentID `86B6B5773BD33AB14A73C584C1A320CA`, duration 38.127s.
It was generated with the isolated stock 0.6.8 generator; the automated server smoke
used a separate ten-check room and did not play or pre-complete this manual room.
The developer completed this sequence successfully. Evidence is archived under ignored
`build/packaging/manual/evidence/`: native/launcher/client/server logs, room save and a
consistent read-only-source SQLite backup. This validates the existing-machine installed
client path; a fresh-machine setup and public hosted room remain separate coverage.

## Local Archipelago client test

This is a connection/item synchronization test. Rocksmith and the telemetry receiver
are not needed. Keep the AP server in its own terminal. Run these from this repository.

First generate the example seed:

```bash
py -3.13 tools/dev.py generate
```

Start a disposable, localhost-only AP server in the first Git Bash terminal:

```bash
py -3.13 tools/dev.py server build/generation/AP_13515657874892102023.zip --host 127.0.0.1 --port 38281 --disable_save
```

In a second terminal, open the graphical client:

```bash
py -3.13 tools/dev.py client --no-telemetry
```

1. Enter server `127.0.0.1:38281` and click **Connect**. When the built-in terminal prompts
   for the slot name, type `RocksmithPlayer` in the bottom **Command** input and press Enter.
   This is the `name` from the example YAML, not a Steam login. The client uses the standard
   AP terminal prompts, with no separate slot/password fields.
2. Expect authenticated status, slot-data schema 1, zero Song Unlocks,
   and `Generic checks unlocked: 1/10`. A fresh slot with empty item history is supported.
3. In the **server terminal**, enter `/send RocksmithPlayer Song Unlock`. Expect one unlock
   and `2/10` in the client. Enter the command once more and expect two unlocks and `3/10`.
4. Click **Disconnect**, then **Connect** and answer the slot prompt. Expect two unlocks and `3/10` again, not extra
   unlocks. Close/reopen the client and connect again; the server restores the same history.
5. To test automatic reconnect, stop the server with `/exit`, then start it again with the
   same command. The client should reconnect. Because this disposable server uses
   `--disable_save`, its test items reset: expect zero unlocks and `1/10` after reconnect.
6. Disconnect, reconnect, and answer the slot prompt with an incorrect name. Expect a clear
   error without authentication or unlocked progress. Reconnect with `RocksmithPlayer`.
7. Optional password test: stop the server and restart it with `--password LocalTest` added.
   Answer the password prompt in the Command input. Try a wrong password, then answer the
   retry prompt with `LocalTest`; answer the slot prompt as needed. This is the host's room
   password, not a Steam or AP website password. A room without a password does not ask for one.
8. Close the client and exit the server. Report any discrepancies and the client/server
   logs. AP's timestamped logs are under the managed source's `logs/` directory in `.dev/`.

For a server-restart test that retains items, omit `--disable_save` and use the same seed
ZIP/save on restart. For a terminal-only client:

```bash
py -3.13 tools/dev.py client --nogui --connect 127.0.0.1:38281 --slot RocksmithPlayer --no-telemetry
```

Use `/status` to inspect synchronized state, `/disconnect` and `/connect` to reconnect,
and `/exit` to close. The server command forwards its arguments to AP's stock MultiServer.
The client uses CommonClient's indexed item history; replay/sync replaces or extends that
history rather than applying unlock increments for every received packet. Invalid slot
data disables progress display. This connection-only test disables telemetry and goal reporting.

The GUI provides server controls, standard terminal prompts, status, AP chat/logs, hints,
and Songs/Catalog tabs for assigned arrangement availability and catalog load/scan controls.
The AP server port (`38281` here) is separate from the RSMods telemetry port (`53513`).

## First-join arrangement assignment and persistence test

Rocksmith can remain closed. Use the Catalog tab to load JSON or scan the installation,
or use the complete catalog from the earlier export. These examples use the existing
workspace export `../catalog-tests/2026-11-30/installed-catalog.json`; substitute your path
if it differs. A future player install will not depend on that development path.

Generate into a separate test directory, then start a server **with saving enabled**:

```bash
py -3.13 tools/dev.py generate --output build/assignment-test
py -3.13 tools/dev.py server build/assignment-test/AP_13515657874892102023.zip --host 127.0.0.1 --port 38281
```

In a second Git Bash terminal:

```bash
py -3.13 tools/dev.py client --catalog ../catalog-tests/2026-11-30/installed-catalog.json --no-telemetry
```

1. Connect to `127.0.0.1:38281` and answer the slot prompt with `RocksmithPlayer`.
2. Expect an assignment confirmation in the AP log. Open **Songs**, or enter `/songs`.
   Record the assignment fingerprint and a few rows' PersistentIDs. A fresh room should
   show ten distinct arrangements: one Available and nine Locked. This prototype's pool
   includes supported Lead, Rhythm and Bass arrangements, including primary/alternate/bonus
   variants; instrument-specific options are not implemented yet.
3. In the server terminal, enter `/send RocksmithPlayer Song Unlock`. Expect two Available
   arrangements and one Song Unlock. The assignment fingerprint and IDs must stay unchanged.
4. Disconnect/reconnect, then close/reopen the client and reconnect using the same catalog.
   Expect **Restored from server**, the same fingerprint/IDs, and the same unlock count.
5. In the server terminal, enter `/save`, wait for `Game saved`, then `/exit`. Keep the client
   open. Restart the server with the same command and seed ZIP. Confirm it loads its existing
   `.apsave`. The client should reconnect and show **Restored from server**, the same mapping
   and one unlock. Check the restoration message as well as the fingerprint: a deterministic
   fresh assignment could coincidentally have the same fingerprint without proving persistence.
6. Optional missing-catalog check: reconnect a client without `--catalog`, provided
   the managed Archipelago catalog cache does not exist. The server mapping should still restore and its
   fingerprint/IDs remain visible, but local availability should say Catalog required.
   In the client's Command input, run `/catalog ../catalog-tests/2026-11-30/installed-catalog.json`.
   The same mapping should become locally available without choosing replacements.
7. Exit the client and server normally. Report the fingerprint and any discrepancies.

The default catalog path is `Utils.cache_path("rocksmith", "catalog.json")` if it exists,
normally `%LOCALAPPDATA%\Archipelago\Cache\rocksmith\catalog.json` on Windows.
An explicit `--catalog` takes precedence, including when that path is missing or invalid:
errors are reported without silently loading the cache. Existing files such as
`local-data/catalog.json` remain untouched and can be loaded explicitly; V1 has no migration
or repository-local fallback. `/catalog <path>` loads
or reloads an export while the client is running, using a background worker. Quoted paths
with spaces are supported. `/catalog` alone shows the loaded path. Reloading an expanded
or reduced library never reshuffles an existing mapping. Missing, ambiguous or changed
assigned IDs are shown as unavailable. Availability is checked against the loaded export;
export again after changing the installed library. Physical archive refresh and incremental
archive caching is not implemented in this step. The gameplay ledger remains separate
from this expendable catalog cache.

Before any new assignment is proposed, the catalog must be complete and contain enough
unique supported arrangements after both exclusion scopes. Ambiguous IDs must be repaired
or excluded. Failure saves no partial mapping. An existing valid mapping is restored even
without a catalog or with an insufficient local pool; affected rows stay unavailable until
the local catalog resolves them again. Corrupt or incompatible stored mappings are refused,
not replaced automatically. Existing assignments can include multiple arrangements of the
same song, each with its own check.

Mappings use schema 1 and the `sha256-v1` selection algorithm. Hash ranking makes initial
selection independent of archive/export ordering. The AP DataStorage key includes the seed,
team and slot. The saved value contains those identities, a slot-data fingerprint, and the
assigned PersistentIDs with selected song/arrangement display metadata; it contains no full
catalog, local archive paths or game assets. A default-only Set initializes the key atomically,
and the client waits for and validates the server-returned value. Concurrent first joins
accept the same winner, even if they proposed different catalogs. Local files are not the
mapping authority, so restarting or reinstalling the client does not reset the assignment.

Server confirmation means the value was accepted into AP's room state and scheduled for
its normal saving. It is not a synchronous disk-flush guarantee. Keep the `.apsave`, use
normal shutdown or `/save`, and do not use `--disable_save` for persistence testing. A new
room/save starts a new assignment. Standard AP DataStorage is shared by authenticated room
clients; the key namespace and validation are application safeguards, not per-slot server
access controls. Unexpected changes to the active server mapping block availability.

Assignment alone sends no location checks or goal status. Gameplay reporting is described below.

## Gameplay check and goal test

The client now includes the read-only telemetry receiver. Close any separate
`rocksmith/client/telemetry.py` receiver and other Rocksmith AP clients before testing; the DLL
bridge has one active consumer. Use the existing tested telemetry DLL. This change does
not require rebuilding/deploying RSMods. Launch Rocksmith normally through Steam.

A fresh one-check fixture (seed 12346) is prepared locally for **South Park Theme by Primus — Lead**,
PersistentID `86B6B5773BD33AB14A73C584C1A320CA`. To reproduce preparation from your full export:

```bash
py -3.13 tools/dev.py gameplay-fixture --catalog ../catalog-tests/2026-11-30/installed-catalog.json --arrangement-id 86B6B5773BD33AB14A73C584C1A320CA --output build/gameplay-majority-test
py -3.13 tools/dev.py generate --players build/gameplay-majority-test/Players --output build/gameplay-majority-test/output --seed 12346
```

The helper writes only a selected metadata catalog and one-check YAML under ignored
`build/gameplay-majority-test/`; it does not modify the full export. The original
`build/gameplay-test/` room/ledger and premature-completion evidence are preserved. For a fresh repeat, use a new
fixture/output directory and gameplay store, or a different generation seed. The same
seed/team/slot/mapping represents the same progress even if its ZIP is copied elsewhere.
Keep existing room saves and ledgers when pending completions exist.

Start the server in the first Git Bash terminal, with saving enabled:

```bash
py -3.13 tools/dev.py server build/gameplay-majority-test/output/AP_93536712667786635593.zip --host 127.0.0.1 --port 38281
```

In another terminal:

```bash
py -3.13 tools/dev.py client --catalog build/gameplay-majority-test/catalog.json --gameplay-store build/gameplay-majority-test/gameplay.sqlite3
```

1. Connect as **RocksmithTest**. In Songs, expect the single South Park Theme Lead
   arrangement to be Available. Start Rocksmith and wait at the main menu/song options for
   five seconds after the client shows its assignment/catalog verified and telemetry connected.
   No AP checks or goal should exist yet. Wait for readiness before every new test attempt.
   Plug in the guitar for this playback test and confirm notes/music actually advance.
   If playback stalls or jumps to results early, expect an insufficient-active-playback
   rejection and no check; report it before continuing. A disconnected guitar's role in
   the earlier failure is unconfirmed. Successful hits are not required.
2. Enter the assigned arrangement, play briefly and exit the song. Expect no check or goal.
3. Launch it again, open RR, resume the song and let it reach results. Expect no check or goal;
   the client should explain that the attempt/completion was ineligible. Opening RR invalidates
   the attempt even if you later resume full-song playback.
4. Launch a fresh full-song attempt. Pause/resume once, then use Restart and confirm the song
   returns to the beginning. Wait five seconds and confirm the client says it is tracking an
   eligible attempt. In the AP server, enter `/save`, then `/exit`, leaving the game/client
   running. Resume the game if switching windows paused it. Let the song finish without RR.
   Expect a locally stored completion, with no AP confirmation yet. Accuracy is not a requirement.
5. Close/reopen the client using the same command/gameplay store, then restart the same AP
   server command/seed/save. Reconnect as RocksmithTest. After assignment restoration, expect
   exactly one AP check, one Encore Clear item, a Completed Songs row and goal reported.
6. Disconnect/reconnect and restart the client once more. Expect one completed check and the
   same item/goal state without another reward. An old results screen/retained snapshot must
   not grant new credit. Starting a new song while disconnected is not eligible; step 4 uses
   a previously armed attempt. For a separate online-completion test, prepare a fresh room
   and leave the server running during the final qualifying attempt instead.
7. Close the game/client and exit the server normally. Report the actual outcome and any
   rejected-completion reason. AP logs are in the managed source's `logs/`; the gameplay ledger
   for this sequence is `build/gameplay-majority-test/gameplay.sqlite3`. Ordinary client runs default
   to the persistent OS user-data ledger described above.

The client needs a fresh observed native attempt ID after readiness. If it attaches mid-song
without an existing recorded claim, or readiness/unlocks arrive between the boundary samples,
it conservatively requires a launch/restart. Pause/resume does not create a new attempt; Restart
does. A stable eligible full-song gameplay snapshot must identify the assigned arrangement.
Completion packets must match that identity, native attempt, eligibility and timing. Preview
song events and historical percentages are not used as completion identities.

Review arrival also requires **more than half the catalog song duration in native tracked
active playback**. For this 38.127-second arrangement, at least 19,064 ms must be recorded.
Paused time, stopped chart clocks and rewind intervals do not accumulate active time;
Restart starts from zero and RR still invalidates the attempt. This is a majority-playback
sanity check, not a precise chart-coverage or accuracy requirement. Zero hits (or unavailable
note counters) do not block a completion with sufficient playback evidence. A missing/zero
catalog duration blocks completion rather than falling back to review alone. Duration is
saved in the attempt claim at authorization, so offline/replayed results use the same value
after catalog reload or client restart. Older claims lacking duration require a fresh attempt.
Existing accepted checks are not revoked; use the new room/ledger for this corrected test.

The client stores raw results and its durable decision/accepted-check ledger before ACKing the
native result. Duplicate/replayed results cannot add another check. If a crash happens between
raw receipt and decision, unacknowledged replay can finish the decision. Accepted checks stay
scoped to the AP seed/team/slot and exact mapping fingerprint, survive client restarts, and are
resent only when the same validated room still reports them missing and their unlock requirement
is met. They are never applied to another room/mapping. The server still provides authoritative
checked-location/item state. Pending rows become Completed only after AP confirms the check.

Goal reporting requires both the final location in AP's checked set and Encore Clear in its
synchronized item history. Merely receiving that item without the final check does not report
goal. The condition is revalidated after reconnect; this supports co-op/server-confirmed progress.

Only starts observed while assignment, catalog and AP item state are ready can be authorized.
An already authorized attempt may finish during an AP outage and queue its check. A native
transport reconnect can recover a previously recorded claim/result, but an unobserved attempt
start is never inferred from a retained result. A native journal gap invalidates affected claims
and requires a fresh attempt. The DLL's replay journal remains process-local and bounded: a
result never received before the game exits cannot be recovered from it.

The integrated receiver defaults to loopback port 53513. `--telemetry-port` must match the DLL;
the AP server port is separate. `--gameplay-store <path>` selects a different durable ledger.
Keep that ledger when pending completions exist. Use `--no-telemetry` for connection/assignment-only
testing; it also disables gameplay and goal reporting. The standalone diagnostic receiver remains
available independently and retains its original CLI/receipt format.

## Catalog controls in the client

The **Catalog** tab loads exported JSON and scans installed songs without a terminal
export command. No native rebuild/deployment or new dependency is needed. Scanning uses
PowerShell 7 (`pwsh`) and the existing parser DLLs in the selected game's `RSMods` folder.
Loose-source development can fall back to sibling `../RSMods/GUI/Lib`. The PowerShell
exporter is a bundled resource extracted temporarily when running from an APWorld ZIP.
Redistributing the parser DLLs remains a separate task. Loading JSON needs neither
PowerShell nor parser libraries.

- **Catalog JSON → Browse → Load Catalog** validates an existing JSON using the same
  resolver as `/catalog`. The status shows success or the reason it was rejected. Invalid
  loads disable local catalog readiness rather than pretending the previous file loaded.
- **Rocksmith installation folder → Browse → Scan Installed Songs** reads base-game and
  installed PC DLC manifests. Choose the folder containing Rocksmith2014.exe and songs.psarc.
  In either picker you can type a folder path and press Enter to change drives/folders.
  A valid installation folder is remembered when selected through Browse, when you finish
  editing the field (Enter or leaving it), or when starting a scan. It is restored on later
  starts using Archipelago's existing persistent settings (`rocksmith.install_directory`),
  separately from the rebuildable catalog cache. Invalid input retains the previous saved
  selection. An unavailable saved folder stays visible for replacement; automatic discovery
  of Steam/default installation locations is deferred.
- Progress is displayed above the controls; **Cancel** stops the current operation. Only
  one UI/terminal catalog operation runs at a time. Scanning runs as a hidden asynchronous
  PowerShell process, and validation/file reads run off the UI loop.
- A successful complete scan atomically refreshes the Archipelago `rocksmith/catalog.json`
  cache (the destination is shown in Catalog) and loads it.
  It never overwrites the JSON selected in the load field unless that file is the managed
  cache itself. Failed/incomplete/cancelled scans preserve the prior cache and loaded
  catalog. Closing the client waits for scanner termination/temporary-file cleanup.
- Cache output is outside the game installation. Scans read metadata, do not modify game
  files, and are best run with Rocksmith closed to avoid competing for CPU/disk resources.
  This is a full rescan; incremental archive caching is still deferred.
- Loading/rescanning does not reroll an existing room's assignments. Missing/ambiguous
  assigned IDs remain unavailable. A stored room mapping still needs current catalog
  verification. The managed cache auto-loads on later client starts; other chosen JSON
  paths can be selected again or supplied with `--catalog`.

Manual UI test (keep Rocksmith closed):

```bash
py -3.13 tools/dev.py client --no-telemetry
```

1. Open Catalog, browse to `build/mixed-game-test/catalog.json`, and Load Catalog. Expect
   two records. Choose a bad/missing JSON path and verify the error, then reload the valid file.
2. Select `G:\SteamLibrary\steamapps\common\Rocksmith2014` as the game folder. Start a
   scan and Cancel while progress is visible. The previously loaded catalog should remain.
3. Scan again and let it finish. Expect the loaded path to become
   `%LOCALAPPDATA%\Archipelago\Cache\rocksmith\catalog.json` on Windows
   and the status to show the full library's record count. Current automated GUI run loaded
   7,677 records; the count can change when your installed library changes.
4. Restart the client with the same command and verify the managed cache auto-loads.
   Close it and start with `py -3.13 tools/dev.py client --no-telemetry --catalog build/mixed-game-test/catalog.json`.
   Expect two records despite the full cache being present. The existing
   `local-data/catalog.json` can likewise be selected explicitly and is never moved or copied.
5. Optionally start the existing mixed-game server and connect as RocksmithTest. Confirm
   its completed progress/assignment is restored, record the fingerprint in Songs, then
   rescan and confirm the fingerprint and progress do not change. No song play is needed.
6. Close the client; if you started the server, exit it normally. Report scan/load/cancel
   behavior and any UI issue. The game folder should restore after restart, including after
   selecting a valid folder without scanning. Alternate catalog-load paths are not persisted;
   use `--catalog` when needed.

The local real-exporter/GUI test covered invalid/valid load, cancelling an actual scan,
full installed-library scan/load, file chooser and unchanged server assignment. Output
was redirected to an ignored test cache so it did not replace the user's managed cache.
The developer's December 5 manual scan/load/cancel/restart sequence passed. Its full
scan produced 7,677 records from 1,707 archives with zero errors; startup auto-load was
independently confirmed in the new client process's log.
That earlier run used the repository-local default. The cache-location change is separately
covered by 129 passing tests and a real-exporter UI scan using an isolated test cache.
The developer subsequently confirmed that cache-location/restart/explicit-override sequence
worked. Installation-folder persistence was then added: 134 tests pass, including actual
settings-file round-trip and invalid-selection coverage. A UI smoke check with isolated
settings confirmed restored field contents and remembering the selected folder; a fresh
full library export was unnecessary for this preference-only change.
The developer also confirmed the selected installation folder was restored correctly
after restarting the client. Automatic installation discovery remains deferred.

**Deferred UI cleanup/improvement:** Keep the current Songs and Catalog interfaces during
debugging/testing. Before player-facing distribution, improve Songs information grouping
(song, artist, arrangement, check/availability), long-name/path wrapping, scrolling/window
resizing, consistent controls/spacing and Catalog picker/progress/error presentation. Check
keyboard focus and navigation. Preserve check order, fixed room assignments, eligibility,
scan cancellation and validation behavior; UI polish must not change gameplay/check logic.

## Mixed-game local test: Rocksmith and APQuest

A fresh controlled two-player room is prepared under ignored `build/mixed-game-test/`,
seed 12349, with slots **RocksmithTest** and **QuestTest**. It uses the pinned environment's
built-in APQuest. No new dependency, native rebuild or deployment is required. Set
`[Archipelago] EnableTelemetry=1` and restart Rocksmith if needed; close any separate receiver.
The selected catalog contains only South Park Theme and 18 And Life primary Lead.

Generation used core item plando, with normal pool removal and beatability validation:

| Location | Item recipient |
|---|---|
| Rocksmith Song Check 01: South Park Theme Lead | Sword for QuestTest |
| APQuest Bottom Left Chest | Song Unlock for RocksmithTest |
| Rocksmith Song Check 02: 18 And Life Lead | Encore Clear for RocksmithTest |
| APQuest Top Middle Chest | Key for QuestTest |
| APQuest Bottom Right Room Left Chest | Shield for QuestTest |

This deliberate fixture verifies cross-game delivery without relying on random placements
or changing world/client logic. Its two reciprocal deliveries use real networked items.
Run these from the standalone repository in separate Git Bash terminals:

```bash
py -3.13 tools/dev.py server build/mixed-game-test/output/AP_93177170670514137506.zip --host 127.0.0.1 --port 38281
```

```bash
py -3.13 tools/dev.py client --catalog build/mixed-game-test/catalog.json --gameplay-store build/mixed-game-test/gameplay.sqlite3
```

```bash
py -3.13 build/mixed-game-test/launch-apquest.py --connect 127.0.0.1:38281 --name QuestTest
```

The ignored APQuest helper reuses the managed interpreter, imports worlds before startup
to avoid the known launcher issue, and calls APQuest's actual client entry point. It does
not modify the framework. Connect the Rocksmith client as RocksmithTest. APQuest should
auto-connect as QuestTest; select its APQuest tab to play. Click inside the game board for
keyboard focus. WASD/arrows move and Space interacts/swings the sword. Lower APQuest's
volume while playing Rocksmith if needed.

1. Confirm both clients joined the same room. Rocksmith shows South Park Theme Available,
   18 And Life Locked and zero Song Unlocks. Do not open APQuest's Bottom Left Chest yet.
2. Wait for Rocksmith assignment/catalog/telemetry readiness, then play South Park Theme
   Lead to natural results without RR. Expect one Rocksmith check and Sword delivered to
   QuestTest, visible in APQuest's inventory. Rocksmith still has zero Song Unlocks, its
   second check stays Locked and no Rocksmith goal is reported.
3. Disconnect only the Rocksmith AP client. In APQuest open Bottom Left Chest (left of
   your starting position) with Space while adjacent/facing it. The server should send
   Song Unlock to RocksmithTest. Reconnect the Rocksmith client; expect one unlock,
   18 And Life Available and the identical arrangement mapping, without a duplicate Sword.
4. Return to song options, wait five seconds after readiness and play 18 And Life primary
   Lead through results without RR. Expect two Rocksmith checks, exactly one Song Unlock
   plus one Encore Clear received by Rocksmith, and its goal reported. No accuracy threshold.
5. Finish APQuest: Top Middle Chest holds Key; use Sword to remove the bush blocking the
   bottom-right room, whose left chest holds Shield. Open the upper-left room with Key,
   activate its button, then defeat the dragon in the upper-right room. Expect QuestTest's
   goal and the server reporting that both players completed their goals. Avoid cheat,
   release or collect commands before verifying the reciprocal item deliveries.
6. Restart the Rocksmith client and reconnect once more; expect the same two checks/items
   and mapping without another reward. Close Rocksmith and both clients, then use `/save`
   and `/exit` in the server. Report delivery/goal results and any unexpected behavior.

Prepared locally: actual mixed-world generation/beatability and placements verified; a
disposable real AP server, production Rocksmith receiver/client and real APQuest GUI/game
inventory passed a smoke test with synthetic native completions and a simulated chest
location event. The subsequent December 5 manual sequence passed: actual song/chest play,
both cross-game deliveries, offline unlock recovery, both goals and reconnect without
duplicate rewards were confirmed by the developer and corroborated by logs/ledger.
The manual ZIP was read without saving; no manual save or ledger was created. Recreating this local fixture
uses `build/prepare-mixed-game.py` (it refuses an existing fixture directory); ordinary
`dev.py generate` does not enable item plando by default.

## RSMods launcher telemetry settings

The native launcher's **Archipelago** tab now exposes **Enable Archipelago gameplay
telemetry** and a bounded local TCP port. Both save to the game's `[Archipelago]` INI
section and require restarting Rocksmith. The default port remains `53513`; the external
client already accepts `--telemetry-port` for a custom value. Debug and Release now support
opt-in telemetry on the validated Remastered executable. No AP server is needed for the
settings/transport-only sequence below.

Build the **GUI** project in the existing `RSMods/RSMods.sln` (Debug/Win32 maps it to
Debug/x64). The native build script builds only the DLL. For a controlled GUI build with
automatic post-build copying disabled, run from the workspace root in a Visual Studio
Developer PowerShell:

```powershell
MSBuild RSMods/GUI/GUI.csproj /restore /t:Build /p:Configuration=Debug /p:Platform=x64 /p:PostBuildEvent= /p:PostBuildEventUseInBuild=false
```

Then, with Rocksmith closed, use the existing workspace commands in Git Bash:

```bash
bash ./build-rsmods.sh
bash ./deploy-rsmods.sh
./RSMods/Installer/Resources/RSModsGUI/RSMods.exe
```

The normal native build/deploy scripts handle the DLL/PDB; they do not build or install
the launcher. Open the newly built launcher executable to test the new tab. Its normal
project build retains the existing runtime-library staging/post-build behavior; no separate
GUI build script was added. Use only the telemetry controls during this test.

1. In Archipelago, disable telemetry and leave port `53513`. Close/reopen the launcher:
   confirm both values persist. Close it, launch Rocksmith to the main menu, wait five
   seconds, and exit. The fresh native log should show `enabled=0` and
   `hooks=skipped sampling=skipped tcp=skipped`, with no telemetry listener.
2. Reopen the built launcher, enable telemetry and set port `53514`. Close/reopen it to
   confirm persistence. Close it and launch Rocksmith again. Start the client from this
   standalone repo:

   ```bash
   py -3.13 tools/dev.py client --telemetry-port 53514
   ```

   Confirm telemetry connects in the client and native log. The startup log should show
   `enabled=1 port=53514` (with other fields between), `invalid_port=0` and listening on
   `127.0.0.1:53514`. No song play or AP server connection is required. Close both.
3. Restore `53513` in the launcher, leaving telemetry enabled. Restart Rocksmith and
   start `py -3.13 tools/dev.py client` without a port override. Confirm it reconnects,
   then close the client and game. Report persistence, disabled behavior and both connections.

If an old diagnostic `RSMODS_TELEMETRY_PORT` environment variable is configured, remove it
from Rocksmith's launch environment before testing INI port selection. The listener remains
loopback-only. Invalid INI ports fall back to `53513`; an invalid diagnostic override retains
the configured port. Startup settings do not change a running process.

The December 5 manual sequence passed: the developer confirmed launcher settings persisted,
telemetry disabled correctly, and client connections worked on custom port 53514 and default
53513. Rocksmith, client and launcher were closed afterward. The final native log independently
confirms enabled startup on 53513, a successful client connection/disconnection and clean TCP
shutdown; disabled/custom-port observations are attributed to the tester's confirmation.
The controls were subsequently moved into the existing WinForms designer, with named
handlers and startup loading alongside other mod settings. The launcher build, settings
regressions and all 134 client tests passed again; an isolated render of the designer tab
was visually inspected. A brief launcher reopen/edit/reopen check remains for the final
layout; the native DLL and previously verified port/disable behavior did not change.

## Production native Release smoke test

This candidate enables the existing validated observers in Release/Win32. No new hooks,
offsets, gameplay commands or client protocol changes were added. Missing settings now
default telemetry **off in both builds**; existing `EnableTelemetry=1` remains enabled
when image/signature checks pass. `VerboseTelemetry=0` is the quiet default. Quiet mode
still publishes the same timer/counter/attempt/result data; it suppresses detailed logs.

From the workspace root in Git Bash, with Rocksmith closed, build the DLL:

```bash
RSMODS_CONFIGURATION=Release bash ./build-rsmods.sh
```

Build the existing GUI project as Release/x64 in Visual Studio if you want the updated
help/defaults, or use its existing MSBuild project directly:

```bash
MSYS2_ARG_CONV_EXCL='*' \
"C:/Program Files/Microsoft Visual Studio/2022/Community/MSBuild/Current/Bin/MSBuild.exe" \
RSMods/GUI/GUI.csproj -restore -t:Build \
-p:Configuration=Release -p:Platform=x64 \
-p:PostBuildEvent= -p:PostBuildEventUseInBuild=false
```

Then deploy the successful native artifacts separately and open the built launcher:

```bash
bash ./deploy-rsmods.sh
./RSMods/Installer/Resources/RSModsGUI/RSMods.exe
```

The installed APWorld/client 0.1.1 is unchanged: no APWorld rebuild/reinstall is needed.
Do not mix artifacts from a later Debug build; both native configurations write to the
same Installer/Resources location. The deploy script creates the existing opt-in debug
log file. Release should show no native debug-console window.

1. **Disabled cold start.** In the native launcher, turn telemetry off and leave the port
   at 53513. Close the launcher, launch Rocksmith to its main menu, wait five seconds,
   and exit. Keep the AP client closed. The log should have startup_schema=2, enabled=0,
   requested_enabled=0, debug_build=0, and hooks/sampling/TCP skipped. There must be no
   telemetry observer installation or listener for that process. Preserve this log before
   the next launch if you want both modes independently archived.
2. **Enable quiet mode.** Reopen the built native launcher, enable telemetry, keep port
   53513 and close it. In the game's existing `[Archipelago]` section, verify
   `VerboseTelemetry=0` (the updated GUI preserves/writes this default). Settings require
   restarting Rocksmith. Do not edit other INI settings.
3. Open **Rocksmith 2014 Client** through the stock AP launcher. In Catalog, load this
   repository's `build/production-rsmods/manual/catalog.json` **before connecting**.
   It contains only South Park Theme / Primus / primary Lead.
4. Start this fresh stock server in a separate Git Bash terminal:

   ```bash
   "C:/ProgramData/Archipelago/ArchipelagoServer.exe" \
     "C:/Users/Admin/Documents/RocksmithArchipelago/Rocksmith2014-Archipelago/build/production-rsmods/manual/output/AP_32939414838198795485.zip" \
     --host 127.0.0.1 --port 38281
   ```

   Connect the client to `127.0.0.1:38281` as **RocksmithTest**, no password. Expect the
   correct Lead assignment, first check unlocked and no completed check. This is seed
   12353; the earlier packaged-client room/save is separate and remains untouched.
5. **Release observations.** Launch Rocksmith normally via Steam. The log should show
   all three observers installed, startup_schema=2, enabled=1, requested_enabled=1,
   debug_build=0, verbose=0, no invalid configuration flags and listening on 53513.
   Confirm the client connects. With normal guitar/audio setup, start South Park Theme Lead.
6. **Pause/restart/RR rejection.** After roughly eight seconds, pause for five seconds,
   Resume, play another five seconds, then pause and Restart. Confirm the chart returns
   to the beginning. After a few seconds, open RR settings with Space and start Practice
   Section briefly. Use the traditional RR pause menu to Resume Song, then pause and
   Exit Song. The AP check must remain incomplete. Attempt summaries should show restart
   and RR invalidation; quiet mode intentionally omits detailed menu/heartbeat/drain logs.
7. **Clean completion.** Start the same Lead arrangement again and let it finish normally,
   without RR/restart. Expect one accepted check, one Encore Clear and goal completion.
   The concise result summary should be eligible with more than half of the 38.127s
   chart in active_ms. Accuracy is not a requirement. Close/reopen the client, reconnect,
   and confirm the same completed mapping/item state without another reward.
8. Close game/client/launchers. In the server use `/save`, wait for confirmation, then
   `/exit`. Report disabled behavior, absence of a debug console, quiet logging, pause /
   restart / RR observations, completion and reconnect. Existing profiling need not be repeated.

If detailed diagnostics are needed later, close Rocksmith/native launcher, set
`VerboseTelemetry=1`, and relaunch. This restores detailed logging without changing the
telemetry protocol or gameplay-check rules. Unsupported executables/signatures disable
sampling and TCP; any partially installed pass-through observer remains until process
exit rather than being live-unhooked.

**December 5 runtime test passed.** The developer confirmed following this sequence exactly:
disabled startup, pause/restart/RR rejection, clean completion and reconnect recovery worked.
Both startup logs show debug_build=0; enabled mode installed all three observers with
verbose=0 and produced no detailed identity/heartbeat/drain logs. Native attempt 1 ended at
Restart, attempt 2 was invalidated by RR, and attempt 3 completed with active_ms=34113.
The persistent ledger contains exactly one accepted check for this room/session, and the
server delivered Encore Clear once. Client restart restored the same mapping and goal.
Evidence is archived under ignored `build/production-rsmods/manual/evidence/`; the tester
confirmed game/client/server/launchers were closed. No new profiling claim is made.

## Telemetry disabled/enabled profiling

The native DLL reads this setting once at startup from the game's
existing `RSMods.ini`. Add this section once, or edit its existing key; preserve other settings:

```ini
[Archipelago]
EnableTelemetry=0
```

`0` skips telemetry hook installation, sampling and TCP startup. `1` enables the existing
behavior on the validated image. Missing/invalid keys default disabled in both builds;
invalid values log a warning. Fully close
Rocksmith before editing and relaunch afterward: this is not a live toggle, because native
hooks live until process exit. The RSMods launcher now exposes this setting as described above.

The accepted historical performance spot check below used the previous Debug diagnostic
build. Current production defaults are opt-in/quiet; no repeat benchmark is required for
this smoke test. `VerboseTelemetry=1` can restore detailed logging when diagnosing an issue.

First rebuild/deploy through the normal workspace scripts with Rocksmith closed. Deploy
only the successful build. Use that same DLL and unchanged other INI/game/RTSS settings
throughout this comparison. No game files or INI were changed while preparing this test.

In the debug log, a valid disabled run must have `[TelemetryConfig]` with `enabled=0`,
`debug_build=1`, `ini_loaded=1`, `invalid_value=0`, followed by
`hooks=skipped sampling=skipped tcp=skipped`. There should be no telemetry-hook install,
observation-start, snapshot/result or telemetry-listening records for that process.
An enabled run must log `enabled=1`, the three successful hook installations, observation
start and TCP listening on 53513. Verify current-run records, not an older appended session.
The normal Framework registration and `[Archipelago]` development marker can still exist
when telemetry is disabled. Closing only the client is the enabled/no-receiver mode.

Use existing MSI Afterburner/RTSS; no new profiler dependency is needed. In Monitoring,
enable Framerate/Frametime, average FPS and 1% low if available, CPU/GPU utilization,
temperature and memory graphs; keep their polling interval unchanged across runs. Save
monitoring history and benchmark results under `build/telemetry-profiling/` with the run label.
Configure Begin/End benchmark hotkeys that do not conflict with Rocksmith controls.
MSI's [monitoring/benchmark overview](https://www.msi.com/blog/msi-afterburner-on-screen-display/)
describes the frame-time and low-FPS graphs. Preserve raw logs, not only screenshots.
Once-per-second hardware/process samples are not per-frame distributions and cannot establish
exact frame-time p99 values. Record available benchmark lows and stutters honestly; raw
per-frame capture would be a separate refinement if necessary.

A fresh one-check room for **18 And Life — primary Lead** is prepared (seed 12348).
The initial spot check uses two modes: baseline A1 has telemetry disabled and all AP
processes closed; full integration C1 has telemetry enabled with the server/client running.
The developer accepted the December 5 spot check as sufficient: nearly unchanged sampled
FPS and a sampled frame-time increase remain recorded; further profiling is deferred.
For C1 only, start the server from the standalone repository:

```bash
py -3.13 tools/dev.py server build/telemetry-profiling/room/output/AP_45775582027840967827.zip --host 127.0.0.1 --port 38281
```

| Mode | INI value | AP client / diagnostic receiver |
|---|---|---|
| A: disabled | `0` | Closed |
| C: enabled, connected | `1` | AP client connected and assignment ready; separate receiver closed |

For C only, launch this in a separate terminal and connect as **RocksmithTest**:

```bash
py -3.13 tools/dev.py client --catalog build/telemetry-profiling/room/catalog.json --gameplay-store build/telemetry-profiling/room/gameplay.sqlite3
```

For each run (**A1**, then **C1**):

1. Close the game/client, set the INI value, launch Rocksmith normally and verify the startup
   markers above. In C connect the client and verify catalog/assignment/telemetry readiness.
2. Let enumeration finish and reach the tuner. Use the same guitar, audio
   settings, arrangement, window mode, resolution and frame cap. Keep other overlays/tools
   and background work consistent; do not change Afterburner clocks/fan/voltage settings.
3. Start the read-only process sampler in another terminal (replace A1 with the run label):

   ```bash
   py -3.13 tools/profile_processes.py --label A1 --seconds 300 --output build/telemetry-profiling/A1-processes.jsonl
   ```

4. Launch **18 And Life — primary Lead**. Start the Afterburner benchmark at the first notes,
   play normally for **90 seconds**, stop the benchmark, then Exit Song. Do not use RR,
   Pause/Resume or Restart inside the measured section; note any unintended interruption
   and repeat that run with a new label. The same section is measured in all modes. A check
   should not be granted because the song is abandoned before review.
5. Stop the benchmark before pausing, switching windows or stopping the sampler. Save the
   benchmark/monitoring logs with this label, let the sampler finish automatically, then close
   Rocksmith and the C client. Copy that run's `RSMods_debug.txt` from the game folder to
   `build/telemetry-profiling/A1-RSMods_debug.txt` before the next launch. Record benchmark
   start/end times and any audible glitch or visible stutter. Sampling covers menus too;
   compare CPU/memory only over the aligned gameplay section.

The sampler uses existing Python/Windows APIs only, does not attach/inject and refuses
to overwrite an existing output file. It queries Rocksmith and all Python processes;
metadata identifies its own PID, and AP log headers identify server/client PIDs. No process
command lines are collected. `cpu_pct_one_core=100` means one logical processor fully used;
`cpu_pct_machine` divides by the recorded logical-processor count. Memory fields are bytes
(working set/private committed), not GPU memory. Process exit, PID reuse or permission
failure must not be interpreted as zero overhead. Captures use UTC timestamps for alignment.

This first pass measures Debug diagnostic overhead, including its existing logging.
It does not establish release-build performance, precise audio latency, or all stress cases.
An enabled/no-consumer mode B, repeated runs, AP outage/reconnect or larger-catalog/50-check
stress can be added if a later concern warrants them; they are not required for this accepted spot check.
Report labels, available FPS/low/frame-time metrics, audio/stutter observations and raw logs.
If enabled runs are worse beyond repeated-run variation, investigate before adding features.

## Bundled offline catalog scanning

The APWorld includes nine pinned, unmodified reader/dependency wheels (about 4.6 MB
compressed), their original license notices, and wheel/file SHA-256 manifests.
Only a scanner worker imports them. World generation, AP networking and native gameplay
telemetry do not use them. The former PowerShell exporter is retained under
`tools/reference/` for development comparisons and is excluded from the APWorld.

Scanner dependencies extract automatically to `Utils.cache_path("rocksmith", "scanner")`
under a content-hash directory. Validated extractions are reused; damaged contents are
quarantined and rebuilt. No packages are installed into AP, no elevated permission is
needed, and no network request occurs. Unsupported runtimes or conflicting preloaded
dependencies report a scan error while preserving the previous catalog.
The initial native bundle supports Windows x64 CPython 3.13, including stock AP 0.6.8's
Python 3.13.15. Other scanner ABIs/platforms are not yet packaged; loading an existing
catalog remains available independently.

**Runtime-verified automatically:** an isolated copy of stock frozen AP 0.6.8 completed
cold/warm scans with external network access denied in the parent and all Python socket
access denied in the worker. Reader, AES and the Pydantic native core were verified to
load from the private bundle. All 150 tests passed, including the Release bridge harness. Both scans returned 7,677 arrangements from 1,707 archives.
A fresh reference-exporter scan matched every arrangement field and per-archive metadata;
only generation/provenance fields and timestamp formatting differ. No game assets changed.
This is process-level socket blocking, not a machine-wide network disconnect.

**Runtime-verified manually (tester confirmation):** the developer followed the scan,
restart/rescan, cancellation and explicit catalog-load sequence exactly and reported
that all steps worked as expected. The client was closed afterward. This confirms the
client workflow; offline operation was separately verified by the automated stock-runtime test.

To repeat the manual test (no RSMods rebuild, game, AP server or Internet required):

1. Close the AP client/launcher. Install `dist/rocksmith.apworld` through the existing
   Archipelago launcher, then reopen **Rocksmith 2014 Client**.
2. In **Catalog**, confirm the saved installation folder and click **Scan Installed Songs**.
   Expect a successful catalog load with the same songs/arrangements as before.
3. Restart the client and scan again to exercise cached dependency loading.
4. Start another scan and click **Cancel**. The previously loaded catalog should remain.
5. Load an explicit catalog JSON to confirm that path overrides still work. Close the client.

## Catalog and TCP diagnostic tools

These tools were migrated from the framework checkout. The Python modules use only the
standard library and can run directly with Python 3.13, without Archipelago setup.
Both tools are included in `rocksmith.apworld` but loaded only by the client; generation
does not import them or require scanner dependencies.

The Catalog tab uses bundled rsrtools/Welder and pinned Windows x64 Python 3.13 dependencies.
They extract automatically under the Archipelago cache and run in a separate worker.
No pip installation, download, PowerShell or RSMods parser DLL is needed by players.
The optional command below runs the former exporter for development comparisons only.
See [the scanner dependency notices](rocksmith/client/scanner_vendor/README.md).

From this repository in Git Bash:

```bash
pwsh -NoProfile -File ./tools/reference/ExportRocksmithCatalog.ps1 \
  -GameDirectory 'G:/SteamLibrary/steamapps/common/Rocksmith2014' \
  -OutputPath './local-data/catalog.json'

py -3.13 rocksmith/client/catalog.py summary ./local-data/catalog.json
py -3.13 rocksmith/client/catalog.py resolve ./local-data/catalog.json ARRANGEMENT_PERSISTENT_ID

py -3.13 rocksmith/client/telemetry.py --catalog ./local-data/catalog.json
```

Use an actual 32-digit PersistentID in place of `ARRANGEMENT_PERSISTENT_ID`. For a quick
exporter check, add `-Archive songs.psarc`; omit it to scan base-game and installed PC DLC
archives. Export refuses an existing output unless `-Overwrite` is supplied, writes only
metadata outside the game installation, and exits with code 2 if an archive failed.
Missing metadata stays unknown. The resolver preserves ambiguous and unsupported IDs;
it does not guess from a title or invent numbered arrangement labels.

The receiver connects to the read-only RSMods bridge at `127.0.0.1:53513`, retries while
the game is unavailable, and stops with Ctrl+C. `--catalog` is optional. Results are
committed to SQLite before ACK, deduplicated by `(session_id, event_id)`, and replay gaps
are recorded explicitly. Snapshots are not separate result receipts. These receipts are
diagnostic records, not AP location checks. The DLL retains a bounded in-memory journal;
results not received before the game exits cannot be recovered from it.

The diagnostic receipt store defaults to `logs/rocksmith-ipc.sqlite3` under the current directory.
No existing catalog or receipt database is moved automatically. Use `--event-store` with
an existing database path to preserve its deduplication history. `logs/` and `local-data/`
are ignored by Git. Keep personal exports and runtime artifacts out of source commits.

`tools/dev.py test` includes the migrated catalog and receiver tests. The native transport and HUD tests
require the separately built RSMods native harness and explicitly skip when it is absent:

```bash
RSMODS_BRIDGE_TEST_EXE='C:/path/to/TelemetryBridgeHarness.exe' py -3.13 tools/dev.py test
```

The harness exercises the real bridge, HUD publisher and HUD registry without loading
the game. Build it in a scratch directory from an x86 Visual Studio developer PowerShell
with `$dll` pointing to the RSMods checkout's `DLL` directory.

```powershell
cl /nologo /std:c++20 /EHsc /W4 /WX /O2 /DNDEBUG /DTELEMETRY_BRIDGE_STANDALONE `
  "$dll/Mods/GameplayTelemetryBridge.cpp" "$dll/Mods/Tests/GameplayTelemetryBridgeHarness.cpp" `
  "$dll/Mods/GameplayTelemetryHud.cpp" "$dll/Framework/HudRegistry.cpp" `
  "$dll/Framework/ModContext.cpp" "$dll/Framework/SettingsStore.cpp" `
  "$dll/Framework/SettingsSchema.cpp" /Fe:TelemetryBridgeHarness.exe
```

Pure Python tests can also run without an Archipelago environment.

```bash
py -3.13 -m unittest discover -s tests -p test_catalog.py -v
py -3.13 -m unittest discover -s tests -p test_telemetry.py -v
```

This migration preserves catalog schema 1, TCP protocol 1, and the receipt schema.
Incremental per-archive caching remains future work; scan/load controls are in the Catalog tab.
First-join assignment/persistence and networked gameplay reporting are integrated above.

The RSMods DLL remains a separate native project providing read-only gameplay telemetry
over localhost TCP. End-to-end check/item/goal reporting has runtime evidence on the tested
South Park Theme Lead configuration; other songs/builds and public hosting need validation.
## Remote-hosting smoke test — passed December 6, 2026

**Runtime-verified manually (tester confirmation):** the developer followed the full
remote-hosting sequence exactly and confirmed assignment restoration, completion,
reward delivery, goal reporting and reconnect recovery. Rocksmith and the client were
closed afterward. This validates the tested one-check hosted room; broader remote
multiworld/fresh-machine compatibility remains separate. The sequence below is retained
for repeating the test with a fresh room and ledger.

Prepared a fresh one-check room using the validated bundled-scanner APWorld and the
isolated stock Archipelago 0.6.8 generator. Seed 12354, seed name 23351388244309342852,
slot **RocksmithRemote** (no password). Catalog fixture contains only South Park Theme /
Primus / primary Lead, PersistentID `86B6B5773BD33AB14A73C584C1A320CA`, duration 38.127 s.
The one check grants Encore Clear and goal; Song Unlock count stays zero.

Ignored artifacts are under `build/remote-hosting/2026-12-06/`: `catalog.json`, `Players/`,
`output/AP_23351388244309342852.zip`, `generation.txt`, `validation.json`, and the complete
`TEST_SEQUENCE.md`. ZIP CRC, slot/check/reward data, catalog identity and unused dedicated
ledger path were verified. No server was started, room uploaded or check awarded.

Upload the generated ZIP to https://archipelago.gg/uploads and choose Create Room.
Use the host/port shown on that room page, slot RocksmithRemote, and no password. Launch
from this repository in Git Bash with the fixed catalog and a fresh dedicated ledger:

```bash
"C:/ProgramData/Archipelago/ArchipelagoLauncher.exe" "Rocksmith 2014 Client" -- \
  --catalog "$PWD/build/remote-hosting/2026-12-06/catalog.json" \
  --gameplay-store "$PWD/build/remote-hosting/2026-12-06/gameplay.sqlite3"
```

Verify the one Available assignment, restart/rejoin before play and confirm its mapping
persists. With native telemetry enabled, complete the Lead chart normally without RR or
Restart; wait for 1/1 checks, one Encore Clear and goal. Close game/client, restart the
client with the same command, and rejoin the same website room to verify unchanged
assignment/check/item/goal state. Keep the room URL and logs; do not create a second room
or use release/collect commands during the test. No local server, native rebuild/deploy,
new APWorld install or full-library rescan is required. The manual test passed as
reported above; existing automatic/local/manual gates were not unnecessarily repeated.
## Tuning eligibility filters

Set `tuning_filter` in the Rocksmith YAML before generating a new room:

```yaml
Rocksmith 2014:
  song_check_count: 10
  tuning_filter: standard_only
```

| Value | Eligible arrangements |
| --- | --- |
| `all` (default) | Existing behavior; other/unknown tunings remain eligible. |
| `standard_only` | Standard tuning family, including uniformly shifted E/Eb/D/etc. |
| `standard_and_drop_only` | Standard family plus the corresponding drop family. |

Classification uses per-string semitone offsets from the manifest, not a song title,
localized tuning label or tuning-pedal setting. Standard has identical offsets on all
active strings. Drop lowers the lowest string two more semitones than the others.
Guitar uses six strings; bass uses its four active strings and ignores the two unused
manifest slots. Double-drop, open and other interval patterns are excluded by both
restrictive modes. Pitch calibration (`CentOffset`) is retained but does not affect
these interval-family filters. Five/six-string bass-specific semantics are not inferred.
Missing active-string offsets are unknown and excluded by restrictive modes.

Scans retain all arrangements and raw tuning/cent metadata. Restrictive filtering occurs
before immutable first-join assignment, alongside existing song/arrangement exclusions.
Insufficient eligible arrangements fail clearly without saving a partial mapping; unknown
metadata prompts rescanning existing catalogs. All works with existing catalogs without
requiring tuning metadata. A restrictive mapping pins the selected offsets: if the local
catalog changes them or loses them, affected checks are blocked without replacement.
Changing the YAML requires a newly generated room; rescan/reconnect does not reroll one.

Newly generated rooms use slot-data schema 2 and APWorld/client 0.2.0, so older clients
reject the new schema rather than silently ignoring a tuning policy. This client also
accepts existing schema-1 rooms without changing their slot-data digest or stored mapping.
Catalog schema remains 1 with optional validated `tuning` and `cent_offset` fields.
The status display shows the generated room's tuning policy. No RSMods change is needed.

Automatic validation: all 166 tests passed, including native Release bridge tests,
actual server assignment/reconnect/non-reroll checks, existing-room compatibility,
standard/drop/open/unknown and bass fixtures, and a real encrypted scanner fixture.
Stock frozen AP 0.6.8 scanned the full library with external networking blocked: 7,677
records and all pre-existing arrangement fields preserved. Of 5,869 playable records,
4,842 classified Standard, 931 Drop and 96 Other; no playable unknowns in this library.
These are source-defined classifications of metadata, not a manual audit of every CDLC.

Manual test artifacts are under `build/tuning-filter/manual/` (ignored): catalog, three
YAMLs, generated ZIP `AP_62036810460167487684.zip`, expected mappings and TEST_SEQUENCE.md.
The one room has slots AllTunings (all three fixture songs), StandardAndDrop (South Park
Theme/Everlong), and StandardOnly (South Park Theme). All are primary Lead. Install the
new APWorld, refresh the normal catalog once, then use the fixture to verify each slot's
assignment. Only the StandardOnly slot needs a short real completion/reconnect test.
No Everlong/Amnesia playthrough is required. Manual validation is pending.
## Path and alternate eligibility filters

To force primary Lead for a friends' test, put these settings in **each player's**
Rocksmith YAML before generating a new room:

```yaml
name: YourUniqueName
game: Rocksmith 2014
Rocksmith 2014:
  song_check_count: 10
  tuning_filter: standard_and_drop_only
  allowed_paths: [lead]
  allow_alternates: false
```

| Setting | Allowed values | Default |
| --- | --- | --- |
| `allowed_paths` | Any nonempty subset of `lead`, `rhythm`, `bass` | `[lead]` |
| `allow_alternates` | Boolean: primary charts only, or primary plus alternate charts | `true` |

Path selections are case-insensitive and normalized to lowercase. New rooms exclude
bonus and unknown variants. Primary-only never guesses that unknown is primary. Paths use validated manifest
route flags, so a Combo arrangement can still be Lead/Rhythm. No extra instrument switch
is needed: `[lead, rhythm]` allows guitar paths and `[bass]` restricts to Bass.

These settings intersect with tuning and explicit exclusions before first-join assignment.
Invalid/empty path lists or insufficient eligible
arrangements fail clearly without saving partial mappings. Stored mappings validate path,
variant and tuning policies; later local route/variant changes that violate the saved policy
block affected checks without replacement. With `path_unlock_mode: separate` or `progressive`, charts instead group
by package/song, and accepted alternates share path access and song checks. Playing every
arrangement is not a goal.

Version 0.3.0 introduced these filters in schema 3; version 0.7.0 uses schema 7 and replaces
`allowed_variants` in new YAMLs with `allow_alternates`. Existing schema-1–6 rooms retain
their original filters and hashes/mappings. Catalog fields and native TCP remain
unchanged; no scan is required specifically for path/variant filtering. Restrictive tuning
still needs the tuning metadata collected by the new scanner.

At the original filter milestone, all 176 tests passed, including 315 nonempty path/variant/tuning combinations, server-side
assignment/reconnect/no-reroll checks, existing-room compatibility and the Release native
bridge harness. Stock AP 0.6.8 generated a verified schema-3 fixture; the full local library
has 1,871 playable primary Lead arrangements in the Standard/Drop families (metadata-based).

Manual artifacts are under ignored `build/arrangement-filters/manual/`: catalog, three
YAMLs, generated ZIP `AP_03772835598268416006.zip`, expected mappings and TEST_SEQUENCE.md.
LeadAny selects three Lead variants; BassOnly selects one Bass; LeadPrimary selects only
South Park Theme primary Lead. Only LeadPrimary needs the short playthrough/reconnect
check. Install the new APWorld first; no RSMods rebuild/deployment is needed. Manual
validation is pending, and the previous tuning-only fixture remains usable with this client.
## Independent song access and completion indicators

The access/completion correction introduced in client 0.3.1 displays two independent states in Songs:

- **Access: Locked/Unlocked**, based on received unlock items.
- **Check: Completed/Not completed**, based on AP server clearance (including collection
  or release), with Pending AP confirmation while a locally earned check is being sent.

For example, `Access: Locked | Check: Completed` is valid. Another participant's goal
can collect an item at a song check without unlocking that song. A subsequent Song Unlock
changes Access to Unlocked while Check stays Completed. Summary counts distinguish songs
unlocked from AP checks completed, and local availability errors remain visible.

That initial correction was presentation-only. Gameplay authorization, played-record storage,
progression, goal rules, slot data and native telemetry behavior remain unchanged.
There is no third Played indicator or new play-accounting feature in this patch.

All 179 tests passed. The dedicated regression uses the real AP goal/auto-collect handler and verifies locked
plus completed, later unlocked plus completed, unchanged reward behavior and reconnect
persistence. Existing eligibility and Release bridge tests are also run.
Manual test artifacts are under ignored build/completion-state/manual/. The room places
Collector's APQuest filler at Rocksmith Check 02 (South Park Theme). Complete the
pre-equipped APQuest goal with auto-release disabled in this diagnostic room, inspect
the two states, grant one diagnostic Song Unlock, and inspect them again. No Rocksmith
launch, native rebuild, deployment or rescan is required. See TEST_SEQUENCE.md.

## Combined nonlinear progression and goals candidate

Version 0.4.0 includes the independent indicators alongside song-specific unlocks and
the two goals described above. Required songs are labelled Goal song; the rest Optional.
Access items are shown with each assigned title. AP-confirmed completion counts toward
either goal, including collection, as requested. There is no Played indicator or new
personal-play requirement.

**Local runtime-verified:** all 188 tests pass, including the Release bridge harness,
new real-server song-key/reconnect and all/subset-goal tests, malformed schema-4 rejection,
and multi-seed multiplayer fill/accessibility. Existing linear-room tests use explicit
legacy fixtures. The isolated stock AP 0.6.8 generator produced the two-mode diagnostic
room; its frozen Python 3.13.15 runtime validated both new slot configurations and built
their assignments using the packaged client.

The [combined test sequence](docs/nonlinear-test.md) uses one room and two short South
Park Theme playthroughs. Candidate `dist/rocksmith.apworld` is ready to install for that
test; no native rebuild, telemetry deployment or catalog rescan is needed. Ignored
artifacts/evidence live under `build/nonlinear/`.

**Tester-confirmed runtime result, December 6, 2026:** the RandomGoalsRetry run used
South Park Theme primary Lead in fresh room 18843827296143456661, seed 12359. The tester
followed the retry sequence exactly and confirmed that the attempt armed, the random-subset
goal completed and reconnect recovery worked. Rocksmith, client and server were closed.
The initial RandomGoals join had used the full catalog, so its immutable assignment
contained non-test songs; the retry supplied its small catalog explicitly at startup.
Earlier AllSongs observations confirmed that sending an unlock changed access without
completing the check, AP-clearing Check 02 left it locked, and normal gameplay completed
Check 01. The final AllSongs manual goal result has not been explicitly confirmed;
its complete goal flow passes the real-server automated tests. Retry artifacts are under
`build/nonlinear-retry/`. No source fix, rebuild or native deployment was needed for the
retry, and no commit was performed.

## Songs UI

Client 0.4.3 uses the selected B layout: lock icon on the left, number, Song/Artist,
Arrangement, then completion icon on the right. Icon and number columns have no headers;
rows have no status labels or repeated Song Check subtitle. Gold/purple backgrounds
indicate goal/optional songs. Legacy rooms use a neutral background because they do not
define a goal-song subset. Locked rows have muted text/icons and darker backgrounds,
while remaining clickable for details. Access and completion remain independent.

Search matches titles, artists, arrangements, check names and access items. Access,
completion and goal filters can be combined; sorting supports Ready first, Goal first,
check order and song/artist names. Reset restores the default view. Summaries retain
whole-assignment totals below the table, alongside the legend. Row selection opens
details including its required access item, availability issue and IDs. Diagnostics retains
the full status and text listing, while the main connection area is shorter. Narrow
windows scroll the table horizontally.

The read-only presentation module does not change generation, progression, assignment,
check reporting, storage, telemetry or Catalog controls. It reuses Archipelago's bundled
Material Design icons, with no new dependency. Rows rebuild when their displayed data or
filters change, rather than at every UI refresh.

**Local runtime-verified:** all 194 tests pass, including presentation purity/legacy/pending
states and the existing progression/native-transport coverage. Real-window checks passed
on the development runtime and the final packaged client on isolated stock AP 0.6.8,
including filters, details, live Locked/Completed updates, icon colors and narrow layout.
**Tester-confirmed:** the complete initial UI sequence passed, and the tester selected B
after comparing screenshots of both icon placements. **Unverified:** a separate manual
run of the final layout/styling. The [UI test guide](docs/songs-ui-test.md) supports reviewing
the existing save without repeating item awards. No game launch or playthrough is needed.
Temporary comparisons, fixtures and screenshots are ignored under `build/songs-ui/`;
there is no alternate-layout setting in the client. No native deployment was performed.

## Catalog UI

Client 0.4.4 groups Catalog into a loaded-catalog summary, scan/load actions and collapsed
Advanced Details. The summary distinguishes identified songs, uniquely playable arrangements
and raw records. These are library counts, not a new room-filtered eligibility calculation.
Counts are cached until the active catalog changes instead of recomputed on each UI tick.

Scan Installed Songs uses the remembered folder; Change Folder selects another without
scanning. If no folder is selected, Scan prompts for one. Load Catalog File opens a chooser
and immediately loads the selected JSON through the existing client operation. Busy controls,
an activity indicator, Cancel, and distinct ready/error/cancel messages reflect the existing
operation state. Advanced Details retains editable folder/file overrides, Load Path, full
loaded/cache paths and catalog diagnostics. Existing AP icons are reused; no dependency
was added. No exclusion tool, new filter behavior or room-assignment change is included.

Scanner, loader, storage and progression source are unchanged. Failed/cancelled scans retain
the loaded catalog; invalid explicit loads clear it as before. **Local runtime-verified:**
all 200 packaged tests passed, including the Release bridge suite, and live GUI checks
passed on development AP and isolated stock AP 0.6.8. **Runtime-verified, tester-confirmed
December 8, 2026:** the complete [Catalog UI sequence](docs/catalog-ui-test.md) passed,
including scan cancellation, a real full scan, explicit load/error recovery and cached
catalog/saved-folder restoration after restart. The client and launcher were closed.
No server or game launch was needed. Local evidence is ignored under `build/catalog-ui/`.

## Configurable accuracy stars

Version 0.5.0 supports `accuracy_stars: 0`–`5` per assigned song; zero is the default and
disables accuracy checks. `accuracy_low_percent` and `accuracy_high_percent` are whole
percentages from 0 to 100 (defaults 60 and 90). Multiple tiers require low below high;
one star uses the high setting. Intermediate targets are evenly spaced and rounded half
up to hundredths of a percent. Three stars at 60/90 give 60%, 75%, 90%.

Each tier is an AP location such as `Song 02 — Accuracy Star 3`, with a stable ID independent
of thresholds. All tiers use the song's existing assigned arrangement and unlock item.
They add shuffled item locations, balanced by extra Practice Tokens in the pool, without
adding assigned songs or unlock items. Configurations are fixed in slot data (introduced
in schema 5; new version-0.6.0 rooms use schema 6).
Existing schema-1–4 rooms keep their behavior and do not gain stars.

Only eligible completed attempts are evaluated. The client checks native accuracy
usability/freshness, nonnegative consistent counts, nonzero judged total and agreement
with the reported percentage. Integer ratio comparisons determine tiers, not rounded UI
percentages. A finish can clear every reached tier. Unusable accuracy does not block a
valid base completion. Accuracy reflects the played difficulty, not maximum difficulty,
mastery or historical best.

Songs remain replayable while any base/star checks are outstanding. Accuracy stars sit
immediately before the right-hand completion checkmark; details and `/songs` show targets
and statuses. Incomplete/Completed filters consider all enabled checks on the row; Ready
first includes replays with remaining stars. Goals use completion locations by default;
version 0.6.0 can additionally require all stars on designated goal songs.
Standard AP auto-release/collection may clear optional stars after goal; filled icons
mean AP clearance, as with the completion indicator.

Reached checks and the decision commit atomically before native ACK. The ledger upgrades
from schema 1 to 2 without deleting receipts/checks and prevents duplicate rewards across
replays/crashes/reconnects. Old clients cannot open the upgraded ledger or join schema-5
rooms. No native code, hooks, offsets or dependencies were added. Runtime checks remain
deferred.

**Local runtime-verified:** all 221 packaged tests pass, including Release bridge,
threshold boundaries, invalid counters, atomic rollback, ledger upgrade, multiplayer fill,
replay, lost-ACK recovery, schema-4 compatibility and unchanged goals. Stock AP 0.6.8
generated the room; its frozen client passed GUI/AP/TCP checks using simulated counters.
**Runtime-verified, tester-confirmed:** the live 40-song run completed successfully.
A read-only audit of its ledger found 31 usable accuracy results and 93 unique native
awards (26 completion checks, 67 stars), with no discrepancies against frozen 60%/75%/90%
targets. Goal was reported once. This replaces the previously pending real-game validation;
it does not claim the separate two-attempt diagnostic sequence was followed. That
[accuracy-star test](docs/accuracy-stars-test.md) remains available for targeted reproduction.
No native rebuild
or deployment is needed. Fixtures/screenshots/logs are ignored under `build/accuracy-stars/`.
No commit was performed.

## Count-based goals and accuracy-star requirements

Version **0.6.0** generates schema-6 rooms with one `goal_song_count` option and the
opt-in `goal_requires_all_accuracy_stars` flag. Zero means all songs; a positive count
selects a fixed random set and must not exceed the song count. The wire count is resolved
to the actual number of required songs. The old `goal_mode` field is absent in new rooms.

Encore and goal reporting wait for completion plus every configured star on goal songs
when enabled. The Songs summary and Diagnostics show the effective requirement, and goal
song progress includes stars when required, even if a base completion icon is already filled.
Disabled stars fall back to completion-only goals. AP-confirmed clearance counts even
without a personal gameplay receipt; receiving Encore Clear alone cannot bypass the checks.
The default remains completion-only. No song access, item-pool, accuracy-award or native
telemetry behavior changed.

Existing schema-1–5 rooms retain their original goal rules, star definitions and assignment
mapping. Older clients cannot join schema-6 rooms; update the APWorld before testing a newly
generated room. Existing YAML files need the obsolete `goal` field removed as described
above. The native DLL and durable gameplay-ledger schema are unchanged.

The stock-AP-generated room and full manual sequence are documented in
[the goal configuration test](docs/goal-configuration-test.md).

**Runtime-verified, tester-confirmed — December 13, 2026:** the developer reported
following the complete sequence exactly. Completion-only and star-required goals,
partial-star reconnect, replay for the remaining stars, and server-restart recovery
all worked. Rocksmith, the client, server and launcher were closed afterwards. This
closes the real-game validation gate for this increment; confirmation is attributed
to the tester, without claiming a separate log/ledger audit.

**Local runtime-verified — December 13, 2026:** all **230 packaged tests passed**,
including the nine existing Release TCP bridge tests. Coverage includes zero/equal/subset
counts, bounds, disabled-star fallback, every required tier, optional-song exclusion,
multiplayer fill/accessibility, AP collection, early Encore item/location rejection,
partial-star replay, reconnect and schema-4/5 goal compatibility. GUI/AP/TCP tests with
simulated counters passed in development AP and isolated frozen stock AP 0.6.8, including
partial/final goal progress and narrow layout. Stock AP 0.6.8 generated the two-slot room.
Evidence is ignored under `build/goal-configuration/` and `build/goal-tests-final.txt`.

**Test audit — December 13, 2026:** removed four redundant/framework-only tests while
retaining multiplayer fill, filtered/insufficient-catalog rejection and server recovery
coverage. Moved star-display assertions into the Songs presentation tests, removed an
unrelated-file fixture and tightened schema-4 accuracy rejection to check the intended
error. All **226 remaining packaged tests passed**, including all nine Release bridge
tests (`build/test-audit-final.txt`). Compatibility and planned-feature coverage were
retained; production code and the tested APWorld binary were unchanged by this cleanup.

## Path unlocks and equivalent alternate charts

Version **0.7.0** adds optional per-song path items and replaces new YAML's
`allowed_variants` with `allow_alternates`. New rooms use slot-data schema 7.

```yaml
Rocksmith 2014:
  song_check_count: 40
  starting_song_count: 3
  accuracy_stars: 3
  path_unlock_mode: separate
  starting_paths: [lead]
  allowed_paths: [lead, rhythm, bass]
  allow_alternates: true
```

- `path_unlock_mode` defaults to `single_chart`, which keeps single-chart assignment.
- In Separate/Progressive mode, `starting_paths` (default `[lead]`) is a nonempty subset of `allowed_paths`.
  These paths open whenever each song opens; `starting_song_count` controls songs separately.
  Other permitted paths need that song's item, such as `Song 07 Rhythm Unlock`.
- `allow_alternates` defaults true. Primary and identified alternate charts share their
  path's access; false accepts only primary. Bonus and unknown variants are excluded in
  new rooms. With path unlocks disabled this flag filters the single-chart assignment pool.
- Song access is still required. Receiving a path item before its song item does not open
  the song. A path unlock received during an attempt applies only to a fresh attempt.
- Every accepted chart shares its song's completion and stars. Each chart's own catalog
  duration is frozen for the majority-playback gate. Changing charts cannot duplicate
  rewards, and playing every path is not required for a goal.

Path items replace existing Practice filler; generation adds no locations. The example
above yields 37 song items, 80 optional path items, 43 Practice Tokens and Encore Clear.
Insufficient filler produces a clear generation error: increase accuracy stars or starting
paths, or disable path unlocks. Path items are classified useful, not required progression;
all song checks remain possible on starting paths under AP's existing gameplay assumptions.

Assignment groups by archive plus song key, requires a primary chart in at least one
starting path, and saves every accepted chart ID. Tuning and explicit exclusions still
apply. A missing permitted part does not exclude the song: its path displays Unavailable
even if the item is received. This accepted prototype limitation can leave ineffective
path items; catalog-informed generation remains deferred. Adding local charts later does
not expand or reroll the saved map. A missing/changed chart cannot authorize gameplay;
other valid charts remain usable, while losing every chart blocks that row.

The Songs arrangement column shows path status; row details and `/songs` list accepted
chart IDs and required items. Shared stars remain immediately left of the completion
icon. New path mappings use schema 2 while the established storage namespace remains
unchanged. Schema-1–6 rooms retain their original assignment, variant policy and checks.
Existing YAMLs must replace `allowed_variants` with the boolean when generating new rooms.
No native DLL/protocol/ledger schema changes, dependencies or catalog rescans are needed.

**Local runtime-verified:** all **244 packaged tests passed**, including nine Release
bridge tests, item-budget/fill checks, grouped-chart validation, exact-chart timing,
mid-attempt unlock rejection, shared awards, missing parts, alternate policy and real AP
save/restart recovery. Development and frozen stock AP 0.6.8 GUI/AP/TCP smoke tests passed
with simulated counters; the three-path display was inspected at normal and narrow sizes.
Evidence is ignored under `build/path-unlocks/` and `build/path-tests-final.txt`.
**Runtime-verified, tester-confirmed — December 13, 2026:** the developer reported
following the complete [path unlock sequence](docs/path-unlocks-test.md) exactly.
Locked-path rejection, Alternate Lead/Rhythm access, shared rewards and recovery all
worked. Rocksmith, the client, server and launcher were closed afterwards. This closes
the real-game validation gate for this increment. Confirmation is attributed to the
tester; no separate log/ledger audit was performed for this documentation update.

## Song re-rolls (0.8.0 candidate)

New rooms use slot-data schema 8 and support deliberate song replacement from the client
terminal. Existing rooms retain their original assignment behavior. No RSMods update,
catalog rescan or new dependency is required.

```yaml
Rocksmith 2014:
  reroll_starting_points: 5
  reroll_points_per_check: 1
  reroll_cost: 5
  reroll_partial_cost: 10
```

Each value accepts 0–10000. Partial cost must be at least normal cost. These are separate
from AP hint points. A first eligible native-earned completion or accuracy-star location
earns points once; replays, reconnects, collection/release and Encore do not. Set starting
points and points per check to 0 with positive costs to prevent purchases, or use 0 costs
for free replacements.

- `/reroll` shows the balance and eligible song numbers with prices.
- `/reroll 7` previews the current song, cost and number of cleared checks carried over.
  It neither spends points nor reveals the replacement.
- `/reroll 7 confirm` buys and reveals the replacement. A changed preview must be repeated.
  Fully cleared songs cannot be replaced; target-song pending checks must first be
  confirmed. A song with any cleared completion/star check uses the partial price.

Replacement uses the room's path, alternate, tuning and exclusion rules and requires an
unassigned song package. Avoid previously rejected packages while unused alternatives
remain; if those run out, older packages can return. Pool exhaustion never spends points.
Cleared checks, their rewards and IDs, goal-song designation, star thresholds and song/path
item ownership stay with the song number. Opening the replacement requires a fresh attempt;
results from an invalidated old-song attempt cannot earn checks. Other songs' active claims
and pending rewards remain intact.

The initial mapping stays immutable. Atomic initialize-if-absent purchase revisions on the
AP server prevent concurrent clients buying the same revision twice. Unique native-earned
location markers fund the balance independently of mapping revisions; SQLite receipts are
replayed idempotently after connection failures. Reconnect after a purchase timeout before
retrying: the purchase may already have been saved. Normal AP save durability applies;
back up the server save to preserve both purchases and progress. DataStorage follows AP's
existing trusted-client model, rather than providing an anti-cheat boundary.

**Local runtime-verified:** all **257 packaged tests passed**, including nine native
Release transport tests and coverage for partial carry-over, replay prevention, pending
receipts, old attempts, another active song, concurrent clients, lost replies, malformed
purchases, insufficient funds, schema-7 compatibility and server-save restart recovery.
Frozen stock Archipelago 0.6.8 GUI purchase/catalog-reload/reconnect smoke passed.
**Unverified:** real Rocksmith re-roll behavior; follow [the manual test](docs/rerolls-test.md).

## Gameplay-only goal correction (0.8.1 candidate)

The real-run log showed another player's auto-collection clearing Rocksmith Song Check 29
and triggering Encore. Goals now require recorded eligible gameplay completions. If
`goal_requires_all_accuracy_stars` is enabled, required stars also need eligible native
performances. AP-collected checks and stars still show Completed and deliver their normal
rewards; their icons are independent of the gameplay goal counter. Goal songs remain
trackable after AP collection, without duplicate check rewards or re-roll points.

Gameplay proof is committed with the native result before ACK, persisted in SQLite ledger
schema 3 and synchronized into the AP room save. Existing native receipt evidence is
backfilled on upgrade; AP clearance alone is never converted into proof. Proof follows the
song number across re-rolls and survives client/server restarts or moving to a client with
no local ledger once synchronized. Keep the local ledger until offline results are synced.

Update the APWorld/client; no DLL rebuild, catalog rescan, YAML change or new dependency is
required. Slot-data schemas 4–8 use the corrected policy; schema-1–3 behavior is unchanged.
Earlier clients still apply their previous rules. An update cannot undo an already reported
server goal or previously released rewards. Use a fresh room for validation.

**Local runtime-verified:** 259 packaged tests passed, including nine Release bridge tests,
the real AP auto-collection handler across two slots, both goal rules after collection, ledger
upgrade/atomicity, proof recovery from an actual server save without a local client ledger,
reconnect and re-roll carry-over. Frozen stock AP 0.6.8 GUI/AP/TCP smoke passed both rules
with simulated native performances and no duplicate check awards/currency.
**Runtime-verified, tester-confirmed:** the developer reported the condensed combined
[gameplay-goal/UI test](docs/gameplay-goals-test.md) working. This confirmation is
attributed to the tester, without a separate log/ledger audit of that combined run.

The same 0.8.1 candidate includes compact Songs summary/legend text that sizes to its
content, plus open/closed lock icons for path access and a minus-circle for unavailable
parts. Full status text stays in details and the CLI. Normal/narrow 40-row stock GUI
captures showed a 32px footer instead of the previous 92px of reserved text bands.
Progression rules are unchanged by these presentation changes. Use the combined
[goal/UI sequence](docs/gameplay-goals-test.md) for manual validation.

Songs also shows tuning beside each arrangement/path and searches tuning names through
the existing search box. Common standard/drop tunings receive readable names; custom
patterns show their string notes. Bass uses its four active strings. Different accepted
alternate tunings remain distinct, with exact chart associations in details. Old single-
chart maps may use the locally resolved catalog tuning when no tuning was saved. Available
charts with missing metadata show Unknown tuning; unavailable parts leave tuning blank.
Labels use string offsets; separate pitch calibration metadata is not shown. Long inline
labels shorten instead of adding row height, with full values in details. No tuning filter,
sort, assignment or progression changes were introduced. The packaged suite now passes
**263 tests**, and stock GUI searches/normal/narrow captures passed with both goal rules.

## Progressive per-song unlocks (0.9.0 candidate)

Progressive mode replaces a song's separate song/path items with repeated copies of
`Song NN Progressive Unlock`. Select Progressive mode when generating a new room:

```yaml
Rocksmith 2014:
  accuracy_stars: 3
  path_unlock_mode: progressive
  starting_paths: [bass]
  allowed_paths: [lead, rhythm, bass]
  allow_alternates: true
```

The first copy opens the song with every configured starting path. Each later copy adds
one remaining allowed path in **Lead → Rhythm → Bass** order. Bass starts therefore give
Bass → Lead → Rhythm. Lead+Bass starts give Lead+Bass → Rhythm. Starting songs begin at
stage one without receiving an item; only their remaining stages enter the pool. Extra
copies stop advancing at the last stage. Copies for another song never affect this one.
Alternates share access, completion and stars with their path/song as before. Upgrades
apply to fresh attempts; they do not make an already-ineligible attempt count.

`path_unlock_mode: progressive` opts into this behavior. It uses the
same filler budget as the corresponding named-path configuration and adds no locations.
With 40 songs, three initially open, three stars and one starting path, the pool contains
117 progressive copies and 43 Practice Tokens (plus the separately locked Encore Clear):
37 copies classified progression open the locked songs; 80 useful copies provide optional
paths. This matches the previous 37 song items + 80 path items + 43 filler slots. An
insufficient item budget still fails generation with guidance rather than adding checks.

Assignment still requires an eligible primary chart in at least one starting path.
Missing charts remain Unavailable at their configured stage; catalog changes never silently
reorder stages. A missing Lead stage can therefore add no playable part before the later
Rhythm stage. This retains the prototype's missing-part limitation; catalog-informed item
generation, custom ordering and a reverse flag remain deferred.

Indexed item history determines the stage, so reconnect and history replay do not grant
extra stages. Song details and `/songs` show the current stage, next path and item name.
Re-rolls retain progress by song number, including its progressive stage. Goals and
accuracy checks remain shared across paths and still require the established gameplay
evidence. Existing item IDs remain defined; new progressive IDs use a separate range.

New rooms use slot-data schema 9 and need the updated client. Schemas 1–8 retain named
song/path access; rooms with progressive mode disabled also keep that access model. No
RSMods change, rebuild/deployment, catalog rescan or new dependency is needed.

**Local runtime-verified:** all **276 packaged tests passed**, including eleven current
native transport/HUD harness tests. Coverage includes item balance/classification,
generation fill/accessibility, primary sets/allowed subsets, first-stage access, caps,
missing parts, history replay, mid-attempt rejection, alternate rewards, re-roll carry-over,
real server-save recovery and schema-8 compatibility. Stock Archipelago 0.6.8 GUI/AP checks
passed Bass-first and combined Lead+Bass starts, including useful-flagged copies and
reconnect. The matching current native test harness is under `build/hud-tests/`; the older
pre-HUD production harness does not support the current HUD commands.
**Runtime-verified, tester-confirmed:** the developer followed
[the explicit progressive test](docs/progressive-paths-test.md) exactly and reported
everything worked as expected. Rocksmith, client, server and launcher were closed
afterwards. This is tester confirmation, without a new independent log/ledger audit.
