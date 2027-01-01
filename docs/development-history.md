# Development history and investigation records

This is the archived investigation and milestone record through December 13, 2026.
For current status, decisions and upcoming work, use [the shared roadmap](roadmap.md).
Earlier statements about pending work, versions, repository layout or commit readiness
are historical snapshots; later entries may supersede them.

Machine paths use `$WORKSPACE` for the original multi-repository workspace, `$GAME_DIR`
for the Rocksmith installation, and standard Windows environment placeholders. These
are documentation placeholders, not shell commands. Local logs, catalogs, backups,
room saves, binaries and other test artifacts are not included in this repository.
Local workspace references identify historical evidence, not files required to clone
or build this standalone project. Source links to the framework/native repositories
are pinned where possible; old line references describe their recorded investigation.

## Project baseline and settled decisions

**The completion-only prototype is end-to-end runtime-verified, including Release and the installed client.** Telemetry, immutable assignment, unlocks/checks/goals, offline recovery and mixed-game delivery have passed testing. APWorld/client 0.1.1 is manually verified on stock AP 0.6.8; development remains pinned to 0.6.9. The developer's Release/Win32 sequence verified disabled startup, quiet enabled mode, pause/restart/RR rejection, clean completion and reconnect recovery. Logs/ledger corroborate one accepted check/reward. Debug/Release builds and native/GUI tests pass; all **221 Python/AP tests pass using the Release transport harness**. Native telemetry is explicit opt-in with validated-image/signature guards. The bundled offline Python scanner is verified on stock AP 0.6.8 with full catalog parity; the developer also confirmed the manual scan/restart/cancel/explicit-load sequence. The developer confirmed the one-check remote-hosting test, including assignment and reconnect recovery. The developer confirmed the completed friends run: song completion delivered unlocks across players and finishing all songs triggered release. Tuning/path/variant filters are implemented. The combined access/completion indicators, nonlinear progression and two-goal candidate passes local tests; the random-subset retry is tester-verified, and the Songs UI B layout is committed/pushed and Catalog UI cleanup is committed/pushed and configurable accuracy stars are ready for in-game validation. Native redistribution, fresh-machine and broader compatibility coverage remain open. Runtime checks, arrangement selection/unlocks and the broader YAML pass remain future work; the all-arrangements completion goal was withdrawn December 13, 2026. The tested game target is Windows Steam Rocksmith 2014 Remastered; other builds, Wine and Proton remain unverified/deferred.

### Current implementation priorities

The friends' real-world run is complete and successful, as confirmed by the developer
on December 6, 2026: completing songs delivered unlocks to the various players, and
finishing all songs triggered the expected release. The remaining completion-label
confusion is still a known issue, not a failed item-delivery/progression test.

1. **Independent access/completion indicators (implemented; combined manual test pending).** Show
   Locked/Unlocked separately from AP Completed/Not completed. Server collection is a
   valid completion status. Keep gameplay, storage and goal semantics unchanged. Any
   additional actual-play accounting belongs to future goal design, not this UI fix.
2. **Nonlinear progression and two goal modes (implemented; combined manual test pending).** Replace interchangeable count-based
   access in new rooms with independent song-specific unlocks and a starting song set.
   Support completing all assigned songs or a fixed random subset with configurable
   required count. Keep the subset immutable; AP-confirmed checks, including collection,
   count toward either goal, as explicitly confirmed by the developer on December 6.
   Review YAML settings with the developer during this milestone; finalize item naming,
   starting count and goal-selection/persistence details before implementation. Preserve
   existing generated rooms and validate item/location balance, logic and placement.
3. **Songs UI improvements (B selected; committed/pushed, developer-confirmed).** Keep Completed for AP clearance, as clarified by the developer. Build on the independent locked/unlocked,
   AP check clearance indicators; show each song's required unlock
   and whether it is a required/optional goal song. Keep unknown clearing causes neutral.
   Then address rows, search/filtering, diagnostics placement and general readability.
4. **Catalog UI cleanup (committed/pushed, developer-confirmed; no exclusion tool).** Improve normal scan/load flow, progress/error messages and
   advanced path controls after the Songs work. Retain validated cache, explicit-path
   override, cancellation and failure-preservation behavior.
5. **Remaining feature/release work.** Continue broader YAML review,
   compatibility/distribution and fresh-machine validation as scoped milestones. Arrangement
   selection/unlocks remain deferred: start with one or more chosen primary arrangements,
   then unlock alternatives. The all-arrangements completion goal has been withdrawn;
   song goals do not require playing every part. The catalog exclusion generator stays at the end of
   this roadmap, with exact tuning lists and other deferred conveniences still separate.

The developer subsequently authorized combining the access/completion indicators,
nonlinear progression and both goal modes into one implementation and test build.
No separate Played indicator or personal-play accounting is required.

### Workspace and repositories

The workspace root has no Git repository of its own. `RSMods/`, `Archipelago/`, and `Rocksmith2014-Archipelago/` are independent Git checkouts. The root contains this roadmap, AGENTS.md (local workspace reference: AGENTS.md), build-rsmods.sh (local workspace reference: build-rsmods.sh), deploy-rsmods.sh (local workspace reference: deploy-rsmods.sh), `backups/`, and `ap-smoke-test/`.

| Repository | Branch | Fork remote | Recorded revision |
|---|---|---|---|
| RSMods | `develop` | [ztap345/RSMods_Archipelago](https://github.com/ztap345/RSMods_Archipelago) | Production Release support committed as `c6dd530` atop `173f80b`. Pushed by the developer; checkout clean before scanner work. Prior telemetry baseline `c9a6e0`, launcher controls `1251b72`; original baseline `bc2856bf99f0738cac8923cdf7b6e5aad2d55f4d`. |
| Archipelago | `main` | [ztap345/Archipelago_Rocksmith](https://github.com/ztap345/Archipelago_Rocksmith) | Framework baseline and current HEAD `8d0b7201c87e333c65cd8d8fe0a1dc69db50cc47` (CI update, #6617). |
| Standalone APWorld/client | `main` | [ztap345/Rocksmith2014-Archipelago](https://github.com/ztap345/Rocksmith2014-Archipelago) | Release documentation/validation committed as `54b5d38` atop packaging `3264b426afb858cbe522ce4ba2eb98f4339c9185`. Pushed by the developer; checkout clean before scanner work. |

The original two working trees were clean on November 27, 2026, and matched their locally recorded `origin/develop` and `origin/main` refs. Neither checkout has a separate `upstream` remote configured. The original RSMods baseline is the parent of the diagnostic commit. On December 3 the untracked catalog/receiver prototypes and their tests were migrated out of the Archipelago checkout into the standalone repository; the framework working tree is clean. The initial networked connection client is implemented there, with gameplay integration still pending.

## Completed environment setup and smoke tests

### RSMods native build and deployment

- The local tools are Git for Windows with Git Bash and Visual Studio 2022 Community (installation version `17.14.37906.3`, MSBuild executable version `17.14.60.43110`). The native project uses MSVC `v143`, C++20, and **Win32**. The development build is `Debug|Win32`. The DLL is a 32-bit XInput proxy loaded as `xinput1_3.dll`; `DllMain` initializes the proxy before RSMods startup. [Native project](https://github.com/ztap345/RSMods_Archipelago/blob/c6dd530279e8ac69de1fdefb5aa25c648a5a6b8c/DLL/DLL.vcxproj) · [DLL entry point](https://github.com/ztap345/RSMods_Archipelago/blob/c6dd530279e8ac69de1fdefb5aa25c648a5a6b8c/DLL/dllmain.cpp)
- In Visual Studio Installer under **Individual components**, include **C++ ATL for v143 build tools (x86 & x64)** with the Desktop development with C++ workload. Installing ATL resolved the missing `atlbase.h` build error. [Visual Studio component list](https://learn.microsoft.com/en-us/visualstudio/install/workload-component-id-vs-community?view=vs-2022) · [ATL include](https://github.com/ztap345/RSMods_Archipelago/blob/c6dd530279e8ac69de1fdefb5aa25c648a5a6b8c/DLL/D3DOverlay.hpp#L7)
- `RSMods.sln` also contains the GUI and installer, which target .NET Framework 4.7.2. The native runtime uses the Visual C++ 2015–2022 redistributable. RSMods documents its bundled DirectX 9 components, ImGui, GDI+, Detours, and RtMidi. The full solution uses managed NuGet restore in CI. [RSMods README](https://github.com/ztap345/RSMods_Archipelago/blob/c6dd530279e8ac69de1fdefb5aa25c648a5a6b8c/README.md) · [CI configuration](https://github.com/ztap345/RSMods_Archipelago/blob/c6dd530279e8ac69de1fdefb5aa25c648a5a6b8c/appveyor.yml)
- Run `bash ./build-rsmods.sh` from the workspace root in Git Bash. Add `--rebuild` for a clean rebuild or set `MSBUILD` to override the Visual Studio 2022 Community path. The script builds the native project, prints the checkout commit, disables the project’s automatic post-build copy, checks for nonempty `xinput1_3.dll` and `xinput1_3.pdb` in `RSMods/Installer/Resources/`, and prints the DLL SHA-256. Build script (local workspace reference: build-rsmods.sh)
- Run `bash ./deploy-rsmods.sh` for a separate deployment. It defaults to `$GAME_DIR` and accepts a `GAME_DIR` override. It requires the executable, an existing `xinput1_3.dll` and `RSMods.ini`, and a stopped game. It verifies a timestamped backup under `backups/`, copies and verifies the DLL and PDB, and creates or empties `RSMods_debug.txt` for the next Steam launch. It preserves the current INI and D3DX DLLs during deployment. `bash ./deploy-rsmods.sh --rollback BACKUP_DIR` restores the previous DLL and INI, restores the previous PDB if present or removes the deployed PDB, and checks the restored DLL. The rollback leaves the debug log and D3DX DLLs in place. Deployment script (local workspace reference: deploy-rsmods.sh)

The saved baseline debug log in `backups/rsmods-20261126-233226-PWJaTP/` records `1.2.8.4-bc2856bf` with Debug enabled. The installed `RSMods_debug.txt` contains `[Archipelago] Development build initialized.` and an activation record for `NonStopPlayTimerMod`. The marker verifies that the modified native DLL ran inside Rocksmith. The installed log still displays the baseline abbreviation in its version banner, so use the marker and the recorded build commit to distinguish the diagnostic build. The log confirms startup and mod activation. The developer manually tested the rollback procedure and confirmed that it restored the previous installation successfully. A visual timer check remains unverified in the available records. Three backup directories contain `.backup-complete`. [Marker source](https://github.com/ztap345/RSMods_Archipelago/blob/c6dd530279e8ac69de1fdefb5aa25c648a5a6b8c/DLL/dllmain.cpp#L224)

| Local runtime record | Observed value |
|---|---|
| Local OS version | `10.0.26300.0` |
| Game installation | `$GAME_DIR` |
| `Rocksmith2014.exe` SHA-256 | `0d42e2ff3c7af6843ecb81259cc64f1ddefa1397b7ce53fdfc0a05d0b61a0dc3` |
| Built and installed `xinput1_3.dll` SHA-256 | `12f94624f559b73683a555970b5460fe00860422590eb741ba1a78f35e9f2fbb` (matching) |

Keep recording the executable hash and build configuration with runtime traces. Remastered and Learn & Play builds have different compatibility requirements, so telemetry observed on this executable needs separate validation on other builds.

### Archipelago Python environment and APQuest

The local virtual environment is `Archipelago/.venv/` with Python **3.13.17**. Use its Windows interpreter at `Archipelago/.venv/Scripts/python.exe` or activate the environment before running commands in `Archipelago/`. The built-in APQuest smoke test used the `APTest` slot and seed `12345`. It generated a one-player seed, hosted it at `127.0.0.1:38281`, connected the APQuest client, delivered items during play, and recorded goal completion. This verifies the Archipelago development environment and the basic generation, server, client, and gameplay loop.

The input is APTest.yaml (local workspace reference: ap-smoke-test/Players/APTest.yaml). The ZIP and save are under `ap-smoke-test/output/`. The archived run is documented in the generation log (local workspace reference: Archipelago/logs/Generate_12345_2026_11_27_00_02_28.txt) and server log (local workspace reference: Archipelago/logs/Server_2026_11_27_00_02_44.txt).

### Recreating the Archipelago environment

From `Archipelago/` in PowerShell, verify that the selected interpreter is Python **3.13.17**, create `.venv`, and run the dependency installer with that environment’s interpreter. Confirm the installation prompts, then check the installed dependency set with pip.

```powershell
py -3.13 --version
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe ModuleUpdate.py
.\.venv\Scripts\python.exe -m pip check
```

The existing virtual environment and APQuest smoke test are confirmed. See command verification (local workspace reference: AGENTS.md#command-verification) for checks without a recorded successful local run. [Archipelago source setup](https://github.com/ArchipelagoMW/Archipelago/blob/8d0b7201c87e333c65cd8d8fe0a1dc69db50cc47/docs/running%20from%20source.md) · [Dependency installer](https://github.com/ArchipelagoMW/Archipelago/blob/8d0b7201c87e333c65cd8d8fe0a1dc69db50cc47/ModuleUpdate.py)

## Known development issues

- **Visual Studio native debugger.** Rocksmith terminates shortly after the debugger attaches. Investigation is deferred. Use diagnostic logging through `RSMods_debug.txt` and the Debug console for the telemetry milestone.
- **Archipelago launcher.** Direct launcher startup encounters a world-loading import deadlock. From `Archipelago/` with its virtual environment active, use this verified workaround to load worlds before running the launcher.

  ```powershell
  python -c "import worlds; import runpy; runpy.run_path('Launcher.py', run_name='__main__')"
  ```

## Runtime telemetry and Archipelago architecture

The source already contains several primitives that make an Archipelago integration plausible. `GameState::GetSongKey()` is polled every 100 ms by the Riff Repeater thread, and RSMods detects song changes from that value. `GameState::IsInSong()` is queried repeatedly and is published to the Direct3D hook each frame. The main framework has explicit `Loading`, `Menu`, and `Song` phases, a mod registry, command dispatch, a tick path, and a main-thread inbox. Those are much better extension points for an Archipelago module than adding a new unmanaged polling thread with ad hoc shared memory access. [RSMods main loop](https://github.com/ztap345/RSMods_Archipelago/blob/c6dd530279e8ac69de1fdefb5aa25c648a5a6b8c/DLL/dllmain.cpp) · [RSMods framework](https://github.com/ztap345/RSMods_Archipelago/blob/c6dd530279e8ac69de1fdefb5aa25c648a5a6b8c/DLL/Framework/README.md)

RSMods also already contains a `SongTimer.cpp`, a user-facing “Show Song Timer” feature, and a “Display Current Accuracy” setting. These do **not** yet prove that their underlying values are suitable for randomizer checks, but they strongly justify a telemetry-discovery milestone before inventing new reverse-engineered offsets. [Song timer source](https://github.com/ztap345/RSMods_Archipelago/blob/c6dd530279e8ac69de1fdefb5aa25c648a5a6b8c/DLL/SongTimer.cpp) · [Accuracy overlay](https://github.com/ztap345/RSMods_Archipelago/blob/c6dd530279e8ac69de1fdefb5aa25c648a5a6b8c/DLL/D3DOverlay.cpp#L274) · [RSMods settings](https://github.com/ztap345/RSMods_Archipelago/blob/c6dd530279e8ac69de1fdefb5aa25c648a5a6b8c/README.md)

The recommended split is therefore a thin in-game RSMods module plus an external Archipelago client. The in-game side should expose only normalized game telemetry and commands: current song identity, arrangement/path if discoverable, song/menu state, timer, completion/result events, relevant score or accuracy fields, and eventually item-driven actions. The external client should own the WebSocket connection, authentication, reconnect handling, AP item ledger, location synchronization, slot-data interpretation, and user-visible connection state. This separation keeps networking failures away from the game's injected process and lets us build on Archipelago's existing Python `CommonClient` infrastructure. Archipelago's own development documentation explicitly separates the “client,” which communicates with the game and server, from the “world,” which performs generation and server-side game logic. [CommonClient](https://github.com/ArchipelagoMW/Archipelago/blob/8d0b7201c87e333c65cd8d8fe0a1dc69db50cc47/CommonClient.py#L1048) · [Adding games](https://github.com/ArchipelagoMW/Archipelago/blob/8d0b7201c87e333c65cd8d8fe0a1dc69db50cc47/docs/adding%20games.md)

For IPC, no format is confirmed yet. The first communication proof should be deliberately boring and local: a localhost named pipe or localhost TCP socket between RSMods and a tiny diagnostic client. The RSMods repository already contains control/server-style infrastructure for other features, but the AP transport should be assessed for lifecycle safety, thread ownership, and whether commands can be marshalled into the existing `Framework::Inbox` rather than mutating game state from an I/O thread. The existing framework explicitly funnels commands and mod ticks through a controlled main thread, which is a useful constraint to preserve. [Existing control server](https://github.com/ztap345/RSMods_Archipelago/blob/c6dd530279e8ac69de1fdefb5aa25c648a5a6b8c/DLL/CC/ControlServer.cpp) · [RSMods framework](https://github.com/ztap345/RSMods_Archipelago/blob/c6dd530279e8ac69de1fdefb5aa25c648a5a6b8c/DLL/Framework/README.md)

On the Archipelago side, `CommonClient` already tracks checked, missing, pending, and received state and deliberately resends locally known location checks after reconnection. The protocol permits clients to send already-reported location IDs again without harm, while `ReceivedItems` uses an index to detect item desynchronization and supports explicit resync via `Sync`. That means our client should treat game events as idempotent facts, not “send once and forget” notifications. [CommonClient](https://github.com/ArchipelagoMW/Archipelago/blob/8d0b7201c87e333c65cd8d8fe0a1dc69db50cc47/CommonClient.py#L1048) · [Archipelago protocol](https://github.com/ArchipelagoMW/Archipelago/blob/8d0b7201c87e333c65cd8d8fe0a1dc69db50cc47/docs/network%20protocol.md#receiveditems) · [LocationChecks](https://github.com/ArchipelagoMW/Archipelago/blob/8d0b7201c87e333c65cd8d8fe0a1dc69db50cc47/docs/network%20protocol.md#locationchecks)

Develop the Rocksmith APWorld, client, and scanner in a standalone Rocksmith project. Ship `rocksmith.apworld` for the generation operator and package the client and its local scanner for Rocksmith players. RSMods remains the native telemetry source. Keep Archipelago core and its requirements free of scanner dependencies. Once the client connects reliably, the APWorld can register it with the Archipelago launcher. [Standalone distribution and client workflow](#standalone-apworld-and-rocksmith-client)

## Phase-gated development roadmap

The roadmap is intentionally gated so that a later phase does not compensate for an unstable earlier layer.

| Phase | Status | Work | Exit condition |
|---|---|---|---|
| **Development environment and smoke tests** | **Complete** | RSMods source baseline and diagnostic build ran in Rocksmith. APQuest smoke-tested the Python framework. | Startup marker appeared in the game log and the developer confirmed successful rollback. APQuest verified generation, local hosting, client connectivity, and gameplay. |
| **Read-only Rocksmith gameplay telemetry** | **MVP runtime-validated; extensions open** | Tested attempt timing, pause/Resume, Restart, RR invalidation, exit/relaunch, retained review results/counters, and arrangement switching. Manifest duration and ID joins verified locally. Mastery/score, numbered/bonus UI labels, and other executables remain unverified. | Evidence recorded for the MVP signals on the tested Remastered executable; retain the documented limits. |
| **External catalog/resolver foundation** | **Bundled scanner automatically and manually verified** | Read installed manifests externally, preserve per-arrangement identity, resolve raw IDs, report unsupported/unknown/ambiguous data. Full local scan and seven runtime-ID joins verified. | 1,707 archives exported and validated; focused unit and failure-path checks pass. |
| **Local IPC prototype** | **MVP runtime-validated** | Loopback TCP protocol 1, snapshot coalescing, acknowledged bounded result replay, diagnostic Python receiver with durable receipts. In-game test verified live delivery, offline completion replay, receiver restart without duplicates, and RR eligibility. No incoming gameplay commands. | Tested December 2, 2026 on the recorded Remastered build. Broader compatibility and session-loss limits remain documented. |
| **Archipelago client prototype** | **End-to-end manually runtime-verified** | CommonClient authentication, slot-data validation, indexed items, standard AP terminal prompts, assignment UI and reconnect/resync. Integrated read-only receiver, durable completion ledger and goal reporting. | Automated tests and actual single-game/three-song/mixed-game checks and goals passed. Distribution remains pending. |
| **Standalone APWorld and client library setup** | **First-join assignment/save persistence manually runtime-verified** | Catalog-independent APWorld generation; local scan/load/cache controls, saved install folder, eligible arrangement assignment, server mapping restore and Songs availability. Launcher registration remains future work. | Automated and manual assignment/unlock/reconnect/server restart and catalog/preferences tests pass. Stock installation/public hosting remain unverified. |
| **Minimal end-to-end gameplay** | **Runtime-verified on tested song/configuration** | Eligible observed starts bind to unlocked assigned arrangements. Review plus majority active playback queues an idempotent location check; server-confirmed final check plus Encore Clear reports goal. Offline completion and client restart use a durable scoped ledger. | December 4 South Park Theme run verifies one qualifying check/item/goal, RR/exit exclusion and offline/restart/reconnect recovery without duplicate rewards. Broader-song/multiplayer compatibility remains open. |
| **Three-check progression** | **Runtime-verified on tested three songs** | Locked arrangement exclusion, successive Song Unlock delivery/availability, reconnect persistence and final-only goal verified on December 4. | Exactly three checks, two Song Unlocks, one Encore Clear; locked-song completion rejected, final-only goal and no duplicate rewards. |
| **Cleanup and simplification** | **Committed and validated** | Removed unused state, separated completion policy from persistence, clarified receiver arguments/native state and shared the existing freshness constant. Required diagnostics/future-check signals retained. | Before/after 111-test suite, 630 decision combinations and seven archived results match. Native tests/build and later 114-test suite pass; startup modes tested in game. |
| **Disabled/enabled performance profiling** | **Spot check accepted by developer; further profiling deferred** | Startup modes verified. Trimmed comparison shows nearly unchanged sampled FPS, small game CPU change, roughly flat game memory and higher sampled frame times. Developer accepts this screening as sufficient for current prototype. | Preserve measured difference and limitations; do not claim performance neutrality or release certification. No additional profiling is required now. Native config/build and 114 tests pass. |
| **Mixed-game session** | **Runtime test passed** | December 5 Rocksmith/APQuest run verified both directions, offline unlock/reconnect and both goals. | Two real games exchanged progression and completed the team without duplicate rewards. Public hosting/wider compatibility remain unverified. |
| **Client catalog controls** | **Manual UI sequence passed** | Catalog tab loads JSON, browses folders/files, runs read-only asynchronous scans with progress/cancel and atomically publishes complete cache output. Existing room assignments stay fixed. | December 5 developer scan/load/cancel/restart confirmation; logs show 7,677 records/1,707 archives/zero errors and fresh-process auto-load. Automated mapping preservation passes; incremental caching/parser packaging deferred. |
| **Songs/Catalog UI cleanup and improvement** | **Deferred while debugging/testing; before player-facing distribution** | Improve grouping/readability, long names/paths, layout/scrolling/resizing, consistent controls and picker/progress/error/focus presentation. Keep the current UI for ongoing tests. | Usability improves without changing check order, assignment identity, eligibility, scan validation/cancellation or gameplay/network behavior. Existing tests and focused UI checks still pass. |
| **Launcher settings and distribution** | **Telemetry controls manually verified; distribution next** | RSMods Archipelago tab saves startup enable/disable and bounded TCP port; native INI port support added. Developer confirmed persistence, disabled behavior and custom/default-port connections. Next: client packaging/launcher registration. | Launcher/native config tests and 134 client tests pass. User-facing setup no longer depends on development-only paths/tools after packaging. Stock install/public hosting remain unverified. |
| **Packaged client and AP launcher registration** | **Manual installed-client gameplay test passed** | APWorld 0.1.1 bundles the client and exporter resource; lazy launcher component, persistent ledger and installed parser discovery. | Developer's stock 0.6.8 installation/launcher/completion/goal/restart test passed and is corroborated by logs/ledger. 144 ZIP-based tests and archive GUI/full scan pass. Parser/native redistribution, fresh-machine setup and public hosting remain open. |
| **Production native Release support** | **Release in-game sequence passed** | Existing three observers available in Release/Win32 behind opt-in and image/signature checks. Quiet logs default; detailed logs are INI opt-in. GUI preserves flags; existing helper selects Release. | Tester confirmed disabled/quiet startup, pause/restart/RR rejection, completion and reconnect. Logs/ledger show one accepted check/reward. Both native configurations, GUI tests and 144 Python/AP tests pass. Broader build/distribution validation remains open. |
| **Check/progression expansion and release** | Planned | Add time/accuracy/song-family checks, catalog filtering, configurable goals, packaging, compatibility tests, user docs and installer/update strategy after baseline cleanup/profiling gate. | Release candidate passes clean-install, upgrade, reconnect, rollback, unsupported-build and mixed-DLC tests. |
| **YAML configuration review and implementation** | **Planned alongside or immediately after instrument/arrangement options** | Review the developer's proposed settings and suggest useful options once the underlying gameplay features are defined. Set defaults, ranges, interactions and accessibility presets; distinguish generation options from local client preferences. | Documented/example YAML, option validation, slot-data handling and generation/client tests agree; supported combinations remain assignable and completable. |

## Standalone APWorld and Rocksmith client

### Packaging and responsibilities

- **APWorld.** Ship a lowercase `rocksmith.apworld` ZIP with a matching `rocksmith/` package and `archipelago.json` manifest. It defines fixed item and location IDs, world options, progression rules, and slot data. Use plain serializable values for slot data so hosted rooms can read it without Rocksmith-specific Python classes. Declare the supported Archipelago version in the manifest and test installation through the stock launcher. [APWorld specification](https://github.com/ArchipelagoMW/Archipelago/blob/8d0b7201c87e333c65cd8d8fe0a1dc69db50cc47/docs/apworld%20specification.md) · [Hosting serialization FAQ](https://github.com/ArchipelagoMW/Archipelago/blob/8d0b7201c87e333c65cd8d8fe0a1dc69db50cc47/docs/apworld_dev_faq.md#i-uploaded-the-generated-output-of-my-world-to-the-webhost-and-webhost-is-erroring-on-corrupted-multidata)
- **Generation and hosting.** The generator operator installs the APWorld and generates locally. The public Archipelago site supports uploading a generated ZIP for hosting. The generator can run without Rocksmith, a local library export, or the scanner dependencies. Rocksmith's own public hosting path remains unverified. [Archipelago setup guide](https://archipelago.gg/tutorial/Archipelago/setup_en)
- **Client and scanner.** The APWorld bundles a lazily loaded external Rocksmith client; generation does not import its runtime or scanner. Keep live gameplay telemetry on the RSMods TCP bridge. The `.apworld` installer does not install dependencies. The exporter needs PowerShell 7 and existing `Rocksmith2014PsarcLib.dll` / `Newtonsoft.Json.dll` in the selected game's RSMods folder; loose-source development retains its sibling parser fallback. Parser/native redistribution remains open. The resolver and diagnostic receiver remain stdlib-only tools. [Dependency discovery](https://github.com/ArchipelagoMW/Archipelago/blob/8d0b7201c87e333c65cd8d8fe0a1dc69db50cc47/ModuleUpdate.py#L41) · [Current exporter](https://github.com/ztap345/Rocksmith2014-Archipelago/blob/3264b426afb858cbe522ce4ba2eb98f4339c9185/rocksmith/client/ExportRocksmithCatalog.ps1#L1)

### Before joining

1. The player selects their Rocksmith installation in the client. A **Scan library** action warms the local cache ahead of first join and works with the game closed. Show scan progress and the status of the last successful scan.
2. Use a persistent, per-archive cache. Compare relative paths, file sizes, and modification times. Reuse metadata for unchanged archives, parse only new or modified archives, and remove entries for deleted archives. Run parsing in the background. Show which archives failed, preserve the last successful snapshot, and offer a full rescan. Keep the full catalog and archive metadata local.
3. Scan base-game manifests in `songs.psarc` alongside DLC and CDLC. Build the base-game list from supported playable instrument arrangements, grouping by song key and retaining each arrangement's PersistentID. The installed archive supplies the list for that client. If a release needs a bundled default, generate it from a versioned export of a supported build. **Source-confirmed and locally verified for the tested archive.** Catalog coverage on other builds and incremental scan performance remain unverified. [Exporter](https://github.com/ztap345/Rocksmith2014-Archipelago/blob/3264b426afb858cbe522ce4ba2eb98f4339c9185/rocksmith/client/ExportRocksmithCatalog.ps1#L54) · [Recorded catalog investigation](#songarrangement-catalog-investigation--november-30-2026)

### Generation, first join, and reconnect

1. The player can specify whole-song and individual-arrangement exclusions in YAML. A song exclusion covers every arrangement. An arrangement exclusion covers only the selected part or variant. Pass the exclusions through slot data using stable identifiers. Exact YAML field names and identifier syntax are open implementation details.
2. The APWorld generates fixed check IDs and item placements. Use stable, unique Archipelago IDs independent of the player's archive order or arrangement IDs. The server and generic trackers can display names such as `Song Check 01`. The Rocksmith client displays the assigned song and arrangement. [World API location IDs](https://github.com/ArchipelagoMW/Archipelago/blob/8d0b7201c87e333c65cd8d8fe0a1dc69db50cc47/docs/world%20api.md#locations) · [Generation output](https://github.com/ArchipelagoMW/Archipelago/blob/8d0b7201c87e333c65cd8d8fe0a1dc69db50cc47/Main.py#L254)
3. After authentication, the client reads slot data and looks for an existing mapping for this seed, team, and player slot. On first join, refresh the cache if needed, apply YAML exclusions and the seed's eligibility rules, and assign eligible arrangements to the generated checks. Report scan failures, ambiguous IDs, or an eligibility shortfall before locking the mapping. A current cache should make this a metadata check and lookup rather than a full scan. [Archipelago connection protocol](https://github.com/ArchipelagoMW/Archipelago/blob/8d0b7201c87e333c65cd8d8fe0a1dc69db50cc47/docs/network%20protocol.md#connected)
4. Persist the mapping before accepting new gameplay checks. Reconnects, client reinstalls, and server restarts with the same save must reuse the assignment. A later library scan can change the pool for future seeds. An active seed keeps its assignments, and the client reports when an assigned arrangement can no longer be resolved. Mid-run controls for replacing broken or too-difficult songs or arrangements are deferred.

**Source-confirmed and locally runtime-verified persistence prototype.** The client uses AP DataStorage's default-only initialize-if-absent operation and validates the returned winner before marking an assignment confirmed. Keys include seed/team/slot; records also bind to slot-data content. Concurrent first joins and same-save local server restarts passed tests. DataStorage is shared by authenticated clients and does not enforce per-slot write ownership; namespacing/validation are application safeguards. Server replies confirm room-state acceptance, not a synchronous disk flush. Public hosted-room restart behavior remains unverified. [DataStorage protocol](https://github.com/ArchipelagoMW/Archipelago/blob/8d0b7201c87e333c65cd8d8fe0a1dc69db50cc47/docs/network%20protocol.md#set)

### Verification before release

- Install the APWorld on a compatible stock Archipelago installation and generate with only a Rocksmith YAML. Test local hosting and upload of the generated ZIP to the public host.
- Time a cold scan, an unchanged warm join, and a scan after adding, changing, or deleting one archive. Verify the warm join does not reopen archives for parsing, and exercise scan failures and the full rescan action.
- Verify that first join works with Rocksmith closed, applies both exclusion scopes, and reports an insufficient pool without saving a partial assignment. Check that later library changes leave an active seed unchanged and that the same mapping returns on reconnect, client reinstall, and restart from the same room save.

## Candidate checks and progression model

The candidate check model should favor **playing music** rather than mastery grinding. Muse Dash provides a useful precedent: players begin with a subset of songs, completing songs gives rewards, “Music Sheets” gate a final goal song, and DLC is optional but expands the song pool. Super Hexagon provides another useful precedent: level access is item-gated and victory is expressed as surviving a configurable amount of time on a goal level. [Muse Dash APWorld guide](https://github.com/ArchipelagoMW/Archipelago/blob/8d0b7201c87e333c65cd8d8fe0a1dc69db50cc47/worlds/musedash/docs/en_Muse%20Dash.md) · [Super Hexagon APWorld guide](https://archipelago.skillysue.nl/games/Super%20Hexagon/info/en)

The proposed Rocksmith MVP should therefore center on song unlock items and song-play locations, with skill-heavy checks optional. A seed might give a small starting song set, place additional song unlocks in the item pool, use some generic progression token for goal access, and complete when the player satisfies a final song condition. The exact method of hiding or enforcing locked songs inside Rocksmith remains **unconfirmed** and should not be assumed; for the first end-to-end prototype, the client can enforce logical access and tell the player which songs are currently legal without modifying the game song list.

The **Super Hexagon-inspired time-based song check** is a priority candidate. The analogy needs to be precise: Super Hexagon's documented Archipelago goal is surviving the goal level for a configured time, defaulting to 60 seconds; it is not documented as an arbitrary cumulative “time spent playing” counter. So our Rocksmith check would be inspired by Super Hexagon's **continuous survival-duration** concept, not necessarily a direct copy of its exact location semantics. [Super Hexagon APWorld guide](https://archipelago.skillysue.nl/games/Super%20Hexagon/info/en)

For Rocksmith, the first proposed form is `Song — Play 30 seconds`, `Song — Play 60 seconds`, and `Song — Play 120 seconds`, but those thresholds are illustrative rather than finalized. RSMods already has three promising source-level signals for making this reliable: `GameState::GetSongKey()`, `GameState::IsInSong()`, and a dedicated song timer implementation. That combination makes a continuous-duration check technically plausible, but it still requires runtime validation before becoming part of generation logic. [Game state source](https://github.com/ztap345/RSMods_Archipelago/blob/c6dd530279e8ac69de1fdefb5aa25c648a5a6b8c/DLL/GameState.cpp) · [Song timer source](https://github.com/ztap345/RSMods_Archipelago/blob/c6dd530279e8ac69de1fdefb5aa25c648a5a6b8c/DLL/SongTimer.cpp)

The preferred initial semantics are **continuous active song time in one attempt**, not cumulative time across repeated launches. The timer should advance only when the identified song is actually in gameplay; it should stop during menu transitions and pauses and reset on song change/restart unless telemetry proves there is a better canonical interpretation. Riff Repeater should be separately configurable because repeating a tiny section for two minutes is materially different from progressing through two minutes of the arrangement. At first join, the client should assign an arrangement long enough for the generated time check or apply an explicit YAML clamping rule if that option is implemented. An eligibility shortfall must be resolved before the assignment is locked.

Cumulative playtime can remain a later option, but it creates persistence and anti-idle complexity: the client would need durable per-song counters, protection against counting menus or stalled states, explicit semantics for rewind/Riff Repeater, and reconciling local counters across reconnect/restart. The continuous single-attempt form has much lower state complexity and is closer to the Super Hexagon model. [Super Hexagon APWorld guide](https://archipelago.skillysue.nl/games/Super%20Hexagon/info/en)

Other candidate locations should be classified by how much telemetry they require. “Complete song/arrangement” is the best general-purpose check if we can detect a genuine transition to results. “Reach X% accuracy” is promising because RSMods already exposes a current-accuracy feature, but we need to inspect and runtime-validate the source behind it before depending on the value. “Reach mastery X%,” Score Attack ranks, lesson completions and Guitarcade milestones are extensions, not MVP requirements, because each adds a separate reverse-engineering and save-state surface. [Accuracy overlay](https://github.com/ztap345/RSMods_Archipelago/blob/c6dd530279e8ac69de1fdefb5aa25c648a5a6b8c/DLL/D3DOverlay.cpp#L274)

Accessibility should be controlled through YAML. An easy preset can use completion and time checks only; a standard preset can add moderate accuracy; an expert preset can introduce high accuracy, Score Attack or arrangement-specific requirements after those signals are proven. This follows the general Archipelago model in which YAML options affect location pools, item pools and generation logic, and mirrors Super Hexagon's ability to exclude its harder hyper levels. [World API player options](https://github.com/ArchipelagoMW/Archipelago/blob/8d0b7201c87e333c65cd8d8fe0a1dc69db50cc47/docs/world%20api.md#player-options) · [Super Hexagon APWorld guide](https://archipelago.skillysue.nl/games/Super%20Hexagon/info/en)

## Risks and open questions

The largest technical risk is not Archipelago networking; it is **Rocksmith-version-dependent memory instrumentation**. RSMods itself carries compatibility fixes between Remastered and Learn & Play builds, and current issues still include crashes tied to particular configurations. Any telemetry pointer or hook we adopt needs an explicit version guard and graceful “unsupported build” behavior rather than dereferencing offsets and hoping they match. [RSMods releases](https://github.com/Lovrom8/RSMods/releases) · [RSMods startup crash report](https://github.com/Lovrom8/RSMods/issues/222)

A second risk is concurrency and process stability. RSMods already performs work from several threads while also maintaining a main-thread framework and per-frame Direct3D hook. Archipelago code should use the existing registry/inbox model instead of performing network callbacks directly against game memory. The fact that the framework serializes command actions and ticks on its main thread gives us a source-backed path to avoid avoidable races. [RSMods framework](https://github.com/ztap345/RSMods_Archipelago/blob/c6dd530279e8ac69de1fdefb5aa25c648a5a6b8c/DLL/Framework/README.md)

A third risk is local-content identity. Official DLC, delisted DLC and CDLC can produce radically different catalogs between players. First-join assignment uses the player's local catalog and YAML exclusions. The APWorld supplies fixed checks and eligibility rules. The project distributes catalog metadata and identifies installed content using the existing local files.

A fourth risk is fork licensing. The current repository presentation does not provide a clear license grant. Forking on GitHub for development is technically available, but public release of a modified RSMods binary/source package should be held behind a licensing decision. [RSMods repository](https://github.com/Lovrom8/RSMods) · [GitHub licensing guidance](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository)

## Original telemetry investigation milestone (historical)

This section preserves the initial investigation plan. Use Current implementation
priorities above for the active work order.

### Initial menu diagnostic runtime test — November 27, 2026

**Runtime-verified.** The developer reported the menu diagnostic test concluded and appeared to work. The archived trace at `telemetry-tests/2026-11-27-menu-transitions/RSMods_debug.txt` confirms `GameplayTelemetryMod` registration, activation, and timestamped menu transitions. The build was Debug | Win32, based on `ac744d4d2c750ab0cb052eb2b9f5b0a39182d13a` with local, uncommitted diagnostic and project changes. The installed DLL SHA-256 was `4297845da403c8265c3ef97b8c16c9fa61554d9fb7b47658c28fb9124782da10`. The tested executable SHA-256 was `0d42e2ff3c7af6843ecb81259cc64f1ddefa1397b7ce53fdfc0a05d0b61a0dc3`. Deployment backup was `backups/rsmods-20261127-133157-DSL9Jp/`.

The trace records song selection, options, pre-song tuner, gameplay, pause/resume, `LearnASong_RiffRepeater`, `RiffRepeater_Pause`, and return to options and selection. Pause remained in framework phase `Song`. Consecutive emitted telemetry records after the first sample were 251–1042 ms apart, consistent with transitions plus approximately one-second heartbeats. This establishes emitted-log cadence only. The trace shows `LearnASong_Game` between RR screens, so that name alone cannot establish whether RR playback is active. Exact action timing, restart detection, song identity, chart timer behavior, accuracy, and results remain unverified. The menu reader returned `where are we actually` at the end of the trace, which must be treated as an unknown read. No diagnostic fault was logged. Other logged errors included Crowd Control connection refusal, repeated `QueryAudioObjectIDs` failures for `Play_Skid18an`, and an invalid tuning read.

The next diagnostic increment should observe timer validity, base and rare values, and selected timer source. Attempt classification and active-time checks remain pending those observations. The telemetry milestone remains in progress.

### Initial timer observations — November 27, 2026

**Runtime-verified for this run.** The developer reported the timer test concluded. Archived trace is `telemetry-tests/2026-11-27-timer-observations/RSMods_debug.txt`. The installed DLL SHA-256 was `220878913368923fafcc7725905a490854579ce64c07ce008d7db72d0226d0cf`; the executable hash remained `0d42e2ff3c7af6843ecb81259cc64f1ddefa1397b7ce53fdfc0a05d0b61a0dc3`. The banner reports Debug, Wwise logging disabled, and `ac744d4d`, with local uncommitted timer diagnostic changes. Deployment provenance and its backup were not captured in this chat for this run.

All 584 samples in song-related menus selected the base timer with readable finite values. The rare fallback branch remains untested. The first Learn a Song pause held exactly 23.427 seconds over 130 samples, then returned to gameplay at 20.051998 seconds. Other observed pauses also held constant. Thus a backward jump on resume can occur in this test sequence; it cannot by itself identify a restart. A later pause-to-game transition dropped from 47.700001 to 3.381 seconds, consistent with a restart but requiring manual action attribution. RR observations include a backward jump inside `LearnASong_RiffRepeater`, and multiple decreasing timer samples while the menu remained `LearnASong_Game`. Active time cannot be inferred solely from that menu name or positive chart progress across transitions. Completion/results and song identity remain unverified.

**Manual action attribution confirmed by the developer.** In the follow-up, the developer confirmed following the test sequence exactly, including normal Resume after the first long pause and Restart after the later short pause. The 23.427 to 20.051998 second regression therefore occurred on normal resume. The 47.700001 to 3.381 second regression corresponds to restart. These observations establish both behaviors for this run; an early restart may still overlap the size of a normal resume regression, so jump magnitude alone does not establish a general restart discriminator.

The current diagnostic source assigns `event=menu_change` to every non-song record and `event=sample` to every song record. Analysis used actual previous/current menu differences instead. Correct this event-label condition before the next run. `SelectionListDialog` also receives a synthetic pre-song zero because of the existing menu classification, so preserve its source label. The trace contains the same categories of Crowd Control, audio-object query, and tuning errors as the first run, with no diagnostic fault logged. Next work is to add song-key freshness and live note-counter observations, and establish a dependable RR/attempt discriminator before implementing checks.

### Initial note-counter observations — November 27, 2026

**Runtime-verified for this run, with actions manually confirmed by the developer.** The developer confirmed following the prescribed pause/resume, restart, and two RR section repetitions sequence exactly. Archived trace is `telemetry-tests/2026-11-27-note-counters/RSMods_debug.txt`. Installed DLL SHA-256 was `9b5033a7c994d3386f83057b003df297afd1cca198a0b4c0270d6d7297e25090`; executable hash remained `0d42e2ff3c7af6843ecb81259cc64f1ddefa1397b7ce53fdfc0a05d0b61a0dc3`. The banner reports Debug, Wwise logging disabled, and `ac744d4d`, with local uncommitted diagnostic and note-data accessor changes. Deployment backup provenance was not captured in this chat for this run.

The trace contains 606 readable counter records and 119 skipped records, with no invalid or unavailable counter records observed. During the first long pause, chart position held at 32.162998 seconds and counters held at 33 hits plus 27 misses (60 total). Normal resume returned at 28.013 seconds with the same counts, establishing a roughly 4.150-second resume rewind in this run. On the confirmed restart, position dropped from 60.314999 to 3.381 seconds and counts cleared from 60 hits plus 59 misses (119 total) to zero. During RR playback under `LearnASong_Game`, counters also reset twice: 9 hits plus 2 misses to zero at diagnostic elapsed_ms=230354, and 4 hits plus 7 misses to zero at elapsed_ms=241669. RR configuration and RR pause menus intentionally skipped counter reads. Therefore the combination of chart regression and note-counter reset also occurs in RR and cannot alone identify a new song attempt. Early restarts with zero judged notes remain unresolved.

No diagnostic fault was logged. Crowd Control connection, audio-object query, and tuning errors recur. Two cosmetic diagnostic issues were found in source and preserved in the archived trace: duplicate `timer_source` fields and `notes_statue=unavailable` instead of `notes_status=unavailable`. The event-label correction from the previous run is present. Next work should establish song-key freshness and a dependable RR/attempt discriminator before implementing active-time checks. All findings remain scoped to the tested executable and action sequence.

### Initial Wwise playing-instance observations — November 27, 2026

**Runtime-verified for this run, with the prescribed action sequence manually confirmed by the developer.** Archived trace is `telemetry-tests/2026-11-27-audio-instances/RSMods_debug.txt`. Installed DLL SHA-256 was `677029c81fda116845c6aad22d6fa3e25e7ad821b6862632e5cb57c0dd072494`; executable hash remained `0d42e2ff3c7af6843ecb81259cc64f1ddefa1397b7ce53fdfc0a05d0b61a0dc3`. The banner reports Debug, Wwise logging disabled, and `ac744d4d`, with local uncommitted diagnostic changes. Deployment backup provenance was not captured in this chat for this run.

All 602 enumerations of playing instances on game object 0x1234 succeeded, with no reported capacity limit. The returned set contains multiple event IDs and changes during normal resume as well as restart and RR. For example, normal resume at elapsed_ms=144127 adds playing ID 65 for event 639442169 while ID 46 for the same event remains present. Restart at elapsed_ms=188622 adds ID 83 for that event while ID 65 remains present. The event name associated with 639442169 has not been established. During the two RR counter resets at elapsed_ms=222810 and 233873, new instances of event 3891503205 also appear. Neither numeric event has been confirmed as the song event. Consequently changes in the complete audio-instance set cannot identify restart, and song-event filtering is required before assessing whether a song-specific playing ID can distinguish attempts.

The normal pause/resume held 31 judged notes while position moved from 22.830999 to 17.391001 seconds. Confirmed restart cleared 104 judged notes and moved position from 55.002998 to 3.381 seconds. Both RR counter resets cleared 11 judged notes. No diagnostic fault or enumeration failure was logged. The previous Crowd Control, audio-object lookup, and tuning error categories recur. A cosmetic capitalization difference (`Audio_status=skipped`) remains in non-song records. Next experiment should obtain a bounded, fresh preview-event candidate and hash its corresponding full-song `Play_<key>` name through the existing Wwise wrapper, then log matching playing IDs alongside the complete set. Preview-to-song identity and any attempt interpretation still require validation.

### Initial song-event candidate experiment — November 27, 2026

**Content provenance manually confirmed by the developer.** The same song used in the diagnostic sequence is the CDLC "18 and Life" by Skid Row. Package identity has not been recorded. Logs contain the existing cached-key-based lookup `Play_Skid18an`; correspondence to the actual active song event remains unverified. Scope the same-song runtime observations to this CDLC and the tested executable. The preview's empty gameplay value and audio-object lookup failures have not been established as CDLC-specific behavior. Compare a built-in song with the same diagnostic before generalizing identity behavior across content types.

**Runtime-verified for this run, with the prescribed same-song action sequence manually confirmed by the developer.** Archived trace is `telemetry-tests/2026-11-27-song-event-candidate/RSMods_debug.txt`. Installed DLL SHA-256 was `c40dffd5ee41277e81ce7a87630177d4a5d6ab1fcb2f78b6b1de7a1d1c0cc290`; executable hash remained `0d42e2ff3c7af6843ecb81259cc64f1ddefa1397b7ce53fdfc0a05d0b61a0dc3`. The banner reports Debug, Wwise logging disabled, and `ac744d4d`, with local uncommitted diagnostic changes. Deployment backup provenance was not captured in this chat for this run.

All 581 gameplay audio samples reported an empty bounded preview string, `song_candidate_status=unsupported_preview_format`, and `song_match_status=no_candidate`. No expected song-event ID was obtained, so the song-specific playing-instance hypothesis remains untested. The new preview reader is called inside `ReadPlayingEvents` after the non-song early return; song selection, options, and pre-song tuning were therefore not sampled by this reader. The existing RSMods cached key still produced `Play_Skid18an` audio-object lookup errors, which does not validate a current full-song event name. Next test should observe the raw preview during selection/options/tuning, with acquisition timestamps and explicit cached-candidate provenance if a candidate is carried into gameplay. Its lifetime and correspondence to the launched song remain unverified. Establish an event match in a short launch test before repeating the complete pause/restart/RR sequence.

The logged candidate fields lack a separating space before `audio_query_result`; correct this formatting before the next build. No diagnostic fault, audio enumeration failure, or capacity warning was observed. Previous Crowd Control, audio-object lookup, and tuning error categories recur. Normal resume regressed from 23.000 to 17.391 seconds, and the confirmed restart regressed from 59.012001 to 3.381 seconds. These repeat the need to distinguish resume rewind from restart using additional evidence.

### Built-in-song comparison — November 27, 2026

**Runtime-verified for this run, with the short selection/launch/play/quit sequence manually confirmed by the developer.** The selected comparison song was "All I Wanna Do" by Splashh. Archived trace is `telemetry-tests/2026-11-27-splashh-comparison/RSMods_debug.txt`. Installed DLL SHA-256 remained `c40dffd5ee41277e81ce7a87630177d4a5d6ab1fcb2f78b6b1de7a1d1c0cc290`; executable hash remained `0d42e2ff3c7af6843ecb81259cc64f1ddefa1397b7ce53fdfc0a05d0b61a0dc3`. The banner reports Debug, Wwise logging disabled, and `ac744d4d` with local uncommitted diagnostic changes. The tested artifact is identical to the preceding CDLC candidate experiment.

All 143 gameplay audio queries succeeded without capacity warnings. All 143 candidate samples again contained an empty preview and `song_match_status=no_candidate`. The existing RSMods cache produced `Play_AllIWannaDo` audio-object lookup failures, and the same tuning-error category appeared. Empty gameplay preview reads and these error categories are therefore observed in both tested songs, and cannot be attributed solely to CDLC. The changed cached key is consistent with acquisition before the new reader's gameplay-only sampling, but the acquisition phase and preview lifetime remain unverified. The next diagnostic should read the bounded preview during selection, options, and tuning, and retain an explicitly timestamped candidate for comparison in gameplay. No diagnostic fault was logged. The missing separator before `audio_query_result` remains in this artifact.

### Preview lifetime and song-event match — November 27, 2026

**Runtime-verified for this run, with the developer reporting an early launch/exit followed by the repeated prescribed short sequence.** Song was "All I Wanna Do" by Splashh. Archived trace is `telemetry-tests/2026-11-27-preview-lifetime/RSMods_debug.txt`. Installed DLL SHA-256 was `77d634bde648b1a19078a2965bb90d4ab1be248d908ca826ec2ba2c223b08748`; executable hash remained `0d42e2ff3c7af6843ecb81259cc64f1ddefa1397b7ce53fdfc0a05d0b61a0dc3`. The banner reports Debug, Wwise logging disabled, and `ac744d4d` with local uncommitted diagnostic changes. Deployment backup provenance was not captured in this chat.

The bounded reader observed `Play_AllIWannaDo_Preview` during selection and options. It became empty at the first pre-song tuner transition and during gameplay, then reappeared on return to options. A transient different preview (`Play_Stro1251_Preview`) appeared earlier in song selection, demonstrating why selection-derived identity requires corroboration. The retained Splashh candidate hashed through Wwise to full-song event `Play_AllIWannaDo`, ID 3924883934. It matched playing ID 74 in the first launch and ID 117 in the second, first observed at chart position 4.199 seconds in each launch. There were 142 matching records and 53 no-match records across 195 song-related queries; no query failures or capacity warnings were observed. The song-specific playing ID was stable within each observed uninterrupted playback span. The two early gameplay spans before the first match and temporary absence during pause mean that zero matches cannot by itself establish an ended attempt.

On each quit path, the song event was still present on the first pause sample and absent at the next sample, before returning to song options. These paths do not test normal resume or restart/RR behavior for the filtered song event. Next run should retain this diagnostic and repeat the full deliberate pause/resume, restart, and two RR repetitions with the same Splashh song. No diagnostic fault was logged; previous Crowd Control, audio-object lookup, and tuning-error categories recur. The audio-field separator correction is present.

### Filtered song-event lifecycle — November 27, 2026

**Runtime-verified for this run, with the full pause/resume, restart, two RR repetitions, exit-RR, and quit sequence manually confirmed by the developer.** Song was "All I Wanna Do" by Splashh. Archived trace is `telemetry-tests/2026-11-27-filtered-song-lifecycle/RSMods_debug.txt`. Installed DLL SHA-256 remained `77d634bde648b1a19078a2965bb90d4ab1be248d908ca826ec2ba2c223b08748`; executable hash remained `0d42e2ff3c7af6843ecb81259cc64f1ddefa1397b7ce53fdfc0a05d0b61a0dc3`. Debug | Win32 diagnostic is based on `ac744d4d` with local uncommitted changes and Wwise logging disabled.

The matched event remained `Play_AllIWannaDo`, ID 3924883934. Initial playing ID 71 disappeared on pause. Normal resume used new ID 89, preserved 68 judged notes, and moved position from 35.514 to 32.791004 seconds. Restart used new ID 107 after a brief gap, reset 157 judged notes to zero, and moved position from 63.255001 to 4.199 seconds. RR produced IDs 118 and 125 during entry, then 142 and 156 for the repeated section, with gaps and counter resets. Leaving RR used ID 170. Thus even the song-specific playing ID changes on normal resume and RR; it is not a canonical attempt identifier. The event-ID match corroborates the retained selection-derived song candidate in this tested case. It does not establish arrangement identity or a stable attempt boundary.

No audio enumeration failure, capacity warning, or diagnostic fault was observed. The recurring Crowd Control, audio-object lookup, and tuning-error categories remain. Next work should evaluate a conservative diagnostic state tracker using menu history, timer discontinuities, and counters, with RR history retained across its ordinary gameplay menu and ambiguous transitions explicitly classified. Early restart, zero-note resume, missed menu edges, and transitions after RR remain unresolved cases. Do not promote playing-ID replacement or counter reset alone into a restart rule. A definitive attempt boundary may require an additional game-state or menu-action signal if these cases cannot be distinguished by existing observations.

### Broad marker investigation and diagnostic expansion — awaiting build and runtime validation

The developer explicitly requested a broad search for simpler attempt/RR markers and implementation of the candidate probes, with build, deployment, and runtime testing reserved for the developer. **Source-confirmed implementation, unverified behavior.** `GameplayTelemetryMod` now includes the following discovery probes. They do not yet establish an attempt rule.

- Grey-note activation boundary in seconds, using the existing `SongTimer::GetGreyNoteTimer` pointer chain. Compare restart with resume/rewind lead-in behavior.
- All intermediate addresses in existing timer, rare timer, note-data, menu, and grey-note chains. These are object-lifetime candidates, with no new guessed memory layouts. Reused addresses alone cannot establish object identity.
- Existing LAS and Score Attack note layouts, streaks, accuracy, Score Attack points/multipliers/failed phrases, and the note-object +0x08 marker tested against 111000. RR and review reads are explicitly experimental. Zero judged notes give unavailable diagnostic accuracy.
- Bounded internal game-stage and arrangement persistent-ID candidates from [RockSnifferLib MemoryOffsets.cs](https://github.com/kokolihapihvi/RockSnifferLib/blob/master/RSHelpers/MemoryOffsets.cs), using its stage chain `{0x18,0x18,0x0C,0x14}` and arrangement chain `{0x18,0x18,0x0C,0x1C0,0x0}` from the same versioned root as the existing timer. The roots and pointer-following semantics were cross-checked against RSMods. [RSMemoryReader.cs](https://github.com/kokolihapihvi/RockSnifferLib/blob/master/RSHelpers/RSMemoryReader.cs) supplies the note-marker evidence. These externally sourced fields are runtime-unverified here, bounded to printable ASCII, and labeled experimental. Arrangement shape is separately checked for 32 hex characters. Raw stage or arrangement changes trigger logging even outside gameplay. No library dependency was introduced.
- Existing Wwise RTPC queries for `Time_Stretch`, `Player_Success`, average/lowest difficulty, P1 streak parameters, and `MusicRamping`, at game object 0x1234 and global scope. Results include status and returned scope/type so defaults and failures are visible. Converted speed is diagnostic only.
- Source position and music-segment position/durations for each matched song-playing ID. Query status accompanies the raw values. Existing events may lack source-position enable flags, and segment duration is not established as full chart duration. No callback or posting flags are changed.
- Debug-only pass-through observers for named and numeric PostEvent, ExecuteActionOnEvent, SeekOnEvent (milliseconds and fraction), SetState, SetSwitch, SetRTPCValue, StopAll, and StopPlayingID. This can expose RR_RewindStart/Stop, RR_AutoContinue and RR_Select_FromSong (already named in RSMods), plus state/switch names and audio actions absent from polling. Original arguments, callbacks, flags and return values are preserved. Nested named/numeric API calls can generate duplicate observations of one action.
- A pass-through observer at the existing versioned loft post-effects state function, preserving the custom EAX/stack ABI documented in `UltrawideRRDim.cpp`. It records requested and previous state IDs, including candidate RR presentation ID 0x13. The existing ultrawide CALL-site override may substitute its request before the observer sees it. Presentation state is not yet a gameplay/RR truth signal.
- Foreground-process state, multiplayer raw value, review-menu membership, and explicitly stale tuner-derived bass hint for test context.

`GameplayTelemetryEvents.cpp/.hpp` isolate temporary event collection from polling, and are included in the native project and filters with the same precompiled-header setting as the mod. The 17 observer installs require a recognized existing version checksum and the expected entry prologue; skipped installs are logged. Existing patched entry points are left alone. Successful trampolines/detours live until process exit; disabling/shutdown stops capture without unsafe concurrent unhooking. Hook callbacks use bounded POD records and a 512-entry try-lock queue, with file formatting/I/O on the framework thread. A bounded 128-entry cache suppresses unchanged RTPC setters. Queue overflow/contention is reported as dropped records. `menu_at_drain` describes collection time, not the exact menu at the intercepted call. Shared uptime milliseconds permit correlation with snapshots.

Record families are `[Telemetry]` (marker_schema=2), `[TelemetryHooks]`, `[TelemetryAudioCall]`, and `[TelemetrySongVoice]`. Broader logging can increase file volume and tick latency; use the timestamps and dropped counts to evaluate the probe itself. Existing exported Lua bindings and menu-movie loading code expose no source-confirmed read-only attempt accessor; their script execution/request functions were not repurposed into speculative gameplay queries. The executable's on-disk .text has no raw section data, so offline string inspection did not supply a validated restart symbol or new direct offset. The diagnostic adds no inferred attempt tracker yet. XML/project references and whitespace were checked, but the expanded code has not been compiled or run. No definitive restart marker is claimed before the developer's test.

### Broad marker runtime results and hook correction — November 27, 2026

**Runtime-verified polling observations, with action attribution limited to the developer's report of following the detailed sequence as closely as possible.** Song was "All I Wanna Do" by Splashh. Archived log is `telemetry-tests/2026-11-27-broad-markers/RSMods_debug.txt` (8,833,840 bytes at capture). Installed DLL SHA-256 was `3c215958ed3b63993ada58fd2ad1572ffc675b0bf545cc3d11e0190f34b59702`; executable hash remained `0d42e2ff3c7af6843ecb81259cc64f1ddefa1397b7ce53fdfc0a05d0b61a0dc3`. Debug banner reports `ac744d4d` plus local uncommitted changes, marker_schema=2. The 2,658 snapshot records had a maximum emitted interval of 1,006 ms, including throttled menu heartbeats; this does not measure hook overhead because every observer installation failed.

The strongest new candidate is `grey_note_s`. In the first zero-note pause it held 7.618 seconds; resume preserved 7.618 while chart position advanced. The subsequent zero-note restart reset position from 11.483 to 4.199 seconds and cleared grey time from 11.483 to zero, despite both note totals being zero. Positive grey time cleared to zero on three more pause-to-start transitions at diagnostic elapsed_ms=167136, 204429, and 427467. It remained positive during all observed RR configurations/repetitions and exit. This is a candidate discriminator for this sequence, not a general restart flag. RR starting at the beginning, manual seeks/rewind, and pause at zero remain untested. A clarification was requested because the transition at elapsed_ms=167136 occupies the prescribed nonzero-note Resume position in the action sequence, yet resets position from 37.884998 to 4.199 seconds, clears 81 notes, and clears grey time. Do not attribute that transition to deliberate Restart or ordinary Resume without the tester's confirmation.

**Tester clarification.** The developer subsequently reported they may have clicked Restart accidentally at the questioned step. Treat elapsed_ms=167136 as a possible accidental restart with uncertain manual attribution. It is not evidence that an ordinary resume resets note counters or grey-note time. A deliberate nonzero-note Resume still needs validation with the broad marker diagnostic.

The internal stage read `las_game` through normal play, pause, restart, and RR. It distinguishes `las_songs`, `las_options`, `las_tuner`, and `las_songreview`, with delays relative to the RSMods menu name. Arrangement ID `78D272964E31BB344FC4D1C65BAFA0D2` was a consistent 32-hex candidate during `las_game`; mapping to an arrangement path remains unverified. The note-layout marker equaled 111000 on all 2,418 readable note samples. Note-data and base-timer object addresses stayed unchanged across restarts and RR, changing after quit and relaunch, so their lifetimes cannot define a single attempt.

Source-position queries succeeded for 2,005 matched-voice samples and failed on three; music-segment queries failed on all 2,008. The source-position API is readable on this artifact, while segment duration has not been obtained. RTPC queries exposed changing Time_Stretch values, including 200 during the requested 50% RR phase; other returned types included defaults/global values, and no persistent standalone RR flag has been validated. Natural completion reached `LearnASong_SongReview` at elapsed_ms=721273 with 547 hits, 43 misses, 590 total, and computed accuracy 92.7119%. The live note object survived only three initial review samples, then became unavailable; `las_songreview` appeared later. Final displayed accuracy was not manually compared. A reliable future result observer must retain the last valid values across this handoff.

**Source-confirmed implementation defect, corrected but awaiting build/runtime validation.** All 17 observers logged `reason=detour_install_failed`; no native audio/state/loft call evidence was collected. The allocated trampoline was zero-filled, but the bundled Detours 1.5 `DETOUR_TRAMPOLINE_EMPTY` macro begins with two NOP bytes. Read-only `dumpbin /disasm:nobytes` inspection of the existing `detours.lib` confirmed `DetourFunctionWithEmptyTrampolineEx` rejects the buffer unless those bytes are 0x90, before patching the target. The installer now initializes the NOP signature and empty stub before publishing the trampoline and installing the hook. `[TelemetryHooks] installer_schema=2` identifies the correction. No build or deployment was performed by the agent. Before another long run, verify successful hook-install messages in a short startup trace. Existing Crowd Control, audio-object lookup, and tuning-error categories recur; no framework diagnostic fault was logged.

### Direct menu-action investigation — runtime binding discovery prepared

The developer explicitly requested investigation and observational hooking of actual Resume, Restart, and RR menu actions, reserving rebuild/deployment/testing for themselves. **Source-confirmed installed-asset evidence.** Read-only inspection used the existing GUI-bundled `Rocksmith2014PsarcLib.dll` and `7za.exe`; no dependency was introduced or game asset edited. `static.psarc` entry `manifests/ui_menu_pillar_learnasong.database.json` identifies `LAS_Pause` as the controller for both `LearnASong_Pause` and `RiffRepeater_Pause`.

| Menu/button | Accepted OnSelect id in the installed manifest |
|---|---|
| Learn a Song pause / ResumeSong | `resumesong` |
| Learn a Song pause / RestartSong | `restartsong` |
| RR pause / ResumeRiffRepeater | `resumeriffrepeater` |
| RR pause / RiffRepeaterSettings | `riffrepeatersettings` |
| RR pause / ResumeSong | `resumesong` |
| RR pause / RestartSong | `restartsong` |
| Both pause menus / ExitSong | `exitsong` |

The manifest also identifies `LAS_Game` and `LAS_RiffRepeater` controllers and their pause/review stage routes. `pausemenu.gfx` and `las_riffrepeater.gfx` contain event-dispatch/callback infrastructure, but string presence does not establish a native callback ABI. The GFx RSMenu model in cache8 exposes event and ActionScript integration; its movie-request functions handle loading and do not establish accepted-action semantics. Keyboard events remain insufficient to identify the selected action across mouse/controller input.

**Source-confirmed limitation.** The installed executable's `.text` and `.rdata` sections have zero raw on-disk size and are populated at runtime. `dumpbin /exports` does expose the actual `luaopen_UIBindings`, `luaopen_GameBindings`, `luaopen_AlphaGame`, `luaopen_ecr`, `luaopen_epgmGFx`, and `luaopen_BehaviorAPI` export RVAs. Several actual Remastered export addresses differ from the historical Lua offset entries in RSMods, so discovery resolves exports by name with `GetProcAddress` rather than trusting those entries. None of the action names currently has a verified native dispatcher address/signature. No unknown callback is invoked or patched.

**Implemented, build/runtime unverified.** The Debug observer installer now performs one bounded `[TelemetryMenuBindings]` discovery pass after its existing executable-checksum guard. It logs resolved Lua export addresses and short code prefixes, scans up to 8 MiB of readable non-executable image sections for identifier/function-pointer metadata pairs matching restart/resume/RR/pause/event-dispatch terms, and emits up to 128 candidates with record/name/function addresses and short function prefixes. Inaccessible regions are skipped in bulk. Candidate records explicitly carry `abi=unverified hooked=0`; they are not accepted menu actions. Discovery duration and capacity limits are logged. The next runtime trace is needed to identify registration tables and trace a verified action dispatcher before adding a direct action detour. The previously corrected 17 audio/loft observer installs remain in this build and still require runtime verification.

Temporary local inspection copies of cache subarchives were placed under `%TEMP%/rsmods-menu-investigation/`. Project files and dependencies are unchanged by this additional discovery pass. The source passed whitespace review. No build, deployment, game launch, branch change, or commit was performed by the agent for this investigation.

### Focused menu-action diagnostic cleanup — awaiting build/runtime validation

At the developer's request, the broad discovery probes were trimmed for the next menu-handler investigation. **Source-confirmed changes, runtime-unverified.** `marker_schema=3` identifies the focused snapshot format. Source-position/music-segment queries, pointer-chain dumps, note-layout-marker polling, computed accuracy/streak fields, Score Attack telemetry, focus/multiplayer/tuner context, broad RTPC polling, and the two SetRTPC observer detours were removed. Unused note-data accessors introduced for those probes were removed; the original accuracy APIs and the developer's LAS hit/miss accessors remain.

The focused diagnostic retains the startup `[TelemetryMenuBindings]` discovery, corrected observer installer, and 15 temporary audio/action/state/loft observer attempts. It keeps chart position with selected timer source, grey-note time, LAS hit/miss totals, and one `Time_Stretch` query on object 0x1234 per observation. RR/review counter reads retain their experimental label. Candidate and internal stage/arrangement fields are emitted as `[TelemetryIdentity]` on change. Full instance lists and filtered song-playing IDs are emitted as `[TelemetryAudio]` only when that observation changes, rather than repeated in every snapshot.

The existing framework tick still samples at its normal cadence. `[Telemetry]` snapshots now emit on menu/identity/audio changes, grey-note/speed/source/availability changes, chart-position regressions, and note-count decreases, plus approximately one-second heartbeats. Counters and chart position advancing normally do not by themselves produce an extra record. Regression/decrease flags describe raw observations and do not classify an attempt. No new check thresholds or attempt tracker were introduced. Whitespace/project XML checks passed. The agent did not build, deploy, or launch the game. Native action-handler addresses and ABIs remain pending runtime discovery.

### Focused menu-action discovery runtime results — November 27, 2026

**Runtime-verified for this run, with the short Resume, Restart, RR entry, Resume Practice, Resume Song, and exit sequence manually confirmed by the developer.** Song was "All I Wanna Do" by Splashh. Archived log is `telemetry-tests/2026-11-27-menu-action-discovery/RSMods_debug.txt` (277,044 bytes at capture). Installed DLL SHA-256 was `d8a71ee51119172de1bd8e46b0afaaab07040dab36f786f2144e08eddb80fe62`; executable hash remained `0d42e2ff3c7af6843ecb81259cc64f1ddefa1397b7ce53fdfc0a05d0b61a0dc3`. Debug banner reports `ac744d4d` plus local uncommitted changes, marker_schema=3, installer_schema=2, discovery_schema=1. All 15 hooks installed. No dropped-record warning or framework diagnostic fault appeared. Recurring Crowd Control, audio-object lookup, and tuning errors remain.

Normal Resume preserved 60 judged notes and grey time 33.404999 seconds while chart time moved to 31.002998 seconds. Restart cleared 99 judged notes and grey time 49.618 seconds to zero while chart time reset to 4.199 seconds. This supplies the deliberate nonzero-note Resume comparison missing from the previous broad run. The loft presentation state changed from 3 to 19 at uptime_ms=423784281 on RR entry, remained 19 through RR playback/repetitions/settings/pause despite the ordinary gameplay menu, and changed back to 3 at uptime_ms=423838078 on exit to full-song play. This is a strong RR-mode candidate in this tested configuration. The known ultrawide state-substitution interaction remains a compatibility caveat.

The event trace contains 287 calls (243 named PostEvent, 17 named and 17 numeric millisecond seeks, nine loft transitions, and one StopAll). Named/numeric seeks are nested observations of the same seek and must not be counted twice. Named RR events include `RR_Select_FromSong`, `RR_Select_FromMenu`, `RR_PreviewStart/Stop`, `RR_Retry`, and `RR_RewindStart/End`. Resume sought to 31002 ms and restart to 4199 ms. No Wwise state/switch setter call was recorded in this run. The game-specific pause-action queue remains a more direct candidate than sound-event inference.

The binding scan examined 3,046,924 bytes in 1,078 ms at startup and found 25 metadata candidates. Particularly relevant names and observed RVAs (module base 0x400000) are `GetPauseMenuEvent` at 0x383950, `ClearPauseMenuEvents` at 0x383A80, `PostPauseMenuEvent` at 0x383AD0, `SetPauseMenuMode` at 0x383D80, and `DispatchUIMessage` at 0x398E00. These records are consistent with a game pause/menu event interface, but names and 32-byte prologues do not establish accepted action semantics or callback ABI. No direct menu-action callback has yet been hooked.

**Source change prepared, awaiting rebuild/runtime observation.** discovery_schema=2 retains the bounded scan and adds a 512-byte code-prefix record only for Get/Post/ClearPauseMenuEvent and DispatchUIMessage. These bounded runtime bodies are needed to inspect arguments, return/stack cleanup, and the underlying queue/dispatcher before installing a direct action observer. No unknown callback is invoked or patched. A short startup-to-main-menu trace is sufficient for this next inspection, avoiding another complete gameplay sequence. Whitespace review passed. The agent did not build or deploy.

### Pause binding-body inspection and direct observers prepared — November 27, 2026

**Runtime evidence captured; code interpretation confirmed by disassembly.** The developer confirmed rebuilding/deploying, launching to the main menu, waiting five seconds, and closing. Archived log is `telemetry-tests/2026-11-27-pause-binding-bodies/RSMods_debug.txt`. Installed DLL SHA-256 was `90fb5e9f372eb0cc12002b2404132653eaab35901514be553146eb79db5dafa6`; executable hash remained `0d42e2ff3c7af6843ecb81259cc64f1ddefa1397b7ce53fdfc0a05d0b61a0dc3`. The trace reports discovery_schema=2 and all 15 existing hooks installed. Only the recurring Crowd Control connection error appeared among the inspected error/fault records.

Captured function bytes were wrapped in temporary COFF containers under `%TEMP%/rsmods-menu-investigation/` solely for the existing Visual Studio `dumpbin /disasm:nobytes`; no source compilation occurred. PostPauseMenuEvent at RVA 0x383AD0 reads the caller's stack argument at [ebp+8], checks one Lua argument, marshals a string, assigns it through the existing engine-string assignment at 0x407840 with EAX=0x12EF8A8, returns zero, and ends with plain RET. GetPauseMenuEvent at RVA 0x383950 checks zero Lua arguments, calls 0x48F3D0, marshals the result as a Lua string, returns one, and uses plain RET. ClearPauseMenuEvents at RVA 0x383A80 checks zero arguments, calls 0x48F4F0, returns zero, and uses plain RET. The wrapper ABI is therefore an int-returning cdecl function with one Lua-state pointer. The underlying getter/clear helper bodies have not been inspected, so their consumption semantics are not assumed.

**Implemented, awaiting rebuild/runtime validation.** Three direct pass-through observers now cover these verified wrappers on the September 2022 Remastered checksum only. Guards verify prologues, plain-return sites, and the Post wrapper's MOV EAX operand identifying the shared engine-string address. The string is read with bounded, guarded POD copies using the existing `EngineString` layout. The observers record the slot before/after the original function and preserve its state pointer and return value; they do not call a getter independently, change Lua values, or clear/consume events themselves. `[TelemetryMenuAction]` records include kind, before/after strings, read validity, Lua return count, thread and uptime. Repeated identical Get observations and empty Clear observations are suppressed. Event strings and whether they correspond to accepted Resume/Restart/RR actions still require the next manual test.

`action_hook_schema=1` identifies the new path. On successful installation of all three verified bindings, broad startup scanning is bypassed. Discovery remains a fallback for unsupported/mismatched bindings. The 15 temporary context hooks remain available, for 18 expected successful installs on the tested build. Signature offsets were checked against the archived bytes and project XML/whitespace checks passed. The agent did not compile, deploy, or launch the new code. A short explicit Resume, Restart, RR Resume Practice/Resume Song, and quit run is needed next; natural completion is unnecessary.

### Direct Lua pause-wrapper runtime test — November 27, 2026

**Runtime-verified installation, no direct action strings observed.** The developer reported the prescribed Splashh sequence, then clarified they were unsure whether Restart visibly returned to the beginning. Archived log is `telemetry-tests/2026-11-27-direct-menu-actions/RSMods_debug.txt` (227,731 bytes). Installed DLL SHA-256 was `296afffb0dff310736738ca6910caa3ab089b24a87f4d09d8b390449df0ee6a8`; executable hash remained `0d42e2ff3c7af6843ecb81259cc64f1ddefa1397b7ce53fdfc0a05d0b61a0dc3`. All 18 hooks installed, action_hook_schema=1. The log contains no PauseMenu.Post/Get/Clear observations after installation; empty Get/Clear calls were suppressed, so their invocation counts cannot be inferred. Post observations were not suppressed, and no dropped-record warning appeared. The 273 context audio calls establish that capture was active. The observed Lua façade is not yet proven to be the exercised menu-action path.

The deliberate Resume preserved 84 judged notes and grey time 40.095001 while position rewound to 36.362 seconds. A subsequent RR entry appears without a separate pause-to-start restart transition. Treat Restart attribution as uncertain for this run rather than using it to validate or reject a restart rule. Existing error categories recur; no framework diagnostic fault was logged.

**Prepared source follow-up, build/runtime unverified.** action_hook_schema=2 adds explicit atomic invocation counters for Post/Get/Clear, reported every five seconds, so unused wrappers can be distinguished from suppressed empty reads. For the existing named sound events Nav_Select, Resume_TMusic, RR_Select_FromSong and RR_Select_FromMenu only, the PostEvent observer captures up to four in-game return addresses from a bounded stack trace and 128-byte code windows around each return site. `[TelemetryMenuCaller]` labels these as caller candidates. They are evidence for tracing the active native UI path, not action classifications or newly patched callbacks. Capture remains bounded POD work in the hook and formatting/I/O remains on the framework thread. No new game offsets or dependencies were introduced. The next short manual test should positively verify one visible Resume and one visible Restart; RR can be deferred until those paths are attributed. No source build, deployment, or game launch was performed by the agent.

### Confirmed Resume/Restart caller paths — November 28, 2026

**Runtime-verified for this run, with visible behavior manually confirmed by the developer.** Song was "All I Wanna Do" by Splashh. The developer confirmed that Resume rewound slightly while remaining mid-song and Restart returned to the beginning. Archived trace is `telemetry-tests/2026-11-28-confirmed-resume-restart/RSMods_debug.txt` (209,271 bytes). Installed DLL SHA-256 was `201abb88712906090c512260326819f02b6d25f191c8cdd778eee649f8dd70a9`, based on `ac744d4d2c750ab0cb052eb2b9f5b0a39182d13a` with local uncommitted diagnostics, Debug | Win32. Executable hash remained `0d42e2ff3c7af6843ecb81259cc64f1ddefa1397b7ce53fdfc0a05d0b61a0dc3`. The latest local deployment backup directory is `backups/rsmods-20261128-213052-s3NVCU/`; association with this deployment has not been independently established from a deployment transcript.

Resume at uptime_ms=525591265 preserved 65 judged notes and grey_note_s=34.436001, while the next gameplay snapshot returned at chart position 31.002998 seconds. Restart at uptime_ms=525612203 cleared 100 judged notes and grey_note_s=49.654999 to zero, with the next gameplay snapshot at 4.199 seconds. This reinforces that chart regression alone cannot reset an attempt. All 18 existing observers installed. Post/Get/Clear Lua wrapper invocation summaries remained zero throughout the run, establishing that these wrappers were unused on the tested path. No dropped-record warning or diagnostic fault was observed.

**Captured-code evidence, interpreted by offline disassembly.** The confirmed Resume Nav_Select call returned to VA 0x62BCA0 and Restart to VA 0x62BD90. The surrounding code contains separate string-compare branches. Resume's successful branch begins at VA 0x62BC85 (RVA 0x22BC85), following a comparison against the string pointer 0x11B3718. Restart's observed branch begins at VA 0x62BD86 (RVA 0x22BD86), following a comparison against pointer 0x11B3740. Both branches are in the same native handler region. The literal contents were not included in the caller windows, so their expected `resumesong`/`restartsong` values remain runtime-unverified. The shared Resume_TMusic event occurs for both actions, while the native branch locations distinguish them in this trace.

**Prepared source change, build/runtime unverified.** `GameplayTelemetryEvents.cpp` now attempts two direct branch observers, `NativePause.Resume` and `NativePause.Restart`. Installation requires the September 2022 Remastered checksum, image base 0x400000, exact compare/branch byte signatures, and bounded reads matching the expected action-name literals. A mismatch leaves that branch unpatched. All four instruction guards were compared against the archived bytes and matched. The entry thunks save/restore flags, atomically increment separate LONG counters, and tail-jump through Detours trampolines. They make no C++ calls and leave general registers and floating-point state untouched. Resume requires relocating MOV ECX,EDI plus CALL rel32; Restart relocates MOV ESI,imm32. Successful trampoline relocation and action correspondence require the next runtime test.

`[TelemetryNativeAction] native_action_schema=1` reports installation guards. Observations report resume/restart counts with `observed_at_uptime_ms`, explicitly the framework drain time. Multiple actions within a drain interval have unknown ordering; this diagnostic does not yet provide exact action timestamps or an attempt tracker. Counters are reset on enable and atomically drained by the framework thread. Hooks remain process-lifetime and Debug-only. Existing caller traces and context observers remain for comparison until the two native probes are validated. Direct RR action hooks remain pending; the previously observed loft-state marker remains the RR candidate. No new dependencies, build, deployment, or game launch were performed by the agent.

The next short test should confirm two ordinary Resume actions and two visible Restart actions, separated by gameplay and pauses, followed by Exit Song. Expected evidence is one matching native count for each accepted action, no Resume/Restart counts during ordinary navigation or exit, and agreement with chart/grey-note/counter behavior. Only after this correspondence is established should unused Lua-wrapper probes and broad context logging be removed or active-time logic be derived.

### Native Resume/Restart observers validated — November 28, 2026

**Runtime-verified for this sequence and executable, with actions manually confirmed by the developer.** The developer reported following the two-Resume/two-Restart sequence on "All I Wanna Do" by Splashh and confirmed the slight Resume rewind and visible Restart return to the beginning. Archived trace is `telemetry-tests/2026-11-28-native-actions/RSMods_debug.txt` (260,790 bytes). Installed DLL SHA-256 was `1d24ec176aebc31ba30c1e785048ef4aaf2eee0cc48555470d4af6073251988a`; executable SHA-256 remained `0d42e2ff3c7af6843ecb81259cc64f1ddefa1397b7ce53fdfc0a05d0b61a0dc3`. The Debug build was based on `ac744d4d2c750ab0cb052eb2b9f5b0a39182d13a` plus local uncommitted diagnostics. Latest local completed backup directory was `backups/rsmods-20261128-214201-yDT8kE/`; a deployment transcript associating this backup with the installed artifact was not captured here.

The startup read confirmed `resume_literal="resumesong"`, `restart_literal="restartsong"`, both signatures passing, and both native branch observers installed. All 20 observers installed. Four native action observations occurred, exactly matching the prescribed order; no other native action count appeared during selection, pauses, Exit Song, or navigation in this trace.

| Action | Framework observation uptime_ms | Chart position before / after (seconds) | Judged notes before / after | Grey boundary behavior |
|---|---|---|---|---|
| Resume 1 | 526264781 | 39.734001 / 36.362000 | 83 / 83 | Preserved at 39.734001 |
| Restart 1 | 526299984 | 69.032997 / 4.199000 | 180 / 0 | Cleared to zero |
| Resume 2 | 526341718 | 33.813000 / 31.002998 | 61 / 61 | Preserved at 33.813000 |
| Restart 2 | 526360578 | 47.423000 / 4.199000 | 90 / 0 | Cleared to zero |

Each observation had a count of one for its corresponding action and zero for the other. Exit Song briefly traversed `LearnASong_Game` with the held chart/counter values before returning to options and generated no native Resume/Restart count. This reinforces that the sampled menu transition alone is insufficient to classify Resume. Lua Post/Get/Clear counts stayed zero through shutdown. No telemetry dropped-record warning or diagnostic fault was logged. Existing Crowd Control connection, audio-object query, and tuning errors recurred.

The direct accepted-action branch is now a runtime-verified discriminator for ordinary Learn a Song Resume/Restart in this tested configuration. It removes the need to infer those two actions from rewind magnitude, note count, or grey boundary. The observations still have framework-drain timestamps and unordered counts within an interval, rather than exact action timestamps. Other executables, input methods, early zero-note restarts with these hooks, and RR menu interactions remain unverified. This run did not exercise RR. Next work should validate RR entry/exit and Resume Practice/Resume Song against these branch observers and the existing loft-state marker, then trim unused discovery/Lua/context diagnostics before implementing a minimal attempt tracker. No source implementation changes, builds, deployment, or game launches were performed by the agent while analyzing this run.

### RR action distinctions and next diagnostic sequence — November 28, 2026

**Tester-described UI semantics, awaiting action-specific runtime correlation.** The developer clarified that traditional RR pause offers Resume Practice, RR settings, and Resume Song. RR settings can be opened directly with Space during playback or through traditional pause. From settings, Practice Section starts the chosen section again. Treat these as separate actions: Resume Practice continues practice, Practice Section begins the selected section again, and Resume Song leaves RR for full-song playback. A section restart is distinct from a full-song Restart. Resume Practice rewind behavior, preserved counters, and full-song attempt continuity across RR require validation; do not infer them from the labels.

**Source-confirmed diagnostic coverage.** The current installed diagnostic already captures caller windows for Nav_Select, RR_Select_FromSong, and RR_Select_FromMenu, plus menu/chart/grey-note/counter observations, loft-state transitions, and the two validated native Resume/Restart branch counters. No additional source instrumentation is needed before the next controlled RR run. The earlier RR run predates caller-window capture and cannot identify the native branches for these individual RR actions. Keep native counters as observations during this test; Resume Song may use the same `resumesong` branch that ordinary Resume uses. Its occurrence under RR must not automatically be classified as an ordinary full-song resume.

The next test uses the existing installed build and "All I Wanna Do" by Splashh. Start normal play, enter settings with Space, select a short section away from the song beginning, and start Practice Section at 100% speed. Observe at least two automatic repetitions. Then exercise traditional RR pause / Resume Practice; traditional RR pause / RR settings / Practice Section; direct Space / RR settings / Practice Section; and traditional RR pause / Resume Song. Separate configuration/pause states with five-second waits and playback actions with roughly ten seconds of practice. Finish with an ordinary full-song pause / Resume and Exit Song. This tests both settings-entry routes, natural RR looping, practice resumption, selected-section restart, and exit to full-song play against the validated ordinary Resume reference. No new implementation, build, deployment, or launch was performed by the agent while preparing this sequence.

### CDLC RR action sequence — November 28, 2026

**Runtime-verified for this configuration, action sequence manually confirmed by the developer.** The developer completed the prescribed sequence using CDLC "18 and Life" by Skid Row. Archived trace is `telemetry-tests/2026-11-28-cdlc-rr-actions/RSMods_debug.txt` (330,561 bytes). Installed DLL SHA-256 remained `1d24ec176aebc31ba30c1e785048ef4aaf2eee0cc48555470d4af6073251988a`; executable SHA-256 remained `0d42e2ff3c7af6843ecb81259cc64f1ddefa1397b7ce53fdfc0a05d0b61a0dc3`. This is the existing Debug build based on `ac744d4d2c750ab0cb052eb2b9f5b0a39182d13a` plus local uncommitted diagnostics, with no intervening agent build/deployment. Latest recorded backup provenance remains as described for the prior native-action run. Cached preview was `Play_Skid18an_Preview`; observed arrangement candidate was `B91F03722071A0312DFC118F9DDDF919`. All 20 observers installed, with no telemetry dropped-record warning or diagnostic fault. Existing Crowd Control connection, audio-object lookup, and tuning error categories recurred.

| Prescribed action | Observed evidence |
|---|---|
| Space from full-song play to RR settings | `LearnASong_Game` to `LearnASong_RiffRepeater`, RR_Select_FromSong at uptime_ms=527077906, loft 3 to 19 |
| Initial Practice Section | RR_Select_FromMenu at 527089031; next snapshot position 29.820999 seconds, grey boundary 33.820999, counters zero |
| Automatic section repetitions | RR_RewindStart/End pairs; no native Resume/Restart counts; loft remains 19 |
| Traditional RR pause / Resume Practice | `RiffRepeater_Pause` to `LearnASong_Game` at 527125625; position 30.281000 to 26.281000 seconds, grey boundary retained at 30.281000; no native Resume/Restart count |
| Traditional RR pause / RR settings | `RiffRepeater_Pause` to `LearnASong_RiffRepeater`; RR_Select_FromSong at 527147515 |
| Practice Section after pause/settings | RR_Select_FromMenu at 527157750; next snapshot returns to position 29.820999 and grey boundary 33.820999 |
| Direct Space to settings, then Practice Section | RR_Select_FromSong at 527173234, RR_Select_FromMenu at 527179828; same selected-section starting values |
| Traditional RR pause / Resume Song | Native resume_count=1 at framework drain 527204562; native Nav_Select return 0x62BCA0, same accepted `resumesong` branch as ordinary Resume; loft changes 19 to 3 at 527205421 |
| Ordinary full-song pause / Resume | Native resume_count=1 at drain 527245796; position 64.105003 to 59.847000, grey boundary retained at 64.105003 |
| Exit Song | Return to song options, no native Resume/Restart count |

There were exactly two native Resume records (Resume Song from RR and ordinary Resume) and no native Restart records. The RR marker remained 19 across settings, practice, traditional pause, and automatic rewinds. Its exit followed the Resume Song framework observation by approximately 859 ms, so it should not be assumed synchronous with the accepted action. `LearnASong_Game` alone still cannot identify full-song playback. RR counters were often zero, so this run does not establish counter preservation on Resume Practice with a nonzero total. Chart/grey values are sampled observations, not exact action-time values.

**Captured native caller evidence.** RR_Select_FromSong used return address 6480491 (0x62E26B) for all three settings entries, including the traditional-pause route. RR_Select_FromMenu used return address 6500678 (0x633146) for all three Practice Section selections. These repeatable paths are candidates for future direct observers; only the ordinary Resume/Restart branches currently have direct counter hooks. Resume Practice generated Resume_TMusic but no Nav_Select caller record in this run. Do not label an audio event or inferred menu transition as a direct accepted-action hook.

**Working integration direction.** Use the accepted `resumesong` branch with prior RR context to distinguish Resume Song from ordinary Resume. Keep RR playback, traditional RR pause, and RR settings distinct; Practice Section and automatic RR loops must not reset the full-song attempt as if Restart had been selected. The user's instruction accepts shared gameplay behavior for official songs as the working assumption, so an identical official-song replay is not required before proceeding. Exact action-hook/RR correspondence on an official song remains inferred from shared handlers, supplemented by earlier official-song RR observations; it is not newly runtime-verified by this CDLC run. Further CDLC-specific timing, metadata, malformed content, and executable compatibility are not established by a single song. Whether RR invalidates or merely suspends a full-song continuous check remains a product-rule decision, not a conclusion from this trace.

No gameplay source was changed while analyzing this run. The log was archived and the roadmap updated. The next implementation should consolidate the validated signals and remove unused Lua/discovery probes before adding diagnostic attempt accounting; precise action timing/order requires an event record if later accounting needs more than per-drain counts.

### Consolidated diagnostic prepared — November 28, 2026

The developer explicitly requested consolidation and removal of unused probes, reserving rebuild, deployment, and testing for themselves. **Source-confirmed cleanup, build/runtime-unverified.** `marker_schema=4` and `installer_schema=3 retained_hooks=3` identify the new diagnostic. The only remaining native observers are the validated `NativePause.Resume`, `NativePause.Restart`, and `LoftPostFxState`. The 14 Wwise context observers and three unused Lua wrappers were removed, together with metadata scanning, export/body dumps, caller-stack/code-window capture, audio voice enumeration/matching, RTPC speed queries, internal-stage polling, the large POD audio queue, and periodic empty Lua invocation summaries. Earlier runtime archives retain their evidence; historical roadmap sections describe prior builds.

Snapshots retain menu/phase, bounded live and cached preview identity with freshness, the experimental arrangement ID candidate, selected chart time and timer source, grey-note boundary, and hit/miss/total cross-checks. RR state is now returned to the mod as a small observation and included in every snapshot as `loft_state`, `rr_active`, and `rr_source=loft_state`, alongside `resume_hook`, `restart_hook`, and `rr_hook` installation flags. Unknown/unreadable RR state remains explicit. These are raw observations: no attempt tracker, active-time accumulation, accepted RR action hook, or gameplay behavior was added. Traditional RR pause and RR settings remain distinct through the existing menu names. Resume Song still requires prior RR context when interpreting the shared native Resume count.

The two action thunks retain their validated branch offsets, signatures, literals, and pass-through trampolines. The loft thunk preserves the same requested-state custom ABI, copies only a bounded state ID, and uses aligned Interlocked LONG storage for its latest state and transition count. Native callbacks perform no logging, allocation, stack walking, Wwise calls, or mutex locking. Formatting occurs on the framework thread. The three hooks/trampolines remain process-lifetime; counters reset on enable and the latest observed loft state persists across enable/disable. Shutdown drains enabled observations before disabling logging. No process-lifetime unhook was introduced.

`[TelemetryNativeAction]` retains per-drain action counts. `[TelemetryRiffRepeater]` now reports the latest observed state and number of loft calls since the preceding drain. Multiple loft transitions within one drain interval collapse to the latest value, with transition_count preserving cardinality. Neither this snapshot nor separate counter reads establishes exact ordering or exact native action timestamps. Both record timing as framework drain, and the loft observation remains a presentation-state candidate subject to the existing ultrawide substitution caveat. New loft installation guards use the original prefix and RET 8 signature already present in `UltrawideRRDim.cpp`. These observers are now explicitly restricted to the tested Remastered checksum; unsupported versions report unavailable hooks without broad fallback scanning.

Sampling remains at the existing framework tick cadence. Normal chart/counter/grey advancement no longer forces an emitted record every tick; snapshots use approximately one-second heartbeats plus menu/identity/availability/native-state changes, native actions, and chart/grey/counter regressions. This changes emitted-log cadence, not observation cadence. Project/filter XML and single compile-item checks passed, all four retained native action signatures matched the archived executable bytes, and source whitespace review passed. The agent did not compile, deploy, launch Rocksmith, introduce dependencies, or change project membership. Standalone framework tests were not run because framework code was unchanged.

Next validation should use CDLC "18 and Life" by Skid Row with one ordinary Resume and one visible full-song Restart, then RR entry via Space, two automatic repetitions, traditional RR pause / Resume Practice, traditional RR pause / settings / Practice Section, direct Space / settings / Practice Section, and traditional RR pause / Resume Song, followed by Exit Song. Expected native totals are two Resume observations (ordinary Resume and Resume Song) and one Restart, with no extra counts from practice actions. RR state should be 19 throughout practice/settings/pause and return to 3 after Resume Song, allowing the previously observed delay. Verify three successful installs, schema markers, identity/timing/counter continuity, and absence of removed probe tags. This cleanup requires the developer's build/runtime confirmation before diagnostic attempt accounting begins.

### Consolidated diagnostic runtime and RR eligibility recommendation — November 28, 2026

**Runtime-verified cleanup/RR observations, with a manual sequence correction.** The developer completed the test, reported accidentally selecting Resume Song instead of Resume Practice once, then repeated the intended step. They also described Resume Song continuing near the chosen practice section rather than restoring the pre-RR chart position. Archived trace is `telemetry-tests/2026-11-28-consolidated-rr/RSMods_debug.txt` (165,239 bytes). Installed Debug DLL SHA-256 was `6b223c34bc99d7af474ab86d47d53ada5cf06e27f34e8143a14465cb15981786`, based on `ac744d4d2c750ab0cb052eb2b9f5b0a39182d13a` plus local uncommitted diagnostics. Executable SHA-256 remained `0d42e2ff3c7af6843ecb81259cc64f1ddefa1397b7ce53fdfc0a05d0b61a0dc3`. Latest completed backup directory was `backups/rsmods-20261128-220915-uSKGnw/`; no deployment transcript association was captured here. Preview evidence includes an initial selection `Play_Stro1251_Preview`, followed by the retained `Play_Skid18an_Preview` associated with the Skid Row test. Preview cache remains a candidate with freshness, not an independently verified display title.

All three retained observers installed; marker_schema=4 and installer_schema=3 were present. There were 345 snapshots and 13 identity records, no removed Audio/MenuCaller/MenuBindings/MenuAction tag records, and no telemetry dropped/fault record. Existing Crowd Control connection, audio-object query, and tuning error categories remained outside the removed probes. Ordinary Resume at drain uptime_ms=527867984 retained 65 judged notes and grey boundary 33.820000 while chart position returned to 28.013000. Native Resume records also occurred at 527938828 and 528032531 when leaving RR; loft returned to 3 about one second after each. There were no native Restart records in this trace. Therefore this run validates the cleaned-up Resume/RR path but does not repeat full-song Restart runtime validation.

RR entry from pause occurred at position 61.049999 with 105 hits, 18 misses, total 123. The first Practice Section snapshot was at chart position 101.466003 with grey boundary 105.466003 and all counters zero. This is direct evidence that practice selection can jump forward and clear the observed counters independently of a full-song Restart. Resume Song subsequently returned at position 97.028008, well beyond the original RR-entry position. The later corrected traditional RR pause / Resume Practice transitioned from position 104.917000 to 100.917000, retaining grey boundary 104.917000 and loft state 19, with no native Resume count. Settings and Practice Section were separately visible, with repeated starts near 101.466003. This aligns with the tester's corrected action account. Counter totals in these practice windows were zero, so they do not establish preservation of nonzero practice counts.

**Recommended product rule, not implemented or yet accepted as final policy.** Entering RR should latch the current full-song attempt ineligible for subsequent full-song continuous-time, completion, and accuracy checks. Resume Song must not restore eligibility. A verified full-song Restart or a fresh song launch begins a new eligible attempt; ordinary pause/Resume preserves eligibility. Checks already earned before RR remain earned. Invalidation should begin on observed RR settings/pause or an active RR marker, without waiting for Practice Section. This avoids relying on chart position as elapsed active time and avoids interpreting reset/repeated-section counters as a whole-song performance. Independent active-wall-time measurement remains technically feasible, but allowing it to qualify across RR would be a different rule permitting section jumps. The existing presentation-marker limitations, polling latency, and unknown hook/state handling still apply to any eventual tracker.

The developer raised invalidation as a possibility and requested assessment, rather than an explicit implementation instruction. Only the trace archive and roadmap were updated during analysis. No attempt eligibility logic, source changes, builds, or deployments were made. Next work is to settle this eligibility rule and then implement narrowly scoped diagnostic attempt accounting using the consolidated observations, with unknown/missing signals handled explicitly.

### Diagnostic attempt eligibility and active time prepared — November 28, 2026

**Policy accepted and implementation explicitly authorized by the developer.** Opening RR invalidates the current full-song attempt. Returning through Resume Song does not restore eligibility. Ordinary pause/Resume preserves the attempt. A native full-song Restart or a fresh observed Learn a Song launch begins a new attempt. This supersedes the earlier recommendation-pending status. No gameplay is blocked or modified and no AP checks are issued or revoked.

**Source-confirmed implementation, full DLL build/runtime-unverified.** `GameplayTelemetryAttempt.hpp` contains a small game-independent, framework-thread-only tracker. `GameplayTelemetryMod` supplies single-player Learn a Song menu classification, selected chart time, native action counts, RR state, and hook readiness every normal tick. A fresh launch requires an observed `LearnASong_PreSongTuner` before entering the song; attaching mid-song creates an explicitly ineligible `unobserved_start`. Session-local IDs increment on fresh launches and native Restart, with summaries retained in transition logs. Ordinary pause and sampled auxiliary/unknown menus suspend time. Song options/selection/main menu, tuner, review, unload, disable, and shutdown close the active attempt. `review_observed` is an observed terminal menu, not proof of a successfully completed performance.

Snapshots use marker_schema=5 and attempt_schema=1, adding attempt_id, attempt_open, attempt_eligible, attempt_active_ms, and attempt_invalid_reason. `[TelemetryAttempt]` emits started, invalidated, and ended records with reason and a frozen summary. Opening any observed RR settings/pause menu, seeing RR active, or receiving an RR-entry count invalidates eligibility and freezes qualifying active milliseconds for the remainder of that attempt. This applies before Practice Section is selected. Ordinary Resume and Resume Song never create a new ID or clear invalidation. Existing chart/grey/note observations remain raw cross-checks; the tracker does not reconstruct a whole-song accuracy value after practice.

Time is monotonic steady elapsed milliseconds, independent of chart deltas. An interval is credited only when both samples represent an open, eligible, known non-RR full-song gameplay state with readable chart time and positive chart advancement, with no current native Resume/Restart action. Initial frozen clocks, pause/menu intervals, rewinds, state boundaries, RR, and ended attempts receive no credit. Advancing resume lead-in is treated as active playback once those conditions hold. Boundary intervals are deliberately dropped, making this a conservative sampled estimate rather than exact engine playtime. Native action timestamps remain framework-drain observations. A gap exceeding 2,000 ms, regressing sample time, missing required hooks/RR validity, or an unreadable playback chart timer latches a diagnostic ineligibility reason until Restart/fresh launch. The 2,000-ms threshold is a diagnostic guard requiring runtime assessment, not a game-derived constant.

The existing loft observer now additionally retains an Interlocked RR-entry count, drained alongside the latest state. This preserves an observed entry even if the latest state has already returned to full-song mode within the same interval. No new offset, hook, dependency, Wwise query, or discovery probe was introduced. The count does not give exact action ordering: RR entry and Restart in the same drain interval conservatively invalidate the new attempt. Multiple Restarts or Resume plus Restart in one interval are also treated as ambiguous. A native Restart can briefly retain a stale RR presentation/menu state; its new attempt waits for known non-RR full-song state before counting. A fresh RR-entry observation still invalidates during that wait. Existing presentation-substitution/version limitations remain.

**Successful local non-game policy tests.** `DLL/Mods/Tests/GameplayTelemetryAttemptTests.cpp` compiled and ran with the existing VS 2022 v143 Win32 compiler using `/std:c++20 /EHsc /W4 /WX`. Assertions covered frozen initial clocks, long pauses sampled normally, Resume rewind and continuation, stalled clocks, forward chart jumps crediting only wall time, RR invalidation and Resume Song, Restart/fresh launch recovery, unobserved starts, short RR entry/exit between ticks, stale RR state after Restart, unordered RR/Restart, missing RR/hook/clock telemetry, sampling gaps, repeated early restarts, review closure, and idempotent stop. Output was `GameplayTelemetryAttemptTests passed`. Test objects/executable/temporary command file are outside source under `%TEMP%/rsmods-attempt-tests-0cc2c208a8784bc393e7be77e1634e04/`. The standalone test source is excluded from the game DLL. The new tracker header was registered once in the DLL project and `Mods\Headers` filter. XML/membership and whitespace checks passed. Framework code was unchanged, so its standalone suite was not run. The agent did not build the game DLL, deploy, launch Rocksmith, or introduce dependencies.

Next runtime test: start the same song, play 30 seconds, pause for 10 seconds and Resume, then play 15 seconds; pause/Restart and play 15 seconds; open RR settings and wait 10 seconds before Practice Section; select a later section, practice/repeat, exercise traditional pause/Resume Practice, then Resume Song and play another 15 seconds. Eligibility should latch false at settings entry and active_ms should stay frozen through all practice and Resume Song. A subsequent ordinary full-song Restart should create a new eligible ID at zero. Exit and relaunch the same song to verify fresh-launch recovery and a new ID. Inspect pause hold, active-time progression, IDs, invalidation reason, ended summaries, and any telemetry_unavailable/sampling_gap diagnostics. Full DLL build and all in-game attempt-time behavior remain pending the developer's rebuild, deployment, and test.

### First attempt-tracker runtime test and direct-launch correction — November 28, 2026

**Runtime-verified for the tester-confirmed sequence on CDLC "18 and Life" by Skid Row.** The developer reported rebuilding, deploying, and following the complete test sequence exactly. Archived trace is `telemetry-tests/2026-11-28-attempt-tracking/RSMods_debug.txt` (240,082 bytes). Installed Debug DLL SHA-256 was `8ccc13c3d749deae6cc85f2c6da5e582172d1b28c8f6c9af215fd0f39845e2f5`, based on `ac744d4d2c750ab0cb052eb2b9f5b0a39182d13a` with local uncommitted diagnostics. Executable SHA-256 remained `0d42e2ff3c7af6843ecb81259cc64f1ddefa1397b7ce53fdfc0a05d0b61a0dc3`. Latest completed local backup was `backups/rsmods-20261128-222732-5lA4E8/`; association with the deployed DLL was not independently verified from a deployment transcript. The trace reports marker_schema=5, attempt_schema=1, and all three observers installed. No telemetry fault/dropped record appeared. Existing Crowd Control, audio-object query, and tuning error categories recurred.

| Attempt | Runtime result |
|---|---|
| 1 | Fresh launch at uptime_ms=528917328, eligible with zero time. First pause held active_ms=31139 across all 12 emitted pause snapshots, from entry at 528969578 through Resume at 528982390 (12.812 seconds apart). Resume preserved ID/eligibility/time while chart rewound 34.618000 to 30.612999. Subsequent play grew active_ms to 59765 before Restart. |
| 2 | Native Restart at 529015281 created eligible ID 2 with active_ms=0. RR settings entry at 529046437 invalidated it immediately, before Practice Section, with active_ms=30909. Every subsequent ineligible snapshot retained 30909 through practice, traditional RR pause/Resume Practice, Resume Song, and later full-song play. |
| 3 | Native Restart at 529162968 created eligible ID 3 at zero. Play accumulated 31142 ms, then Exit Song closed it. |
| 4 | The same song relaunched directly from Song Options at 529204406 with chart/grey/counters at zero. No tuner screen was observed. The tracker incorrectly marked this legitimate fresh launch `unobserved_start`, leaving time at zero. This is a launch-detection defect, not evidence against the user's sequence. |

**Source correction prepared; full DLL build/runtime-unverified.** Launch recognition now separately classifies `LearnASong_SongOptions`. Observing that screen closes the prior attempt and arms a fresh launch, covering the direct Song Options-to-game path as well as the existing tuner route. Leaving through song selection/main menu/review cancels that launch context; entering from an entirely unobserved start remains ineligible. Returning from RR still cannot re-arm eligibility. This supersedes the earlier tuner-only fresh-launch requirement. Startup now logs attempt_schema=2 (marker_schema remains 5 because snapshot fields are unchanged).

The standalone Win32 MSVC policy suite passed again with `/std:c++20 /EHsc /W4 /WX`, including a new regression scenario for RR invalidation, direct fresh launch from Song Options without a tuner, time accumulation, and cancellation of launch context after leaving options. Source whitespace checks passed. No new hook, offset, dependency, DLL build, deployment, or game launch was performed by the agent. The prior runtime confirms sampled pause exclusion, RR invalidation persistence, native Restart recovery, and exit closure, while exact wall-time accuracy beyond the documented conservative estimator remains unverified.

Only a short follow-up is needed after rebuild/deploy: launch the same song, play briefly, open RR settings, start Practice Section so traditional RR pause is available, and Exit Song back to Song Options. Wait five seconds, launch the same song again, and play at least 15 seconds. The second launch should get a new eligible ID with zero initial active_ms and then accumulating time, regardless of whether Rocksmith shows the tuner. Exit Song and close. This targets the observed fresh-launch defect without requiring repetition of the full pause/Restart/RR sequence.

### Direct-launch fix verified and arrangement scope recorded — November 28, 2026

**Runtime-verified for the developer-confirmed short sequence on CDLC "18 and Life" by Skid Row.** The developer reported rebuilding, deploying, and following the short RR/exit/relaunch sequence exactly. Archived log is `telemetry-tests/2026-11-28-direct-launch-fix/RSMods_debug.txt` (97,621 bytes). Installed Debug DLL SHA-256 was `48ea77ecee19566828d342dee06b1fdb84039b364db5dd3b1b6ed15fe76d6abf`, based on `ac744d4d2c750ab0cb052eb2b9f5b0a39182d13a` plus local uncommitted diagnostics. Executable SHA-256 remained `0d42e2ff3c7af6843ecb81259cc64f1ddefa1397b7ce53fdfc0a05d0b61a0dc3`. Latest completed local backup was `backups/rsmods-20261128-223856-KZhHPB/`; an associating deployment transcript was not captured. Startup reports marker_schema=5 and attempt_schema=2, with all three observers installed and no telemetry fault/dropped records. Existing Crowd Control, audio-object lookup, and tuning error categories recurred.

Attempt 1 began eligible, invalidated at RR settings entry uptime_ms=529675437 with active_ms=25367, and closed ineligible on exit at 529687500. Attempt 2 then began directly from Song Options at 529696531, without a tuner, with eligible=1 and active_ms=0. It accumulated 38166 ms and closed eligible on exit at 529742484. This verifies recovery after an RR-invalidated attempt through a fresh direct launch, addressing the prior defect. The same arrangement candidate `B91F03722071A0312DFC118F9DDDF919` appeared in both launches. These are diagnostic eligibility/time observations; no AP location completion has been implemented.

**Future arrangement direction, updated December 13, 2026.** The developer withdrew the earlier proposal to require all arrangements of a selected song. Plan instead for one or more chosen primary arrangements initially, with additional parts unlocked as alternative ways to satisfy that song's checks. Lead/Rhythm/Bass and alternate/bonus/numbered parts must still be distinguishable by stable arrangement identity rather than display label alone. Exact initial selection, unlock items, generation/grouping and accuracy semantics remain a later design task; this is not implemented by current path/variant filtering.

**Source-confirmed existing metadata path.** Native telemetry already reads the experimental 32-hex arrangement candidate. `RSMods/GUI/SongManager.cs` uses the existing `Rocksmith2014PsarcLib` to extract arrangement manifests from installed `songs.psarc` and DLC/CDLC archives, retaining per-song arrangement lists, song keys, ArrangementType, and tuning. `RSMods/GUI/UI.cs` around lines 2086–2091 labels `Represent == 0` as Alt, otherwise `BonusArr == 1` as Bonus, and uses ArrangementName. The manifest-import path around lines 4195–4231 reads an arrangement entry key and ArrangementName. This provides an existing route for catalog metadata and suggests a join against the live ID, without another native hook or memory offset. Equality of the current memory ID to the relevant manifest key, exact displayed numbering, and selection behavior across arrangements remain unverified. Retain the ID observation now and defer catalog mapping; the GUI's C# parser is not a new DLL dependency or a reason to put file enumeration on a game callback.

**Next telemetry priority: natural song completion.** The tracker already observes `LearnASong_SongReview` and emits `ended reason=review_observed`; note-counter snapshots are read through the initial review window when available. Earlier official-song evidence showed this window is brief, so a future stable result record must retain the last valid counters and their freshness. A review observation alone is not yet a fully validated completion check, and computed hit/(hit+miss) accuracy must not be equated with a displayed mastery value. The existing installed build is sufficient for the next clean natural-finish trace: launch "18 and Life", play to natural results without RR/Restart/Exit Song, leave review visible for 15 seconds, record exact on-screen result labels/values, then return to main menu and close. No source changes or rebuild are needed for this observational test. Source code, dependencies, branches, and deployed artifacts were unchanged during this analysis; only the archive and roadmap were updated.

### Natural completion and results comparison — November 28, 2026

**Runtime-verified for this run, corroborated by the tester's results screenshot.** The developer selected "South Park Theme" by Primus because its displayed length is 0:38, provided `song_completion_1.png`, clarified that the large 92.7% is their highest recorded completion percentage, and confirmed the test had concluded after closing the game. Completed log and screenshot were archived under `telemetry-tests/2026-11-28-natural-completion/` as `RSMods_debug.txt` (131,811 bytes) and `song_completion_1.png`. Installed Debug DLL SHA-256 remained `48ea77ecee19566828d342dee06b1fdb84039b364db5dd3b1b6ed15fe76d6abf`; executable SHA-256 remained `0d42e2ff3c7af6843ecb81259cc64f1ddefa1397b7ce53fdfc0a05d0b61a0dc3`. Source baseline remained `ac744d4d2c750ab0cb052eb2b9f5b0a39182d13a` with local uncommitted diagnostics; backup provenance is the preceding direct-launch build's recorded backup, with no new deployment reported for this run. Startup reports marker_schema=5, attempt_schema=2, and all three observers installed. No telemetry fault/dropped record appeared. Existing Crowd Control, audio-object query, and tuning error categories recurred.

The screenshot shows title South Park Theme, artist Primus, arrangement label Lead, duration 0:38, longest streak 2, current displayed accuracy 1%, current displayed mastery 1%, and the separate large historical best completion percentage 92.7% (meaning manually clarified by the tester). Preserve these as separate fields. The screenshot does not establish a native memory source for mastery or historical best completion. The 92.7% must not be used as this attempt's measured accuracy, mastery, or completion eligibility.

Attempt 1 started eligible at uptime_ms=530363750. The trace includes an ordinary pause at chart position 8.561000 seconds and native Resume at 530374296, returning to 7.867000 while retaining eligibility and active_ms=4268. No native Restart or RR invalidation occurred. Gameplay naturally transitioned to `LearnASong_SongReview` at 530405687, logging `ended reason=review_observed`, eligible=1, active_ms=34659, with the last readable chart position 38.125999 seconds. The prior gameplay samples and initial review snapshot both held final counters of 2 hits, 135 misses, total 137. Computed hit/(hit+miss) accuracy is approximately 1.459854%, consistent with the screenshot's whole-percent 1% but insufficient to determine the game's general rounding rule or prove equivalent denominators for all content/difficulty conditions.

By the next emitted review record 1,003 ms later, chart time, grey boundary, and note data were unavailable. Earlier evidence and the sampling cadence mean the actual lifetime may be shorter than that interval. Review remained visible until return to Song Options at 530426531, about 20.844 seconds after its first observation. Active time remained frozen at 34659 through review and later menus. Chart endpoint is an observed final position, not yet an independently read total duration. Active time remains the documented conservative advancing-clock estimate, not an assertion that a 38-second chart must yield 38 seconds of credited wall time.

**Completion signal assessment.** The eligible full-song gameplay-to-review transition now has a directly observed natural-finish example on this song and the earlier official Splashh run. Previously tested Exit Song paths returned to options without review. This supports a future completion candidate based on review arrival tied to an open eligible attempt; it does not establish every menu route, song, failure mode, or executable variant. The current code only records review_observed, not a durable result/completion object or AP check. A minimal next implementation should capture a single final diagnostic result per attempt on review entry, retain the last valid counters with timestamp/source/freshness across object teardown, and distinguish eligible completion candidates from invalidated RR attempts and ordinary exits. Keep measured accuracy separate from mastery and historical best completion; those sources remain unverified. No new hook appears necessary for this next diagnostic increment. No gameplay source, build, deployment, or dependency was changed during this analysis; only the completed evidence archive and roadmap were updated.

### Retained diagnostic result prepared — November 28, 2026

The developer explicitly authorized retaining diagnostic completion summaries and final counters, reserving DLL rebuild, deployment, and runtime testing for themselves. **Source-confirmed implementation; full DLL build/runtime-unverified.** `GameplayTelemetryResult.hpp` adds a game-independent collector driven by the existing attempt tracker's transition events on the framework thread. It emits one `[TelemetryResult] result_schema=1` record when an open tracked attempt ends with `review_observed`. Eligible attempts are labeled completion_candidate=1; RR-invalidated/otherwise ineligible attempts are retained with completion_candidate=0 and their invalidation reason. Exit Song, Restart, repeated review samples, and observer shutdown do not themselves create completion summaries. No AP checks are emitted and this remains an observational completion candidate, not a universal proof of natural completion.

The result retains attempt ID, eligibility/reason, active_ms, capture time, cached preview event candidate, and last valid arrangement-ID candidate. The note reader now returns validated hit/miss counts as structured data in addition to the existing raw snapshot fields. Reads occur before transition logging to reduce exposure to the short review-object lifetime. The collector prefers a valid live review sample, otherwise uses the latest valid sample from the same attempt, with original elapsed sample time, source menu context (gameplay/pause/RR/review), age at capture, and a cached-fallback flag. A readable review sample whose total regresses below the last intact sample is flagged and falls back to that sample. Negative counters are rejected. All per-attempt counter/identity caches reset on a new launch or native Restart, preventing prior-attempt leakage.

Raw counters are retained even when stale. The diagnostic marks counter data stale if its age at capture exceeds 1,000 ms or its age cannot be established, and withholds computed accuracy in that case. Zero judged notes also produce accuracy=unavailable, never a synthetic 100%. Fresh nonzero counters compute hits/(hits+misses)*100 in double precision. accuracy_usable additionally requires attempt eligibility. The 1,000-ms freshness cutoff is a diagnostic policy requiring runtime assessment, not an engine-derived constant. mastery_percent and historical_best_percent remain explicitly unavailable. Counts from RR-ineligible attempts remain diagnostic data and must not be interpreted as a valid whole-song performance.

The latest summary is owned in memory, immutable after capture, and retained through counter teardown, review, menus, and subsequent attempts until replaced by the next review result or reset when the observer is enabled. It is not a persistent history beyond debug logs. Counter age/status describe freshness at capture rather than aging a frozen result during later menus. Snapshot references (`retained_result_attempt_id`, `retained_result_completion_candidate`, `retained_result_counters_status`) allow checking retention while raw notes_status becomes unavailable. The full result record is logged only once per review-ended attempt. Identity fields remain candidates: the arrangement has passed the existing 32-hex check, but no new label mapping, metadata parser, or identity guarantee was introduced.

Startup now logs marker_schema=6, attempt_schema=2, result_schema=1. The existing three native hooks, offsets, RR invalidation and time policies are unchanged. The new header was added once to the DLL project and `Mods\Headers` filter; no new translation unit or dependency was introduced. **Successful local non-game tests:** the combined standalone attempt/result tests compiled with existing VS 2022 v143 Win32 `/std:c++20 /EHsc /W4 /WX` and reported `GameplayTelemetryAttemptTests and result tests passed`. New scenarios cover live review preference, final accuracy, identity retention, fallback source/age, counter teardown, duplicate suppression, prior result surviving a subsequent launch, next-result replacement, regressed review counters, stale/negative/missing/zero counters, Exit Song exclusion, new-attempt/Restart cache isolation, and ineligible RR review results. Project/filter XML and membership checks plus whitespace checks passed. Test outputs remain in the previously recorded temporary test directory outside source. No full DLL build, deployment, game launch, new dependency, or framework change was performed by the agent.

Next runtime test should use the short South Park Theme by Primus for three attempts: (1) natural completion with 15 seconds at review and a screenshot; (2) launch again, play briefly, Exit Song back to options without finishing; (3) launch again, open RR settings, start Practice Section, use traditional RR pause / Resume Song, and let the song finish, then wait 15 seconds at review and take a screenshot. Expected output is exactly two result records, the first eligible and the third ineligible due to RR, with no result for the aborted middle attempt. Raw counters may disappear in review, while the retained result reference/status must remain. Return to main menu and close before analysis. This exercises lifecycle separation and in-game retention; the fallback and stale-data paths may still need targeted validation if live review counters remain readable on both completions.

### Retained result runtime validation — November 28, 2026

**Runtime-verified for the developer's three-attempt South Park Theme by Primus test.** The developer supplied two screenshots and explicitly identified the first as normal completion and the second as the RR attempt, then separately confirmed closing Rocksmith. A preliminary log snapshot was taken while the game remained open; the archive was refreshed after closure, growing from 392 to 425 lines. Final archive is `telemetry-tests/2026-11-28-retained-results/RSMods_debug.txt` (210,154 bytes), with `normal-completion.png` and `rr-completion.png`. Installed Debug DLL SHA-256 was `ddcf56bbca37f9a8d058ea1b6b44fdd69da9e922ae8a2c457199298a866b16b2`, based on `ac744d4d2c750ab0cb052eb2b9f5b0a39182d13a` plus local uncommitted diagnostics. Executable SHA-256 remained `0d42e2ff3c7af6843ecb81259cc64f1ddefa1397b7ce53fdfc0a05d0b61a0dc3`. Latest completed local backup was `backups/rsmods-20261128-230420-dqcFyW/`; no independent deployment-transcript association was captured. Startup reports marker_schema=6, attempt_schema=2, result_schema=1 and all three observer installs. No telemetry fault/dropped record appeared. Existing Crowd Control, audio-object query, and tuning error categories recurred.

| Attempt | Observed result |
|---|---|
| 1: normal finish | Exactly one result at uptime_ms=531185062, completion_candidate=1, active_ms=33912, 0 hits / 137 misses / total 137, accuracy_percent=0, accuracy_usable=1. |
| 2: Exit Song | Attempt closed with reason=left_song, active_ms=8788. No result record was emitted. The prior result remained referenced as attempt 1 rather than being reassigned to attempt 2. |
| 3: RR then finish | Invalidated when RR settings opened at 531253125; active_ms froze at 3514. Exactly one review result at 531292546, completion_candidate=0, invalid_reason=riff_repeater_opened, 0 hits / 22 misses / total 22, accuracy_percent=0, accuracy_usable=0. |

Both results used valid live review counters with counters_source=review, counters_age_ms=0, counters_from_cache=0, and review_counters_regressed=0. Live note objects became unavailable approximately one second later in the emitted snapshots, while retained_result_counters_status stayed available with the correct result/eligibility reference through review, subsequent menus, and later attempts. Attempt 1 returned from review to options about 20.844 seconds after capture, and attempt 3 after about 21.094 seconds, without duplicate result emission. The final closed log contains exactly two result records, matching the normal/abandoned/RR-invalidated sequence. This validates in-game owned-summary retention after live object teardown and separation across attempts. Fallback, stale, negative, and regressed-review paths remain covered by non-game tests rather than exercised by this runtime run.

Both screenshots show Lead, 0% accuracy, 0% mastery, longest streak 0, displayed length 0:38, and historical best completion 92.7%. Computed current accuracy of 0% agrees with both screenshots. The differing totals (137 for the full song, 22 after RR) reinforce that an RR result cannot be used as a whole-song performance even when the displayed percentage matches. The live arrangement candidate was `86B6B5773BD33AB14A73C584C1A320CA` on both results, giving a tester-screenshot-correlated Lead observation for this song, but not yet a manifest join or a general mapping for arrangement variants. Mastery and historical best still have no validated memory reader.

The retained diagnostic result increment passes this runtime sequence. Combined with prior runs, ordinary pause/Resume, native Restart, fresh direct launch, RR invalidation persistence, Exit Song exclusion, natural review arrival, final-counter capture, and post-teardown retention now have runtime evidence on the tested executable/configuration. This is not an AP check implementation or a blanket compatibility claim. No source change, build, deployment, dependency, branch, or commit was made during this analysis. The completed evidence archive and roadmap were updated. The next focused investigation can join the existing song/arrangement candidates to installed catalog metadata, retaining priority on necessary telemetry; displayed mastery/score and exact independent duration remain separate unverified signals.

### Song/arrangement catalog investigation — November 30, 2026

**Source-confirmed installed metadata, correlated with previously runtime-observed IDs.** Read-only PowerShell reflection used the already bundled `RSMods/GUI/Lib/Rocksmith2014PsarcLib.dll` and `Newtonsoft.Json.dll`, following the existing `GUI/SongManager.cs` `ExtractArrangementManifests()` path. No package installation, game launch, rebuild, deployment, game asset modification, or source implementation was performed. Derived metadata and provenance were saved to `telemetry-tests/2026-11-30-catalog-investigation/catalog-evidence.json`. The artifact contains parser SHA-256, archive paths/SHA-256/sizes/package-author metadata, 291 arrangement records, and the three live-ID matches. Sources were `songs.psarc` (278 records), `dlc/skid18an_p.psarc` (6), `dlc/primsout_p.psarc` (4), and `dlc/Primus_John the Fisherman_BLV_p.psarc` (3). All sampled PersistentID values were 32-hex and unique within this sample; this does not establish collision freedom across the whole installed catalog.

| Previously observed live ID | Manifest match | Route | Song key / event | Manifest SongLength |
|---|---|---|---|---|
| B91F03722071A0312DFC118F9DDDF919 | Skid Row / 18 And Life / Lead | RouteMask=1, PathLead=1 | Skid18an / Play_Skid18an | 241.633 seconds |
| 86B6B5773BD33AB14A73C584C1A320CA | Primus / South Park Theme / Lead | RouteMask=1, PathLead=1 | PrimSout / Play_PrimSout | 38.127 seconds |
| 78D272964E31BB344FC4D1C65BAFA0D2 | Splashh / All I Wanna Do / raw ArrangementName=Combo | RouteMask=1, PathLead=1 | AllIWannaDo / Play_AllIWannaDo | 219.559 seconds |

The live memory value joins directly to manifest Attributes.PersistentID; the preview candidate also corresponds to manifest SongEvent plus `_Preview` for all three matched songs. The South Park Lead match is additionally corroborated by results screenshots. SongLength=38.127 closely agrees with the previously observed natural endpoint 38.125999 seconds, supporting seconds as the duration unit for this sample. SongOffset is separate (these three have -10); it must not be subtracted from SongLength or treated as an active-time adjustment without separate validation. Metadata duration is now obtainable independently of a playing timer, but no catalog-duration field has yet been wired into native snapshots or timing checks.

**Route semantics and variants.** The existing GUI model documents ArrangementType 0=Lead, 1=Rhythm, 2=Combo, 3=Bass. However raw Combo arrangements in the sample can have RouteMask 1 with PathLead=1 or RouteMask 2 with PathRhythm=1. Splashh has separate primary Combo entries in those two routes; its primary Lead-route entry has SongPartition=2. Therefore display/path classification should retain ArrangementName/Type plus RouteMask and PathLead/PathRhythm/PathBass instead of deriving the route from ArrangementName/Type alone. The inspected route masks agree with bits 1=Lead, 2=Rhythm, 4=Bass. Four internal test charts use mask 7 with all path flags set, so combined/unknown masks must not be forced into one route.

Represent and BonusArr are available independently. Skid Row includes primary Lead, alternate Lead (Represent=0), primary Rhythm, alternate Rhythm, and Bass, all with distinct PersistentIDs. Its alternate Lead ID is `3EE855156A920C4848B3062D2EA4779B`; primary Rhythm is `D26704F50910D40AF7CD502AF1B7CAEE`; alternate Rhythm is `21F0B5A55147D2C3939AABE219283174`; Bass is `D08E9B339BE1B9CFC9C47F924899E9EC`. The base catalog has BonusArr=1 examples for Paint It, Black and Knights of Cydonia, both also Represent=0. The GUI's current `if Represent==0 ... else if BonusArr==1` formatting consequently suppresses the Bonus label for those entries; retain both raw flags in a future catalog rather than adopting that precedence as a verified game rule.

Exact UI numbering remains **unverified**. ArrangementSort is zero on the inspected primary/alternate/bonus examples; SongPartition differs by content convention, and the inspected community-authored file uses partition 0 for primary instrument arrangements. FullName can end in `_Combo2` even for Splashh's primary Lead route. None is a proven universal display ordinal. Use PersistentID as the distinct arrangement key and retain raw flags/partition/sort/FullName. Treat any friendly numbered label as provisional until the tester compares the selection UI to switched live IDs. Do not collapse alternate/bonus variants by song key or route.

The sample includes 65 vocal records and seven non-shipping records, including explicitly named internal RS2 test charts. Vocals can have a 32-hex ID and ArrangementType=0 despite lacking playable instrument metadata and having SongLength=0, so type=0 or valid ID alone does not establish Lead. Shipping=false flags identify internal examples here; raw property presence/default behavior in arbitrary CDLC still requires care before treating missing/default values as an absolute exclusion. A production catalog should distinguish supported playable routes, vocals, internal/unavailable entries, missing metadata, and duplicate/ambiguous IDs. Future arrangement selection/unlocks should use eligible playable identities, not every manifest object indiscriminately; the earlier all-arrangements requirement was withdrawn December 13, 2026.

**Correction to earlier CDLC coverage terminology.** `songs.psarc`, `skid18an_p.psarc`, and `primsout_p.psarc` all report PackageAuthor=Ubisoft. Historical test sections called Skid Row CDLC based on the developer's description. Installed package metadata now suggests those tested files are Ubisoft packages; author strings are metadata rather than cryptographic provenance, but those runs must not be counted as confirmed CDLC runtime coverage. Preserve the historical observations while qualifying their content-origin claim. The inspected `Primus_John the Fisherman_BLV_p.psarc` reports author ` rummhamm87`, song key PrimusJohnFish, event Play_PrimusJohnFish, length 220.976 seconds, and playable Lead/Bass plus Vocals. Lead ID is `D8FCE7DF920745D982244496D2BE0439`; Bass is `33C0626945CB47F09353D148F3557529`. Its manifests were read successfully, but its live telemetry has not been tested.

**Minimal integration direction.** Keep the existing bounded native ID observation and resolve PersistentID against an external, locally generated catalog. Reuse the installed parser for a standalone diagnostic export; keep archive enumeration/decryption outside native game hooks and framework ticks. The export should retain raw source metadata and provenance, plus a bounded lookup schema covering PersistentID, song key/event/title/artist, route flags, variant flags, duration, and package identity. No new native hook, memory offset, or dependency is needed for the observed mapping. Existing native `Lib/Json/json.hpp` is available if a later explicitly authorized diagnostic needs to read a small exported JSON map once, but the preferred eventual client/catalog resolution remains outside the DLL. Missing IDs or collisions must be explicit unresolved/ambiguous results rather than guessed labels or first-match selection. This investigation artifact is evidence, not a production exporter or a deployed catalog integration.

Next runtime validation can use the unchanged installed diagnostic: open 18 And Life in primary Lead, alternate Lead if exposed by the selection UI, primary Rhythm, and Bass; allow about ten seconds of gameplay per selection then Exit Song, recording the exact alternate/numbered UI label. Then open the community-authored John the Fisherman package in Lead and Bass with the same short observations. No completion, note playing, rebuild, or deployment is needed for this identity test. Return to main menu and close before log analysis. This will validate part switching, the alternate-ID mapping, and an independently metadata-identified community package. Exact numbering/bonus UI behavior and full-catalog duplicate handling remain later validation work. The roadmap and derived evidence are the only workspace writes for this investigation.

### Arrangement switching runtime validation — November 30, 2026

**Runtime-verified live ID/manifest joins with arrangement labels manually confirmed by the developer.** The developer reported completing 18 and Life in Lead, Alternate Lead, Rhythm, Alternate Rhythm, and Bass, and John the Fisherman in Lead and Bass. A read-only process check found zero Rocksmith2014 processes before archiving. Completed log is `telemetry-tests/2026-11-30-arrangement-switching/RSMods_debug.txt` (343,621 bytes), with derived `arrangement-matches.json` joining all seven observed IDs to the earlier catalog evidence. Installed DLL SHA-256 remained `ddcf56bbca37f9a8d058ea1b6b44fdd69da9e922ae8a2c457199298a866b16b2`; executable SHA-256 remained `0d42e2ff3c7af6843ecb81259cc64f1ddefa1397b7ce53fdfc0a05d0b61a0dc3`. Baseline remained `ac744d4d2c750ab0cb052eb2b9f5b0a39182d13a` with local uncommitted diagnostics, marker_schema=6/attempt_schema=2/result_schema=1. No new build or deployment was needed; deployment provenance remains the retained-result build recorded earlier. All three observers installed. No telemetry fault/dropped record or attempt invalidation appeared. Existing Crowd Control, audio-object lookup, and tuning error categories recurred.

| Attempt | Tester-confirmed part | Live ID / manifest PersistentID | RouteMask / Represent |
|---|---|---|---|
| 1 | 18 and Life / Lead | B91F03722071A0312DFC118F9DDDF919 | 1 / 1 |
| 2 | 18 and Life / Alternate Lead | 3EE855156A920C4848B3062D2EA4779B | 1 / 0 |
| 3 | 18 and Life / Rhythm | D26704F50910D40AF7CD502AF1B7CAEE | 2 / 1 |
| 4 | 18 and Life / Alternate Rhythm | 21F0B5A55147D2C3939AABE219283174 | 2 / 0 |
| 5 | 18 and Life / Bass | D08E9B339BE1B9CFC9C47F924899E9EC | 4 / 1 |
| 6 | John the Fisherman / Lead | D8FCE7DF920745D982244496D2BE0439 | 1 / 1 |
| 7 | John the Fisherman / Bass | 33C0626945CB47F09353D148F3557529 | 4 / 1 |

Every observed ID had exactly one match in the inspected metadata sample. All seven attempts started eligible with new IDs and closed via Exit Song, producing zero result summaries, consistent with these being short identity observations rather than natural finishes. Part changes therefore select distinct live PersistentIDs, including both alternates. This supports the proposed per-arrangement location identity without inferring it from route alone. The first five join to the Ubisoft-authored Skid Row package; the final two join to the inspected community-authored `Primus_John the Fisherman_BLV_p.psarc` (PackageAuthor ` rummhamm87`, song key PrimusJohnFish). This establishes live arrangement-ID readability and observed attempt lifecycle on that community package. It does not establish its natural-completion, RR, accuracy, or duration behavior through a full performance.

The tester's confirmed labels correlate Represent=0 with Alternate for both Skid Row guitar routes and Represent=1 with their primary routes; all seven have BonusArr=0. Numbered variants, bonus-label precedence, multiple community package conventions, and full-catalog collision resolution remain unverified. Existing raw ArrangementType/Name/RouteMask/Path flags, PersistentID and manifest duration are sufficient for a future external resolver to attach known song/part metadata without new native hooks. A minimal next implementation can export a local metadata catalog and resolve the already logged IDs, preserving explicit unresolved/ambiguous status and per-arrangement identity, before any AP generation options or additional native telemetry work.

Only the log archive, derived join evidence, and roadmap were written during this analysis. No gameplay source, dependency, build, deployment, branch, or commit was changed. The arrangement-switching diagnostic passes this seven-part sequence.

### External catalog/export and resolver prototype — November 30, 2026

The developer authorized proceeding after the discussion placing catalog resolution in the external client and declared-catalog input in generation. **Source-confirmed implementation and successful local non-game runs.** New files in the Archipelago checkout are `ExportRocksmithCatalog.ps1`, `RocksmithCatalog.py`, and `test/rocksmith/test_catalog.py`. No APWorld is registered and no game/server client is launched. This is a reusable catalog/identity foundation for those later components, not a networked Archipelago integration. Both repository statuses were checked independently before changes. Archipelago HEAD remains `8d0b7201c87e333c65cd8d8fe0a1dc69db50cc47`; existing RSMods diagnostic modifications were left untouched. No dependency installation, DLL build, deployment, commit, branch operation, or server connection occurred.

The PowerShell 7 exporter uses the GUI-bundled parser and Newtonsoft assembly from the sibling RSMods checkout, with an explicit ParserDirectory override. It opens PSARC files read-only, inflates manifest JSON into memory through the existing library, and exports only selected metadata fields rather than charts/audio/assets. Reading raw JSON rather than default-filled model properties preserves absent fields as null, including missing Shipping or variant flags on custom content. The default scan is songs.psarc plus recursively discovered PC *_p.psarc files under dlc. A selected-archive list supports focused diagnostics. IDs must be 32-hex and agree with their manifest entry key. The export records parser hash, archive paths, sizes, timestamps, author metadata, optional archive hashes, and scan errors. Output is a versioned UTF-8 JSON file written via a temporary sibling file and rename, outside the game directory; an existing file requires the explicit Overwrite switch. Optional HashArchives is read-only but adds the cost of hashing source archives.

The Python module uses only the standard library and imports neither worlds nor CommonClient. It validates schema/types/finite duration, normalizes exact 32-hex IDs to uppercase, indexes PersistentID, and resolves against one unique supported entry. Unknown IDs remain unresolved, invalid strings remain invalid_id, duplicate IDs are ambiguous, and incomplete scans produce incomplete_catalog rather than claiming a unique match. Vocals, explicit non-shipping content, missing song metadata, and conflicting/unsupported route masks are retained with unsupported reasons. Missing optional metadata stays unknown. RouteMask and consistent Path flags determine Lead/Rhythm/Bass, including raw Combo entries. Raw Represent and BonusArr are preserved; variant labels are derived manifest interpretations, and numbered_label remains null rather than guessing a UI ordinal. This metadata classification is not a runtime accessibility or entitlement check and does not allocate AP IDs, select seed options, modify attempts, or award checks.

**Verified local artifacts, kept outside both repositories:**

| Artifact under catalog-tests/2026-11-30/ | Observation |
|---|---|
| sample-catalog.json | Four-archive hashed export, 291 records, 219 supported instrument records and 72 unsupported records. |
| installed-catalog.json | Full scan of 1,707 archives (base plus 1,706 PC DLC/CDLC archives), 7,677 records and unique IDs, complete=true, zero source scan errors. File size 5,497,962 bytes. Archive hashing was not enabled for this full scan; sizes/timestamps and parser hash are recorded. |
| verification.json | Resolves all seven IDs from the archived arrangement-switching test and asserts song key, route mask, and Represent match the previously inspected manifests. |
| incomplete-catalog.json and corrupt-game/songs.psarc | A synthetic invalid archive generated complete=false and exporter exit code 2; the resolver refused resolution from that incomplete catalog. This synthetic file is outside the actual game installation. |

The full scan resolved 5,869 supported instrument records: 2,174 Lead, 1,796 Rhythm, and 1,899 Bass. The remaining 1,808 records correspond to the observed 1,800 vocal and eight non-shipping entries. No PersistentID collisions were present in this installation snapshot; collision behavior was exercised in unit tests. These are installed metadata counts, not a promise that every record is selectable under the user's current game/profile setup. The seven previously runtime-tested IDs all resolve automatically, including Skid Row alternate Lead/Rhythm and community-authored John the Fisherman Lead/Bass. No new gameplay run was needed.

**Tests and environment.** The sandbox blocked the virtual environment's base interpreter, so the already configured Python 3.13.17 environment was used through approved outside-sandbox execution. The required pytest invocation was attempted but failed with `No module named pytest`. No dependency was added. The same standard-library unittest cases then passed with `python -m unittest discover -s test/rocksmith -p test_catalog.py -v` (11 tests). Cases cover exact/invalid/missing IDs, case normalization, duplicate ambiguity, route/Combo classification, distinct alternates, raw bonus/Represent preservation, missing fields, unsupported content, incomplete scans, invalid schema/flags/numbers including overflow, UTF-8/BOM/Unicode, file loading, and CLI exit codes. The full exported catalog was validated by the CLI and the seven archived IDs were asserted by a local verification run. Corrupt-archive behavior, atomic output path success, overwrite rejection with preserved file hash, PowerShell parsing, and source whitespace checks passed. The Archipelago framework test suite was not run because framework code was unchanged.

From Archipelago/ in PowerShell 7, inspect the already generated full catalog with:

```powershell
.\.venv\Scripts\python.exe RocksmithCatalog.py summary ../catalog-tests/2026-11-30/installed-catalog.json
.\.venv\Scripts\python.exe RocksmithCatalog.py resolve ../catalog-tests/2026-11-30/installed-catalog.json 3EE855156A920C4848B3062D2EA4779B
.\.venv\Scripts\python.exe -m unittest discover -s test/rocksmith -p test_catalog.py -v
```

To create a new catalog at a separate output path (or add `-Overwrite` when deliberately refreshing an existing export):

```powershell
pwsh -File ./ExportRocksmithCatalog.ps1 -GameDirectory '$GAME_DIR' -OutputPath '../catalog-tests/local-catalog.json'
```

At this milestone, the catalog was an explicit local snapshot and the next integration step was read-only local IPC. The current plan for incremental refresh, stable AP location IDs, first-join assignment, and standalone packaging is recorded in [Standalone APWorld and Rocksmith client](#standalone-apworld-and-rocksmith-client). The catalog prototype can run without a DLL rebuild or deployment.

### Read-only localhost TCP bridge prepared — November 30, 2026

The developer chose TCP and explicitly authorized implementing the read-only IPC bridge, reserving DLL rebuild, deployment, and gameplay testing for themselves. **Source-confirmed implementation; full DLL build/in-game behavior unverified.** `DLL/Mods/GameplayTelemetryBridge.hpp/.cpp` add an owned worker to the existing GameplayTelemetryMod lifecycle. `Archipelago/RocksmithTelemetry.py` is a standalone diagnostic receiver, optionally using RocksmithCatalog for external metadata enrichment. It does not connect to an Archipelago server, register an APWorld, send location checks, receive AP items, or mutate gameplay. The previously discussed cross-repository parser dependency remains accepted for this prototype; replacing it with a self-contained reader/licensing review is a packaging TODO. The receiver itself consumes the already exported JSON and does not invoke the exporter or load the RSMods parser.

**Transport/lifecycle.** The listener binds only AF_INET 127.0.0.1, default port 53513, with Windows exclusive-address use. Production port can be changed using the game process's inherited `RSMODS_TELEMETRY_PORT`; invalid values log a warning and use the default. Receiver `--port` must match. Start occurs from OnEnabled on the framework thread; it generates a new GUID session and creates one jthread. All WinSock startup, bind/listen, accept, recv/send/select, and cleanup happen on that worker. It never accesses game memory or dispatches framework/game commands. Framework ticks publish owned JSON snapshots/results into atomic immutable shared_ptr slots; no socket I/O or client waits occur in native game hooks or the publisher. Shared_ptr atomic operations may synchronize internally, but no shared lock is held across network operations. Snapshot publication follows the existing heartbeat/transition cadence; a loading snapshot is published before the normal game reader is ready.

Sockets are nonblocking and use a 50-ms select poll. Handshake, an outstanding write, and an unacknowledged result each have a five-second deadline. Stop requests worker cancellation and joins it; socket ownership remains entirely on the worker. OnDisabled and OnShutdown stop it idempotently. Registry ownership keeps construction outside loader-lock initialization. Bind/startup failures log status and leave the gameplay diagnostics active. Only one client is served at a time; extra queued connections do not displace the active receiver. No TLS, remote bind, gameplay control channel, or arbitrary request execution was introduced. The implementation uses existing vendored JSON and standard Windows WinSock/Ole32 libraries, not new third-party dependencies.

**Protocol 1.** Messages are UTF-8 newline-delimited JSON. Client first sends `{"type":"hello","protocol":1,"client":"rocksmith-diagnostic"}`. Server replies with hello containing a GUID session_id, read_only=true, result_capacity=256, last_event_id, acknowledged_through, and oldest_event_id; then it sends the current snapshot. Each envelope carries protocol and session_id. Snapshot frames carry snapshot_id and data containing menu/status, identity candidates, timers, RR state, hook availability, attempt state, note counters, and the retained result. Result frames carry event_id and a structured copy of the existing diagnostic completion summary, including its eligibility/counters/source/freshness and null mastery/historical-best fields. Incoming traffic is restricted to initial hello and `{"type":"ack","protocol":1,"session_id":"...","event_id":N}` for the fully transmitted outstanding result. Invalid protocol/JSON/session/ACK, oversize input, or any other message (including gameplay commands) disconnects that client. Main-thread inbox use is unnecessary for these ACKs because they change only transport receipt state.

Client input is limited to 4 KiB per line and server output to 64 KiB per line. Pending snapshots coalesce to the latest immutable frame. A session-local sequence indexes the latest 256 result frames in a bounded journal, including acknowledged frames until overwritten. Only one result is awaiting ACK at a time. After reconnect, unacknowledged retained events replay with the same session/event IDs; acknowledged results are not emitted again. If unacknowledged results have been overwritten, server emits an explicit gap interval before the next available event. The receiver also enforces contiguous IDs or a declared gap rather than accepting silent skips. This is bounded process/observer-session replay, not native disk persistence: exiting Rocksmith or disabling/re-enabling the observer ends that journal and creates a new session on restart. Previously committed receiver receipts remain on disk. The bridge does not guarantee delivery of a result generated while no receiver exists if the game exits before reconnecting.

**Receiver durability and operation.** The Python receiver uses only the standard library (asyncio/json/sqlite3) and the local catalog module. It connects only to 127.0.0.1 and retries after disconnect/startup refusal. Each result is transactionally committed with SQLite synchronous=FULL before an ACK is sent. Default store is `Archipelago/logs/rocksmith-ipc.sqlite3`, with primary key (session_id,event_id); identical replay is deduplicated, while reuse of an identity with different data is rejected. Gaps are also persisted. Snapshots, including their last_result field, are not independently recorded as new result receipts. The receiver prints diagnostic menu/attempt/time/RR status and optional catalog labels, plus full result records. It can be stopped with Ctrl+C and restarted with the same store. These receipts are diagnostic transport facts, not AP location checks or a future item's side-effect ledger.

**Local non-game verification passed.** The actual bridge implementation and `Mods/Tests/GameplayTelemetryBridgeHarness.cpp` compiled/linked as a standalone Win32 executable using existing VS 2022 v143 `/std:c++20 /EHsc /W4 /WX`. The test macro changes only platform/PCH/logger setup, not socket/journal logic. Modified production GameplayTelemetryMod.cpp and GameplayTelemetryBridge.cpp also passed Win32 `/Zs /Y-` syntax checks with the project's Debug defines and warnings-as-errors. No DLL was linked or copied. Test outputs/temporary command files are under `%TEMP%/rsmods-tcp-tests-7a3b7c4ca2e448a79e360e6e53efe2f3/`. New bridge source/header entries appear once in the DLL project/filter, with the same ../stdafx.h PCH override as existing telemetry sources. XML, membership, and whitespace checks passed.

The combined Python unittest suite passed 28 tests (11 catalog, eight receiver/protocol/storage, nine actual native transport tests) through the existing approved Python 3.13.17 environment, with no pytest installation. Tests cover fragmented framing, malformed/oversized input, version rejection, no-handshake timeout, gameplay-command rejection, wrong-session ACK, replay before ACK, suppression after ACK, occupied-port failure preserving the original listener, bounded overflow with gap notification, slow-reader shutdown, actual Python receiver storing/acknowledging native output, durable dedup after reopening the store, changed-payload rejection, storage failure before ACK, event-sequence gaps, distinct game sessions, and snapshots not creating result receipts. A strengthened wrong-ACK/replay test passed again individually. Existing standalone attempt/result policy tests also passed. Harness integration is enabled with `RSMODS_BRIDGE_TEST_EXE` pointing to the test executable; otherwise native test cases explicitly skip. The unmodified framework suite was not run. No game launch, deployment, dependency installation, commit, or branch operation was performed by the agent.

After the developer rebuilds and deploys, run from Archipelago/ in PowerShell and keep the terminal open:

```powershell
.\.venv\Scripts\python.exe -u RocksmithTelemetry.py --catalog ../catalog-tests/2026-11-30/installed-catalog.json | Tee-Object -FilePath logs/rocksmith-ipc-test.txt -Append
```

The terminal initially waiting/refused is expected if Rocksmith has not yet started. Expected native markers are marker_schema=7, tcp_protocol=1, and `[TelemetryTCP] listening address=127.0.0.1 port=53513`. Prototype runtime sequence: start receiver before the game; launch to main menu and verify snapshots; finish South Park Theme naturally with receiver connected; stop the receiver at Song Options; complete another attempt while receiver is offline and remain at review; restart the receiver and verify the second result is received; stop/restart once more while still at review and verify no repeated result receipt; then finish a third RR-invalidated attempt with receiver connected. Expect three distinct persisted results, two eligible and one ineligible, assuming those exact three attempts and no extra finishes. Close Rocksmith while receiver is connected, then stop receiver with Ctrl+C and report both closed before log/database archival. Keep the same SQLite store throughout. This tests live publisher integration, offline replay, deduplication, eligibility preservation, and normal shutdown, rather than Archipelago networking. All in-game TCP behavior remains pending that test.

### TCP bridge precompiled-header build correction — December 2, 2026

The developer's first DLL build reported C1020 unexpected #endif in GameplayTelemetryBridge.cpp. **Source-confirmed cause:** the production stdafx.h include sits inside the standalone/production conditional include block. MSVC /Yu resumes from the PCH include without the earlier conditional state, making the later #endif unmatched. Prior standalone compilation and /Y- syntax checks did not exercise this /Yu configuration.

**Corrected and locally compiled, DLL link/runtime still pending.** The bridge's single ClCompile project entry now sets PrecompiledHeader=NotUsing. The production branch still includes stdafx.h normally and the standalone harness keeps its minimal includes. The actual production source compiled successfully to a temporary Win32 object with the project Debug defines, /std:c++20 /EHsc /W4 /WX /O2 /GL /MTd and /Y-. The project XML override and whitespace checks passed. Temporary object/command are under the previously recorded rsmods-tcp-tests directory. The agent did not link the game DLL or deploy. The developer's command also contained `base ../deploy-rsmods.sh`; use `bash ../deploy-rsmods.sh` after a successful rebuild.

The current sequence remains TCP runtime validation first, then the developer creates and clones the standalone world repository, followed by populating the APWorld basics and migrating prototype components under the updated standalone/first-join design. No migration or remote repository operation was started while correcting this build configuration.

### TCP IPC runtime validation and migration gate — December 2, 2026

**Runtime-verified for the developer-confirmed South Park Theme TCP sequence.** The developer reported following the sequence exactly and explicitly confirmed both Rocksmith and the receiver were closed. A read-only process check found no Rocksmith2014 process. Archived evidence under `telemetry-tests/2026-12-02-tcp-bridge/` contains `RSMods_debug.txt` (210,944 bytes), `receiver.txt` (25,294 bytes), `receipts.sqlite3` (20,480 bytes), and derived `verification.json`. Installed Debug DLL SHA-256 was `db83ebefc5d6e724fcb6e425a5b0f5881a1bc1d120441c4ab009033f8b7231d9`; executable SHA-256 remained `0d42e2ff3c7af6843ecb81259cc64f1ddefa1397b7ce53fdfc0a05d0b61a0dc3`. RSMods HEAD remains `ac744d4d2c750ab0cb052eb2b9f5b0a39182d13a` with local diagnostics, and Archipelago HEAD remains `8d0b7201c87e333c65cd8d8fe0a1dc69db50cc47` with local catalog/receiver utilities. Latest completed deployment backup was `backups/rsmods-20261202-195210-sWaZE7/`; no independent deployment transcript association was captured during analysis. The successful runtime also demonstrates that the corrected project configuration produced a DLL the developer could load; the agent did not build or deploy it.

Native startup reports marker_schema=7, tcp_protocol=1, and listening on 127.0.0.1:53513 with session_id `1e855b9a-6560-4d05-9bef-d0d27989677a`. The receiver was started before the game, initially reported connection refusal, then connected with acknowledged=0 and received live loading/menu/gameplay snapshots. Reconnects reused this session with acknowledged=1 and then acknowledged=2. Exactly three result messages were printed, each new_receipt=true and catalog.status=resolved; no result was repeated at the deliberate extra receiver restart.

| Event / attempt | Native result | Durable receiver receipt |
|---|---|---|
| 1 / 1, live natural completion | Eligible; active_ms=34155; 0 hits, 137 misses, total 137 | One row, received UTC 2026-12-03T00:58:23.851028+00:00 (December 2 local time) |
| 2 / 2, completion while receiver offline | Eligible; active_ms=34165; 0 hits, 137 misses, total 137 | One row after reconnect, UTC 2026-12-03T00:59:36.745364+00:00 |
| 3 / 3, RR then natural finish | Ineligible from RR settings entry; active_ms frozen at 6279; 0 hits, 36 misses, total 36; accuracy_usable=false | One row, UTC 2026-12-03T01:00:33.072470+00:00 |

The second result was generated at native uptime_ms=181228812 while disconnected; the next connection occurred roughly 5.6 seconds later and delivered that event. After its ACK, a further restart began at acknowledged=2 and delivered neither event 1 nor event 2 again. All three payloads preserved the expected completion eligibility and current counters, and resolved the South Park Lead ID `86B6B5773BD33AB14A73C584C1A320CA` against the external catalog. The receiver transcript showed normal snapshots through exit to the main menu and a retryable WinError 64 connection loss when the game closed. This is observed connection termination, not a telemetry fault. A final graceful native stopped log was not present, so the standalone worker-stop test remains the direct evidence for orderly join behavior.

The archived SQLite database was opened with a read-only URI through the existing approved Python environment. `PRAGMA integrity_check` returned ok. Verification asserted exactly three rows, event IDs 1/2/3 in one session, eligibility true/true/false, and zero gap records. Native diagnostics reported no telemetry fault/dropped record; earlier Crowd Control/audio-object/tuning diagnostics remain outside this bridge's error classification. This validates the MVP transport with the tested game/build, not unbounded replay, offline delivery across game exit, other executable versions, or Archipelago network/check reporting.

**Migration gate reached.** The current TCP test passes. Follow the developer's specified order: they create the remote standalone world repository and clone it locally as a sibling checkout; then populate the minimal `rocksmith/` APWorld package, `archipelago.json`, fixed item/location definitions, options and basic generation tests. Migrate the catalog/client/scanner prototype components into that project while retaining the existing Archipelago checkout as the test/runtime environment and RSMods as the native source. Generation must follow the updated fixed-check/first-join assignment design, including exclusions and persistent per-slot mappings; do not revert to requiring a personal library scan during generation. No remote repository operation, clone, migration, gameplay source modification, dependency installation, build, deployment, branch change, or commit was performed during this analysis. Only the evidence archive and roadmap were updated.

Start with `RSMods/DLL/GameState.cpp`, `RSMods/DLL/SongTimer.cpp`, and the existing current-accuracy implementation. Trace where song identity, in-song state, timing, arrangements, accuracy, and results are read, and identify the thread and lifecycle phase for each signal. Begin with source inspection. When collecting runtime observations, use narrowly scoped diagnostic logging and record the baseline commit, tested DLL revision and hash, game executable hash, and observed transitions.

Use a normal playthrough, pause and resume, restart, Riff Repeater, an abort or failure, and a results screen to establish how the signals behave. In particular, determine when the timer advances, resets, or jumps before choosing how to count continuous active song time. Keep this phase observational. IPC, Archipelago client and APWorld work, gameplay changes, and song gating belong to later phases.

## Standalone APWorld scaffold — December 2, 2026

**Source-confirmed.** The developer created/cloned `Rocksmith2014-Archipelago/` from `https://github.com/ztap345/Rocksmith2014-Archipelago.git`. Its initial scaffold contains `rocksmith/` with a manifest, world, fixed item/location tables, options, regions and rules; an example YAML; ten unittest cases; development test/build/generate commands; README and Git ignores. It introduces no dependencies, changes no Archipelago core files, and leaves the existing catalog/TCP prototypes in place pending migration. The checkout is on unborn `main`; the initial commit has not been created.

**Provisional generation model.** `song_check_count` selects 1–50 generic completion checks, default ten. The first is available immediately; each received `Song Unlock` opens the next check in numeric order. The random pool contains N−1 unlocks. The final real, network-addressed check has a locked `Encore Clear` progression item, whose receipt satisfies the logical goal. `Practice Token` is repeatable filler for common options. This is a generation scaffold, not finalized balancing or native song-list gating. Experimental item IDs are `0x52530000`–`0x52530002`; locations are `0x52530101`–`0x52530132`. Tests found no collisions with the other locally loaded worlds; IDs are not globally reserved.

**Slot-data schema 1.** A per-player assignment seed is drawn once, and slot data exports ordered completion checks, stable location IDs, unlock counts, goal location ID, `rr_invalidates_attempt=true`, and exclusions. YAML `excluded_song_keys` uses exact case-sensitive song keys; `excluded_arrangement_ids` accepts 32 hexadecimal digits and normalizes uppercase. Generation checks syntax without opening a local catalog. Resolution, eligibility shortfalls, actual assignment and persistent mapping remain client work. No song metadata or archive path is required for generation.

**Runtime-verified locally, non-game.** Using the existing Archipelago Python 3.13.17 environment and framework revision `8d0b7201c87e333c65cd8d8fe0a1dc69db50cc47` (0.6.9), `tools/dev.py --archipelago ../Archipelago test` passed all ten tests. Coverage includes 1/10/50-check pool balance; restrictive fill and accessibility over three seeds; two-player fill; unlock and goal rules; fixed IDs; plain/stable slot data; per-player assignment seeds; exclusion syntax; bounds; and filler creation. The same ten tests passed in a fresh process with `--apworld dist/rocksmith.apworld`. Both loose source and the packaged archive generated the example YAML with seed 12345 through the real `Generate.main`/`Main.main` pipeline, producing `AP_13515657874892102023.zip` containing multidata and spoiler output. Outputs are ignored under `build/generation/` and `build/packaged-generation/`. No scanner or Rocksmith installation was used by the world.

The archive was created with container-format metadata supplied by APWorldContainer; the development helper loads it using AP's WorldSource/import mechanism without installing into the framework. `dist/rocksmith.apworld` SHA-256: `8e895e5e436ffb00f739aee73d95e38328a3a03ac67bddb3ca41884ac0282923`. Generated files and local IDE settings are excluded from the initial commit contents.

**Unverified/deferred.** Stock launcher installation, other core versions, server/client authentication, first-join persistence, gameplay-to-location reporting and goal status transmission. Next: review/commit the scaffold, migrate prototypes, then implement the external networked client and first-join mapping. No DLL rebuild or in-game test is required for this scaffold. No deployment, commit, push or branch change was performed by the agent.

## Pinned Archipelago development dependency — December 2, 2026

**Source-confirmed.** The developer committed the scaffold as `244ee04a97a80f8cdb944d885b756e97c20df1c3`. At their request, the standalone repository now declares its managed development dependency in `archipelago-dev.json`: upstream `ArchipelagoMW/Archipelago`, commit `8d0b7201c87e333c65cd8d8fe0a1dc69db50cc47`, source ZIP SHA-256 `7b33759842b1220d7c58fbeaf74f694e10becd96d6f071559f1c05c4b12ca21d`, and Python 3.13. The pinned source is downloaded and extracted rather than cloning or modifying a framework Git checkout. The source revision/archive are pinned; transitive Python dependencies still follow that revision's declared requirements, not a complete wheel lock.

`py -3.13 tools/dev.py setup` verifies the archive checksum, validates extraction paths, prepares `.dev/archipelago-<commit>/`, creates an isolated `.dev/venv/`, installs core/bundled-world requirements and ModuleUpdate's setuptools compatibility dependency, then runs `pip check`. Requirement files are installed separately under core constraints, as in ModuleUpdate, so hash mode in one world does not apply to unrelated requirements. Pip failures stop setup; readiness is written only after success and is tied to the pin. The default test/build/generate commands require that readiness and automatically relaunch in the managed interpreter. They do not download/install anything implicitly. `--archipelago` remains an explicit checkout override using the calling interpreter without enforcing the development pin. `.dev/` is ignored and excluded from the APWorld.

**Runtime-verified locally, non-game.** Downloaded the exact upstream source archive (22,675,306 bytes) and verified the recorded SHA-256. Managed setup from base Python 3.13.17 created a fresh virtual environment with `include-system-site-packages=false`, installed the declared requirements, and completed `pip check` with no broken requirements. Default `tools/dev.py test` passed 21 tests: the existing ten world tests plus eleven offline tests for pin validation, cache reuse, failed/corrupt downloads, extraction boundaries/symlinks, source reuse, stale readiness, interrupted installation, pip error propagation, and separate hashed-requirement installs. Default `build` produced `dist/rocksmith.apworld`; loading that archive with the default managed environment and generating seed 12345 produced `build/pinned-generation/AP_13515657874892102023.zip`. The explicit sibling checkout override also passed all 21 tests. The original framework checkout and virtual environment were not modified by managed setup.

**Deferred by explicit developer instruction.** GitHub Actions integration is a future task when ready: use the pinned dependency for tests, test-seed generation, and downloadable artifacts. No workflow was created. Cross-platform setup, fully locked transitive dependencies, stock launcher installation, and the networked client remain unverified or future work. No DLL rebuild, deployment, commit, push, or project branch change was performed by the agent.

**Commit follow-up.** On the developer's explicit request, committed the six pinned-environment source/documentation files as `af358368f5013f2323b7a0c98b356cb4990957a2` (`Pin Archipelago development environment`). Staged whitespace validation passed. The standalone working tree is clean and one commit ahead of recorded `origin/main`; no push was performed. The previously recorded 21-test, package, and seed-generation results apply to these changes.

## Catalog and diagnostic receiver migration — December 3, 2026

**Source-confirmed.** Moved `RocksmithCatalog.py`, `RocksmithTelemetry.py`, `ExportRocksmithCatalog.ps1`, and their two unittest modules from the Archipelago checkout into the standalone repository root and `tests/`. Verified the copied contents against the originals before removing the original untracked source files. The only changes inside the migrated Python implementations are introductory docstrings; the exporter and migrated tests are unchanged. Catalog schema 1, TCP protocol 1, result receipt schema, ACK ordering, and bounded native replay semantics are preserved. `tools/dev.py` puts the standalone repository on the import path ahead of an explicit framework override so local prototype imports cannot resolve to obsolete sibling copies. The framework working tree is now clean; no tracked framework source was changed.

The modules remain outside `rocksmith/` and the APWorld archive. Their commands run with ordinary Python 3.13 and standard-library dependencies. The exporter retains PowerShell 7 and the sibling `../RSMods/GUI/Lib` parser dependency, configurable with `-ParserDirectory`; redistribution and a self-contained scanner remain TODOs. Incremental caching was not added. Runtime catalogs and receipt databases were not moved: the receiver's path-relative default now points to the standalone repository's `logs/rocksmith-ipc.sqlite3`, and `--event-store` can reuse an existing database. `logs/` and `local-data/` are ignored. README documents commands, dependency boundaries, retained limitations and native-test prerequisites. GitHub Actions remains explicitly deferred.

**Runtime-verified locally, non-game.** With Python 3.13.17 and the pinned managed Archipelago environment, the complete suite passed all 49 tests with no skips: ten world tests, eleven environment tests, eleven migrated catalog tests, eight migrated receiver/protocol/store tests, and nine actual native transport tests. Set `RSMODS_BRIDGE_TEST_EXE` to the existing standalone `TelemetryBridgeHarness.exe` under `%TEMP%/rsmods-tcp-tests-7a3b7c4ca2e448a79e360e6e53efe2f3/`; executable SHA-256 `5ce31d29a77464267d7b73cd615047a5acfe306562e6bc615664ed58471dd10a`. The harness does not load Rocksmith. Without this optional executable, the nine native tests explicitly skip.

The migrated exporter read `songs.psarc` from the existing game installation without launching/modifying the game and wrote `build/migration-tests/base-catalog.json`: complete=true, 278 distinct entries, 209 resolved instrument arrangements (75 Lead, 67 Rhythm, 67 Bass), and 69 unsupported entries. The migrated resolver CLI produced that summary with plain base Python; the receiver's CLI help also worked without Archipelago imports. The package build passed. An isolated directory containing only the development helper files, built `rocksmith.apworld`, and example YAML generated seed 12345 successfully using the pinned framework environment: `build/migration-tests/generator-only/output/AP_13515657874892102023.zip`. That directory contains no catalog, exporter, receiver, parser DLLs or game installation, confirming generation independence. Validation outputs stay ignored under `build/`.

**Ready for review/commit.** No new dependency, native source change, DLL rebuild, game launch, deployment, commit, push or branch change was performed. The networked CommonClient integration, first-join assignment, persistent mapping and actual AP location reporting remain next. Existing in-game behavior was not re-tested during this migration; the prior recorded runtime evidence and the native harness tests are its relevant bridge baseline.

## Planned user interfaces — December 3, 2026

**Requested future task; not implemented.** Add an enable/disable control for the Archipelago gameplay telemetry mod in the RSMods launcher/configuration GUI. Persist it through the existing settings mechanism and connect it to the mod's existing enable/disable lifecycle. **Source-confirmed:** GameplayTelemetryMod already implements IsEnabled, OnEnabled and shutdown/disable handling, and the framework owns enable transitions. GUI wiring and the exact configuration field still need investigation; live changes versus restart-required behavior must be explicit and validated. Disabling telemetry must leave the external client visibly disconnected/waiting and must not grant gameplay credit for an unobserved interval. Default behavior and any treatment of an in-progress attempt should be settled during implementation. Schedule this with functional UI work before wider player testing; it is independent of the optional in-game objective overlay. No native or GUI implementation was changed when recording this task.

**Proposed alongside the toggle.** A configurable telemetry TCP port, default 53513, in RSMods settings and the external client; keep the address loopback-only. Distinguish it from the AP server port, validate the port range, expose bind/connection errors and specify restart requirements. This setting has not been implemented.

## Archipelago client connection and basic UI — December 3, 2026

**Source-confirmed.** Added external `RocksmithClient.py` and `RocksmithClientUI.py`, based on the pinned framework's CommonContext, ClientCommandProcessor and GameManager. The developer explicitly requested the standard AP built-in terminal prompts for slot name/password, citing the SC2 and Sly 2 clients they use. The final UI therefore has the inherited server bar/connect controls, AP terminal/logs/hints, and a connection/progress status panel; it has no dedicated credential fields. Optional CLI credentials remain available. Authentication uses the existing CommonClient helpers, including password retry. Disconnect/shutdown release pending prompts before waiting on the server task.

The client requests schema-1 slot data and all local/remote/start items (`items_handling=0b111`). It validates the generated check definitions, goal, assignment seed, exclusions and RR policy; incompatible data disables progress display. Song Unlock counts are derived from CommonClient's synchronized indexed history instead of incrementing per received packet. Generic availability is capped at the slot's check count. Disconnected progress is cleared and restored from the server after reconnect. **Source-confirmed protocol detail:** this core omits ReceivedItems when the history is empty, including on Sync. A read-only slot-data Get round trip after Connected lets an empty fresh slot become ready after the initial item stream without time-based assumptions.

Added `tools/dev.py client` and a `server` command forwarding to stock MultiServer, using the existing managed environment. README includes the developer's local test commands and expected counts, reconnect/restart behavior, password retry and incorrect-slot cases. Client implementation remains outside the APWorld package; no new dependencies or native modifications were introduced. Arrangement assignment, scanner controls, live telemetry ingestion into this client, location checks and goal status reporting are explicitly not connected yet. Receiving Encore Clear alone does not send a goal status in this phase.

**Runtime-verified locally, non-game.** With Python 3.13.17 and pinned AP 0.6.9, all 66 tests passed with no skips: the previous 49 (including nine native transport tests) plus 17 client tests. Ten integration tests use the actual MultiServer WebSocket handler and CommonClient, a freshly generated example seed and disposable localhost ports. They cover valid authentication/slot data/items, empty history, Sync without duplicate unlocks, automatic reconnect, fresh-client history restoration, password/slot prompts, wrong-password retry, wrong-slot refusal, unsupported schemas, and disconnect/shutdown while a prompt is pending. State/validation tests cover corrupt schema/checks, address validation, indexed replay/gaps, unsupported item IDs, and preventing goal/check side effects.

The actual `dev.py server` and `client --nogui` commands were also launched as subprocesses against a disposable localhost server: a server `/send RocksmithPlayer Song Unlock` produced one unlock and 2/10 generic availability; `/status` and `/exit` worked and both processes exited successfully. Logs are under ignored `build/client-entrypoint-smoke/`. The final Kivy GUI was opened, its standard terminal input handoff and connect dispatch exercised, its screenshot visually inspected, and clean shutdown verified. Evidence screenshot: `build/client-ui-smoke0002.png`; scratch smoke scripts are ignored build artifacts. The independent APWorld package build passed again.

**Ready for developer local-server test, not an end-to-end gameplay test.** Public hosting/TLS, stock launcher registration/installation, same-save server restart through the GUI, and user manual UI behavior remain unverified. The full manual sequence is in `Rocksmith2014-Archipelago/README.md` under Local Archipelago client test. No RSMods rebuild/deployment, game launch, commit, push or branch change was performed.

**Runtime-verified by the developer's manual confirmation — December 3, 2026.** The developer reported following the short sequence exactly: generated the example seed, connected the graphical client to the local AP server, received one server-sent Song Unlock, observed one unlock and 2/10 generic checks unlocked, then disconnected/reconnected and observed the same counts. This confirms the tested UI/authentication, item delivery and reconnect behavior without duplicate unlocks. This entry records the tester's statement; logs were not independently collected or inspected for this manual run. The longer README scenarios (server restart, password retry and incorrect-slot UI behavior), public hosting and actual gameplay check reporting are not established by this confirmation. The connection milestone is ready to commit; persistent first-join arrangement assignment remains next.

**Commit follow-up.** At the developer's explicit request, committed the six client/UI source, test and documentation files as `cc0a93f72be6035d41a0798b631404a5dda9dbc1` (`Add Archipelago client connection and basic UI`). Staged whitespace validation passed; the prior 66-test run and developer manual connection confirmation apply. The standalone working tree is clean and one commit ahead of recorded `origin/main`. No push was performed.

## Persistent first-join arrangement assignment — December 3, 2026

**Source-confirmed.** Added standard-library `RocksmithAssignments.py` plus client integration, CLI catalog loading/reloading and a Songs tab. No generation import depends on the catalog or this module. First join loads an existing complete exported JSON catalog, applies exact song-key and normalized PersistentID exclusions, rejects unresolved ambiguity/insufficient pools, and ranks supported unique IDs with the versioned `sha256-v1` algorithm using the generated assignment seed. Selection ignores archive/export ordering and assigns one distinct arrangement per generic check. Multiple arrangements of one song are allowed. The current pool includes Lead/Rhythm/Bass and primary/alternate/bonus variants; instrument-specific options remain future work. Catalog I/O and proposal construction run in background workers. Automatic scanning, archive freshness detection and incremental caching were not added.

Mapping schema 1 records seed/team/slot, a slot-data SHA-256, and selected PersistentIDs with song key, artist/title, route and variant. No full catalog or local archive/game paths are uploaded. The room key is `rocksmith:arrangements:v1:<SHA256(seed_name)>:<team>:<slot>`. On authentication the client reads this key and subscribes to changes. If absent and a valid catalog is available, it sends a default-only Set with a reply token, waits for the response and validates the returned record. It never assumes its own proposal won and never replaces an existing record. Missing catalog, incomplete catalog, insufficient pool, ambiguity, invalid existing records (including null), incompatible identity/configuration, or missing server confirmation do not enable assignment readiness or create a partial mapping. Unexpected active-record changes block readiness.

Reconnects and new/reinstalled clients restore the server record before checking local availability. Adding/removing catalog entries cannot reshuffle it; unresolved/ambiguous/identity-changed assigned IDs are marked unavailable. A stored record can be displayed without a local catalog, with all rows requiring catalog verification. `/catalog <path>` reloads JSON; `/songs` and the Songs tab show the fingerprint, names, routes/variants, IDs and Available/Locked/Completed/unavailable states. Generic item counts remain separate from assignment readiness. No gameplay location or goal messages are sent yet.

**Runtime-verified locally, non-game.** All 87 tests passed with no skips through the pinned Python 3.13.17/AP 0.6.9 environment: the prior 66 plus nine pure assignment tests and twelve actual AP-server assignment tests. Coverage includes input-order stability, min/max check counts, both exclusion scopes, ambiguity, incomplete/insufficient catalogs, corrupt records, seed/team/slot namespace separation, waiting for confirmation, simultaneous proposals from different local pools accepting the same winner, reconnect/fresh-client restoration without a local mapping file, library changes, invalid-load recovery, unexpected server replacement, and loading the mapping and item history from AP's actual `.apsave` format after restarting the listener. The native bridge regression tests also passed unchanged.

An additional process-level test used the real exported installed-library catalog with normal `dev.py server` and `client --nogui --catalog ...` commands, saving enabled, `/save`, normal `/exit`, a new server process reading the same ZIP/APSAVE, and client automatic reconnect. It restored the mapping as **Restored from server**, retained one Song Unlock/2-of-10 availability, and exited both processes successfully. Evidence under ignored `Rocksmith2014-Archipelago/build/assignment-entrypoint-8e73c91c/` contains server/client transcripts, room ZIP/APSAVE and `verification.txt`. Assignment fingerprint was `db4abbe1a730b1551e37fb0abad3290a608f6637e5a1f3dfa05e28d4ee857fc3`. The saving API queues normal AP saves; confirmation does not establish crash-proof/fsync durability. Saving-disabled servers/new saves cannot retain mappings across restart.

The live Kivy GUI connected to a disposable AP server using the full catalog, navigated to Songs through the actual tab event, rendered the server-confirmed mapping/availability, and shut down cleanly. The final screenshot `build/assignment-ui-smoke0002.png` was visually inspected. Scratch smoke scripts and outputs are ignored build artifacts, not source files. README contains a dedicated first-join/persistence manual sequence using a new test output directory and saving enabled. No native code, game files, dependency, commit, push, deployment, or branch was changed. Developer manual testing, public hosting, scanner/cache UI, and gameplay reporting remain pending.

**Runtime-verified by developer confirmation — December 3, 2026.** After receiving the five-step manual sequence, the developer reported that testing was complete and everything worked. This confirms the tested first-join Songs assignment, unchanged mapping after a Song Unlock, reconnect/client restart restoration, and saving-enabled same-room server restart restoration. The specific fingerprint and logs were not supplied or independently inspected for this manual run; attribute these observations to the tester. No in-game completion/location or goal reporting was exercised. This milestone is ready to commit; gameplay telemetry-to-location integration remains next.

**Commit follow-up.** At the developer's explicit request, committed the eight assignment/client/UI/test/documentation files as `e50e4d5e8e4c7808263d1b11f5247d13ab10354c` (`Persist first-join arrangement assignments in AP room saves`). Staged whitespace validation passed; the recorded 87-test run, process-level saved-room restart test and developer manual confirmation apply. The standalone working tree is clean and one commit ahead of recorded `origin/main`. No push was performed.

### Eligible completion checks and goal reporting — December 3, 2026

The developer reported pushing the assignment commit; the local tracking ref matches `e50e4d5e8e4c7808263d1b11f5247d13ab10354c`. At their request, implemented completion-to-location integration in the standalone client. Changes remain uncommitted. No native files, game installation, framework checkout, dependencies, deployment, branch, commit or push were changed in this task.

**Source-confirmed.** New `RocksmithGameplay.py` consumes the existing protocol-1 receiver on the client's asyncio event loop. Generation stays independent of the catalog/receiver/runtime. SQLite retains native receipts, observed attempt claims, completion decisions and accepted checks. Claims require assignment/catalog/item readiness and a connected AP server at both snapshots surrounding a newly observed native attempt ID, with that location unlocked at both samples. The first active snapshot on attach never creates a claim. A full-song gameplay/pause snapshot binds the PersistentID only with valid chart time, RR false and all existing observers available. Native ineligibility or arrangement changes invalidate the claim. Ordinary Resume retains the attempt; Restart creates a fresh attempt. Retained snapshot results never count as new completion events.

Native result frames must match the claimed attempt and arrangement, remain completion candidates with invalid_reason=none, and have positive active_ms and a capture timestamp no earlier than the first observed attempt sample. Native capture time and snapshot elapsed_ms share the observer clock. Accuracy, mastery, score and historical completion percentages are not requirements. RR and Exit Song remain excluded through the native eligibility/review semantics already tested. Continuous song-time/accuracy checks are future work.

Accepted decisions/checks commit atomically before the receiver ACKs a result. Raw receipt is a separate earlier transaction; if decision persistence fails, the connection closes without ACK and duplicate replay retries the decision. Event identity is native session GUID plus event ID; accepted progress is scoped by AP seed/team/slot storage key plus exact mapping fingerprint. Already armed attempts may finish while AP is offline. Their accepted checks survive client restart and resend only after the same room/mapping is validated and the location is unlocked. The ledger retains confirmed facts to recover from a server-save rollback. Another room/mapping cannot consume them. A journal gap invalidates affected claims and requires a new attempt. A result never received before native process exit remains unrecoverable under the existing process-local bounded journal.

The AP server's checked set remains authoritative. The Songs row becomes Pending AP confirmation, then Completed on server acknowledgement. Goal reporting requires both the final location in that set and Encore Clear in synchronized item history; an injected goal item alone is insufficient. Reconnect clears the local goal flag and revalidates those conditions. No incoming gameplay command was added. All current native telemetry fields retain their diagnostic/candidate meaning; no new native hook or offset was introduced.

**Runtime-verified locally, non-game.** The pinned Python 3.13.17/AP 0.6.9 environment passed **107 tests, no skips**: the prior 87 plus 13 completion-policy/receipt-ordering tests and seven actual AP-server/fake-native TCP tests. Coverage includes eligible check/item/goal flow, stale attach, late unlock, pause/Resume rewind, Restart/RR, arrangement mismatch, abandonment, invalid timing, native session isolation, journal gaps, durable ledger reopen, decision failure before ACK/replay recovery, AP outage/client restart, duplicate reconnect, goal-item-only refusal and room isolation. The nine existing compiled native TCP harness tests passed unchanged. No real Rocksmith or default telemetry port was contacted by these simulated-native tests.

An additional live Kivy smoke test used a disposable AP server, protocol-1 simulated telemetry peer and fresh ledger. It showed the eligible attempt, delivered the final location/Encore Clear, received CLIENT_GOAL server-side, and rendered Completed plus Goal reported. Screenshots `Rocksmith2014-Archipelago/build/gameplay-ui-armed0001.png` and `build/gameplay-ui-goal0001.png` were captured; the goal screenshot was visually inspected for layout. The scripts, screenshots, SQLite files and fixture outputs are ignored artifacts. All test servers/client windows were closed. Whitespace validation passes.

**Unverified in-game.** End-to-end Rocksmith-to-AP reporting awaits the developer. Prepared `build/gameplay-test/` with a one-record catalog and one-check generated room for South Park Theme by Primus, primary Lead, PersistentID `86B6B5773BD33AB14A73C584C1A320CA`, slot `RocksmithTest`, seed 12345/room `13515657874892102023`. The source metadata came from the existing complete November 30 catalog; full export/game files were not altered. README documents Git Bash server/client commands and an exit/RR/restart/pause/offline-completion/client-restart/same-save-server-restart sequence. Use the dedicated `build/gameplay-test/gameplay.sqlite3` ledger and close the standalone diagnostic receiver first. Existing tested DLL suffices; no rebuild/deploy is required. Different output paths alone do not create a new logical room when seed/team/slot/mapping are unchanged. AP normal saves are required and are not a claim of crash-proof fsync durability. Broad executable/CDLC compatibility and public hosting remain unverified.

### Premature completion found during manual step 3 — December 3, 2026

**Runtime-verified failure; completion gate is not validated.** The developer reported that South Park Theme started without notes and then showed completed during step 3 (the abandonment test). Read-only inspection of the latest native log, SQLite ledger and AP logs confirms a false-positive AP check/goal. Evidence archived under `telemetry-tests/2026-12-03-premature-completion/` includes native/client/server logs, consistent SQLite backup, selected catalog and installed hashes. The executable hash remains `0d42e2ff3c7af6843ecb81259cc64f1ddefa1397b7ce53fdfc0a05d0b61a0dc3`; installed DLL SHA-256 is `db83ebefc5d6e724fcb6e425a5b0f5881a1bc1d120441c4ab009033f8b7231d9` (existing diagnostic build, not rebuilt or deployed by the agent).

Native session `367afb59-d1dd-4432-af43-3a00d2a23308`, attempt 1, started at elapsed_ms=93832. Chart time stayed at zero, advanced to 4.367 seconds and stalled, then returned to zero. At elapsed_ms=105875 (12.043 seconds after the observed start), Rocksmith's reported menu changed from LearnASong_Game to LearnASong_SongReview. The native collector emitted result event 1 with completion_candidate=true, invalid_reason=none, active_ms=250 and fresh readable hit/miss/total counters all zero. Catalog duration is 38.127 seconds. No ordinary Exit Song/options transition preceded this review in the captured trace. Audio-object lookup errors for Play_PrimSout occurred, but this category appeared in earlier tests too and does not establish the playback failure's cause.

The client ledger recorded reason=accepted for location 1381171457; client and actual AP server logs confirm that check, Encore Clear delivery and goal reporting at 19:39:07 local time. This is a new native result, not a duplicate retained snapshot or a mapping mix-up. An earlier native session's claim in the same ledger was ineligible and had no accepted result. **Source-confirmed deficiency:** the client only requires positive active_ms, matching identity/observed eligibility and review-based completion; native eligibility does not reject a stalled chart merely because it later reaches review. Thus a broken/empty playback path can pass. The automated suite did not cover this malformed-playback case.

**Next corrective design, not yet implemented:** retain completion review as necessary but insufficient, and validate actual playback evidence against the resolved local arrangement (its duration is already available). Add explicit rejection of this short/stalled/zero-judged-note case and a regression reproducing the captured payload/timing. Any duration tolerance must account for leading/trailing silence, sampled timing and Resume rewinds rather than assume active_ms exactly equals manifest length. A zero-hit performance must remain valid when missed notes demonstrate real playback; this is not an accuracy requirement. Missing/unusable counters and duration need an explicit conservative policy. Playback failure's underlying game/audio cause remains unverified. Suspend this manual sequence, preserve its credited room/ledger as evidence, and prepare a genuinely fresh seed/ledger for the corrected test. No source implementation, test-state reset, dependency, build, deployment or commit was performed during this diagnosis; only evidence and this roadmap were written.

### Majority-playback correction — December 3, 2026

At the developer's explicit request, corrected the Python gate and prepared a fresh room. The developer clarified that majority playback is sufficient and reported testing without a guitar plugged in. **Unverified:** this may be relevant to the game's playback failure, but causation is not established by the logs.

**Source-confirmed.** Completion now requires native active_ms strictly greater than half the locally resolved arrangement's positive finite song_length_s, in addition to the existing observed-start/identity/eligibility/review requirements. South Park Theme's 38.127-second duration requires at least 19,064 active milliseconds. Native active time excludes pause, stopped clocks and rewind boundary intervals; Restart starts a new attempt at zero and RR invalidation remains unchanged. This is a coarse majority-playback sanity check, not exact unique chart coverage or an accuracy threshold. Hit/miss counters are not prerequisites: zero hits, zero judged notes or unavailable counters cannot alone reject an otherwise sufficiently played eligible completion. Missing/zero/unusable duration fails closed with a diagnostic reason.

Local duration is copied into each attempt's durable allowed-arrangement claim at authorization. No server mapping schema/fingerprint or native protocol change is needed. Offline/replayed results use that frozen duration even after catalog reload or client restart; legacy claims lacking duration require a fresh launch/Restart. Existing accepted checks/server progress are not revoked, so the failed room and its ledger are preserved instead of reused.

**Runtime-verified locally, non-game.** All **111 tests passed, no skips**, in the existing pinned Python 3.13.17/AP 0.6.9 environment, including the nine compiled native transport harness tests. Four new tests cover the captured 250-ms/12-second stalled South Park playback, exact-half versus greater-than-half boundaries with zero hits/notes, missing/invalid/legacy durations, and premature result ACK without AP check/item/goal on an actual local AP server. Existing durable-reopen coverage now also changes the current catalog duration after arming and verifies the frozen claim still applies. The initial run exposed an old room-isolation test fixture lacking duration; that fixture was corrected and the full suite rerun successfully. Transcript: ignored `Rocksmith2014-Archipelago/build/majority-tests.txt`. Whitespace validation passes.

Generated a fresh one-check room for the same South Park Theme Lead arrangement and slot `RocksmithTest`, with seed **12346**, room **93536712667786635593**, under `Rocksmith2014-Archipelago/build/gameplay-majority-test/`. The fresh ZIP is `output/AP_93536712667786635593.zip`; selected catalog and YAML are beside it. No APSAVE or gameplay ledger exists there yet. README's manual sequence now uses these new paths, with dedicated `build/gameplay-majority-test/gameplay.sqlite3`, and asks the tester to plug in the guitar and confirm chart/music progress. The original test files/evidence remain intact. The generated room was not left running. No native change, dependency, rebuild, deployment, commit or push was performed. **Unverified in-game:** corrected majority-playback acceptance/rejection still requires developer testing.

### Majority-playback end-to-end test passed — December 4, 2026

**Runtime-verified on the tested song/configuration.** The developer confirmed following the full South Park Theme Lead sequence exactly, that everything worked as expected, and that Rocksmith, client and server were closed. Native/client/server logs and the durable ledger independently support the core outcomes. Evidence archived under `telemetry-tests/2026-12-04-majority-completion/` includes native/client/server logs, room ZIP/APSAVE, selected catalog, consistent SQLite backup and installed hashes. Native session: `1600ef53-c3cf-44e4-9e99-a4763cb33b8c`. Mapping fingerprint: `23025afb6cf67fa001ddda17fbb4fa25039ef736d70a6edc79de399e873bbeaa`. Executable SHA-256 remains `0d42e2ff3c7af6843ecb81259cc64f1ddefa1397b7ce53fdfc0a05d0b61a0dc3`. Installed DLL SHA-256 is `a7d0d274f2636a6c33b9c4bb36a16b7cf77e9b64312239c5ca12d553f81c2aed`, different from the failed-run DLL; no build/deploy transcript explaining that binary change was supplied. The agent did not build/deploy during this review.

- Attempt 1 closed via left_song with active_ms=10546 and emitted no result/check.
- Attempt 2 invalidated on RR entry with active_ms=6281. Review emitted event 1 with completion_candidate=false and riff_repeater_opened; the ledger rejected it with no location.
- Attempt 3 ended at full_song_restart with active_ms=10297. Attempt 4 began at zero and reached review with active_ms=37177, exceeding the 19,064-ms majority requirement for the 38.127-second arrangement. Event 2 was accepted for location 1381171457. Pause/resume was manually confirmed as part of the tester's exact sequence; sampled active time remains a conservative estimator.
- The original AP server closed at 22:31:22 local time. The client durably stored the completion at 22:32:09, then closed. The restarted server loaded a save with zero received items at 22:32:23. The new client restored the mapping and sent the queued check at 22:32:46. Server logs contain exactly one Encore Clear delivery and one goal announcement. Subsequent reconnect restored the same mapping and one-item history without another reward. Re-reporting an achieved goal on reconnect is idempotent protocol behavior.

The tested native/TCP/durable-client/AP check/item/goal path, offline completion and saved-room recovery pass. The visible Completed row and full restart/reconnect outcome are also attributed to the tester's confirmation. The stalled-playback case remains covered by automated regression; this run did not deliberately reproduce it. Missing-guitar causation, broader song/executable coverage, multiplayer/public hosting and exact unique chart coverage remain unverified. No telemetry fault/dropped-record message was found in the archived native log. Existing 111-test results apply; documentation-only recording did not require rerunning tests. No implementation, dependency, build, deployment, commit or push was performed during verification. Gameplay integration is ready for commit when requested.

**Commit follow-up — December 4, 2026.** At the developer's explicit request, committed the nine standalone gameplay/client/UI/receiver/test/tool/README files as `805d73f658c424fee08dbce997d95f990ed5b802` (`Report eligible gameplay completions and Archipelago goal`). Staged whitespace validation passed. The recorded 111-test run and December 4 in-game success apply; no implementation changed during commit preparation. Working tree is clean, one commit ahead of recorded origin/main. No push was performed. Runtime evidence, generated rooms, ledgers and environment files were excluded. This roadmap remains outside the repository.

### Three-check progression fixture and cleanup/performance gate — December 4, 2026

The developer reports pushing `805d73f`; the local tracking ref matches and the standalone working tree is clean. They authorized preparing the multi-song progression test and requested explicit cleanup/simplification plus profiling because Rocksmith is performance-sensitive. No gameplay implementation change is needed to prepare this test.

**Runtime-verified locally, non-game.** Generated a fresh seed 12347, room `45321544805026197314`, slot `RocksmithTest`, under ignored `Rocksmith2014-Archipelago/build/progression-test/`. Selected three unique primary Lead arrangements from the existing complete November 30 catalog. Loaded the actual generated multidata, validated its JSON-shaped slot data and computed the first-join mapping with the production resolver. Expected order: Song Check 01 = Skid Row / 18 And Life (`B91F03722071A0312DFC118F9DDDF919`); Check 02 = Splashh / All I Wanna Do (`78D272964E31BB344FC4D1C65BAFA0D2`); Check 03 = Primus / South Park Theme (`86B6B5773BD33AB14A73C584C1A320CA`). Requirements are zero, one and two Song Unlocks respectively. Catalog durations remain 241.633, 219.559 and 38.127 seconds. Fixture generation transcript and expected-mapping JSON are ignored build artifacts. No listener, APSAVE or ledger was created; existing rooms are preserved. New ledger path is `build/progression-test/gameplay.sqlite3`. No source edits, dependency, build, deployment or commit were performed; unchanged implementation retains its recorded 111-test result.

**Pending manual test.** Connect with the selected catalog and verify the expected three rows. First deliberately finish South Park Theme while its AP row is Locked; expect zero checks/items/goal. Then finish Check 01, expect one Song Unlock and Check 02 Available; reconnect and verify persistence. Finish Check 02, expect two Song Unlocks and Check 03 Available with no goal. Finally finish Check 03, expect three checked locations, exactly two Song Unlocks plus one Encore Clear and goal. Reconnect/client restart must not duplicate rewards. Keep RR closed, plug in the guitar, verify chart/audio advance and wait for client readiness before each fresh launch. User will run the room/game, then close all three applications and report results.

**Required next gate: baseline, cleanup, reprofile.** After this progression test, measure the existing implementation before simplifying it, then repeat the same scenarios afterward. Cover both injected native code and external Python client. Compare equivalent settings/song/build with telemetry disabled, telemetry enabled with no consumer, and telemetry plus connected AP client. Use identical build configuration and executable/DLL hashes for each comparison; Debug measurements are diagnostic and eventual distribution configuration requires its own validation. Capture frame-time distributions/tail spikes, native/client CPU and memory, visible/audio glitches, telemetry tick/hook/serialization costs, log volume, queue/journal bounds and client SQLite/UI work. Exercise gameplay/pause/RR/restart plus AP outage/reconnect and large catalog/50-check load. Avoid the known native-debugger attachment failure; decide low-overhead measurement methods before instrumenting. No new profiler dependency is authorized by this planning step. Set measurable acceptance budgets from the baseline before cleanup; current evidence supports no performance guarantee.

Review unused probes/diagnostic output, duplicated state and validation, lifecycle ownership, thread handoff and retry/persistence complexity. Preserve required eligibility, native ACK/durability and room/mapping isolation guarantees; simplify only with evidence and regression coverage. Investigate repeated work on native timing-sensitive paths first, then Python/catalog/UI overhead; Python slowness alone must not be confused with native frame cost. Re-run correctness tests and targeted game scenarios after meaningful changes, compare before/after profiles, and retain reasons for remaining complexity. This gate precedes feature expansion and the mixed-game test, followed by catalog UI, RSMods telemetry toggle/TCP-port controls, packaging and launcher registration. Cleanup/profiling implementations remain future work requiring their own scoped change; this task only records the milestone and prepares the progression room.

### Three-song progression passed — December 4, 2026

**Runtime-verified for the tested configuration.** The developer confirmed following the full three-song sequence exactly, that everything worked, and that Rocksmith, client and server were closed. Native/client/server logs and the SQLite ledger independently confirm the core progression. Archived evidence: `telemetry-tests/2026-12-04-three-song-progression/` (native and two client logs, server log, room ZIP/APSAVE, catalog, expected-mapping JSON, SQLite backup and installed hashes). Room `45321544805026197314`, seed 12347, slot RocksmithTest; native session `4b5bfa4d-ec41-451e-bb64-14902a375bd1`; actual mapping fingerprint `a264447b64e7f4131aabddaf67a148c417e46ceeab13abb1cda3875d422a79d5`.

- Locked South Park Theme finished with active_ms=34158 and native completion_candidate=true. The client correctly rejected event 1 because the arrangement was not unlocked at attempt start. No AP check/item/goal was sent.
- 18 And Life finished with active_ms=243901. Event 2 completed Check 01; exactly one Song Unlock arrived at 22:54:03 local time. Reconnect restored the same mapping and one-item history.
- An intervening attempt 3 was RR-invalidated and exited without a result/check. The subsequent All I Wanna Do attempt 4 finished with active_ms=215754. Event 3 completed Check 02 and delivered the second Song Unlock at 22:59:20. No goal was reported before Check 03.
- South Park Theme attempt 5 finished with active_ms=34160. Event 4 completed Check 03, delivered one Encore Clear and reported goal at 23:00:17. The ledger contains exactly three accepted locations and the server logged exactly two Song Unlock deliveries and one Encore Clear delivery.
- A fresh client at 23:00:46 restored the same mapping and three-item history (two unlocks), revalidated goal and caused no further reward. Server shutdown is logged at 23:01:07. The visible availability transitions and full sequence outcome are additionally attributed to the tester's confirmation.

These observations establish the tested three-song logical progression and locked-song exclusion across the selected CDLC/official library records, not a general compatibility or performance guarantee. Active time is an estimator and need not equal manifest duration; it is used only for the agreed majority-playback gate. The known initial stalled-playback failure remains regression-tested, not deliberately reproduced here. No implementation, dependency, build/deployment, commit or push was performed during this verification. Existing 111-test results apply; no rerun is needed for evidence-only updates. Standalone working tree remains clean. Next is the previously requested performance baseline before cleanup, then simplification and comparative re-profiling before further feature expansion.

### Conservative cleanup and equivalence checks — December 4, 2026

The developer revised the plan: cleanup first, then disabled/enabled profiling; a pre-cleanup performance baseline is optional and is not a gate. They explicitly authorized removing unused code, improving human readability/organization and simplifying only for a concrete benefit with matching before/after results. This supersedes the earlier baseline-before-cleanup recommendation. Profiling remains a separate next step, not a performance claim from this cleanup.

**Source-confirmed scope.** In `RocksmithGameplay.py`, extracted completion validation into a private, side-effect-free `_completion_decision` helper with early returns. This separates policy from duplicate-event lookup and atomic decision/check persistence, reducing nesting without changing guard order, reasons, thresholds, database schema or ACK timing. Removed the unused AttemptGate.session attribute; transport Session still owns native-session validation and every claim/decision continues to use the frame's session ID. Named the integrated receiver's arguments explicitly instead of seven positional values. No catalog/client framework, assignment, reconnect/goal, SQLite, transport, gameplay or protocol policy was removed or redesigned.

Native changes are limited to `GameplayTelemetryResult.hpp` and `GameplayTelemetryMod.hpp/.cpp`: replace the repeated 1000-ms freshness literal with one shared constant of the same value; clarify that previousArrangementFields stores diagnostic fields rather than just an ID; group framework-thread state ownership comments and correct the stale claim that external arrangement resolution remains unverified. The existing hooks, bounded replay, observers, timer selection, log/snapshot fields and their timing remain intact. Reviewed diagnostic fields retain consumers/diagnostic value; no remaining native hook/probe was identified as orphan code safe to delete without changing output or coverage. Existing uncommitted native prototype/project edits were preserved. No new files were added to the native project or new dependency introduced.

**Runtime-verified locally, non-game.** The pre-cleanup and post-cleanup full suites each passed all 111 tests, no skips, including the existing nine native TCP harness tests. Native attempt/result tests separately compiled under MSVC Win32 C++20 /W4 /WX and passed both before and after the native edits. A differential comparison loaded the preserved pre-cleanup Python source and current source, evaluated 630 combinations covering absent/unbound/invalid/mismatched claims, duration edge cases, timing, identity, eligibility and zero-note data, and compared duplicate decisions plus full claim/decision/accepted-check tables. All outputs matched. Replayed the seven archived result events across the premature-completion, valid majority/offline-completion and three-song progression archives into separate stores with their recorded claims; before/after decisions and durable tables matched. The known failure remains rejected and valid results remain accepted. These are correctness comparisons, not a pre/post performance profile or proof over every possible input.

The ordinary `bash ./build-rsmods.sh` Debug/Win32 incremental build passed with zero errors; DLL SHA-256 is `81dce50abc8809b90956e12518875fdb57ddf7139e9b514a4b70223626253c09`. No deployment or game launch was performed. Native installation/runtime compatibility of this newly built DLL still needs the normal controlled runtime validation; source edits were deliberately restricted to names/comments/a same-valued constant. Evidence and preserved source are ignored under `Rocksmith2014-Archipelago/build/cleanup-baseline/` (tests.txt, tests-after.txt, comparison.txt, native-build.txt and standalone native test executables); the comparison scratch script is `build/compare-cleanup.py`. No source correctness test was weakened or removed, and no new production dependency, branch, commit or push was introduced.

**Next profiling scope.** Compare genuinely disabled native telemetry, enabled with no receiver, enabled with the connected AP client, and reconnect/large-catalog/50-check stress using comparable game/build settings and recorded hashes. The current observer remains Debug-only and installs process-lifetime detours during initialization; merely closing the receiver is not the disabled baseline. Establish an explicit startup-level enable/disable control and verify what it skips before measurement, keeping this functional addition separate from the cleanup. Launcher settings can follow later. Capture frame-time tails, audio glitches, native/client CPU/memory, queue/journal bounds and diagnostic overhead with a low-overhead method that avoids the known debugger attachment failure. The existing evidence does not yet establish performance overhead or a safe budget. No profiling tool dependency has been installed or approved by this cleanup.

Build note: the full DLL link emitted two LNK4099 warnings because the existing detours.lib has no detours.pdb available. This limits debug information for those library objects; there were no compile errors or telemetry-source warnings. No dependency was replaced to address it.

**Future-check preservation review.** At the developer's request, rechecked cleanup removals against the planned time/accuracy/arrangement checks. The only removed state was AttemptGate.session, a write-only duplicate of each incoming frame's session_id; transport validation, native session GUIDs, durable session/attempt/event identities and journal-gap handling remain. Completion logic was moved intact, not deleted. Native active time, chart position, note hit/miss/total counters, accuracy/freshness, arrangement IDs, catalog duration, RR/pause/restart observations and retained results remain available. Mastery/historical-best placeholders remain explicitly unavailable; no working mastery/score implementation was removed. A signal unused by today's completion-only checks is not grounds for deletion when it supports the roadmap's future checks. Preserve those capabilities during subsequent cleanup/profiling work and distinguish them from genuinely unreferenced duplicate state. No further implementation change was needed for this review.

### Startup enable/disable and profiling preparation — December 5, 2026

At the developer's explicit request, added a genuine startup disable path and prepared the disabled/enabled experiment. They confirmed already using MSI Afterburner/RTSS, so no profiling dependency was installed. This task does not deploy or edit the installed game's INI.

**Source-confirmed.** New `GameplayTelemetryConfig.hpp` reuses the existing SimpleIni dependency to read `[Archipelago] EnableTelemetry` from RSMods.ini during OnInitialize. Only `0` and `1` are valid. Missing key preserves the existing Debug-enabled default; invalid values fail closed and log a warning. Release remains disabled regardless of the key. The value is latched for the process: changing it requires closing/relaunching Rocksmith. `IsEnabled` uses the latched flag; disabled initialization returns before installing native observers. Enable/tick/disable/shutdown callbacks are also guarded, so the disabled observer performs no sampling, hook installation/drain or bridge startup. Framework registration and the normal development marker may still appear. Installed hooks remain process-lifetime when enabled; this is deliberately not a live-unhook feature. Existing signature guards and Debug-only implementation remain unchanged.

Startup diagnostics are `[TelemetryConfig] startup_schema=1 enabled=N debug_build=N ini_loaded=N invalid_value=N restart_required=1`; disabled adds `hooks=skipped sampling=skipped tcp=skipped`. The true disabled run must show enabled=0, debug_build=1, ini_loaded=1, invalid_value=0 and no current-process telemetry hook installation/start/listening or telemetry observations. Enabled must show all three observers installed and listening. These current-process conditions require manual verification before interpreting performance data. The new header is registered in DLL.vcxproj and its existing Mods/Headers solution filter.

**Runtime-verified locally, non-game.** Standalone MSVC Win32 C++20 /W4 /WX config tests pass: absent file/key defaults, explicit zero/one, whitespace, immutable previously read startup result after INI edit, Release restriction and invalid-value rejection. The full Python/AP/native-transport suite passes **114 tests, no skips** (prior 111 plus three CPU-unit/PID-reuse/time-regression tests). Native Debug/Win32 build passes; DLL SHA-256 `62765a93906bfdd0dba1f0041d37f24f6f1b46c59f3a6dd877d13c6f5242e6f3`. Existing missing detours.pdb link warnings remain. Build/test logs are ignored under `Rocksmith2014-Archipelago/build/telemetry-profiling/`. No DLL deployment, in-game runtime or performance conclusion is claimed.

New standalone development tool `tools/profile_processes.py` uses only stdlib ctypes/Windows process APIs to sample Rocksmith2014.exe and Python processes at one-second default intervals. It does not attach a debugger, inject, suspend or write process memory. JSONL records CPU cumulative seconds and derived one-core/machine-normalized CPU, resident/private bytes, thread count, PID and creation identity with UTC/elapsed timestamps. Its own PID and processor count are metadata. AP log PID headers distinguish client/server from the sampler; no command lines are collected. Output creation refuses overwrites. PID reuse/first observation/counter regression are not treated as valid CPU deltas. Permission/missing-process data are not zero overhead. Actual three-second Windows sampling smoke test captured its own CPU deltas and positive working/private memory successfully. Native process/audio/frames are not inferred from this smoke test.

Prepared a fresh 18 And Life primary Lead single-check fixture at `build/telemetry-profiling/room/`, seed 12348, room `45775582027840967827`, slot RocksmithTest, dedicated catalog/YAML/ZIP and future ledger path. No AP listener was left running and no saved progress is needed to prepare it. This is only metadata/generation, not a catalog scan or game asset change. README contains reproducible server/client/sampler commands and the full experiment. Run one unchanged DLL/Debug configuration through A=disabled/no client, B=enabled/no client, C=enabled/connected AP client, preferably A1/B1/C1/C2/B2/A2. Keep the AP server running in all modes, RTSS/settings/guitar/audio/background work constant, wait for enumeration and a 60-second warm-up, and measure the first 90 seconds of the same Lead chart before Exit Song. Save each run's Afterburner benchmark/history, process capture and native log before the next launch. Align CPU/memory to gameplay using timestamps rather than average menus/loading into the result.

MSI's official monitoring/benchmark overview is linked in README. Existing hardware-history polling is not raw per-frame data and must not be used to claim precise p99 frame times. Capture available FPS/low/frame-time metrics, raw history and audio/stutter observations; investigate differences exceeding repeat variability. Initial runs measure the existing Debug diagnostic/logging overhead, not release performance or exact audio latency. AP outage/reconnect and larger-catalog/50-check stress follow baseline review. No source signals for planned future checks were removed. All changes (including preceding cleanup) remain uncommitted; deployment and actual profiling are for the developer's next test.

### Initial disabled/full-integration comparison — December 5, 2026

The developer reduced the experiment to one true baseline (telemetry disabled, AP server/client closed) and one full integration run (telemetry enabled, server/client connected). This supersedes the earlier six-run order and server-running-in-all-modes instructions for this first screening. They also chose to start capture at the tuner and omit the separate 60-second song-options wait. Invalid initial captures were deleted at their request; the retained A1 benchmark later included a pause/window-switch tail. They explicitly asked to keep it and exclude the last ten seconds rather than rerun. Full integration subsequently completed and all three applications were reported closed.

**Runtime-verified configuration/capture.** A1 startup logs show enabled=0, debug_build=1, ini_loaded=1, invalid_value=0 and hooks/sampling/TCP skipped. C1 logs show enabled=1, all three observers installed, observation started and the TCP client connected. No telemetry fault/dropped record was found. Current installed DLL SHA-256 is `6e7400be1e6fc728ea6664b72689670c6a81ef95e35a34706fb72257043ffe2e`, modified at 12:39:59 local, before both captures; per-run hashes were not captured, so exact binary equality relies on the test procedure and file timestamp rather than two independent hashes. User rebuilt/deployed before these tests; no deployment was performed by the agent during analysis.

**Analysis window.** A1 benchmark ran 99.875 seconds ending 13:14:38 EST. Excluding its final ten seconds yields 89.875 seconds from approximately 13:12:58.125 to 13:14:28. C1 Rocksmith benchmark ran 95.203 seconds ending 13:23:12; compare only its first 89.875 seconds, approximately 13:21:36.797 to 13:23:06.672. End timestamps have one-second precision, so alignment is approximate at that scale. C1's separate python.exe benchmark entry is the client window and is not used as Rocksmith FPS. Selected 89 A1 and 90 C1 HML monitoring records, and 88/89 process samples per process covering about 88.33/89.37 seconds. A1 sampler ended before the untrimmed benchmark, but covers the entire retained window. No extrapolation is used for missing samples.

**Observed values, not a controlled causal estimate.** Mean sampled FPS: A1 143.672, C1 143.430 (about -0.17%); median sampled FPS 143.9 in both. HML median sampled Frametime: 7.920 ms vs 9.382 ms (+1.462 ms); means 8.999 vs 10.503 ms; sampled maxima 35.937 vs 44.916 ms. One vs two polling records exceeded 20 ms. These are monitor samples, not a raw per-frame distribution; no recomputed 1%/0.1% low or per-frame p99 is claimed for the trimmed interval. Original whole-run benchmark low-FPS summaries remain contaminated/incomparable and are not used for the conclusion.

Game process CPU, calculated from cumulative CPU seconds over selected sample endpoints, averaged 10.422% vs 10.665% of the 12-logical-processor machine (+0.243 percentage points), equivalent to 125.066% vs 127.983% of one logical processor. Mean game private memory 604.95 vs 599.11 MiB; working set 527.59 vs 523.05 MiB. No game-memory growth signal is apparent in this short pair; this is not a leak test. The AP client PID 6812 and server PID 61520 consumed a combined 0.294% machine CPU and 648.61 MiB private memory; four additional idle Python processes raised the observed non-sampler external Python private footprint to 686.58 MiB. Their specific role is not independently established from collected data (no command lines collected). Sampler overhead was separately identified: about 0.118% vs 0.122% machine CPU and around 10.4/10.3 MiB private. Average CPU/GPU temperatures were similar, but one pair does not establish variance or causality.

**Assessment.** No material average-FPS drop is evident at the approximately 144-FPS ceiling, and game CPU/memory changes are small. However, sampled frame times increased; do not declare the integration performance-neutral or explain this away using the frame cap. Audio latency/glitches cannot be determined from these captures and require tester observations. A targeted enabled-without-server/client B1 run is a reasonable next diagnostic if the developer wants to isolate native telemetry from the external client/RTSS/background workload, rather than automatically requiring a full repeat matrix. No additional test or code change was started during analysis. Existing correctness-test results remain unchanged.

Raw captures, native logs, PID-identifying AP logs, analysis script, JSON metrics and current installed hashes are archived at `profiling-tests/2026-12-05-A1-C1/`. Working analysis files remain under ignored `Rocksmith2014-Archipelago/build/telemetry-profiling/`. The script performs the requested trim and equal-duration selection; it does not delete or edit raw captures. This is an initial screening, not release performance certification or proof that the extra 1.46-ms sampled time is caused by native telemetry.

### Cleanup/control commits and profiling disposition — December 5, 2026

The developer explicitly accepted the A1/C1 comparison as a sufficient spot check and declined additional profiling at this stage. The measured sampled frame-time difference remains in the evidence; this acceptance is a project scope decision, not proof of zero overhead. Native-only repeats, stress profiling and release performance remain deferred rather than current blockers. Mixed-game AP testing is next.

At their explicit request, created two local commits:

- RSMods develop: `c9a6e0898795885b125304d8101c609d18fd2f1e` — `Add read-only gameplay telemetry and startup enable control`. Includes the previously uncommitted native telemetry foundation required by the control, native cleanup/config/tests, note-counter getters, project wiring and native README. Sixteen files committed. Staged project XML contains only telemetry entries. Unrelated whitespace edits and the extra D3D/UltrawideFullStage.hpp/Scrapped.hpp filter entries were preserved in working files and excluded from the index; DLL.vcxproj and DLL.vcxproj.filters remain modified for those unrelated changes. No source data was discarded or reverted.
- Standalone main: `0c1f230ea758c760e8cd1d8bc0b8796085e58ae0` — `Clean up completion policy and add telemetry profiling tools`. Four files committed: client-side policy cleanup, standalone process sampler, its tests and README. Profiling instructions now match the developer's two-run/server-closed-baseline/tuner-start procedure rather than the superseded six-run/warm-up plan. Working tree is clean.

Both commits passed staged whitespace checks. Recorded 114-test run, native policy/config tests, native build, functional game tests and the accepted profiling spot check apply. Only documentation/staging scope changed during commit preparation; no implementation changed or test rerun was needed. Captures, generated rooms, databases, scratch scripts, build outputs and environments were excluded. Both repositories are one local commit ahead of their recorded remotes. No push, branch change, rebuild or deployment was performed. This roadmap remains outside the repositories.

### Mixed-game room preparation — December 5, 2026

The developer reported pushing both cleanup/control commits; local tracking refs match. At their request, prepared a two-game manual test without changing native code, APWorld generation logic, client policy, the framework or dependencies. APQuest is already bundled in the pinned environment and was previously smoke-tested. Production edits in this task are documentation only; all fixture/launch/verification scripts and outputs are ignored local build artifacts.

**Source-confirmed fixture.** `Rocksmith2014-Archipelago/build/mixed-game-test/` contains two YAMLs, selected catalog, fresh output ZIP `AP_93177170670514137506.zip`, expected mapping JSON and an APQuest launch helper. Seed 12349; slot 1 RocksmithTest, slot 2 QuestTest. Two primary Lead arrangements map to South Park Theme then 18 And Life. Core item plando (enabled explicitly for this fixture) places QuestTest's Sword at Rocksmith Song Check 01 and RocksmithTest's Song Unlock at APQuest Bottom Left Chest, using normal pool removal. Encore Clear remains locked at Rocksmith Check 02. APQuest Key is at Top Middle Chest, Shield at Bottom Right Room Left Chest, hard mode/hammer/traps off. These controlled placements expose both directions directly rather than relying on random fill; no game logic was bypassed in generation.

**Runtime-verified locally, non-game.** The real Generate/Main pipeline produced the two-player archive; exact placements, player ownership, slot-data validation, deterministic song assignment and world.can_beat_game() all passed. A disposable actual MultiServer on an ephemeral port, production RocksmithContext/GameplayRuntime and protocol-1 synthetic native peer exercised Check 01 to Sword delivery into the real APQuest GUI/client and game inventory. Rocksmith then disconnected; a simulated APQuest starting-chest location event delivered Song Unlock while it was offline, and reconnect restored the exact mapping plus one unlock. Synthetic eligible Check 02 reported Rocksmith goal; another reconnect retained two items without duplicates. APQuest remained not-goaled. This tests actual clients/network/item application while instrument input/chest keyboard interaction/dragon victory remain manual validation. The initial smoke harness waited on a class attribute rather than completed widget construction; its GUI-readiness wait and reconnect credentials were corrected, then the complete verification passed. No upstream fix was required.

The APQuest game/sword screenshot `build/mixed-game-test/quest-sword-smoke0001.png` was visually inspected. Its helper `launch-apquest.py` reuses the managed interpreter, imports worlds first and invokes the official APQuest client entry point. Running it through base `py -3.13 ... --help` successfully re-executed into the managed environment and validated --connect/--name options. All disposable listeners/client windows closed; the test read the actual ZIP with saving disabled and used a temporary gameplay ledger. The fresh manual output has no APSAVE and no gameplay.sqlite3. Verification transcript is `build/mixed-game-test/verification.txt`; generation transcript is `build/mixed-preparation.txt`. The existing 114-test suite applies to unchanged production implementation; this task ran targeted mixed-server/GUI validation rather than repeat unrelated tests.

**Manual test next.** Start the prepared server, Rocksmith client with selected catalog/dedicated ledger and the APQuest helper as QuestTest. Ensure native telemetry is enabled and ready. Do not open APQuest's Bottom Left Chest initially. Finish South Park Theme; expect one Rocksmith check and Sword in APQuest, with Rocksmith still locked at zero unlocks. Disconnect only the Rocksmith client, open APQuest's Bottom Left Chest, then reconnect to receive one queued Song Unlock and unlock 18 And Life. Complete that arrangement; expect two Rocksmith checks, one Song Unlock plus Encore Clear and Rocksmith goal. Finish APQuest via Key/top-left button, Sword/bush, Shield and upper-right dragon; expect QuestTest goal and team completion. Restart Rocksmith client once, verify unchanged mapping/items, then close game/clients and save/exit server. README contains exact commands and controls. Avoid release/collect/cheat commands before verifying reciprocal delivery. No rebuild/deploy is required. No commit or push was performed while preparing this fixture; earlier room saves/captures and unrelated native project edits are preserved.

### Mixed-game runtime test passed — December 5, 2026

**Runtime-verified for the tested two-game fixture.** The developer confirmed following the full mixed-game sequence exactly, both reciprocal item deliveries and both goals working, and Rocksmith, both clients and server closed. Native/client/APQuest/server logs and the Rocksmith SQLite ledger corroborate the result. Evidence archived under `mixed-game-tests/2026-12-05-rocksmith-apquest/`: native log, three AP logs, consistent ledger backup, catalog/expected mapping, room ZIP/APSAVE and installed hashes. Room `93177170670514137506`, seed 12349; native session `2043f6dc-6a1f-4286-ae7f-a36677677f12`; mapping fingerprint `2bfea6f3aefcc88310f9fb1945283ae1a4dffc69714200bbb5b343af2ce328e6`.

- South Park Theme attempt 1 reached natural review with active_ms=34159, native eligibility true and matching Lead ID. Event 1 was accepted for Rocksmith location 1381171457. At 13:53:17 local the server sent Sword from RocksmithTest to QuestTest, corroborated by both clients.
- At 13:54:02 QuestTest's Bottom Left Chest sent Song Unlock to RocksmithTest while its client was disconnected, as manually confirmed. At 13:54:17 the reconnect restored the same mapping and one-item history/one Song Unlock. This verifies receiving progression from another game through indexed history recovery rather than synthetic local unlocks.
- 18 And Life attempt 2 reached review with active_ms=238374 and matching Lead ID. Event 2 accepted location 1381171458, delivering exactly one Encore Clear and reporting RocksmithTest goal at 13:59:02.
- QuestTest completed its goal at 14:00:08; MultiServer announced team completion. The tester's confirmation covers the actual APQuest inventory/chest/button/dragon interaction, beyond the earlier simulated chest-event smoke test.
- Rocksmith client restart/reconnect at 14:00:33 restored the same mapping and two items (one Song Unlock and Encore Clear). Server logs contain one Sword delivery, one Song Unlock delivery and one Encore Clear delivery, with no repeated reward. The ledger contains exactly two accepted locations/events. Server shutdown is logged at 14:01:20 and the APSAVE is archived.

Installed DLL SHA-256 is recorded in the archive; no rebuild/deploy or source implementation was performed during verification. Existing 114-test and native build/config results apply to unchanged implementation; only README/roadmap evidence status was updated. No new dependency, commit or push. This closes the controlled local mixed-game prototype gate for the tested Remastered configuration; broad games/arrangements/build compatibility, public hosting, stock installation and distribution remain open. Profiling spot check remains accepted without further testing per developer direction. Next is MVP usability: local catalog scan/load controls, RSMods launcher telemetry enable/disable and port UI, then client packaging/launcher registration, retaining the established read-only native/external networking boundary.

### Catalog scan/load UI — December 5, 2026

At the developer's explicit request, added Catalog-tab controls in the standalone client. This task changes no native/game files, no framework checkout, no APWorld generation logic and introduces no dependency. Existing PowerShell 7 and the sibling RSMods/GUI/Lib parser DLLs remain the accepted prototype scanning dependency; packaging them remains deferred. Loading JSON needs neither scanner prerequisite.

**Source-confirmed.** The Catalog tab has editable installation-folder and catalog-JSON paths, file/folder browse popups (with typed folder navigation for other drives), Load Catalog, Scan Installed Songs and Cancel. Progress/errors are displayed above the controls, and loaded-file status is separate from the selected path. Only one managed catalog operation runs at a time; `/catalog` uses the same operation owner. A cancelled/closed client terminates the child exporter and waits for cleanup. JSON load reuses existing Catalog validation, background file reads and assignment reconciliation; invalid explicit loads still fail closed. Chosen game-folder and alternate JSON paths are not persisted yet; the managed local-data/catalog.json cache auto-loads on future startup as before.

New `RocksmithCatalogScan.py` validates the game folder, output location and existing parser dependencies, starts pwsh with structured -File arguments and no shell interpolation/window, reads progress asynchronously and enforces a ten-minute deadline. Full scans read existing base-game/PC DLC metadata through the unchanged exporter. Output is produced in a private temporary directory beside the managed cache, then validated for schema/completeness before an atomic same-volume replacement. Failed, incomplete or cancelled scans leave the existing cache/catalog in place; publication errors do not delete the old cache. Scans write only the external managed cache, never game assets or an arbitrary JSON selected for loading. The UI recommends scanning with Rocksmith closed because full scans consume CPU/disk. Incremental archive caching, automatic game-folder detection and parser redistribution were not added.

**Runtime-verified locally, non-game.** The UI smoke test connected to a disposable saving-disabled actual AP server using the existing mixed-game ZIP, loaded invalid then valid JSON via actual button events, cancelled a real exporter subprocess from the UI, retried a full installed-library scan and loaded **7,677 arrangement records**. The previously assigned two-song mapping fingerprint `2bfea6f3aefcc88310f9fb1945283ae1a4dffc69714200bbb5b343af2ce328e6` remained unchanged and assignment readiness recovered after load. Selected base-game archive size/mtime stayed unchanged. File chooser open/dismiss and orderly shutdown passed. The scan wrote an ignored test cache, not the user's default cache; the disposable server/GUI closed and no Rocksmith process was started or contacted through telemetry.

The initial screenshots showed progress below the viewport, so it was moved above the fields and long labels given content-driven height. The revised layout was rechecked using the already validated full scan output (no unnecessary second full scan), with invalid/valid load, busy/cancel, mapping preservation and file chooser again passing. Final screenshots `build/catalog-ui-test/scanning0002.png` and `loaded0002.png` show the revised UI; loaded0002 was visually inspected. Actual-exporter evidence remains output.txt/scanned-catalog.json/scanning0001.png/loaded0001.png, layout-only evidence is layout.txt, and the scratch harness is smoke.py. These and the test transcripts are ignored artifacts.

Unit/integration coverage adds scanner success with structured special-character paths, unchanged game assets, failure/incomplete/invalid output retention, missing game/parser/PowerShell, cancellation/child termination/temp cleanup, publication failure and timeout, plus context load/scan/busy/shutdown behavior. Existing server assignment/telemetry/goal tests remain unchanged. README includes Catalog-tab instructions and a manual no-game load/error/cancel/full-scan/cache-restart/mapping-preservation sequence. Manual UI validation by the developer is next. No deployment, branch change, commit or push was performed; preceding mixed-game documentation remains in the same pending README.

**Final validation:** all **125 tests passed with no skips**, including the nine existing native TCP harness tests, eleven new scanner/control tests and the prior 114. Final transcript: `Rocksmith2014-Archipelago/build/catalog-controls-tests.txt`. Whitespace validation passed. No post-test implementation changes were made; no native rebuild/deploy is needed for this UI increment.

### Catalog controls manual sequence passed — December 5, 2026

**Runtime-verified on the developer's installed library.** The developer confirmed following the catalog scan/load sequence exactly, everything working and the client closed. Archived evidence at `catalog-tests/2026-12-05-client-ui/` contains the two client logs and completed managed cache. The first client log records missing-JSON rejection at 14:28:31 local, recovery to the selected two-record catalog at 14:28:37, invalid game-folder rejection at 14:29:10, then a complete scan from 14:29:29 to 14:29:41 and cache load at 14:29:42. Cache is schema 1, complete=true, **7,677 arrangement records from 1,707 archives and zero errors**. A new client process at 14:30:01 auto-loaded that managed cache, followed by another successful explicit load at 14:30:08.

Cancellation and the visible UI sequence are attributed to the tester's explicit confirmation; the logs do not contain a distinct cancellation entry, so they do not independently timestamp it. Actual process cancellation/cache retention and server-mapping preservation were already verified by the automated real-exporter/GUI test. No new manual AP-room mapping check is claimed from these two disconnected-client logs. No source implementation, native build/deploy, dependency, commit or push was performed during this review; only evidence and README/roadmap status were updated. Existing 125-test and GUI smoke results apply. Catalog controls are ready to commit when requested. Next implementation milestone is RSMods launcher telemetry enable/disable and TCP-port controls, followed by client distribution/launcher integration and deferred scanner packaging.

**Catalog/UI commit follow-up — December 5, 2026.** The developer requested retaining the current testing/debug UI and adding a deferred Songs/Catalog cleanup/improvement step. Recorded that milestone in the phase table and committed README, preserving check order, assignment/eligibility and scanner cancellation/validation semantics. No UI implementation changed during commit preparation. At their explicit request, committed the six standalone scan/client/UI/test/documentation files as `c9b0927ec632502b9815edf6b8921372e50c1f75` (`Add client catalog scan and load controls`). Existing mixed-game documentation/status was included. Staged whitespace validation passed; the 125-test suite, real-exporter/GUI verification and developer manual confirmation apply. Working tree is clean and one commit ahead of recorded origin/main. No push, native change, rebuild or deployment was performed. Local catalogs, room saves, captures and environment files were excluded. Next remains RSMods launcher telemetry/port controls; broad Songs/Catalog polish is deferred before player-facing distribution.

### Catalog default-location research — December 5, 2026

At the developer's request, inspected the pinned AP 0.6.9 client/framework source and upstream primary source rather than implementing a path change. **Source-confirmed:** Utils.local_path documents that installation/source locations may be read-only. Utils.user_path chooses local/home based on write permissions; in this pinned version Windows home_path falls back to local_path, so it must not be described as an unconditional AppData location. Factorio uses user_path('factorio', 'config', 'apconfig.ini') and user_path('factorio', 'saves', 'Archipelago.zip'). ALttP's adjuster persists small settings using Utils.persistent_store, backed by user_path('_persistent_storage.yaml'). AP's JSON datapackages use cache_path('datapackage', game, checksum+'.json'); cache_path delegates to the existing platformdirs.user_cache_dir('Archipelago', False). SC2 stages downloaded releases in the OS temporary directory; game-required assets are a different category from this rebuildable catalog.

**Read-only local resolution:** the pinned environment's existing platformdirs dependency resolves the shared cache root to %LOCALAPPDATA%/Archipelago/Cache. Calling the path resolver did not create a catalog or migrate files. Upstream Utils.py and Factorio/Client.py still show the same relevant conventions. Sources: https://raw.githubusercontent.com/ArchipelagoMW/Archipelago/main/Utils.py and https://raw.githubusercontent.com/ArchipelagoMW/Archipelago/main/worlds/factorio/Client.py ; pinned local Utils.py lines 134-222/327-367, Factorio Client.py 488/642 and ALttP Client.py 671-675.

**Recommendation, not yet adopted:** use the client-side Utils.cache_path('rocksmith', 'catalog.json'), normally %LOCALAPPDATA%/Archipelago/Cache/rocksmith/catalog.json on Windows, for the automatically generated rebuildable catalog. This aligns with AP's cache convention rather than the earlier proposed separate Rocksmith2014Archipelago app-data root. Preserve explicitly selected imports/--catalog overrides and existing local-data/catalog.json during any future migration. Do not put gameplay.sqlite3 or other pending-check state in an expendable cache directory; persistent-state placement/migration needs separate treatment. The dependency-free scanner can continue accepting an output path supplied by the AP client. No implementation, dependency, test run, catalog move, commit or push was performed for this investigation; the current default remains repository-local pending user direction.

### Archipelago catalog cache default — December 5, 2026

At the developer's request, adopted `Utils.cache_path("rocksmith", "catalog.json")` for generated catalogs and automatic startup loading. The developer clarified that this is V1 with no legacy catalogs: no migration layer, copying or repository-local fallback is implemented. Existing `local-data/catalog.json` remains untouched and can be loaded explicitly through Browse, `/catalog` or `--catalog`. This supersedes the previous location recommendation and repository-local startup behavior.

**Source-confirmed.** `RocksmithCatalogStorage.py` delegates path resolution to the existing AP utility. The client supplies that destination to the AP-independent scanner and displays it in Catalog. Startup loads an explicit `--catalog` first, including missing/invalid paths (normal validation errors, no silent cache fallback); otherwise it loads the managed cache only when present. Resolving a path does not create directories or files. Successful scans still validate and atomically publish; failure/cancellation retention is unchanged. An explicitly loaded file remains independent of the managed scan destination. Gameplay SQLite placement and durable pending-check state are unchanged. No dependency, native/game change, deployment or commit is included.

**Runtime-verified locally, non-game.** All **129 tests pass with no skips**, including the nine native TCP harness tests and four new storage tests covering AP delegation, absent-cache behavior, unchanged existing files and authoritative explicit paths. Transcript: `Rocksmith2014-Archipelago/build/catalog-cache-tests.txt`. Actual Windows cache-location/manual startup verification remains pending; automated scan/UI verification uses an injected ignored cache to preserve the developer's existing catalog.

The real-exporter GUI smoke test also passed with an injected `build/catalog-ui-test/ap-cache/rocksmith/catalog.json`: initial UI path and scan destination matched, cancellation retained the loaded catalog/mapping, and a complete scan published/loaded **7,677 records**. A fresh context loaded the generated cache; an explicit selected JSON took priority. The previous repository-local catalog stayed byte-for-byte unchanged, the sampled game archive's size/mtime stayed unchanged, and the disposable AP room retained mapping fingerprint `2bfea6f3aefcc88310f9fb1945283ae1a4dffc69714200bbb5b343af2ce328e6`. File chooser and shutdown passed. Evidence: ignored `build/catalog-ui-test/cache-output.txt`, `scanning0003.png`, `loaded0003.png` and scratch `smoke.py`. No game process was launched or telemetry connection made. README provides the actual-cache/restart/override manual sequence; no native rebuild/deploy is needed.

### Saved installation folder — December 5, 2026

**Runtime-verified by the tester.** The developer confirmed the preceding cache-location test completed and worked correctly. This covers the instructed actual-cache scan/restart and explicit override sequence; no additional independent log inspection is claimed here.

At their request, added persistence for the selected installation directory; automatic Steam/default-location discovery remains a future task. **Source-confirmed:** the client uses existing `Utils.persistent_load`/`persistent_store` under category `rocksmith`, key `install_directory`, separate from the expendable JSON cache and gameplay ledger. Valid folders contain both Rocksmith2014.exe and songs.psarc. Browse selection, finishing a typed edit (Enter/focus loss), and starting a scan save the resolved path. Startup restores it without scanning or writing game files. Invalid/empty selections retain the previous preference; a saved folder that becomes unavailable remains visible for correction and normal scanner validation rejects it. Settings-write failures log a warning and do not block scanning. No new dependency or default-folder discovery was introduced.

**Runtime-verified locally, non-game.** All **134 tests passed, no skips**, including nine native TCP harness tests and five new preference tests. Actual isolated settings-file round-trip covers save/reload without modifying fake game files; invalid/incomplete selections do not write preferences, malformed/missing preference values default empty, disconnected folders remain visible, and a settings-write failure does not block a successful mocked scan/load. Transcript: `Rocksmith2014-Archipelago/build/catalog-install-settings-tests.txt`. A Kivy/UI smoke check with isolated in-memory preferences verified restored field text, scan-triggered saving and restoration in a fresh context, cancellation and unchanged room mapping. It reused the previous validated full export rather than rescanning. Evidence: `build/catalog-ui-test/install-settings-output.txt`, `scanning0004.png`, `loaded0004.png`; no real user preference was overwritten. Manual Browse/type/restart validation is next. README updated. No native rebuild/deploy, commit or push performed.

**Manual validation follow-up.** The developer confirmed the test completed and the selected installation folder restored correctly after restarting the client. This is tester-confirmed runtime evidence; no independent client-log inspection is claimed. They authorized committing the cache-location and installation-folder changes together. Automatic installation discovery remains deferred. The existing 134-test/UI results apply; only documentation changed during commit preparation.

Committed the eight standalone source/test/documentation files as `5e94d81` (`Use Archipelago catalog cache and remember installation folder`). Staged whitespace validation passed. The standalone working tree is clean and one commit ahead of origin/main; no push was performed. Local catalogs, logs, settings, test artifacts and unrelated RSMods project edits were excluded. The master roadmap remains a workspace-level document outside the standalone repository.

### RSMods launcher telemetry controls — December 5, 2026

The developer reported pushing the catalog/preferences commit and authorized implementing native launcher enable/disable and TCP port controls. No deployment, game launch, branch change, commit or push was performed in this task. Existing unrelated DLL.vcxproj / DLL.vcxproj.filters edits were preserved.

**Source-confirmed.** Added a standalone Archipelago settings panel to the existing WinForms launcher: enable checkbox, integer port control constrained to 1–65535, auto-save and explicit restart/default/loopback/Debug-DLL text. Model and panel live under `GUI/Archipelago/` and are registered in GUI.csproj. The existing settings dictionary now reads/preserves/writes `[Archipelago] EnableTelemetry` as 0/1 and `TelemetryPort` as a decimal integer, including when unrelated mods are saved. Loading controls does not save. These startup edits reuse SaveSettings_Save with a restart flag that suppresses the normal live `update all` message; all existing callers retain their old behavior. Missing enable key preserves the existing Debug-enabled default; invalid enable values fail closed. Resetting all launcher settings restores these defaults. No native observers or gameplay policy changed.

Native startup config now parses `TelemetryPort`, defaults to 53513 and logs invalid input/fallback. Port and enable state are latched in OnInitialize; OnEnabled starts the existing loopback bridge on that port. Existing diagnostic RSMODS_TELEMETRY_PORT still overrides the INI; invalid diagnostic input retains the configured port. Native and GUI numeric parsing reject empty, zero, negative/signed, fractional, trailing-junk, overflow and out-of-range values. The disabled path still returns before installing observers or starting telemetry; Release remains disabled. The client already supports --telemetry-port, so no Python implementation or protocol changes were required. A compile-time assertion keeps native configuration/bridge defaults aligned.

**Runtime-verified locally, non-game.** Debug/Win32 native build succeeded through build-rsmods.sh with automatic deployment disabled; final DLL SHA-256 `5bee2beff53101e312cf2f7a03aa25180abbfe61e0b3794c028c89a7101b39e6`. The existing two missing detours.pdb link warnings remain. Debug/x64 GUI build succeeded using its declared NuGet dependencies; no new dependency was introduced. GUI post-build game copying was suppressed. New `GUI/Tests/BuildAndRun.ps1` performs local runtime-library/CustomMods staging and tests the built assembly against a disposable fake install without constructing the normal game-facing MainForm. Tests passed section-aware parsing, invalid/boundary values, restored control bounds/state, no load-time saves, one save per edit, actual full-dictionary INI round trip, telemetry preservation across unrelated saves and retention of known unrelated settings. The settings panel was rendered and the screenshot visually inspected: labels/controls/restart guidance are visible.

Extended native config tests pass under Win32 C++20 /W4 /WX: default and valid boundary ports, invalid INI fallback, disabled settings retaining their port, immutable previously read values, shared parser behavior for valid/invalid diagnostic overrides, and prior enable/Release restrictions. Repeatable entry point: `DLL/Mods/Tests/BuildTelemetryConfigTests.ps1`. All **134 Python/AP tests passed with no skips**, including nine existing native TCP harness tests; bridge worker/protocol code is unchanged. Evidence under ignored `Rocksmith2014-Archipelago/build/launcher-telemetry/`: gui-build.txt, gui-tests.txt, controls.png, native-config-tests.txt, final-native-build.txt and client-tests.txt.

**Manual runtime validation pending.** README in both repos documents keys, startup-only semantics, default/override precedence and safe build/test commands. The standalone README gives an installed-game sequence: disabled startup (no observers/listener), enabled port 53514 with matching client, then restored default 53513 and default client. No AP server or song play is needed. The native build/deploy scripts handle only DLL/PDB; run the GUI test/build script separately and open the built `Installer/Resources/RSModsGUI/RSMods.exe` for the new tab. Automatic installation discovery, wider UI polish and client/scanner distribution remain deferred.

### Launcher settings runtime test passed — December 5, 2026

**Runtime-verified by the tester.** The developer confirmed that settings persisted, telemetry disabled correctly, and the client connected on both test ports (53514 and restored default 53513); Rocksmith, client and launcher were all closed afterward. This supersedes the pending manual gate above. The disabled/custom-port observations and launcher persistence are attributed to that explicit confirmation; their earlier native logs are not independently available in the final-run log inspected here.

The final native log independently shows startup enabled=1, debug_build=1, ini_loaded=1, invalid_value=0, port=53513, invalid_port=0; loopback listening at 2.20 seconds, client connection at 14.01 seconds, disconnection at 18.92 and stopped at 22.36. Session `7a05c33d-a7b8-4547-9017-d322b6ca940c`. No telemetry fault/error appeared in that inspected run. Installed INI currently has EnableTelemetry=1 and TelemetryPort=53513. A copy of this log is preserved outside source control at `Rocksmith2014-Archipelago/build/launcher-telemetry/manual/RSMods_debug-default-port.txt`.

Read-only installed-artifact inspection records DLL SHA-256 `e8ea4b8e50f50104354d1fca73a622d8c4ff57a6ce0a8c9ceac2d0b7b6f3d46f`, timestamp December 5 15:13:08 local, and game executable SHA-256 `0d42e2ff3c7af6843ecb81259cc64f1ddefa1397b7ce53fdcf0a05d0b61a0dc3`. This is the tester's rebuilt/deployed binary; it differs from the earlier agent-built hash, so no byte-for-byte build equality is claimed. Prior local native/GUI/134-test results apply to the unchanged source. Only documentation/evidence changed during this review; no rebuild, deployment, commit or push performed. Next: commit this verified increment when requested, then client packaging/Archipelago launcher registration; scanner bundling and clean-install validation remain part of distribution work.

Deployment backup: `backups/rsmods-20261205-151307-RA3Jgo` (completed-marker present). Native checkout base remains `c9a6e0898795885b125304d8101c609d18fd2f1e` plus the pending launcher/config source changes; configuration Debug/Win32. Unrelated native project-file edits remain excluded from this implementation's intended commit scope.

### Pre-commit conventions review — December 5, 2026

The developer requested checking minimal scope/current conventions, specifically questioning new GUI build scripts. **Source-confirmed:** RSMods already builds GUI/GUI.csproj through RSMods.sln, with solution Debug/Win32 mapped to GUI Debug/x64; AppVeyor uses the existing solution and only the established framework test runner. The new telemetry feature needs no additional build pipeline. Removed the uncommitted GUI/Tests/BuildAndRun.ps1 and DLL/Mods/Tests/BuildTelemetryConfigTests.ps1 wrappers. Historical test evidence above describes the runners actually used; those descriptions are superseded as current build instructions. Copies remain only in ignored build/launcher-telemetry/ as local evidence, not repository tooling. Both READMEs now point to the existing GUI project/Visual Studio/MSBuild workflow and retain suppression of automatic game copying for controlled local builds.

Retained the focused C#/C++ regression sources. Removed the optional screenshot/form-rendering branch from the C# test because capture was a local diagnostic concern. **Runtime-verified locally, non-game:** compiled the reduced test directly with the existing .NET C# compiler against the previously built, unchanged launcher; parsing, bounds, controls, actual INI round trip and unrelated-save preservation still pass. Native/production GUI source was unchanged in this review, so the prior builds, 134-test suite and developer's disabled/custom/default-port runtime confirmation still apply. No deployment or repeat in-game test was needed for removal of wrappers/test-only capture. Whitespace validation passes.

**Scope findings.** GUI.csproj changes add only the two required compile entries (plus an end-of-file newline); existing post-build behavior, solution configurations, dependencies and CI are unchanged. The feature reuses the launcher settings dictionary/save path and native startup configuration. Numeric ports are read at initialization; no per-frame work, observers, bridge worker/protocol or gameplay eligibility policy changed. The small section-aware C# reader preserves the numeric 0/1 semantics and native-style manually edited INI spacing, whereas the older generic reader assumes formatted global keys/on-off values. Existing dictionary-based rewriting of known settings is retained, not replaced with a general INI framework.

**Remaining convention difference, explicitly identified:** existing main-form controls are designer-created in UI.Designer.cs; the new isolated Archipelago panel/tab is assembled in code. This keeps the tested change localized, but the tab does not appear in the main form's visual designer. That tradeoff remains for review before commit rather than claiming complete designer-convention alignment. No production UI restructuring was performed during this review. Unrelated DLL project/filter edits remain preserved and outside intended commit scope. Nothing committed or pushed.

### WinForms designer alignment — December 5, 2026

At the developer's explicit request, moved the Archipelago tab and all seven fields (tab, checkbox, numeric port and four labels) into the existing UI.Designer.cs partial class. **Source-confirmed:** initialization, field declarations, parent control membership, tab order, numeric bounds/default, BeginInit/EndInit, layout suspension/resumption and event subscriptions now follow the surrounding designer conventions. The tab uses the same Azure background as other tabs. Named Save_ArchipelagoTelemetry / Save_ArchipelagoPort handlers are in the existing Save Setting Middleware region in UI.cs; saved values and invalid-value warning visibility load in PriorSettings_LoadModSettings while the existing AllowSaving flag remains false. Handlers reuse the existing dictionary/save path and restart-only flag. Removed the programmatic TelemetrySettingsPanel class and its GUI.csproj entry, leaving only the numeric/section-aware settings model as an added production compile entry. No DLL/protocol/gameplay behavior changed.

**Runtime-verified locally, non-game.** The existing Debug/x64 GUI project builds successfully. The settings regression source was adapted to test parsing, bounds, real dictionary/writer round trips, enabling without losing a custom port, unrelated-save preservation and read-without-creation; assertions for the removed custom panel were removed rather than simulating the new full MainForm startup. The revised test passes against the built launcher. All **134 Python/AP tests pass with no skips**, including the nine existing native bridge harness tests. A disposable preview rendered only the actual new designer initialization/layout statements with inert event handlers, and its screenshot was visually inspected for visible controls/text. This verifies isolated layout, not full launcher constructor behavior, saved-value loading or Visual Studio designer round-trip editing. No normal launcher/game process was started. Ignored evidence under build/launcher-telemetry/: designer-build-final.txt, designer-settings-tests.txt, designer-client-tests.txt, DesignerPreview.cs/exe and designer-tab.png. These scratch artifacts are not build tooling or source-commit content.

**Build-instruction correction.** During the first designer build, PostBuildEventUseInBuild=false alone did not suppress the C# project's existing post-build event: it staged 48 local library files. Its hard-coded C:/Program Files (x86)/Steam/steamapps/common/Rocksmith2014/RSMods game-copy destination was checked and absent; the actual G: installed DLL timestamp remained December 5 15:13:08, so no game copy occurred. Cleared PostBuildEvent explicitly on the verified final build and corrected both README commands to include /p:PostBuildEvent= as well as the skip flag. The normal project/CI post-build configuration itself is unchanged. No new wrapper script or dependency was introduced.

Whitespace checks pass. No deployment, native rebuild, commit or push performed; unrelated native project/filter edits remain untouched. The prior tester-confirmed disabled/custom/default-port results apply to unchanged native behavior, while a short normal-launcher visual/edit/reopen check remains appropriate for the final designer-based layout. No repeat full gameplay sequence is needed for this UI-only alignment.

### Commits and remaining-work inventory — December 5, 2026

At the developer's request, committed the eleven intended native/GUI/test/documentation files as RSMods `1251b726ec99acf3b99f54d965d533465f9e567a` (Add launcher telemetry enable and TCP port controls), excluding the unrelated project/filter edits. Committed the standalone README as `e73e7bb0ef2de2976407aec3b2c4ac62aee5fb68` (Document RSMods launcher telemetry settings and validation). Staged whitespace checks passed. No tests were repeated for commit-only work; the recorded final GUI build/settings regression/134-test results apply. The developer subsequently reported pushing. Read-only Git inspection shows both branches match their recorded tracking refs and both working trees are clean. RSMods now has developer commit `173f80b` atop the feature commit, containing the previously excluded DLL project/filter edits. No agent push was performed.

**Current inventory, source-confirmed against the world/options/client and recorded runtime evidence:**

1. **Client packaging and Archipelago launcher registration (recommended next).** Define/install the external client and its resources without relying on tools/dev.py, .dev or a source checkout. Register a normal client entry point with a compatible stock AP installation. A .apworld generation archive already exists; it currently excludes the external scanner/client tools. Preserve the existing CommonClient interaction conventions.
2. **Scanner distribution.** Remove the sibling RSMods/GUI/Lib runtime dependency through an agreed packaging approach; verify redistribution terms and declare/check the scanner prerequisites. Keep generation independent of local scanning and client-only parser dependencies.
3. **Production native delivery.** Telemetry is intentionally Debug-only, including hook code. A production-ready native build needs deliberate support/enable defaults, controlled diagnostics, executable/version guards and installer/update/rollback handling. The accepted development profiling spot check is complete; repeat profiling only for material implementation changes or anomalies.
4. **Packaged settings and durable data.** Preserve default cache/explicit catalog paths and saved install folder. Choose a persistent packaged-client location for the gameplay ledger (currently repository logs/rocksmith-gameplay.sqlite3), distinct from an expendable cache. Ensure custom-port setup is clear on both sides and restart/error status remains understandable.
5. **Songs/Catalog UI cleanup before player-facing distribution.** Improve song/artist/arrangement/check grouping, long text/path wrapping, sizing/scrolling, navigation and error/progress clarity while preserving fixed mapping and eligibility behavior. This remains deferred during current debugging unless selected as the next milestone.
6. **Stock/clean-install and hosted validation.** Install the built APWorld on a compatible stock AP environment, generate/host normally, launch the packaged client, scan/assign/play and verify cross-game checks/goals. Exercise missing scanner libraries, unavailable library content, unsupported native builds, port mismatch, disconnect/restart and safe update/rollback paths. Current local mixed-game and offline-recovery gates are already complete; do not present them as untested. Confirm ID namespace/distribution permissions before public distribution.
7. **Original gameplay feature expansion.** Current generation exposes 1–50 generic completion checks, song/arrangement exclusions, ordered Song Unlocks and final Encore Clear. Continuous single-attempt active-time checks are a priority candidate but are not generated yet. Accuracy thresholds, accessible difficulty/goal options, instrument/arrangement selection and arrangement unlock progression need definition and implementation. Time checks must fit assigned chart duration and retain pause/restart/RR semantics; accuracy must use validated current-attempt counters. Mastery/Score Attack/lessons/Guitarcade remain separate telemetry investigations. Logical song access is intentional for the prototype; physical song hiding is not an established requirement.
8. **Explicitly deferred convenience/automation.** Automatic Steam/default install discovery, incremental per-archive scan caching, GitHub Actions with the pinned AP dependency, broader game/AP/build compatibility and Wine/Proton. Reuse of an existing catalog already avoids reparsing archives on every join. These are not prerequisites for another controlled local completion-only test.

This inventory distinguishes a working completion-only development prototype from a distributable build and from the broader gameplay feature set. No implementation, dependency, build, deployment or new commit was performed for the inventory; only the workspace roadmap was refreshed. The README's older Next milestones list still contains historical completed gates and should be refreshed alongside the next planned source/documentation increment.

### Planned YAML configuration pass — December 5, 2026

At the developer's request, added a dedicated YAML configuration pass **during or immediately after instrument and arrangement options**. The developer has additional configuration ideas to bring to that milestone; review those and propose useful settings then, without treating a speculative option list as approved requirements now. Cover clear names/descriptions, sensible defaults/ranges, option interactions, accessibility/difficulty presets and whether each setting belongs in generated slot data or local client preferences. Candidate discussion areas include instrument/arrangement requirements, check types/thresholds, song eligibility/exclusions, progression and goals. Final scope remains to be agreed at that milestone. Implement and validate the agreed options with example YAML, generation/assignment/client tests and documentation, including short charts and insufficient eligible catalogs where relevant. No YAML or implementation changes are part of this planning update.

### Client packaging and Archipelago launcher registration — December 5, 2026

At the developer's explicit request, implemented an installable client/APWorld candidate using the pinned framework's APQuest/SC2 component convention. **Source-confirmed:** `rocksmith/components.py` registers one URI-capable Rocksmith 2014 Client component, imports the entry point lazily, and delegates process lifecycle to LauncherComponents.launch. Client modules moved from top-level prototype files into `rocksmith/client/` with relative imports; tests/dev commands now use that canonical package. No duplicate runtime copies or global import aliases are maintained. The catalog/diagnostic receiver remain directly runnable stdlib tools, and their focused tests still run with site-packages disabled. Generation imports only world definitions and lightweight component registration; a source-free subprocess test confirms no client runtime/UI/scanner imports at world load.

The existing tools/dev.py build command now includes the bundled PowerShell resource alongside Python files in lowercase rocksmith.apworld. No new build wrapper, executable packager, dependency, CI workflow or core patch was added. The client uses CommonClient's base parser and URI helper, preserving prompts, explicit catalog/ledger overrides and custom ports. URI credentials are separated from the address passed to the connection validator. Gameplay/assignment/slot schemas, check IDs and native TCP protocol are unchanged.

The default durable ledger is now `platformdirs.user_data_dir('Archipelago', False)/rocksmith/gameplay.sqlite3`, normally `%LOCALAPPDATA%/Archipelago/rocksmith/gameplay.sqlite3`, distinct from the expendable catalog cache and installed APWorld. This uses an existing AP dependency. Explicit --gameplay-store paths remain authoritative; no old development database/catalog is automatically moved or deleted. Scanner code uses importlib.resources.as_file so the exporter remains available until child exit/cancellation when loaded from ZIP. Packaged scans find the two existing parser DLLs in the selected game's RSMods folder; only loose-source development retains the sibling RSMods/GUI/Lib fallback. No parser DLL or game asset is redistributed. Missing scanner prerequisites still allow JSON loading/gameplay.

**Runtime-verified locally, non-game.** Source and ZIP suites pass **144 tests**, including nine native TCP harness tests and ten new packaging/launcher/resource/storage tests. The ZIP run covers all prior completion, assignment, persistence, failure/cancel and server regressions using archived modules. A source-free subprocess checks lazy registration and temporary resource extraction. Separate Python -S tests pass 11 catalog tests and 17 diagnostic/transport tests, proving no site-package requirement for those tools. An archive-only Kivy smoke test loaded an explicit two-record catalog, ran a real installed-library scan through the extracted resource and installed parser DLLs, and loaded **7,677 arrangements** into an isolated ignored cache. The sampled game archive size/mtime stayed unchanged and real saved preferences/catalog cache were not overwritten. Screenshot archive-ui0001.png was visually inspected. Evidence is ignored under build/packaging/.

**Stock compatibility evidence.** The user's existing %PROGRAMDATA%/Archipelago distribution is 0.6.8 (frozen Python 3.13.15), older than the prototype's declared 0.6.9 minimum. Copied only its runtime/data/executables into ignored build/packaging/ap-0.6.8 and tested there; installed APWorlds/core/registry were not modified. A temporary test manifest first permitted 0.6.8, then actual frozen generation, registered-client help/startup, catalog load, real server authentication/assignment and rejoin restoration passed. Ten-check room `85979157254460514952`, slot RocksmithPlayer, fingerprint `5566f687dac609d561641dd5a9c57b105d25849bcfc63450c8bb9e169a1356a4` restored unchanged. Server ran at localhost:38287 with saving disabled and was stopped after the test; closed stdin prevented console /exit, so only the verified isolated server PID/path was terminated. No real Rocksmith process or default game telemetry port was contacted. A further frozen client startup exercised gameplay-runtime/SQLite initialization and orderly exit on an unused test port with an ignored explicit ledger; connection refusal was expected. Based on that evidence the final manifest is world version **0.1.1**, minimum AP **0.6.8**. Development remains pinned to source 0.6.9; other versions remain unverified.

Final candidate: `Rocksmith2014-Archipelago/dist/rocksmith.apworld`, SHA-256 `055d8c2de79433aa132bcc0c36022bc5edf82afab46630162df4393014e9415b`. Test artifacts include source-tests.txt, archive-tests.txt, archive-ui.txt, stock-generation.txt, stock-client-start.txt, stock-client-join.txt, stock-client-rejoin.txt, stock-gameplay-start.txt and stdlib test logs. No normal windowed frozen launcher/client interaction or real gameplay with this packaged candidate is claimed yet; the source GUI/archive layout and prior native/gameplay evidence do not replace that manual gate.

Prepared a fresh manual one-check room using the final archive and isolated stock 0.6.8 generator: seed **12352**, room **02971130794895653005**, slot **RocksmithTest**, South Park Theme / Primus / primary Lead, PersistentID **86B6B5773BD33AB14A73C584C1A320CA**, duration 38.127s. YAML/catalog/ZIP are under ignored build/packaging/manual/. No save/ledger or accepted check was created for this manual room. README contains stock Install APWorld/restart/component startup, loading the one-record catalog before first join, real normal completion and client restart/restore steps. No native rebuild/deployment is needed. No commits/pushes or additional source dependencies were introduced. Native RSMods checkout is untouched; parser redistribution and production native distribution remain separate milestones.

### Installed APWorld/client runtime test passed — December 5, 2026

**Runtime-verified by the developer and corroborated by logs/ledger.** The developer confirmed following the full manual sequence: stock APWorld installation, launcher startup, real song completion and reconnect recovery all worked, then Rocksmith/client/server/launcher closed. No relevant running processes remained during inspection. Installed %PROGRAMDATA%/Archipelago/custom_worlds/rocksmith.apworld SHA-256 is `055d8c2de79433aa132bcc0c36022bc5edf82afab46630162df4393014e9415b`, exactly matching the tested candidate. The installed game DLL remains `e8ea4b8e50f50104354d1fca73a622d8c4ff57a6ce0a8c9ceac2d0b7b6f3d46f`; no native rebuild/deployment was performed by the agent.

Room `02971130794895653005`, seed 12352, stock AP/client 0.6.8, slot RocksmithTest. The client loaded the one-record catalog at 20:11:08 local, joined at 20:12:10 and received assignment fingerprint `e2166aad8a728838e8b84bbc33b9113117e75493df7050e266dfd104458854cd`. Native session `3e4e28eb-ac18-4c1f-81a7-d0563f19bebb`, port 53513, attempt/event 1, correct Lead ID. Review result retained active_ms=33908 (above half of 38.127s), eligibility true, no invalid reason and fresh review counters (118 hit / 19 missed / 137 total). The default persistent user-data ledger has exactly one accepted completion decision and one accepted location, 1381171457, scoped to this room/mapping/session/event.

At 20:15:09 the server delivered Encore Clear once and announced the player's goal/team completion. A new launcher-started client at 20:15:31 auto-loaded the shared full catalog (7,677 records), rejoined at 20:15:42 and restored the same assignment fingerprint; no second Encore Clear delivery appears. Its repeated goal status message is idempotent, not a duplicate reward. The server closed at 20:16:04 and the room APSAVE is present. Initial telemetry refusals before game startup and a connection attempt to the previously selected remote address preceded the successful localhost join; these recovered and are not counted as a failure-free startup trace.

Evidence archived outside source control at `Rocksmith2014-Archipelago/build/packaging/manual/evidence/`: RSMods_debug.txt, original/restarted client logs, launcher logs, server log, room APSAVE and a consistent SQLite backup made from the source ledger opened read-only. Catalog/ZIP fixtures remain in the parent manual directory. This closes the installed-client packaging/launcher/gameplay gate on this existing Windows machine, not a fresh-machine or public-host certification. Prior 144-test results apply to unchanged implementation; only README/roadmap/evidence changed in this review. No new dependency, build, deployment, commit or push performed. The verified packaging increment is ready to commit on request.

**Packaging commit follow-up — December 5, 2026.** At the developer's explicit request, committed the 27 intended source/test/documentation paths as `3264b426afb858cbe522ce4ba2eb98f4339c9185` (`Package Rocksmith client and register Archipelago launcher component`). Git records nine prototype-to-package file moves; no duplicate runtime implementations remain. Staged whitespace validation passed. The recorded 144-test ZIP suite, source/stdlib/frozen runtime checks and developer's installed-client completion/reconnect test apply; no implementation changed or tests were unnecessarily repeated for this commit. APWorld binaries, runtime logs, catalogs, room saves, SQLite data, scratch tools and local environments remain ignored/excluded. Standalone working tree is clean and one commit ahead of origin/main; RSMods is clean and untouched. No push or deployment performed. The workspace-level roadmap is outside both repositories.

### Production native build support — December 5, 2026

The developer reported pushing the packaging commit, then explicitly authorized production RSMods build support and tests. **Source-confirmed:** removed the telemetry events' Debug-only compile guards; the same three bounded pass-through observers now compile in Debug and Release Win32. The existing Remastered checksum `0x00B13D7C`, image base `0x00400000`, Resume/Restart literals and accepted branch bytes, Loft prefix/RET8 and detour safeguards remain. Loft and both action signatures are validated before any target is patched. Installation reports readiness; unknown images/signatures or a failed required observer leave the module inactive, skipping sampling/TCP. If an installation failure occurs after an observer was successfully patched, that bounded pass-through observer remains process-lifetime; no live unhook or new target/offset was introduced.

Startup config now requires **EnableTelemetry=1 explicitly in both configurations**; missing/invalid settings default off. Existing explicit 0/1 and port values remain authoritative. This deliberately replaces the earlier missing-key Debug-enabled default to keep ordinary RSMods installs opt-in. Added hidden/restart-latched **VerboseTelemetry=0/1**, default zero; invalid values stay quiet without enabling/disabling otherwise valid telemetry. The GUI model defaults off, preserves the hidden verbosity key during all dictionary-based saves, reports invalid values and uses designer-based help consistent with Release support. No new GUI build scripts, project layout, dependency, global logger behavior or client protocol changes were introduced.

Quiet mode retains startup, hook/install errors, attempt changes, one retained-result summary and TCP lifecycle logging. It suppresses detailed identity, heartbeat/menu-marker and native-drain formatting/output. Sampling, timing, RR/restart interpretation, counters, result retention and TCP snapshots/results are unchanged, preserving future-check signals. File logging retains the existing opt-in RSMods_debug.txt convention; ordinary Release builds allocate no debug console. Startup log schema is now **2** and distinguishes requested_enabled from the effective supported enabled state, plus debug_build, verbose, invalid flags and port. Failure logs identify required_hooks_unavailable. Native networking still accepts only negotiation/ACKs on loopback.

The existing workspace build-rsmods.sh was extended, not replaced: default Debug retained; **RSMODS_CONFIGURATION=Release** selects Release/Win32, invalid configurations are rejected before MSBuild, automatic post-build copying is disabled and deployment remains separate. Bash syntax/help/invalid-input checks passed. This helper is a workspace file outside both repositories; normal Visual Studio Release/Win32 builds remain supported. Native configurations share Installer/Resources outputs, so the final successful output was explicitly left as Release.

**Runtime-verified locally, non-game.** Final native Debug/Win32 and Release/Win32 builds pass, with only the existing two missing-detours.pdb LNK4099 warnings. Debug DLL SHA-256 `d72c51aa8a3e87310681a24697c2ae389613888adb852627bc1f4272f4213ee8`; final Release DLL SHA-256 **548453f6dbe0c23e8a8c9360656201a767fa44c599d09b19d4a129d9dc2db702**. Release import inspection shows the existing Windows/DirectX dependencies and no Debug CRT dependency. Release/x64 GUI build and real INI round-trip regression pass, including off-by-default, invalid verbosity and preserving VerboseTelemetry=1 during normal saves. Native configuration/image-guard and attempt/result tests pass compiled under /O2 /W4 /WX in both Debug (/MTd, _DEBUG) and Release (/MT, NDEBUG); valid/invalid image identity, port boundaries, opt-in/disable/invalid settings, verbosity independence and latch behavior are covered. Standalone Debug and Release harnesses for the real bridge implementation also built. All **144 packaged-client Python/AP tests pass with the newly built Release bridge harness**, including its nine native transport tests. The local disposable runner is only under ignored build/production-rsmods/, not source tooling.

Evidence: ignored `Rocksmith2014-Archipelago/build/production-rsmods/` contains debug-build-final.txt, release-build-final.txt, release-dependencies.txt, native-tests-final.txt, gui-build.txt, gui-tests.txt and python-release-transport-tests.txt. The shared output is the final Release DLL/PDB; the Debug artifacts were preserved only in this ignored evidence directory. Installed game DLL remains `e8ea4b8e50f50104354d1fca73a622d8c4ff57a6ce0a8c9ceac2d0b7b6f3d46f`; no game/INI modification, deployment, in-game runtime, commit or push was performed. Release behavior is **not yet runtime-verified in Rocksmith**; compiler/unit/transport tests do not substitute for it. The accepted prior performance spot check is retained; no new performance claim or mandatory repeat benchmark is made.

Prepared a fresh manual South Park Theme / primary Lead fixture with the already installed-compatible APWorld/client 0.1.1: **seed 12353, room 32939414838198795485, slot RocksmithTest**, existing verified Lead PersistentID `86B6B5773BD33AB14A73C584C1A320CA`, duration 38.127s. YAML/catalog/ZIP are under build/production-rsmods/manual/. Generated through the existing isolated stock 0.6.8 generator; no manual room save/check/ledger was pre-created. Both READMEs document defaults, quiet/verbose behavior and compatibility limits. Standalone README contains Release build/GUI build/separate deployment plus disabled cold start and enabled quiet pause/Resume/Restart/RR-rejection/clean-completion/reconnect sequence. No APWorld/client rebuild or reinstallation is needed because only native source and documentation changed. Production distribution/parser licensing and broader-build certification remain separate work.

### Release in-game validation passed — December 5, 2026

**Runtime-verified by the tester and corroborated by native/client/server logs and durable ledger.** The developer confirmed following the complete Release sequence exactly: disabled startup, pause/Resume/Restart/RR rejection, clean completion and reconnect recovery worked; game/client/server/both launchers were closed. No relevant running processes remained during inspection. This closes the pending Release functional gate for the tested Windows Remastered configuration, not other executables or a new performance certification. Visual observations such as pause/resume operation and absence of a native debug console are attributed to the tester's sequence confirmation; quiet logs intentionally do not retain detailed Resume drain records.

Saved disabled-runtime.txt shows startup_schema=2, enabled=0, requested_enabled=0, debug_build=0, ini_loaded=1, port=53513, verbose=0 and no invalid flags, followed by hooks/sampling/TCP skipped. There are **zero** observer/listener/attempt/result tags in that disabled run. Enabled log shows all three observers installed, effective/requested enabled=1, debug_build=0 and verbose=0; there are **zero** detailed identity/heartbeat/native-drain log lines. Session `007a677e-b216-4cd5-84db-dc001c13c6a9`, listening at 2.22s and client connected at 2.35s, stopped at 297.69s.

Attempt 1 started at 113.61s and ended at 133.93s for full_song_restart (active_ms=8781); attempt 2 started at that restart, became ineligible at 149.98s for riff_repeater_opened (active_ms=9032), and left the song at 174.33s with active time still 9032. No completion decision/accepted check exists for those attempts. Clean attempt 3 started at 194.66s and reached review at 233.29s: eligible, no invalid reason, active_ms=34113, correct Lead ID `86B6B5773BD33AB14A73C584C1A320CA`, fresh review counters 113 hit / 24 missed / 137 total (82.481752% diagnostic accuracy). Its active time exceeds half of the 38.127s chart. Native result event 1 is the only accepted decision/check for this session and room.

Room `32939414838198795485`, seed 12353, slot RocksmithTest; assignment fingerprint `95cc6355d1d71dbb582f4d4cbfaa78f1e1c6932978aaf3e23f5f2d6488c29ce1`. The server delivered Encore Clear and confirmed goal at 21:01:06 local. The restarted stock AP 0.6.8 client restored the same fingerprint at 21:01:48; repeated goal status was idempotent and no second Encore Clear delivery appears. Server closed and APSAVE was written at 21:02:15. Ledger inspection confirms exactly one accepted location 1381171457 for this session/room/mapping, and the RR claim is marked Native attempt became ineligible.

Tester-built and installed Release DLL SHA-256 match: **d0dc65796be565ca956b1f8d94c2e0832c13b5b4654502b8f1ff45c0fafc6ae2**. This is the tester's rebuild, distinct from the earlier agent-built candidate hash. Game executable SHA-256 remains `0d42e2ff3c7af6843ecb81259cc64f1ddefa1397b7ce53fdcf0a05d0b61a0dc3`. Deployment backup `backups/rsmods-20261205-205210-rNjgQi` has its completed marker. Native checkout base is `173f80be556bac2bd2664b8bc49b331bbe6fc10e` plus pending production changes, configuration Release/Win32. Agent did no deployment or game launch.

Evidence archived outside source control in `Rocksmith2014-Archipelago/build/production-rsmods/manual/evidence/`: disabled/enabled native logs, both client logs, launcher logs, server log, room APSAVE and a consistent SQLite backup made from the live file opened read-only after the apps were closed. Both READMEs and current phase status updated. Existing native/GUI/144-test results apply to unchanged implementation; no unnecessary test rerun or profiling was performed for this review. No source changes, dependency, build, deployment, commit or push. Production Release support is ready to commit on request; parser/native redistribution, fresh-machine/public-host tests and future check/YAML work remain separate milestones.

**Release support commit follow-up — December 5, 2026.** At the developer's explicit request, committed the twelve intended native/GUI/test/documentation files as RSMods `c6dd530` (`Support opt-in production Release gameplay telemetry`) and the standalone README as `54b5d38` (`Document production Release telemetry and runtime validation`). Staged whitespace checks passed; the recorded native Debug/Release, GUI, 144-test Release-harness and developer in-game Release results apply to unchanged code. Both repositories are clean and each is one commit ahead of its recorded tracking branch. No push, build or deployment was performed for commit preparation. Generated artifacts, captures, room saves, SQLite databases and local runners were excluded. The existing build-rsmods.sh extension and this roadmap remain workspace files outside both repositories; normal VS/MSBuild production support is fully contained in the native source commit.
## Bundled offline Python catalog scanner — December 5, 2026

**Implemented, source-confirmed.** The standalone APWorld now contains unmodified,
pinned wheels for rsrtools 1.1.0, PyCryptodome 3.23.0, Pydantic 2.12.5/core 2.41.5,
SimpleJSON 3.20.2, TOMLI-W 1.2.0, typing-extensions 4.15.0, annotated-types 0.7.0,
and typing-inspection 0.4.2. Original distribution metadata and licenses remain in
all nine wheels. A source-controlled manifest hashes each wheel and extracted file.
No changes to Archipelago core, its requirements, the developer environment's installed
packages, or RSMods. The former PowerShell exporter moved to `tools/reference/` and
is excluded from the APWorld; it remains an independent development comparator.

**Architecture.** Dependencies extract on demand into `Utils.cache_path("rocksmith",
"scanner")/<manifest-sha256>`. Completed caches are validated/reused; damaged ones
are quarantined and rebuilt atomically. Extraction does not run pip or download anything.
A separate spawn worker uses a stdlib runpy target and extracted reader/loader resources,
so dynamically ZIP-loaded source development and frozen AP both work without importing
game generation/client GUI code in the scanner. Imports stay inside the worker; an
already-loaded typing-extensions is reused only at the exact pinned 4.15.0 version.
Other preloaded conflicts fail clearly instead of replacing existing modules.

Only manifests and optional toolkit metadata are requested from Welder, in read mode.
The adapter retains the 16 MiB per-manifest size limit via the pinned reader's private
TOC (no public size accessor). Optional toolkit failures do not invalidate song data.
Unknown/null values and entry-ID fallback preserve the existing catalog schema. Full
success and Catalog validation are still required before atomic catalog replacement;
cancellation, timeout and failures preserve the old catalog and reap the worker.

**Runtime-verified automatically.** An isolated stock AP 0.6.8 installation ran the
packaged scanner under frozen 64-bit Python 3.13.15. Cold/warm extraction/scanning passed;
reader, AES, and native Pydantic core origins were checked against the private cache.
External socket connections/name resolution were denied in the parent (loopback allowed
for Windows asyncio); every Python socket audit event was denied in the worker, with
explicit rejection probes. No machine-wide network settings were changed. Both scans
returned 7,677 arrangements from 1,707 archives, with no errors. A fresh run of the old
PowerShell/.NET scanner returned the same library. Every arrangement field and all
per-archive metadata matched; only parser identity/hash, generation time and timestamp
formatting intentionally differ. Game archives were only opened for reading.

**Tests.** All 150 tests passed in 44.301 seconds against the built APWorld ZIP, including
all nine existing Release native TCP harness tests. New coverage includes wheel corruption,
cache reuse/repair, real independently constructed encrypted PSARC reads with socket access
blocked, optional malformed toolkit metadata, truncated archive rejection, validation and
atomic publication failures, cancellation, unexpected worker exit and worker termination/join.
The archive still imports/registers lazily without reader/native dependencies in generation.
`git diff --check` passes. Source-independent reader/dependency loading was exercised in
stock frozen AP, not just the development virtual environment.

Candidate: `Rocksmith2014-Archipelago/dist/rocksmith.apworld`, 4,564,908 bytes,
SHA-256 `485e262a7e804560dc542e7fa2b649f5ad605bfc09349496849a63d4a2a47fd3`.
Evidence is ignored under `build/offline-scanner/` (reference scan, parity JSON, full tests)
and `build/packaging/scanner-offline-stock-final.txt` plus the isolated stock runtime's
`scanner-evidence/` (catalogs/cache/provenance result). Stock validation ran only in the
workspace copy; the player's installed APWorld/catalog/ledger were not replaced.

**Runtime-verified manually (tester confirmation).** The developer reported following
the scan, restart/rescan, cancellation and explicit catalog-load sequence exactly; all
steps worked as expected, and the client was closed afterward. This verifies the client
workflow; it does not add a separate manual offline-network or fresh-machine claim.
Neither Rocksmith nor an AP server was required by this sequence. Initial
scanner binaries support Windows x64 CPython 3.13 only; existing catalog loading remains
available on unsupported scanner runtimes. Fresh-machine/runtime redistribution testing,
other ABIs/platforms, default install discovery, incremental archive caching, scanner UI
polish, native distribution and future time/accuracy/arrangement/YAML work remain separate.
No commits, pushes, game launch or native deployment performed.
## Remote-hosting test passed — December 6, 2026

**Runtime-verified manually (tester confirmation).** The developer reported following
the full remote-hosting sequence exactly and confirmed assignment restoration,
completion, reward delivery, goal reporting and reconnect recovery. Rocksmith and the
client were closed afterward. This completes the one-check remote-hosting gate for the
prepared room and tested configuration. Room URL/server logs were not supplied with
this confirmation; the result is attributed to the tester rather than a separate log
audit. Remote multi-game, fresh-machine and broader-build coverage remain open.

At the developer's request, prepared the next remote-hosting test before tuning filters
and deferred Songs/Catalog UI cleanup. No filtering, UI, native or client implementation
changed. The validated APWorld is the scanner commit `f639f2e809d749696c9b8407cbe6536b9a1e2d2c`;
installed and dist APWorld SHA-256 both match
`485e262a7e804560dc542e7fa2b649f5ad605bfc09349496849a63d4a2a47fd3`.

**Local generation verified.** Isolated stock frozen AP 0.6.8 generated seed 12354,
seed name 23351388244309342852, slot RocksmithRemote, one completion check. Fixed catalog:
South Park Theme / Primus / primary Lead, ID 86B6B5773BD33AB14A73C584C1A320CA, duration
38.127 s. Location 1381171457 grants Encore Clear (1381171201), with no Song Unlock items.
No password, saving enabled. Generated multidata declares minimum server version 0.5.0.
ZIP CRC, exact slot/game, location/item data, slot-data requirements, catalog ID and absent
fresh ledger were checked. ZIP SHA-256:
`b399b6c9c45c06349252a06d9b052daf7a5ce2f7b6222fbe5a70305bbb485fbf`.

Ignored artifacts: `Rocksmith2014-Archipelago/build/remote-hosting/2026-12-06/` contains
Players YAML, one-record catalog, output ZIP, generation log, validation record and
TEST_SEQUENCE.md. No upload, server start, client/game launch, accepted check, deployment,
commit or push occurred. Implementation is unchanged; the 150-test suite was not repeated.

**Manual sequence (completed by tester; retained for reference).** Developer uploads only the generated ZIP to
https://archipelago.gg/uploads, creates one room, records its URL/host/port, and starts the
installed client with explicit fixture catalog/dedicated ledger. Join as RocksmithRemote,
verify the initial assignment, restart/rejoin before play, then complete the song normally
with telemetry ready and RR closed. Expect exactly one check, one Encore Clear and goal.
Restart client/rejoin the same hosted room after game closure and confirm mapping, check,
item and goal retention. Do not use collect/release or create a second room. The RSMods
bridge remains loopback; no local AP server or game port forwarding is involved. Native
rebuild, redeploy, APWorld reinstall and full catalog rescan are unnecessary.

Tuning filtering is the next requested feature after hosting, before a broader real-world
test. Current manifests expose per-string Tuning and CentOffset; current catalog does not
retain these yet. Proposed first modes are all, standard/drop families, and standard-only;
exact semantics (including shifted standard, bass active strings and unknown metadata)
remain to agree. Filter arrangements before immutable first-join mapping, preserve complete
catalog data, and later add exact include/exclude lists. No tuning option is implemented.

## Tuning filtering implemented — December 6, 2026

**Source-confirmed; manual test pending.** APWorld/client 0.2.0 adds YAML `tuning_filter`
with all (default), standard_only, and standard_and_drop_only. Uniform transpositions
(E/Eb/D/etc.) belong to Standard; lowering the lowest string two additional semitones
belongs to Drop. Guitar uses six strings; four-string bass ignores unused manifest slots
4/5. Open/double-drop/custom patterns and unknown active offsets are excluded in restrictive
modes. CentOffset is retained independently and does not change family classification.
Extended-range bass-specific meaning is not inferred from unused slots.

Scanner preserves per-arrangement raw six-slot Tuning and CentOffset. Catalog schema 1
accepts these optional, validated fields; existing catalogs remain usable for All. The
complete catalog is preserved; only first-join assignment eligibility is filtered. Unknown
metadata contributes to a clear rescan diagnostic when a restricted pool is insufficient.
No partial mapping is saved. Restricted mappings pin their selected offsets, and later
missing/changed local tuning blocks affected checks without rerolling. All does not add a
tuning-metadata requirement. Existing exclusions, progression and gameplay checks remain.

Newly generated slot data is schema 2 with a required canonical tuning-filter value.
Older clients reject this schema instead of ignoring the filter. Current client accepts
schema 1 without default-field injection, preserving existing room hashes and mapping
rows. New mappings validate their tuning evidence independently of the local catalog;
policy is also covered by the immutable slot-data fingerprint. No TCP/native change.

**Automatically runtime-verified.** Stock frozen AP 0.6.8/Python 3.13.15 scanned 1,707
archives, producing 7,677 arrangements with all pre-existing record fields identical to
the reference scanner. Among 5,869 playable IDs: Standard 4,842, Drop 931, Other 96,
Unknown 0. This classification is derived from observed manifest offsets, not a manual
pitch audit of all CDLC. Socket-denied scanner/provenance checks passed as before.
All 166 tests passed in 44.809 seconds, including nine Release transport tests, real
server filtered assignment/reconnect/no-reroll, old-room reconnect, old catalog refusal
for restrictive rooms, family/malformed/bass/cent fixtures and encrypted manifest extraction.
No source dependency, game file, native build/deploy, commit or push changed.

**Manual fixture prepared.** Stock AP 0.6.8 generated seed 12355, room seed name
62036810460167487684. Three slots use a fixed three-record catalog: South Park Theme /
Primus / primary Lead Standard; Everlong / Foo Fighters / primary Lead Drop D; Amnesia /
5 Seconds of Summer / primary Lead Other. AllTunings has all three checks, StandardAndDrop
has two, and StandardOnly has only South Park Theme. Exact mapping sets and generated
schema-2 policies were verified using the JSON wire representation (the compact archive
stores sequence data as tuples). Artifacts/guide are under ignored build/tuning-filter/.
No room was hosted, player connected, save/ledger/check pre-created or song launched.
Install the new APWorld, refresh the catalog, inspect all three slots, then complete and
rejoin StandardOnly. UI cleanup remains deferred. The exclusion-generator request remains
at the end of this roadmap below; exact tuning include/exclude lists remain future work.
## Path and variant filtering implemented — December 6, 2026

**Source-confirmed; manual test pending.** At the developer's request, APWorld/client
0.3.0 adds `allowed_paths` and `allowed_variants` OptionSets. Paths accept any nonempty
subset of lead/rhythm/bass; variants accept primary/alternate/bonus/unknown. Defaults
preserve the complete existing pool, including unknown variant metadata. YAML values are
case-normalized. `[lead]` forces Lead for that player's slot; `[primary]` additionally
excludes alternate/bonus/unknown. Set in each friend's YAML before room generation.
These intersect with tuning/exclusions before first join, preserving deterministic rank.
Insufficient combinations cannot save a partial map. Arrangement selection/unlocks,
one-per-song grouping and the broader YAML review remain separate; no UI cleanup performed.

Shared policies.py is stdlib-only and imported by options/client validation without
loading catalog/network/UI code during generation. New rooms use slot-data schema 3 so
older clients cannot ignore path/variant restrictions. Current client still accepts
schema-1/2 rooms without injecting new defaults or rewriting stored data. New stored maps
validate paths and variants against slot data and retain the allowed variant list for
local checks; later disallowed local variant changes block checks without rerolling.
Existing local route and tuning guards remain. Scanner, dependencies and native TCP unchanged.

**Automatically verified.** All 176 tests passed in 45.028 seconds with no skipped Release
bridge tests. New coverage includes all 7 nonempty path subsets x 15 variant subsets x
3 tuning modes (315 combinations), invalid/empty selections, YAML normalization, default
pool/order preservation, exclusions/intersection, stored-policy tampering, actual server
reconnect/no-reroll, insufficient pool refusing persistence, and schema-2 compatibility.
Metadata from the prior full scan yields 1,871 playable primary Lead arrangements in
Standard/Drop families in this library; this is not a manual pitch audit.

**Manual fixture prepared and generation verified.** Stock frozen AP 0.6.8 generated
seed 12356, seed name 03772835598268416006, with slots BassOnly, LeadAny and LeadPrimary.
A six-record catalog contains 18 And Life alternate Lead, primary/alternate Rhythm and
primary Bass; South Park Theme primary Lead; Welcome To The Family bonus Lead. Primary
18 And Life Lead was intentionally omitted from this metadata fixture to make the short
LeadPrimary selection deterministic. Original game files were untouched. All three slots
also use standard_and_drop_only. Generated slot JSON/schema, exact assigned ID sets and
fresh ledger absence were validated. No server was started, player connected, check/goal
awarded, game launched, deployment, commit or push performed.

Candidate APWorld SHA-256:
`b6af5d489f13d06133b36706c6c5178f792bb7c65c5410f2a7b33691b5db0f47`
(4,567,960 bytes). Generated ZIP SHA-256:
`0aebd7a4a538f4dc411188e2f8d5b53ae1353da88d231ceb2aaec61b754d8c45`.
Ignored evidence/manual guide: build/arrangement-filters/. Test LeadAny's three Lead
variants, BassOnly's one Bass, then LeadPrimary's South Park Theme completion/reconnect.
No native rebuild or new scan is needed specifically for path/variant metadata. The
previous tuning-only manual fixture remains usable in the newer client. The planned
catalog exclusion generator stays at the end of the roadmap below.
## Planned nonlinear progression, goal modes and completion-state clarity

**Developer feedback from the completed real-world test.** The developer confirms that
the friends' run worked flawlessly: completing songs delivered unlocks to the various
players, and finishing all songs triggered the expected release. This is tester-confirmed
runtime evidence; the room URL, seed, exact final YAMLs, player count and logs were not
provided for an independent audit. It does not establish that every prepared controlled
fixture or every filter combination was manually exercised. The developer requests
song-specific nonlinear unlocks rather than generic counts, and two goal modes: all
assigned songs or a fixed randomly selected subset. No implementation is authorized by
this planning discussion yet.
The starting-song count, item naming model and exact goal-selection identifiers still
need final design. Arrangement selection/unlocks remain deferred separately.

**Reported UI confusion.** The developer confirmed that the misleading Completed labels
appeared in the Rocksmith Songs tab after another participant finished their game. Source
shows songs_text labels every server-checked location Completed, without checking recorded
local gameplay. AP on_goal_achieved invokes collect_player when auto-collect is enabled;
collect_player clears checks containing items destined for that completed participant,
including checks in other worlds. Auto-release separately delivers remaining outgoing
items, which can include generic Song Unlocks. This mechanism is consistent with the
report; the real room's options/logs have not been audited to prove the exact cause.

Nonlinear items alone will not resolve this. Distinguish song access (locked/unlocked),
actual recorded song completion, and AP check delivery/collection. A server-cleared check
without a matching played record must not be presented as proof of a playthrough. Use
neutral wording when the clearing cause is unknown, since another co-op client or lost
local history can also produce that state. Existing accepted_checks is a useful durable
basis, but current authorization excludes already-server-checked locations; it will need
to permit unplayed, unlocked songs to record personal completion even after AP collection.
Do not resend rewards or treat item reception/automatic checking as gameplay evidence.

**Requested goals (clarified by developer).** All songs requires actual qualifying
completions for every assigned song. The second mode uses a randomly selected subset of
the assigned songs, not a player-chosen list. Proposed YAML controls the required count;
choose the subset deterministically for the room and persist it with the assignment.
Other assigned songs remain optional for this goal. Required targets must pass the
path/variant/tuning filters already applied to assignment. Validate the count against
the assigned pool; reconnect, rescan or client restart must not reroll the subset.
Goal songs should be visible from the start, with required/optional labels; this is a
specific random target set, rather than completing any N songs. Exact option names,
defaults and generation/first-join selection mechanics remain to finalize. Persist played/goal progress apart
from AP checked locations, including reconnect behavior; remote/shared-client persistence
needs design. The current last-numbered-check Encore Clear shortcut cannot define both
new goal modes correctly. Keep existing generated rooms compatible.
## Independent lock/completion indicators — scope corrected December 6, 2026

The developer clarified that this task requires only two independent indicators:
locked/unlocked access and completed/not-completed AP check status. Completed remains
valid for server collection/clearance. An initial implementation added an unwanted Played
indicator, play cache, and gameplay authorization changes; these were removed before
commit/deployment. gameplay.py is restored to the committed baseline. No new play tracking,
ledger migration, goal change or recording of already-cleared checks is part of this patch.

Client/APWorld 0.3.1 renders Access and Check independently, with separate unlocked and
AP-completed counts. A collected locked check displays Locked plus Completed; receiving
an access item changes only the lock indicator. Existing local availability errors remain
visible. The broader actual-play accounting discussion is deferred to future goal design,
not a prerequisite implemented here. The roadmap order is corrected accordingly.

Regression coverage uses actual AP goal/auto-collect handling, locked/completed labels,
later unlocked/completed labels, unchanged duplicate-reward/gameplay behavior and reconnect.
A dedicated stock-0.6.8-generated manual room remains under build/completion-state/manual/:
seed 12357, seed name 95019087261602115719, ClearanceTest and APQuest Collector. Check 02
is South Park Theme and contains Collector's Confetti Cannon. Complete the pre-equipped
APQuest goal with auto-release disabled only in this diagnostic room, inspect Locked plus
Completed, grant one diagnostic access item and inspect Unlocked plus Completed. No
Rocksmith playthrough, native rebuild, deployment or rescan is required. No server/client
was started or check awarded during preparation. All 179 tests passed in 53.512 seconds, including the Release native bridge harness. Gameplay source matches the committed baseline; the candidate was rebuilt. No deployment or commit performed.
## Combined nonlinear progression and goals candidate — December 6, 2026

**Source-confirmed.** The developer authorized combining the feedback in one test build
and explicitly confirmed that AP-completed checks count toward both goals. APWorld/client
0.4.0 generates schema-4 rooms: a configurable random starting set (default two, capped
to the song count), one independent numbered unlock per remaining song, and either All
Songs or a fixed random subset selected at generation. The subset count is configurable
and cannot exceed the song count. The immutable assignment maps those slots to local
titles; global item names remain numbered because local assignment occurs after generation.
The client displays each access item and required/optional goal status, alongside separate
Access and Check indicators. No Played indicator or new personal-play ledger was added.

Each song check contains a randomized pool item. A separate Encore location contains
Encore Clear and is checked after the required song locations are AP-confirmed. Goal
reporting waits for server confirmation and Encore Clear receipt. The generation pool
contains N minus starting-count unique keys and starting-count filler, plus fixed Encore,
balancing N song locations plus Encore. Existing schemas 1–3 retain their original
linear unlock/final-song behavior. Arrangement requirements, native telemetry and all
gameplay eligibility rules remain unchanged; no RSMods code was modified.

**Local runtime-verified.** All 188 Python/AP tests passed in 58.698 seconds, including
the Release native bridge harness, legacy-room fixtures, new individual-key/reconnect
tests, AP-confirmed all/subset goals, duplicate/early Encore protection, malformed new
slot-data rejection, and multi-seed multiplayer fill/accessibility. The isolated stock
AP 0.6.8 generator produced seed 12358 / 23428265670134949755. Its frozen Python 3.13.15
runtime imported the packaged client, validated both schema-4 configurations and built
the expected assignments. Evidence is under Rocksmith2014-Archipelago/build/nonlinear/.
Candidate DLL behavior was not changed or re-profiled.

**Unverified: manual combined run.** The prepared local room has AllSongs and RandomGoals
slots, three primary Lead arrangements each, and South Park Theme available for each
short playthrough. The diagnostic sequence uses server commands for two non-played checks
and one specific key; it covers independent lock/completion labels, non-sequential access,
both goals and client/server restart. Instructions: Rocksmith2014-Archipelago/docs/nonlinear-test.md.
Load its small catalog before connecting for first assignment. The candidate archive is
dist/rocksmith.apworld, SHA-256 133FFF4DB91DAFED1C7805925AEC394A39269E857B3F761869471ECD56EFED71.
No installation, native deployment, commit or push was performed. This candidate supersedes
the separate UI-only manual room; broader Songs/Catalog polish remains deferred.

### Manual test evidence — December 6, 2026

**Runtime-verified, tester-confirmed.** The developer reported following the RandomGoalsRetry
sequence exactly: South Park Theme armed, the random-subset goal completed and reconnect
recovery worked. The sequence included stopping/restarting the server with its save intact
and reconnecting the installed client. Rocksmith, client and server were closed afterward.
This used seed 12359, room 18843827296143456661, slot RandomGoalsRetry, with South Park Theme
primary Lead assigned to initially unlocked required Check 02. Optional checks were not
required for the goal. Ignored fixture/expected mapping artifacts: build/nonlinear-retry/.

The original RandomGoals slot had been joined before the small catalog was loaded, which
persisted non-test songs as designed. The tester also reported an unarmed attempt there;
its exact cause was not established from logs. A fresh retry room and explicit catalog
startup override resolved the test setup without source changes, resets, save deletion,
reinstallation or native deployment. Do not classify this as a corrected telemetry defect.

Earlier AllSongs observations were also tester-confirmed: /send unlocked Check 03 without
clearing it; /send_location cleared Check 02 without unlocking it; normal gameplay completed
Check 01. The tester had not initially sent /send_location for Check 03 and was advised to
do so. Final AllSongs manual goal reporting was not explicitly confirmed; the full All Songs
goal/Encore path is covered by the passing real-server automated test. Do not mark every
step of the original combined sequence manually verified. All 188 tests remain the recorded
code-validation baseline; only documentation was updated after the successful retry.

## Songs UI — selected layout and validation, December 6, 2026

**Source-confirmed; tester-selected.** Client/APWorld 0.4.3 uses the chosen B layout:
lock icon at left, number, Song/Artist, Arrangement, completion icon at right. Icon/number
columns have no headers; the Goal column, row status labels and Song Check subtitle are
removed. Gold and purple backgrounds indicate goal/optional songs; legacy rooms remain
neutral. Locked rows use muted text/icons and darker backgrounds while retaining clickable
details and an independently visible completion icon. Future check indicators can use
the right-hand area; no future checks or alternate-layout preference were implemented.

Search matches title, artist, arrangement, check name and access item. Access/completion/
goal filters and sorting are unchanged. Counts and legend sit below the table. Row details
retain requirements, availability issues and IDs; Diagnostics retains full status text.
Rows rebuild only when displayed data or filters change. Existing Material Design icons
are reused without new dependencies. Progression, assignment/storage, gameplay/telemetry,
Catalog behavior and presentation-model state derivation were not changed.

**Runtime-verified, tester-confirmed.** The developer followed the complete initial UI
sequence exactly and everything worked as expected, then closed the client, launcher and
server. After subsequent screenshots, they explicitly selected B. **Unverified:** a
separate manual run of the final compact layout/styling; visual selection is not recorded
as a complete runtime test.

**Local runtime-verified.** The 194-test suite includes six read-only presentation cases
plus prior progression/Release bridge coverage. Live GUI checks passed on development AP
and packaged stock AP 0.6.8 / frozen Python 3.13.15: split column placement, numeric-only
numbers, footer position, muted locked rows, clickable details, filters/reset, independent
status updates, narrow/wide layout and disconnect. Captures used a temporary unsaved server
and did not alter the tester's room saves. Screenshots/logs remain ignored in build/songs-ui/.

Pre-commit cleanup removes the unused PURPLE text-color constant; purple backgrounds
remain intact. Documentation now describes the chosen layout rather than intermediate
comparisons. No legacy/progression support, telemetry fields or future-check metadata was
removed. The APWorld was rebuilt after cleanup, and all 194 packaged tests passed in
59.744 seconds, including the Release bridge harness. Cleaned archive SHA-256:
940437D32224D840ABEC5C4341B6F3205C43CA8124ED21DD8915A885647C8BF6.
Whitespace checks passed. No installation, native deployment, commit or push.

The reusable UI room is seed 12360 / 03581121637946654734, slot SongUITest, with goal
Check 01 (18 And Life), optional Check 02 (South Park Theme) and 03 (All I Wanna Do).
Use docs/songs-ui-test.md in the standalone repo; preserve the existing save and do not
repeat award commands just for visual review. Catalog cleanup is the next separate UI
milestone. The exclusion generator remains deferred below.

## Catalog UI cleanup — December 8, 2026

**Source-confirmed.** The developer authorized the proposed scan/load cleanup without
the exclusion tool and required existing behavior to remain unchanged. Client/APWorld
0.4.4 now has a dedicated CatalogPanel, separating Catalog widgets from the main Songs/
connection manager. A small read-only presentation module supplies counts and operation
status. Summary counts distinguish identified song keys, uniquely playable arrangements
and raw records; they are library counts, not room-filtered eligibility. They are cached
until the active catalog object changes, avoiding a library recount on every UI refresh.

The normal page shows loaded/not-loaded/incomplete state, scan/load actions, remembered
folder with Change Folder, progress text/activity/Cancel, and clear success/error/cancel
states. Choosing a catalog in Load Catalog File immediately invokes the existing loader.
If no installation folder is selected, Scan prompts for one first. Advanced Details is
collapsed initially and retains direct folder/file entry, Load Path, loaded/cache paths
and diagnostics. Existing AP icons are reused with neutral/green/amber status colors.
No new dependency, exclusion generator, song table, filtering rule or room behavior was
introduced. The saved-folder, cache, scanner, loader, assignment, progression and native
telemetry source files are unchanged.

**Existing behavior retained.** Failed/cancelled scans preserve the prior active catalog;
an explicitly invalid/incomplete file load clears it and reports an error, as before.
Selecting Change Folder alone does not scan. Scan output still uses the existing cache
destination, explicit file overrides remain supported, and loading/rescanning does not
reroll stored room assignments. The UI delegates operations to RocksmithContext.

**Local runtime-verified.** All 200 packaged tests passed in 61.929 seconds, including
six new summary/status tests and all existing scanner/control/progression/Release bridge
coverage. Development GUI checks and the final archive on isolated stock AP 0.6.8 /
frozen Python 3.13.15 passed chooser loading, advanced overrides, summary caching, busy
controls, cancellation/failure preservation, success and narrow layout. The stock check
also exercised Change Folder without scanning and Scan's missing-folder prompt. Scan
outcomes were controlled at the existing scanner boundary; encrypted archive reading is
still covered by automated scanner tests. A UI-only issue where the progress indicator's
own animation reset opacity was fixed by controlling visibility on its container.

**Runtime-verified, tester-confirmed — December 8, 2026:** the developer followed the
complete installed-client Catalog UI sequence exactly and everything worked as expected.
This includes chooser loading, advanced paths, invalid-file rejection/recovery, folder
selection, scan cancellation, a real full installed-library scan and cached catalog/saved
folder restoration after restart. Client and launcher were closed afterward. No AP server
or Rocksmith playthrough was used. This records the tester's confirmation; no independent
full-scan log audit was performed during this documentation update. All 200 automated
tests remain the code-validation baseline; no source changes followed the manual test.

Instructions: Rocksmith2014-Archipelago/docs/catalog-ui-test.md. No server or Rocksmith
launch is required. Scratch catalogs, screenshots and logs are ignored under
build/catalog-ui/. The GUI tests used scratch outputs and mocked preference writes, not
the tester's real cache/install preferences. Candidate SHA-256:
324757E412F4512EB8B4ADC2D950630715F9B941E51F3D4F629C59D75832FBBF.
The agent performed no installation, native deployment, commit or push. The developer confirmed
the preceding Songs UI changes were committed/pushed before this task. The exclusion
generator remains a separate future feature at the end of the roadmap.

## Accuracy stars approved; runtime-check design review — December 8, 2026

**Developer-approved direction (implementation recorded below).** Use a bounded configurable number
of accuracy-star tiers with configurable low/high percentage thresholds; zero disables
accuracy checks. Resolve the tiers during generation and keep them fixed for the room.
Each tier is a separate stable AP location, named by song slot and ordinal star number.
Song titles, exact thresholds and total star count are displayed locally; standard remote
AP messages use the stable tier name. One eligible completed attempt earns all reached
unearned tiers. Replays must remain eligible while accuracy checks are outstanding, even
after base completion. Preserve completion/RR/restart/observed-attempt protections and
durable duplicate-safe awards. Goals remain completion-based for this phase; star goals
are a possible future option. The implementation below finalizes the count cap, precision
and one-star case. Maximum difficulty is not implied by hit accuracy.

**Source-confirmed.** The native result already exposes hit/miss totals, final percentage,
accuracy_usable and counter freshness. The tracker already exposes active_ms in snapshots
and results. It counts monotonic elapsed intervals only while eligible full-song gameplay
has an advancing readable chart clock. Pauses, stopped clocks, rewind/action intervals and
boundary samples are dropped; restart resets the attempt and RR invalidates it. This is
active time, not a furthest-chart-position counter. The client currently awards only final
completion, and its durable result decision accepts one location per result. Star awards
need client/generation/ledger/schema work; no new native hook appears necessary from this
source review, but threshold correctness still needs runtime validation.

**Runtime checks under discussion.** A matching count/low/high design could generate
fixed time milestones (zero disables); absolute seconds require excluding too-short
arrangements before locking assignments, while percentage-of-duration milestones can
work across short and long songs. Generated checks cannot simply be removed after local
assignment without a compatible generation/logic design. Mid-song awards provide a
distinct partial-play reward; end-only time awards largely overlap completion. Mid-song
AP rewards cannot be revoked if RR opens later, and need explicit durability/abandonment
semantics. Awarding during playback would extend the existing final-result award flow.

**Developer-selected sequence:** completion plus stars likely provides
enough initial locations; implement/test accuracy first and defer runtime checks unless
playtesting identifies a need for partial-song or non-accuracy rewards. For N songs and S
stars per song, there are N*(1+S) song locations, plus the separate Encore. Location count
alone does not guarantee that progression items are accessible at the chosen difficulty.
No runtime-check option was approved, removed or implemented by this review. No source
files were modified, builds/tests run, deployment or commit performed. The developer
confirmed Catalog cleanup was committed/pushed before this discussion. The exclusion
generator remains deferred at the end of the roadmap.

## Configurable accuracy stars implemented — December 8, 2026

**Source-confirmed.** The developer authorized accuracy stars, deferred runtime checks
and required goals unchanged. APWorld/client 0.5.0 generates schema-5 rooms with
accuracy_stars 0–5 (default 0, disabled), accuracy_low_percent and accuracy_high_percent
(whole 0–100, defaults 60/90). Multiple tiers require low below high; one uses high.
Intermediate thresholds round half up to hundredths of a percent using integer arithmetic.
Targets are fixed in slot data as accuracy_thresholds_bps. Old schemas 1–4 retain their
behavior and stored mappings; older clients reject schema 5.

Each assigned song keeps its base completion and existing unlock. Each enabled star adds
a stable ordinal AP location (Song 02 — Accuracy Star 3), not another assigned arrangement.
IDs are reserved at 0x52531000 + song_index*16 + tier, up to five tiers for 50 songs.
Extra locations are balanced by extra shuffled Practice Tokens; unlock count is unchanged.
Goal locations and Encore logic still depend only on the original completion checks.
Standard server auto-release/collection can clear optional stars after goal, as with other
checks; the client shows AP clearance, not a separate personal-achievement record.

Only eligible completed attempts earn tiers. Existing observed-attempt, identity, duration,
RR/restart and timing protections remain. The client validates accuracy_usable, available
counters, age <=1000ms, valid nonzero hit+miss totals, matching percentage and valid source.
Exact integer hit/total comparisons determine every reached threshold. Missing/stale/bad
accuracy skips stars while preserving an otherwise valid base completion. Completed songs
remain eligible for replay while any stars are outstanding. Awards/decision/audit commit
atomically before native ACK, and existing accepted-check keys prevent duplicates. Ledger
schema 1 upgrades additively to 2, preserving receipts/checks; older clients reject version 2.

The UI puts accuracy stars immediately left of the right-hand completion checkmark, as
explicitly requested. Outlines/filled icons show AP status; row details and /songs list
thresholds and statuses. Incomplete/Completed filters consider all enabled row checks;
Ready first includes replays with remaining stars. Goal/optional backgrounds, completion
counts and goal counts remain separate from star counts. No native code/hooks/offsets,
gameplay writes or new dependencies were introduced; protocol-1 result fields are reused.

**Local runtime-verified.** All 221 packaged tests passed in 69.816 seconds, including
the Release bridge harness. Coverage includes 0/1/5 stars, thresholds/rounding/bounds,
stable IDs, pool balance/multiplayer fill, unavailable/stale/zero/inconsistent counters,
atomic rollback and retry, ledger upgrade, replay after completion, offline and legal
lost-ACK reconnect recovery, schema-4 rooms and unchanged goals. Auto-release is tested
separately. Stock AP 0.6.8 generated the new room. Development and final frozen stock
0.6.8 GUI/AP/TCP tests passed with simulated final counters, including partial/full awards,
goal before all stars, replay, star placement, details/filters, narrow layout and recovery.
The capture peer was corrected to replay an unacknowledged result after reconnect rather
than emit an invalid duplicate on the same connection; production protocol code is unchanged.

**Unverified: real Rocksmith accuracy-star awards.** The manual room is seed 12361,
53397439122564364978, slot AccuracyTest, one primary Lead South Park Theme arrangement.
Thresholds 0%/1%/2% permit two short attempts: initially quiet strings, then normal play.
Disable server release_mode/collect_mode for this diagnostic room before joining so
unchanged completion-based goal reporting cannot auto-clear the remaining optional stars.
The guide uses an explicit one-song catalog and separate persistent test ledger, and
includes server/client restart plus replay after completion. Instructions:
Rocksmith2014-Archipelago/docs/accuracy-stars-test.md. No RSMods rebuild/deployment needed.
Exact native accuracy/rounding/freshness remain to validate against the results screen.
Evidence and fixtures are ignored under build/accuracy-stars/. Candidate SHA-256:
00AF80A6D8137AB182C05F38B30E9CDF080AA96266E5570B242DDD20B6826FEB.
No installation, deployment, commit or push was performed. Runtime checks, accuracy-based
goals, maximum-difficulty requirements and the exclusion generator remain deferred.

## Live accuracy-star run and filler review — December 8, 2026

**Runtime-verified, tester-confirmed.** The developer reported the live run completed
successfully, with excessive Practice filler. Read-only inspection of installed-client
log RocksmithClient_2026_12_08_19_24_22.txt, RSMods_debug.txt and the schema-2 gameplay
ledger corroborates real accuracy awards and one goal report at 23:01:01. The latest room
scope is slot 5, mapping 8adb1efc8550a866cd4ecd9ac560838b7c8e3bc2092555c04b4e38a22efeb427.
All 31 accepted result evaluations had usable counters (age 0ms), with accuracies from
70.7743547% to 99.7054492%. Frozen thresholds were 60%/75%/90%. Reconstructing each batch
from frozen claim targets and hit/total counts found zero discrepancies: 93 unique native
awards, comprising 26 base completions and 67 stars (25 first, 24 second, 18 third).
Replays included an 86.52% result with three new checks followed by 97.75% with one, and
89.95% with three followed by 92.14% with one. Two results had no new local awards; the
ledger did not duplicate them. The client logged no ignored completions or unavailable
accuracy in this run. This is real-game evidence, not the earlier simulated TCP fixture.

Client log evidence: ProgramData/Archipelago/logs/RocksmithClient_2026_12_08_19_24_22.txt
lines 121/168/218/262 (accuracy batches), 1701 (goal) and 1723 (final inventory). Ledger:
%LOCALAPPDATA%/Archipelago/rocksmith/gameplay.sqlite3, opened mode=ro. Native
log: $GAME_DIR/RSMods_debug.txt. This audit read
existing artifacts; it did not create/host a room, change configuration or implement fixes.

**Source-confirmed filler cause.** The live setup had 40 songs, three stars and three
starting songs (also consistent with final item history of 161 items and 37 unlocks).
Pool: 37 song unlocks, 123 Practice Tokens and one fixed Encore Clear. Practice therefore
accounts for 76.4% of all items, or 76.9% of the shuffled pool. Each star adds a location
but currently adds a Practice Token to balance it. Practice Token has no gameplay effect.
This is the current item model, not an accuracy/replay reward duplication bug.

**Design discussion, not implementation approval.** Reducing filler requires fewer
network locations or additional useful item effects; removing items alone unbalances
generation. A possible client-only design is per-song progressive access: first level
opens song/completion/first star, then levels two/three enable higher stars. For this run
that would yield 117 access items and 43 Practice Tokens plus Encore, but introduces
permit gates and potentially extra replays. Gating every star separately could reduce
filler further but risks excessive repetition. Arrangement/path unlocks are another
future direction; global licenses alone add too few items to solve bulk filler, and
per-arrangement progression needs explicit generation/assignment design. No item behavior
or YAML was changed by this investigation. Existing planned/future check metadata is kept.

Additional requested goal ideas remain unimplemented: optionally require all accuracy
stars on designated goal songs, and replace the redundant all/subset mode with a goal-song
count (equal counts means all; fewer means a fixed random subset). Defaults/validation
and backward compatibility need to be finalized before implementation.

## Pending death-run and alternative-arrangement ideas — December 8, 2026

At the developer's request, recorded pending ideas in the standalone README alongside
the star-goal option, goal-count simplification and filler review. **Unimplemented:** a
received player-death event (DeathLink/death-run design) invalidates the active attempt
for completion and accuracy awards until a fresh attempt. Event sources, event/result
races, recovery and feedback need design. The developer explicitly requires Rocksmith to
continue running: invalidation must not force gameplay to stop, restart or exit.
DeathLink is not currently implemented.

**Pending UI idea:** an in-game attempt-validity indicator should make current AP check
eligibility visible, including invalidation from a death event or Riff Repeater. Placement,
appearance, wording and client-to-native status communication need design; the current
read-only TCP bridge does not establish support for sending these UI updates. This records
a requested feature only, without implementing an overlay or changing eligibility rules.

The developer also proposed choosing an easier rhythm/bass/alternate part to satisfy
the same song's completion. **Source-confirmed current behavior:** one immutable assigned
arrangement per numbered song; other parts do not satisfy its checks. A future accepted
set could expand through arrangement unlocks, with any accepted part awarding that song's
checks rather than requiring every part. Allowed paths/variants, deterministic/persisted
sets, accuracy semantics and generation logic require design. The developer subsequently
withdrew the all-arrangements goal; additional parts are alternative routes to song checks.
No implementation,
configuration, dependency or gameplay changes were made for this documentation update.

## Count-based goals and required accuracy stars — December 13, 2026

At the developer's explicit request, implemented the previously recorded goal ideas in
standalone APWorld/client version 0.6.0. **Source-confirmed:** removed the generation
`goal` choice; `goal_song_count` defaults to 0 meaning all songs, positive equal counts
also mean all, smaller positive counts select a fixed random subset, and oversized counts
fail generation. Zero preserves the prior default for every pool size without clamping
invalid positive requests. New schema-6 slot data stores the resolved count, fixed goal
locations and strict boolean `goal_requires_all_accuracy_stars`, with no `goal_mode`.

The flag defaults false. When true, Encore and final goal reporting require completion
and every configured star on each designated goal song. Optional songs' stars do not gate
the goal. Disabled stars remain completion-only; full stars means the configured highest
threshold, not necessarily 100%. AP-confirmed checks, including server collection, count.
Receiving Encore Clear or clearing Encore early cannot bypass missing required checks.
Songs summary/Diagnostics/CLI expose the effective requirement and count a goal song only
after its required checks are confirmed. Existing completion/star icons and access rules
are preserved. Encore's generation rule includes required stars (currently sharing song
access), retaining fill/accessibility behavior. Updated the example YAML and README;
older YAMLs must remove `goal` and choose the intended count explicitly.

Existing schema-1–5 rooms retain their old rules and immutable mapping; tests explicitly
restore schema-4 and schema-5 rooms. The new client rejects malformed/ambiguous schema-6
goal data. Corrected the startup log's previously hard-coded schema 1 label to report the
actual validated schema. No native source, memory offsets, hooks, telemetry protocol,
ledger schema, dependency, item pool, accuracy-award logic or song-access behavior changed.

**Local runtime-verified:** source suite passed 230 tests with nine native tests skipped;
final packaged suite passed all **230 tests with no skips** in 72.183 seconds using the
existing Release bridge harness. New coverage exercises counts/bounds, all tiers,
disabled-star fallback, goal versus optional checks, fill/accessibility, AP-cleared checks,
early Encore item/location rejection, partial-star replay and reconnect. An initial new
test started immediately after receiving an unlock without a telemetry readiness sample;
the unchanged conservative gate correctly rejected it. Fixed the test's boundary timing,
then reran the full packaged suite successfully. Production eligibility logic was not
weakened. Dev and isolated stock AP 0.6.8 GUI/AP/TCP smoke tests passed with simulated
counters, including withheld/finished goals, replay, icons, details/filters, narrow layout
and reconnect. The stock smoke helper required the console launcher and its fixture's
expected working directory; those local test-launch issues were resolved without client
changes. All test apps/listeners closed afterwards.

Stock AP 0.6.8 generated seed 12365, room 48444895313526358691, two one-song slots using
primary Lead South Park Theme: CompletionOnly uses count 0/flag false; StarGoal uses
count 1/flag true. Thresholds 0%/1%/2% enable a short diagnostic sequence. Guide:
Rocksmith2014-Archipelago/docs/goal-configuration-test.md; ignored evidence/fixtures:
build/goal-configuration/ and build/goal-tests-final.txt. Candidate dist/rocksmith.apworld
SHA-256: 796EF9864AE915E302F7C1DC2BBF45465EDD134483B25639E4DE6F5028318538.
**Unverified:** real-game testing of this increment; the developer will install/test it.
No normal-install deployment, native build/deployment, commit or push was performed.
Filler redesign, arrangement alternatives, DeathLink, in-game validity UI and runtime
checks remain deferred. The catalog exclusion generator remains last below.

**Runtime follow-up — December 13, 2026. Runtime-verified, tester-confirmed:** the
developer reported following the complete goal-configuration sequence exactly, with
both goal rules, partial-star reconnect, replay and server-restart recovery working.
Rocksmith, the client, server and launcher were closed afterwards. This closes the
real-game gate marked unverified above and makes the increment ready to commit on
request. README and test guide updated. This records the tester's confirmation without
claiming an independent log/ledger audit. No implementation changed; the 230-test result
continues to apply. No build, deployment, dependency, commit or push was performed.

## Test audit before the goal-configuration commit — December 13, 2026

At the developer's explicit request, audited the standalone Python test suite and its
developer-tool tests for obsolete/framework-only assertions, redundant scenarios and
organization. Retained separate unit/integration coverage where it protects different
failure boundaries, plus compatibility and planned-feature metadata/eligibility tests.
No native RSMods test/source changes were made.

**Source-confirmed removals and retained coverage:**

- Removed WorldTests.test_check_count_bounds: it only retested Archipelago Range's
  built-in bounds. Generated pools still exercise the supported minimum and maximum.
- Removed WorldTests.test_two_player_fill: default multiplayer fill is already covered
  by ProgressionTests.test_subset_bounds_and_fill; optional/required-star fill matrices
  remain. Kept its no-unfilled-locations assertion in that existing progression matrix.
- Removed TuningTests.test_insufficient_filtered_pool_cannot_save_partial_assignment:
  ArrangementPolicyTests.test_filter_intersection_and_exclusions_cannot_save_partial_mapping
  already exercises insufficient standard-only pools after path/variant filtering.
- Removed AssignmentServerTests.test_insufficient_catalog_does_not_save_partial_assignment:
  test_exclusions_and_insufficient_pool_recovery already checks no partial server mapping
  for insufficient eligible records and then verifies recovery with an expanded catalog.

Moved the accuracy-star presentation case into SongsPresentationTests, eliminating the
separate class's borrowed setup/teardown methods. Removed the catalog-storage fixture for
an unrelated local-data file that the tested functions never reference, retaining explicit
override, invalid/missing path, cache selection and persistence checks. Consolidated
schema-4 unit compatibility assertions with the goal compatibility test. Its accuracy
rejection now uses otherwise-valid old slot data and the expected error text: the old
downgrade fixture could instead fail on schema-6 goal fields, providing false confidence
in the accuracy guard. Renamed the default-goal star-access test to avoid implying stars
can never gate a configured goal. Removed unused test imports. No tests for planned
arrangements, tuning, runtime eligibility/counters, durability, packaging or profiling
were removed as obsolete.

**Local runtime-verified:** all **226 packaged tests passed with no skips**, including
the nine existing native Release TCP tests, in 73.209 seconds. Evidence:
Rocksmith2014-Archipelago/build/test-audit-final.txt. Production code and the previously
tested APWorld binary are unchanged by this audit (SHA-256 remains
796EF9864AE915E302F7C1DC2BBF45465EDD134483B25639E4DE6F5028318538), so the developer's
real-game goal test remains applicable. README/test guide updated; whitespace validation
passed. No dependency, build/deployment, commit or push was performed. Goal configuration
and the test cleanup are ready for the developer to commit; provide commands/message
rather than running Git mutations, per their standing preference.

## Arrangement goal scope revision — December 13, 2026

At the developer's explicit request, removed the proposed all-arrangements completion
goal from the plan. The desired future model is one or more chosen primary arrangements
initially, followed by unlocks for additional eligible parts. An accepted unlocked part
can satisfy the same song's completion/accuracy checks; every part is not mandatory.
This preserves the easier Rhythm/Bass alternative discussed earlier. Selection defaults,
path/variant limits, item design, grouping/persistence and accuracy semantics still need
design. Current fixed single-arrangement assignment is unchanged. Updated README and
earlier planning references to prevent the withdrawn requirement being treated as future
scope. Stable arrangement identities and metadata remain necessary for the retained idea.
Documentation only: no implementation, test removal, dependency, build/deployment,
commit or push. The passing 226-test suite and tester-confirmed goal run remain applicable.

## Catalog-informed generation deferred — December 13, 2026

The developer explicitly put catalog-informed generation on the back burner as a later
improvement. The discussion considered player-specific exports accompanying or embedded
in YAML: either capability counts supporting local assignment, or fuller song data
supporting selection during generation. Desired benefit: other players should eventually
see actual song titles on unlocks rather than only numbered Song X labels. Counts alone
do not establish song names; this requires identities/metadata and appropriate AP
naming/data-package design as well as selection before generation finishes. Do not
promise that adding a compact count profile alone changes names in other clients.

Read-only modeling used the December 8 cached catalog, with 1,871 primary-Lead packages
passing standard/drop filters: 1,626 have primary Rhythm and Bass, 165 Bass only beyond
Lead, 21 Rhythm only beyond Lead, and 59 Lead only. For uniform 40-package samples with
three starting songs/three stars, optional primary Rhythm/Bass parts average 73.5 extra
arrangement items, leaving 49.5 of the original 123 Practice Tokens. These are modeled
averages, not a generated or approved item pool; generation currently precedes catalog
assignment. Missing parts, allowed paths/variants, item budget with stars disabled and
package-aware grouping still require decisions. This modeling did not change files or
settings. The subsequent documentation update records deferral only.

Precedent reviewed: the community YAYARG integration's library-derived YAML Creator and
optional song-data JSON export, documented by its developer at
https://github.com/Thedrummonger/Archipelago/blob/YARGV2/worlds/yayarg/docs/guide_en.md
and https://github.com/Thedrummonger/YargArchipelagoPluginV2/releases/tag/V2.5.0.
This establishes a library-export workflow precedent, not validation of the proposed
Rocksmith capability-profile design. No export, generation, assignment or naming changes
are authorized by this deferral. The catalog exclusion generator stays last below.

## Simplified path unlock model — December 13, 2026

The developer chose a simpler prototype direction while catalog-informed generation
remains deferred: assume each song has Lead, Rhythm and Bass. Start with one or more
chosen primary paths and unlock the remaining permitted paths. Available alternative
charts of an unlocked path require no separate unlock; Lead and Alternate Lead 1 are
functionally equivalent for access and the same song completion/accuracy checks. The
all-arrangements completion goal remains withdrawn. No YAML/catalog export is needed
for this simplified direction. Missing actual parts are an accepted prototype limitation,
not evidence that every catalog song has all three paths or that an unlock creates a chart.

**Source-confirmed feasibility:** catalog Arrangement.route derives Lead/Rhythm/Bass
from route_mask plus consistent path flags, independently of primary/alternate/bonus
variant metadata. Grouping alternatives by path therefore needs no numbered-name parsing
or new native signal. Full implementation still requires song/package grouping, expanded
persistent assignment and eligibility logic. Primary selection must be distinct from
accepted alternative-chart policy so existing primary-only selection does not silently
reject the requested equivalent charts. Preserve allowed-path, tuning and exclusion
constraints; finalize bonus/unknown chart policy explicitly rather than assuming consent.

**Modeled count:** with 40 songs, three starting songs, three stars, all three paths
permitted and Lead initially available for each song, two extra path items per song
replace 80 of 123 Practice Tokens, leaving 43. The pool remains 37 song unlocks + 80 path
unlocks + 43 Practice Tokens + fixed Encore Clear = 161. This replaces the earlier
catalog-average model for this proposed fixed-slot configuration; actual useful effects
can be fewer when a permitted path is absent. Additional initially available paths reduce
the number of path items. Low/zero-star item budgets remain to resolve before implementation.
README updated to reflect the chosen direction. Documentation only; no source, settings,
dependency, build, deployment, commit or push changes.

## Path unlock implementation and alternate boolean — December 13, 2026

At the developer's explicit request, implemented the simplified path model in standalone
version 0.7.0. The developer approved rejecting insufficient item budgets rather than
adding checks, and replacing new YAML's allowed_variants set with allow_alternates.
**Source-confirmed:** new schema-7 rooms expose path_unlocks (default false), starting_paths
(default Lead; used only when enabled), allowed_paths and allow_alternates (default true).
Primary/alternate charts are accepted when true, primary only when false; bonus/unknown
are excluded from new rooms. Existing schema-1–6 rooms retain their saved policies/maps.

Path mode groups by archive/song key, deterministically ranks packages and requires a
primary chart in at least one initial path. The grouped schema-2 map records exact chart
IDs, routes, variants and tuning; the old storage namespace is unchanged. Initial paths
open with the song, remaining permitted paths require song-specific useful items. Missing
parts remain unavailable (accepted prototype limitation), without fabricated chart IDs
or excluding the song. Added charts cannot expand a stored map. Per-chart local identity
or tuning changes block that chart; remaining valid charts can still authorize play.
Primary selection, alternate acceptance, allowed paths, tuning and explicit exclusions
are applied before assignment. No generation-time catalog export was introduced.

Path items replace filler, preserving locations and existing check/goal semantics. The
40-song/3-start/3-star/Lead-start example is 37 song items + 80 path items + 43 Practice
Tokens + Encore. Negative filler fails early with configuration guidance. Low-star rooms
can enable more initial paths or disable path mode rather than receiving extra locations.
Useful classification reflects that alternatives never become mandatory AP progression.

Every chart of an unlocked path shares its song's completion/stars. Frozen claims use
the actual played chart's duration. Tightened attempt-boundary authorization from song
location alone to (location, chart ID), preventing a newly unlocked path from slipping
into an existing attempt through another already-authorized chart of the same song.
Decision lookup likewise selects the bound chart. Existing ledger tables and atomic
award/ACK behavior remain unchanged. No native source/hooks/offsets/protocol changes,
dependencies or game modifications. UI/CLI show path access and all assigned chart IDs;
three compact path rows avoid clipping Bass at narrow sizes. The all-arrangements goal
remains withdrawn.

**Local runtime-verified:** final packaged suite passed all **244 tests with no skips**
in 83.353 seconds, including the nine existing Release bridge tests. New coverage includes
pool balance/useful classification, budgets/invalid settings, per-song path ownership,
package separation, alternate toggle, missing charts, corruption/exclusions/tuning,
exact-chart duration, unlock timing, shared star rewards, reconnect and actual APSAVE
reload with path ownership/partial shared checks. Old synthetic linear fixtures now
explicitly preserve their original four-variant policy before forced schema downgrades;
an initial mismatch was corrected in the fixture rather than weakening validation.
No tests from the prior audited suite were removed. Dev and isolated frozen stock AP
0.6.8 GUI/AP/TCP tests passed with simulated Alternate Lead then Alternate Rhythm results,
shared awards/goal and reconnect. Visually checked normal/narrow path rows; an initial
shared-label clipping issue was fixed before the final suite/archive. Test apps closed.

Stock AP 0.6.8 generated seed 12368, room 87932441729533384247, slot PathTest, using a
five-chart 18 and Life fixture. The raw catalog also contains unsupported entries, so the
fixture uses the production resolver's supported charts. Three easy thresholds 0/1/2%
and a star-required goal enable two full plays: Alternate Lead clears completion/first
star and naturally awards Rhythm; Alternate Rhythm earns the rest and naturally awards
Bass/Encore. The guide also checks locked access and persistence. Evidence/fixtures:
Rocksmith2014-Archipelago/build/path-unlocks/ and build/path-tests-final.txt. Guide:
Rocksmith2014-Archipelago/docs/path-unlocks-test.md. Candidate dist/rocksmith.apworld
SHA-256: 024038DC526E29FD0B09DE42A1C17A84230A89419CF0DD994729B7F67C6F797D.
**Unverified:** real-game testing; the developer will install/test this candidate.
No normal-install deployment, native rebuild/deployment, commit or push was performed.
Catalog-informed generation and the other deferred features remain separate; the catalog
exclusion generator stays last below.

**Runtime follow-up — December 13, 2026. Runtime-verified, tester-confirmed:** the
developer reported following the full path unlock sequence exactly. Locked-path
rejection, Alternate Lead/Rhythm access, shared rewards and recovery all worked.
Rocksmith, the client, server and launcher were closed afterwards. This closes the
real-game gate marked unverified above; the version-0.7.0 increment is ready to commit
on request. README/test guide updated. Confirmation is attributed to the tester without
claiming an independent log/ledger audit. No implementation changed; the 244-test result
continues to apply. No build, deployment, dependency, commit or push was performed.

## Shared documentation reorganization — December 13, 2026

Moved this detailed record into the standalone repository and created
[the canonical roadmap](roadmap.md) for current status, decisions and work planning.
Both project READMEs link to it. The original workspace plan is a pointer, and workspace
agent instructions now direct updates to the tracked documents. Historical local machine
paths were replaced with placeholders; source links were repaired or pinned, while local
evidence references remain descriptions rather than unavailable file links. No runtime
artifacts were copied. Historical statements above are preserved as dated records and
are superseded by the current roadmap where appropriate.

Local Markdown targets and Git whitespace checks passed. Documentation only; no runtime
code, dependency, build, deployment, commit or push changed. The existing 244-test result
and tester-confirmed path-unlock run remain applicable.

## Planned catalog exclusion generator

At the developer's request, add this as a future feature at the end of the roadmap.
Provide a filterable table on the Catalog page with checkboxes for songs the player
wants excluded. Export the selected exclusions by copying a YAML-ready list to the
clipboard and/or saving a file for use in configuration YAML. Preserve exact song keys
(and later clarify any arrangement-level scope), provide clear selection/export feedback,
and do not alter existing room assignments. This is a deferred UI/configuration helper,
not part of the current tuning-filter implementation. Final columns, filtering controls,
file format and whether to support one or both export actions remain to design.

## Deferred Guitarcade investigation and ordering — December 13, 2026

The developer requested a Guitarcade minigame investigation after stabilizing current
features, the catalog exclusion generator, and song replacement commands. Updated the
canonical roadmap's later sequence to exclusion generator → replacement commands →
Guitarcade investigation, explicitly superseding the historical exclusion-tool-last rule.
Song replacement command semantics remain to design; existing immutable assignments and
automatic-reassignment protections were not changed.

The future investigation should assess identity/state, attempt boundaries, final score
versus personal best, retries/abandonment, instrument/difficulty differences and signal
lifecycle/version compatibility. Consider optional checks/unlocks, score thresholds,
runtime validation and item/location balance, while distinguishing AP eligibility from
physical game restrictions. No investigation findings are claimed by this entry. No
implementation, native hook/offset, dependency, build, deployment, commit or push was
authorized or performed. This update changes planning documentation only.

## Point-funded song re-rolls — 0.8.0 candidate

The developer explicitly selected replacement commands ahead of the previous later-feature
order and approved configurable points, normal/partial costs and replacing partially
cleared songs. Implemented `/reroll`, `/reroll N` and `/reroll N confirm` in the external
client. The preview does not reveal the replacement. Fully cleared songs are ineligible;
partially cleared songs carry over their completion/stars and cost more by default.
Goal requirements, path/song items, AP IDs/rewards and star thresholds remain unchanged.

**Source-confirmed:** slot-data schema 8 carries four integer options (0–10000):
`reroll_starting_points=5`, `reroll_points_per_check=1`, `reroll_cost=5`,
`reroll_partial_cost=10`. Partial cost cannot be below normal cost. Earlier wire schemas
retain immutable assignment behavior. New single-chart maps also record the source archive
to distinguish song packages consistently during recovery without requiring a local catalog.
Replacement reuses established catalog eligibility and avoids assigned packages. Previously
rejected packages are avoided until unused alternatives run out; exhausted pools never buy.

**Source-confirmed:** stock AP DataStorage has no compare-and-swap. The initial assignment
therefore remains immutable, and each numbered purchase revision uses atomic initialize-if-
absent with the parent mapping fingerprint, replacement, carried checks, cost and earned
funding snapshot. Concurrent proposals for one revision share one server winner. Earnings
use a grow-only dictionary of native-earned AP location IDs. The original assignment hash
remains the SQLite receipt scope, preserving pending checks and preventing replay awards
across replacements. Durable native receipts are replayed idempotently into server earnings;
no cross-database transaction or framework/server modification is required. Normal AP save
durability and trusted-client assumptions apply.

Attempts freeze their song's purchase revision inside the existing allowed-row JSON; no
SQLite schema migration is required. Invalidation withdraws older target-song claims,
preserving other songs' active claims and pending receipts. Replaying purchase history on
reconnect preserves attempts started after the purchase, while stale results stay invalid.
No RSMods source, DLL, TCP protocol, dependency, deployment or real-game assets were changed.

**Local runtime-verified:** the final packaged candidate passed **257 tests** in 73.416s,
including nine existing native Release TCP harness tests and thirteen new re-roll tests.
Coverage includes partial carry-over, duplicate/replay prevention, first native-earned
currency, collection without currency, pending checks, another active song, old results,
malformed purchases, insufficient funding, package exhaustion/history fallback, concurrent
clients, a persisted purchase with lost reply, schema-7 compatibility, actual AP save/reload
and post-purchase active-attempt reconnect recovery. These are automated/simulated results,
not a tester's Rocksmith confirmation.

Frozen stock Archipelago **0.6.8** GUI smoke passed preview, purchase, catalog reload and
reconnect using the packaged client in the isolated test installation. Candidate version
**0.8.0**, based on standalone commit `981a1e7e16953b102d98b2fb78dd299290027fae` plus these
uncommitted changes. APWorld SHA-256:
`175632678098961FCAF44629FE70E4F13DC13F979D9294BFC5FD77C8B3B1DC57`.
Ignored evidence: `build/reroll-tests-final.txt`, `build/rerolls/stock-gui-final.txt` and
`build/rerolls/stock-result.json`. RSMods working tree was checked and remained clean.

Prepared seed **12369**, room **88178973727380592445**, slot **RerollTest**, isolated
catalog/YAML under `build/rerolls/`, and [the full manual sequence](rerolls-test.md).
**Unverified:** real Rocksmith re-roll behavior, pending the developer's manual test.
No commit, push or installation into the normal player Archipelago installation occurred.

### Re-roll manual validation and real-run preparation

**Runtime-verified, tester-confirmed:** the developer reported following the complete
re-roll sequence exactly and that everything worked as expected. This covers untouched
and partial purchases, old-attempt invalidation, point earnings, carried-over checks,
replay without duplicate points, insufficient funds, saved-room recovery, AP-collected
checks without currency and fully cleared rejection. Rocksmith, client, server and launcher
were closed afterwards. Confirmation is attributed to the tester; no independent log or
ledger audit was performed for this update.

Prepared an ignored real-run YAML under `build/rerolls/live/Players/RocksmithPlayer.yaml`:
40 songs, three starting songs, ten random completion-only goal songs, three stars at
60/75/90%, primary Lead only, standard/drop tuning families and default 5/1/5/10 re-roll
economy. This preserves the earlier live configuration while replacing obsolete option
names. Use the full local catalog before joining a new room, rather than the three-song
diagnostic catalog. No commit, push or deployment was performed.

## Gameplay-only goal correction — 0.8.1 candidate

**Runtime-verified, log-observed:** the real-run client log
`RocksmithClient_2026_12_22_19_25_26.txt` shows Jeremy completing Kingdom Hearts 2 and
auto-collecting remaining items at 22:45:38. Rocksmith Song Check 29 was among the
locations cleared to deliver his items. Zack received Encore Clear at 22:45:40, and
the Rocksmith client reported goal immediately afterwards. The server advertised
`collect_mode: auto` and `release_mode: auto`. **Source-confirmed:** AP collection
registers checks in source worlds, and the previous client counted AP-confirmed checks
toward goals. The user requested actual gameplay goal requirements while retaining
AP-collected check indicators and rewards.

**Source-confirmed:** the corrected modern-room gate requires both AP confirmation and
native-earned completion evidence for every goal song. With the all-stars goal rule,
required stars also need eligible performances. AP-collected icons remain Completed;
the separate goal counter excludes them until gameplay evidence exists. Authorization
keeps AP-cleared goal songs playable/trackable for missing proof, while completion/star
reward and re-roll-currency accounting remain independent. Existing timing, RR,
restart, arrangement/path access and counter-validity rules still apply.

SQLite schema 3 adds an idempotent native-goal evidence table committed with completion
decisions before native ACK. Migration backfills only actual accepted native receipts
and accepted completion decisions; AP check state is never proof. Grow-only goal markers
are synchronized to a separate AP DataStorage key scoped by room/slot and initial mapping
hash, preserving evidence across re-rolls, reconnects, server saves and another client
without the original ledger once synchronized. Unsynchronized offline evidence still
requires the local ledger. Shared markers follow AP's existing trusted-client model.
Outstanding storage reads cancelled by reconnect no longer cancel the reporting loop.

Client/APWorld version is 0.8.1; slot-data schema remains 8. The corrected policy applies
to schemas 4–8 without changing generated mappings or YAML. Schemas 1–3 keep their
original behavior. Old clients still apply their old policy; updating cannot undo an
already reported server goal or released rewards. No native source/protocol, RSMods
build/deployment, new dependency, commit or push was performed.

**Local runtime-verified:** packaged regression coverage includes 259 tests, with nine
native Release bridge tests. New cases reproduce production auto-collection across two
AP slots and restore gameplay proof from an actual server save into a client without
local receipts. Updated coverage checks AP-collected icons/currency, both goal rules,
premature Encore items, replay/collection without gameplay credit, ledger upgrade and
transaction atomicity, reconnect, and re-roll evidence carry-over. Final results are
recorded in ignored `build/gameplay-goal-tests-final.txt`.

Frozen stock Archipelago 0.6.8 GUI/AP/TCP smoke passed completion-only and all-stars
goals with simulated native performances: AP-collected icons remained filled, goals
waited for gameplay, and re-roll balances remained five. Evidence is ignored under
`build/gameplay-goals/stock-gui-final.txt` and `stock-result.json`.
Candidate is based on commit `747873cff74e28295473a02a8bb4d8a3b1247935` plus these changes;
APWorld SHA-256: `74CDF0EAA2F08B48711D6A30FD957A325C1001834E73928EE67D1EF55CAB4D7C`.

Prepared fresh seed 12372, room `06024998764839182683`, slots GameplayGoal/StarGoal,
and an isolated South Park Theme catalog. See [the manual sequence](gameplay-goals-test.md).
**Unverified:** real-game validation of this increment. The earlier re-roll guide's final
manual star grant no longer satisfies an unearned gameplay star requirement in 0.8.1;
use the new guide for the changed policy. Historical test results above retain their
original version-specific meaning.

## Compact Songs footer and path icons — combined 0.8.1 candidate

The developer requested implementing two recorded feedback items before testing the
gameplay-goal fix. **Source-confirmed:** changed only Songs presentation: content-sized
12dp summary/legend labels with zero internal padding and 2dp footer spacing replace
fixed 48dp/44dp bands. The goal requirement is inline instead of a forced extra line;
Diagnostics retains its full wording. Labels wrap and grow with their text, including
errors. Path status uses the existing open-lock/closed-lock MDIcons, with a minus-circle
for unavailable parts. Row details/CLI retain text; source path state, permissions,
assignment, item and check rules are unchanged. No dependency or native changes.

**Local runtime-verified:** 259 packaged tests passed, including nine native Release
bridge tests, recorded in ignored `build/compact-songs-tests.txt`. Stock Archipelago
0.6.8 GUI/AP/TCP smoke passed both gameplay-only goal rules using simulated native
performances. Actual AP item delivery changed the Rhythm icon from closed to open.
A separate presentation fixture repeated rows to model a 40-song table and included
an unavailable part. Its screenshots were inspected at 1280×800 and 820×640: the
footer occupied 32px at both sizes versus the previous 92px reserved for text bands;
summary, legend and all three path states were readable without clipping. This is
simulated presentation evidence, not a 40-song real-game run or manual confirmation.
The initial expanded-catalog smoke selected a locked Bass chart by record order; its
rejection was correct. The helper was corrected to select Lead explicitly and the
combined smoke passed. Product code did not need correction for that fixture error.

Ignored evidence: `build/compact-songs/layout-result.json`, `compact-normal.png`,
`compact-narrow.png`, `stock-result.json` and `stock-gui-final.txt`. Candidate hash
`18148C4950C71DFE2635FA55EFFE627AFE96C1F16782491028F29AE25A826A97` supersedes the earlier
0.8.1 candidate hash above. The package includes both gameplay-goal and UI changes.

Prepared fresh combined seed 12373, room `20232059295480813888`, slots GameplayGoal
and StarGoal, with the three real South Park Theme parts. Updated the same
[manual guide](gameplay-goals-test.md) to include compact layout and path-icon checks
before the gameplay-goal sequence. The older goal-only room was preserved. **Unverified:**
manual combined real-game validation. No deployment, commit or push was performed.

## Inline searchable arrangement tuning — combined 0.8.1 candidate

The developer replaced the planned tuning filter/sort controls with inline tuning beside
each part and inclusion in the existing search, then requested implementation. They also
requested leaving tuning blank for unavailable options. **Source-confirmed:** the table
now renders path/arrangement plus tuning without increasing row height. Distinct alternate
tunings are deduplicated per path, while details retain every chart ID, variant and tuning.
The Arrangement column receives slightly more of the flexible table width. Long text
shortens on a single line, with the full values in details. Unavailable parts retain their
name/minus icon without any tuning text. Missing metadata on an available chart remains
explicitly Unknown tuning.

Names derive from standard-relative string offsets: standard/drop families use pitch
names, custom patterns list their string notes, bass ignores unused strings, and octave
shifts remain explicit. Pitch calibration is not represented by these labels. Persisted
tuning is preferred; legacy single-chart maps without it can resolve the exact catalog
ID for display only. Search includes tuning labels and sharp/flat equivalents/glyphs.
No new sorting/filter controls, dependencies, native changes, catalog rescan, saved-map,
authorization, goal, item or reward changes were introduced.

**Local runtime-verified:** 263 packaged tests passed in 86.117s, including nine native
Release bridge tests and four new focused cases covering standard/drop/bass/custom/
octave/unknown labels, alternate tunings, locked-path search, enharmonic searches and
legacy catalog fallback without map mutation. Evidence: ignored `build/tuning-display-tests.txt`.
Stock Archipelago 0.6.8 GUI/AP/TCP checks passed tuning search, clear/reset results,
40-row normal/narrow layouts, path icons and both gameplay-goal rules. The screenshots
were inspected again after hiding unavailable tuning; the footer remains 32px high.
Early multi-app smoke teardown hit framework Kivy/KivyMD lifecycle errors after functional
checks; the helpers now run each GUI case in its own process, both closing cleanly.

Final ignored evidence: `build/compact-songs/stock-tuning-final.txt`,
`stock-tuning-stars.txt`, `stock-result-GameplayGoal.json`, `stock-result-StarGoal.json`,
`compact-normal.png`, `compact-narrow.png` and `layout-result.json`. Final APWorld hash:
`C4D11A4A2BF3A9967E0BC6B0D81003753CE368FF4E5D4FF778734C07827775DD`, superseding earlier
0.8.1 candidate hashes above. The same fresh combined room and guide now include tuning
display/search checks alongside compact layout, path icons and actual-gameplay goals.
**Unverified:** manual combined real-game validation. No deployment, commit or push.

## December 29, 2026 — RSMods upstream merge smoke test

**Runtime-verified, tester-confirmed.** The developer reported the smoke sequence
worked as expected on Windows Steam Remastered. Release Win32 was built from the
uncommitted merge of `eff7c4aa81fc24e00c5f6f723fcdb35c03e371d7` and
`b6e66a329138c811ab50516711f2c0a768d36030`, staged tree
`f5b8654816fb1cfc87731b5ccacbdfe3f113d788`. The deployment script verified
the DLL and PDB after backing up to `$WORKSPACE/backups/rsmods-20261229-153051-sdcqMU`.
DLL SHA-256 `D47F35ADF00A0D0BCA1848CB8EC5DF9F7CB7BA33F23425E025B8902F19331872`.
Game SHA-256 `0D42E2FF3C7AF6843ECB81259CC64F1DDEFA1397B7CE53FDCF0A05D0B61A0DC3`.

**Runtime-verified, log and save audit.** The managed environment ran the packaged
0.8.1 client against an isolated copy of room 20232059295480813888, slot GameplayGoal.
With Ultrawide off and quiet telemetry enabled, all three observers installed and
the client connected on loopback port 53513. South Park Theme Lead attempt 1 ended
on restart. Riff Repeater invalidated attempt 2. After another restart, attempt 3
reached review with 33,577 ms active, 127 hits and 10 misses (92.70%). The ledger
recorded one accepted result and four native checks. The server saved these plus
Encore and goal status 30. The client logged one Encore Clear. Local evidence is
under `build/rsmods-smoke-20261229-153051/` and in `RocksmithClient_2026_12_29_15_31_55.txt`.

**Unverified independently** in this capture were exact paused time and reconnect
recovery. Only one native connection was logged. This smoke run did not exercise
the separate AP-collected goal sequence. Use a fresh save and ledger for that test.

## Combined 0.8.1 manual test confirmation

**Runtime-verified, tester-confirmed:** after receiving the condensed combined sequence
and server/client commands, the developer reported, "This is all working." The sequence
covered compact Songs layout, path icons/unlock feedback, inline tuning/search, AP-cleared
icons without automatic gameplay-goal completion, actual completion-only and star-required
goals, unchanged re-roll balances and a saved-room recovery check. The condensed sequence
used two full song playthroughs; a separate zero-accuracy negative test for the star-required
slot remained automated coverage. No independent log/ledger audit of this combined run
was performed for this update; no additional shutdown details were supplied.

Marked the combined milestone and UI feedback items tester-confirmed in the roadmap.
The separate December 29 merge-smoke evidence above remains distinct. Source tests were
not repeated for this documentation-only confirmation; the recorded packaged baseline
remains 263 passing tests. No commit or push was executed by the assistant.

## Progressive per-song unlocks — 0.9.0 candidate

The developer selected a first stage containing the configured starting path set, followed
by remaining allowed paths in fixed Lead → Rhythm → Bass priority. Bass starts therefore
progress Bass → Lead → Rhythm; Lead+Bass starts progress Lead+Bass → Rhythm. Custom
ordering/reversal is deferred. **Source-confirmed:** implemented opt-in
`progressive_path_unlocks` (requires `path_unlocks: true`) in new slot-data schema 9.
Repeated `Song NN Progressive Unlock` items use a new stable ID range. The initial
starting songs implicitly own stage one; indexed AP item history supplies later stages,
independently per song and capped at the last stage. Old schemas 1–8 and progressive-off
rooms retain named song/path item access. No native protocol, DLL or dependency change.

The item budget is unchanged from equivalent named-path settings: 40 songs, three starting,
three stars and one starting path need 117 copies plus 43 filler items. Exactly 37 copies
are progression-classified to open locked songs; 80 optional copies are useful. Generation
rules require the first copy for locked-song checks and preserve starting-song access.
Other starting sets reduce the stage/item count; insufficient filler still fails early.
The first stage opens at least one assigned eligible primary chart under the existing
assignment rules. Missing extra charts retain their fixed stage and remain unavailable;
stages never shift based on catalog changes. This preserves the accepted prototype
missing-part limitation rather than introducing catalog-informed generation implicitly.

Client song/path access, details and `/songs` use the same stage policy. Alternate charts
still share path access and song rewards; mid-attempt upgrades do not authorize old
ineligible attempts. Re-rolls retain stages by song number. Existing native-goal evidence,
AP clearance indicators, tuning/search and negotiated attempt-status behavior are retained.

**Local runtime-verified:** 276 packaged tests passed in 83.993s, including eleven current
native transport/HUD tests. Nine new focused tests cover budgets/classification, every
nonempty primary/allowed subset, first-stage/capped/per-song access, restrictive fill and
accessibility, malformed/schema-8 policies, missing-chart fixed stages, real AP history
replay, alternate shared rewards, mid-attempt upgrades, re-roll carry-over and server-save
recovery. Existing HUD access queries also correctly track the new progressive gate.
Evidence: ignored `build/progressive-tests-final.txt` and `build/progressive-focused.txt`.

The first full packaged attempt used the obsolete pre-HUD production harness and stalled
on a HUD command. The verified stale test processes were stopped. The existing matching
`build/hud-tests/GameplayTelemetryBridgeHarness.exe` responded to the HUD protocol and was
used for the fully passing rerun. RSMods source and binary artifacts were not changed.
The manual fixture helper also needed a non-stdlib filename and JSON normalization of AP
server slot data; these were isolated helper corrections, not product behavior changes.

Frozen stock AP 0.6.8 GUI/network checks passed Bass-first stages 0→1→2→3, independent
starting-song stage one, useful-flagged copies, a combined Lead+Bass stage, item-history
sync and reconnect. GUI screenshots were inspected. Ignored evidence is under
`build/progressive/stock-BassFirst.json`, `stock-MultiStart.json`, `stock-bass.txt`,
`stock-multi.txt` and the stage/recovery PNGs. These are simulated delivery/UI results;
actual native gameplay for the new mode remains **unverified** until the developer tests.

Prepared seed 12375, room `19070228054675684505`, BassFirst/MultiStart slots and an explicit
real catalog with South Park Theme's three parts plus 18 And Life's five parts. The
[explicit guide](progressive-paths-test.md) uses one full 38-second playthrough, a brief
locked-path check and no full 18 And Life playthrough. Manual save/ledger paths were
verified fresh. Candidate is based on commit `bae20605f36879b355b5293242862d20b6750fef`
plus these changes; APWorld SHA-256:
`0FB623630FB0881D59ADB58DBFBC7B6366141C1FD9E77AEE17FEC711DAD6DB84`.
No deployment, branch change, commit or push was performed.

### Progressive 0.9.0 manual validation complete

**Runtime-verified, tester-confirmed:** the developer reported following the progressive
unlock sequence exactly and that everything worked as expected. This confirms first-copy
song opening, implicit starting-stage credit, Bass → Lead → Rhythm priority, capped copies
and per-song independence, the combined Lead+Bass starting set, rejection of the old
attempt after a mid-attempt upgrade, fresh South Park Theme Lead completion and saved-room
recovery under the stated test conditions. Rocksmith, client, server and launcher were
confirmed closed afterwards. No independent log/ledger audit was performed for this update.

Marked the progressive milestone complete in the roadmap, README and reproduction guide.
This does not close the separate full in-game attempt-indicator validation gate, missing-
part/catalog-informed generation work or deferred ordering options. The existing packaged
baseline remains 276 passing tests; source tests were not repeated for this documentation-
only confirmation. No commit or push was executed by the assistant.

### YAML configuration cleanup (0.9.1)

**Source-confirmed:** replaced the two public path toggles with `path_unlock_mode`
(`single_chart`, `separate`, `progressive`). Existing schema-9 flags, item/location IDs,
starting-stage and goal/re-roll semantics remain unchanged. New defaults are Lead-only
and standard/drop tuning families; all other defaults are retained. Generation logs
effective starting songs, goal/star rules, mode and filler count. Built-in WebWorld option
groups organize exported templates. Hidden Removed-option guards reject old toggle keys,
including false, with explicit conversion guidance. No new dependencies were introduced.

Added a complete configuration guide, refreshed the basic example and provided a separate
40-song progressive profile (three starting songs, ten goal songs, three stars at
60/75/90%). The subdirectory keeps default example generation to one player. Explicit
old path/tuning selections in fixtures preserve their intended coverage; the old-catalog
regression now explicitly omits tuning metadata. The first full rerun exposed two
default-dependent fixture assumptions, corrected before the passing rerun.

**Local runtime-verified:** all **281 packaged tests passed**, including eleven actual
native bridge/HUD harness tests using the existing HUD-capable executable. Five focused
configuration tests cover defaults/capping, all mode-to-wire mappings/budgets, obsolete
YAML rejection, examples and grouped template export. Full generation passed for the
basic profile (seed 12376, ten shuffled items/two filler) and progressive profile
(seed 12377, 160 shuffled items/43 filler). Frozen stock Archipelago 0.6.8 on Python
3.13.15 passed both profiles' parsing, all three choices, default selection, old-toggle
rejection and grouped template export. The isolated helper initially tried importing
the unshipped framework test module; it was corrected to use shipped parsing/export
APIs. Full world generation was checked in the pinned source environment, not claimed
for that frozen helper.

Ignored evidence: `build/yaml-config-tests-final.txt`, `build/yaml-config-basic.txt`,
`build/yaml-config-progressive.txt`, `build/yaml-config/stock.txt` and
`build/yaml-config/stock-results.json`. Candidate APWorld SHA-256:
`CEC87AEAE1DEFF2EDFA00C15C423A5336EEC9F941D5B6EB5469840CFF628FC6C`.
RSMods source remained untouched. In-game validation of this configuration change is
**unverified**; existing generated-room compatibility is covered by automated tests.
No normal installation, game deployment, commit or push was performed.

The developer requested a separate modification/commit for investigating an uncapped
song count. This cleanup retains the existing 50-song limit and ID allocation; that
investigation has not started. Fully AP-cleared but gameplay-incomplete goal-song re-roll
eligibility also remains a separate design question.

### Song capacity and ID allocation (0.10.0)

The developer approved a separate investigation after committing the YAML cleanup,
accepted fresh-room regeneration without migration, and selected 1,000 songs instead
of an unbounded or 10,000-song design. Implementation was then explicitly authorized.

**Source-confirmed:** the 50-song cap came from shared tables, Range options and client
validation. Extending the old formulas would collide at song 128 (path/progressive
items) and song 255 (completion/Encore). The pinned framework registers finite name
tables at world load, uses signed-64-bit IDs in native location storage, and tests
IDs below 2^53 for JavaScript clients. A fixed 1,000-entry ceiling avoids custom dynamic
registration. RSMods carries individual gameplay events rather than AP assignments.

Added `rocksmith/ids.py` as the allocation source. Encore is 0x52530100, completions
follow it, and named unlocks, progressive unlocks, each path and each star tier occupy
separate blocks as documented in `docs/id-layout.md`. Definitions total 5,003 items and
6,001 locations. Generation still creates only the requested count/tiers. New rooms
emit schema 10, version 0.10.0; all defaults and progression/goal rules are retained.
The Songs number column was widened for four digits. Old protocol-shaped fixture tests
remain for existing branches, but are not evidence of actual old-ID room compatibility.
No ID migration or native source changes were added.

**Local runtime-verified:** all **287 packaged tests passed**, including eleven existing
native bridge/HUD harness tests. New tests cover ID uniqueness/ranges, former collision
boundaries, 999/1,000 and rejection of 1,001, all three unlock modes at 1,000 songs/five
stars with successful fill/accessibility, rejection of former room IDs, name-package
size and real-server first join, Song 1000 stages and mapping-preserving reconnect.
The first maximum-server test incorrectly expected tokenized search to match only a
row number; another row legitimately matched its title. The assertion was corrected
without changing search behavior before the passing packaged run.

Fresh generation passed for the 1,000-song fixture (seed 12378, room
84783679142529863098, 6,000 shuffled items) and short real South Park fixture
(seed 12379, room 28115055158225765471). The maximum fixture uses synthetic metadata
and must not be used as a native gameplay catalog. Manual steps are in
`docs/song-capacity-test.md`; manual SQLite/save targets were fresh when prepared.

Frozen stock AP 0.6.8/Python 3.13.15 passed maximum-size grouped assignment, Song 1000
progressive stages, reconnect and filtered GUI display. The inspected capture shows
the four-digit number legibly. Measured package: 764,192 bytes; join including GUI
creation: about 8.84 seconds. These are local smoke observations, not a controlled
performance benchmark. Full unfiltered UI and sustained maximum-size gameplay overhead
remain **unverified**. No speculative performance refactoring was included.

Ignored evidence: `build/song-cap-tests-final.txt`, `build/song-capacity/stock-results.json`,
`build/song-capacity/stock.txt`, `build/song-capacity/stock-song1000.png` and fixture
generation logs. APWorld SHA-256:
`3ED30746DD2B87D07865BB6D2A444E985C831E4494B538DC2C8F97028D7B00D9`.
No normal APWorld installation, game deployment, commit or push was performed.

### Song capacity 0.10.0 manual smoke test complete

**Runtime-verified, tester-confirmed:** the developer reported following the full
South Park Theme sequence exactly and that everything worked as expected. This
confirms APWorld installation/client startup, progressive Lead → Rhythm → Bass
access, eligible native completion, reached accuracy-star checks, Encore/goal reporting
and reconnect recovery under the prepared short-room conditions. Rocksmith, the client,
server and launcher were confirmed closed afterwards. No independent log/ledger audit
was performed; this does not verify full-table UI or sustained maximum-size gameplay
performance. The separate 1,000-song automated/frozen checks remain the capacity evidence.

Updated the roadmap, allocation guide and manual test guide. No source changed and
tests were not repeated for this documentation-only confirmation. The 287-test packaged
baseline remains applicable. No commit or push was executed by the assistant.

### DeathLink implementation (0.11.0)

The developer deferred distribution/fresh-machine validation because another machine
is unavailable and selected DeathLink next. Receive-only implementation was explicitly
authorized first. During implementation the developer added an outgoing trigger and
selected: final accuracy strictly below the lowest configured star threshold sends a
death, invalidates the attempt and awards no new checks/goal evidence; stars disabled
means no outgoing deaths. This expands the initial receive-only scope by explicit
tester answers. Goals and prior earned checks remain intact.

**Source-confirmed:** added `death_link` default false in a Linked Events option group,
new slot-data schema 11 and version 0.11.0, without changing the 0.10.0 ID layout. Older
schema-10 rooms omit the option and stay disabled. CommonClient's tag/update/receive/send
hooks are reused. The Python runtime tracks the current observed open game/pause attempt,
persists incoming invalidation into its existing SQLite claim, and maps the reason to
the already supported native DeathLink HUD status. Menus do not bank penalties. A settled
attempt cannot reopen from a stale snapshot; late old results cannot close a newer attempt.
Incoming event validation and a bounded duplicate history prevent malformed/repeated
events from invalidating later attempts. Subscription is cleared on session/server reset.

The minimum threshold is frozen with the attempt authorization. A below-minimum eligible
result atomically records a failed claim/decision with no new awards or goal evidence.
Unusable final accuracy cannot pass that minimum but does not send a death. Already
invalid attempts do not send or echo deaths. Accepted results are immutable; ordering
is the client's processing order, not an inferred comparison of AP/native clocks.
Only a newly recorded accuracy failure schedules a notification, scoped to the same
connected room. DeathLink has no delivery ACK: a lost connection/crash can lose that
notification; it is not replayed later. Failed results remain durable. No new dependencies,
native source changes, offsets or gameplay-control messages were added.

**Local runtime-verified:** all **301 packaged tests passed**, including twelve native
bridge/HUD harness tests (one new DeathLink reason/display test). New unit/server coverage
includes playing/pause invalidation, menus/fresh attempts, durable store reopening and
reconnect, results ordering, malformed/duplicate events, no echo, threshold freezing,
59/60/61% behavior, unavailable counters, outgoing deduplication and reward/goal isolation.
One old schema-7 fixture needed the new flag removed explicitly. Initial peer tests used
CommonContext without a game-specific authentication implementation, then exposed a
subscription race before assignment readiness. The fixture now uses RocksmithContext,
waits for readiness before subscribing and cleans up on setup failures. No product
behavior was weakened to satisfy those tests.

Frozen stock AP 0.6.8/Python 3.13.15 passed paused incoming death/HUD-reason generation,
no echo, durable reconnect, one outgoing death at 59%, no resend on replay, completion
at exactly 60%, and stars-disabled receive-only behavior. Telemetry in that check was
simulated. Native harness output confirmed `AP Invalid` / `DeathLink received` using
the existing binary. The local manual peer also connected and sent successfully in
a temporary unsaved source-framework session.

Prepared fresh seed 12380, room 50099443553929396725, slots DeathReceive/DeathAccuracy/
DeathPeer, using real South Park Theme Lead metadata. The combined guide is
`docs/deathlink-test.md`. Manual saves/ledgers are separate from automated evidence.
Ignored logs: `build/deathlink-tests-final.txt`, `build/deathlink/stock-results.json`,
`build/deathlink/stock.txt` and `build/deathlink/peer-check.txt`. Candidate SHA-256:
`54BA14A6FCDDC742B964BEE6F650E0CE1FE4DB3E4C73B65AFBF197A53EF6A364`.
In-game validation remains **unverified**. No normal installation, deployment, commit
or push was performed by the assistant.

### DeathLink 0.11.0 manual validation complete

**Runtime-verified, tester-confirmed:** the developer reported following the full
DeathLink sequence exactly and that everything worked as expected. Rocksmith, client,
server, launcher and test peer were confirmed closed afterwards. Under the prepared
South Park Theme conditions this confirms menu deaths do not bank, paused incoming
deaths invalidate the current attempt without controlling the game, invalid attempts
earn nothing and do not echo, a fresh stars-disabled attempt completes and goals,
reconnect preserves progress, a below-60% eligible finish sends a death with no new
progress, and reopening the client does not resend the failed result's death.

This is attributed to the tester, without an independent log/ledger audit. The guide's
optional successful accuracy-slot run is not separately claimed. Exactly-60% passing,
counter-failure handling and other edge cases retain their automated evidence.
Updated the roadmap/test guide. No source changed; the 301-test packaged baseline
remains applicable and tests were not repeated for documentation-only confirmation.
No commit or push was executed by the assistant.
