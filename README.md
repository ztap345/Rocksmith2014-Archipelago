# Rocksmith 2014 Archipelago

Standalone APWorld prototype for the Windows Steam version of Rocksmith 2014 Remastered.
This prototype supports seed generation, a read-only local catalog exporter/resolver,
and a diagnostic TCP receiver. The external client can authenticate with an Archipelago
server, validate slot data, receive items and reconnect. Arrangement assignment and
gameplay-to-location reporting are not connected yet.

## Repository layout

- `rocksmith/`: the generation package and APWorld manifest.
- `examples/Rocksmith.yaml`: a minimal player configuration.
- `RocksmithCatalog.py`: standard-library catalog validation and arrangement ID lookup.
- `RocksmithTelemetry.py`: standard-library diagnostic TCP receiver and durable receipts.
- `RocksmithClient.py`: CommonClient-based AP connection, slot-data and item status.
- `RocksmithClientUI.py`: server/status controls using Archipelago's existing UI and terminal prompts.
- `ExportRocksmithCatalog.ps1`: read-only archive metadata exporter (PowerShell 7).
- `tests/`: world, catalog, receiver, and optional native transport tests.
- `archipelago-dev.json`: upstream source commit, archive checksum, and development Python version.
- `tools/dev.py`: setup, test, package, and generation commands.
- `tools/dev_environment.py`: pinned source download and isolated environment setup.
- `tools/tests/`: offline tests for dependency integrity and setup failures.

The package imports Archipelago's existing APIs and requires no modifications to
Archipelago core. Development uses upstream Archipelago revision
`8d0b7201c87e333c65cd8d8fe0a1dc69db50cc47` (0.6.9), recorded in
`archipelago-dev.json`. Setup verifies the downloaded source ZIP against its recorded
SHA-256 before extraction. Python 3.13 is required for managed setup; the tested patch
version is 3.13.17. Other core versions and stock launcher installation remain unverified.

## Prototype generation rules

`song_check_count` selects 1–50 generic arrangement-completion checks (default 10).
`Song Check 01` is available immediately. Each received `Song Unlock` makes one more
check available in numeric order. The pool contains one fewer unlock than checks.
The final check has a locked, network-addressed `Encore Clear` item; receiving it
satisfies the world goal. `Practice Token` is repeatable filler for AP common options.
These are provisional scaffold rules, not finalized gameplay balance.

Logical access will be enforced by the future client. This scaffold does not hide songs
inside Rocksmith. The intended completion requirement is an eligible attempt reaching
results, with Riff Repeater invalidating that attempt. Time and accuracy thresholds,
arrangement-mode options, and mastery or score checks are deferred.

Locations have stable IDs independent of the installed library. The experimental item
IDs are `0x52530000`–`0x52530002`; location IDs are `0x52530101`–`0x52530132`.
They are checked against the locally loaded worlds, but are not globally reserved.

## Options and slot data

- `excluded_song_keys`: exact, case-sensitive song keys, excluding every arrangement
  of that song. Use identifiers rather than song display names.
- `excluded_arrangement_ids`: individual PersistentIDs, exactly 32 hexadecimal digits;
  normalized to uppercase.

Both default to empty lists. Generation validates identifier syntax without needing a
catalog. Whether identifiers resolve, or leave enough eligible arrangements, must be
checked by the future client before saving an assignment.

Slot-data schema 1 contains an assignment seed, ordered completion checks with location
IDs and unlock requirements, both exclusion lists, the goal location ID, and the RR
invalidation policy. All values are plain JSON data. The assignment seed is drawn once
per player during generation; it is an input to the future assignment algorithm, not
a saved arrangement mapping or its persistence mechanism.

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

1. Validate the new connection/UI against the developer's local AP server.
2. Assign eligible local arrangements on first authenticated join and persist the mapping
   before accepting checks. Validate reconnect and same-save room restart behavior.
3. Connect eligible completion telemetry to assigned checks and report goal completion.
4. Validate installation and generation through a compatible stock Archipelago launcher.
5. Future task when ready: add GitHub Actions using the pinned development dependency
   to run tests, generate a test seed, and publish build artifacts. No workflow is included yet.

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
py -3.13 tools/dev.py client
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
py -3.13 tools/dev.py client --nogui --connect 127.0.0.1:38281 --slot RocksmithPlayer
```

Use `/status` to inspect synchronized state, `/disconnect` and `/connect` to reconnect,
and `/exit` to close. The server command forwards its arguments to AP's stock MultiServer.
The client uses CommonClient's indexed item history; replay/sync replaces or extends that
history rather than applying unlock increments for every received packet. Invalid slot
data disables progress display. Receiving `Encore Clear` does not report goal yet.

The GUI currently provides server controls, standard terminal prompts, status, AP chat/logs and hints. Actual
song names, scan controls and arrangement assignment will be added with the next phase.
The AP server port (`38281` here) is separate from the RSMods telemetry port (`53513`).

## Catalog and TCP diagnostic tools

These tools were migrated from the framework checkout. The Python modules use only the
standard library and can run directly with Python 3.13, without Archipelago setup.
Neither tool is imported by the generation package or included in `rocksmith.apworld`.

The current exporter requires PowerShell 7 and the existing RSMods GUI parser assemblies
`Rocksmith2014PsarcLib.dll` and `Newtonsoft.Json.dll`. Its default parser directory is
the sibling `../RSMods/GUI/Lib`; override it with `-ParserDirectory` for another location.
This is a retained prototype dependency, not a requirement for seed generation.
Parser redistribution/packaging and replacing this cross-repository dependency remain
future tasks. No DLLs or game assets are bundled here.

From this repository in Git Bash:

```bash
pwsh -NoProfile -File ./ExportRocksmithCatalog.ps1 \
  -GameDirectory 'G:/SteamLibrary/steamapps/common/Rocksmith2014' \
  -OutputPath './local-data/catalog.json'

py -3.13 RocksmithCatalog.py summary ./local-data/catalog.json
py -3.13 RocksmithCatalog.py resolve ./local-data/catalog.json ARRANGEMENT_PERSISTENT_ID

py -3.13 RocksmithTelemetry.py --catalog ./local-data/catalog.json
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

The default receipt store is now under this repository's `logs/rocksmith-ipc.sqlite3`.
No existing catalog or receipt database is moved automatically. Use `--event-store` with
an existing database path to preserve its deduplication history. `logs/` and `local-data/`
are ignored by Git. Keep personal exports and runtime artifacts out of source commits.

`tools/dev.py test` includes the migrated catalog and receiver tests. Nine transport tests
require the separately built RSMods native harness and explicitly skip when it is absent:

```bash
RSMODS_BRIDGE_TEST_EXE='C:/path/to/TelemetryBridgeHarness.exe' py -3.13 tools/dev.py test
```

The harness source remains in `RSMods/DLL/Mods/Tests/GameplayTelemetryBridgeHarness.cpp`;
it exercises the real bridge without loading the game. Pure Python tests can also run
without an Archipelago environment:

```bash
py -3.13 -m unittest discover -s tests -p test_catalog.py -v
py -3.13 -m unittest discover -s tests -p test_telemetry.py -v
```

This migration preserves catalog schema 1, TCP protocol 1, and the receipt schema.
Incremental per-archive caching, first-join assignment/persistence, and networked client
integration remain future work.

The RSMods DLL remains a separate native project providing read-only gameplay telemetry
over localhost TCP. Its existing diagnostic runtime evidence does not yet establish an
end-to-end Archipelago check.
