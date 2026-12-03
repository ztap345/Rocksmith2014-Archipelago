# Rocksmith 2014 Archipelago

Standalone APWorld prototype for the Windows Steam version of Rocksmith 2014 Remastered.
This initial scaffold supports seed generation. It does not yet connect to Archipelago,
scan a song library, or turn gameplay telemetry into location checks.

## Repository layout

- `rocksmith/`: the generation package and APWorld manifest.
- `examples/Rocksmith.yaml`: a minimal player configuration.
- `tests/`: generation, progression, identifier, and slot-data tests.
- `tools/dev.py`: development commands using an existing Archipelago source environment.

The package imports Archipelago's existing APIs. It introduces no third-party dependencies
and requires no modifications to Archipelago core. The current development target is
Archipelago 0.6.9 with Python 3.13.17. Other versions and stock launcher installation
remain unverified.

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

From this repository in Git Bash, use the existing sibling Archipelago environment:

```bash
../Archipelago/.venv/Scripts/python.exe tools/dev.py --archipelago ../Archipelago test
../Archipelago/.venv/Scripts/python.exe tools/dev.py --archipelago ../Archipelago build
../Archipelago/.venv/Scripts/python.exe tools/dev.py --archipelago ../Archipelago generate
```

The helper loads this package into the running process without installing or copying
it into Archipelago. It uses the environment's existing dependencies and disables
automatic dependency installation and settings saves. Do not use it with another
Rocksmith APWorld already installed in that environment.

Build produces `dist/rocksmith.apworld`, using APWorldContainer for the container-format
metadata. Generate uses the example YAML and seed 12345, writing a seed ZIP and spoiler
under `build/generation/`. Override `--players`, `--seed`, or `--output` after `generate`.
Build outputs and IDE settings are ignored by Git.

Test the actual archive in a fresh process:

```bash
../Archipelago/.venv/Scripts/python.exe tools/dev.py --archipelago ../Archipelago --apworld dist/rocksmith.apworld test
../Archipelago/.venv/Scripts/python.exe tools/dev.py --archipelago ../Archipelago --apworld dist/rocksmith.apworld generate --output build/packaged-generation
```

## Next milestones

1. Migrate the existing catalog and TCP receiver prototypes into this repository with
   their tests. Keep scanner dependencies separate from generation imports.
2. Add the external CommonClient-based connection, item handling, and location reporting.
3. Assign eligible local arrangements on first authenticated join and persist the mapping
   before accepting checks. Validate reconnect and same-save room restart behavior.
4. Connect eligible completion telemetry to assigned checks and report goal completion.
5. Validate installation and generation through a compatible stock Archipelago launcher.

The RSMods DLL remains a separate native project providing read-only gameplay telemetry
over localhost TCP. Its existing diagnostic runtime evidence does not yet establish an
end-to-end Archipelago check.
