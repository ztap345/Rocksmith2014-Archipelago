# Rocksmith 2014 Archipelago

Standalone APWorld prototype for the Windows Steam version of Rocksmith 2014 Remastered.
This initial scaffold supports seed generation. It does not yet connect to Archipelago,
scan a song library, or turn gameplay telemetry into location checks.

## Repository layout

- `rocksmith/`: the generation package and APWorld manifest.
- `examples/Rocksmith.yaml`: a minimal player configuration.
- `tests/`: generation, progression, identifier, and slot-data tests.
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

1. Migrate the existing catalog and TCP receiver prototypes into this repository with
   their tests. Keep scanner dependencies separate from generation imports.
2. Add the external CommonClient-based connection, item handling, and location reporting.
3. Assign eligible local arrangements on first authenticated join and persist the mapping
   before accepting checks. Validate reconnect and same-save room restart behavior.
4. Connect eligible completion telemetry to assigned checks and report goal completion.
5. Validate installation and generation through a compatible stock Archipelago launcher.
6. Future task when ready: add GitHub Actions using the pinned development dependency
   to run tests, generate a test seed, and publish build artifacts. No workflow is included yet.

The RSMods DLL remains a separate native project providing read-only gameplay telemetry
over localhost TCP. Its existing diagnostic runtime evidence does not yet establish an
end-to-end Archipelago check.
