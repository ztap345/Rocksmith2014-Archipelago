# Network IDs and song capacity

Version **0.10.0**, slot-data schema **10**, supports 1–1,000 songs with defaults
unchanged. Regenerate earlier rooms; no migration of old checks, items, saves or
gameplay receipts is provided. Historical protocol branches/tests are not a promise
that rooms using the previous allocation remain playable.

`rocksmith/ids.py` owns the allocation. Other modules re-export the corresponding
tables for existing callers. Every table is predefined at world load; generation
creates only the requested songs and enabled accuracy tiers.

For song number `n` from 1 to 1,000:

| Definition | ID |
| --- | --- |
| Reserved legacy Song Unlock item | `0x52530000` |
| Encore Clear item | `0x52530001` |
| Practice Token item | `0x52530002` |
| Encore location | `0x52530100` |
| Song completion location | `0x52530100 + n` |
| Song Unlock item | `0x52540000 + n` |
| Progressive Unlock item | `0x52550000 + n` |
| Lead Unlock item | `0x52560000 + n` |
| Rhythm Unlock item | `0x52570000 + n` |
| Bass Unlock item | `0x52580000 + n` |
| Accuracy Star 1 location | `0x52590000 + n` |
| Accuracy Star 2 location | `0x525A0000 + n` |
| Accuracy Star 3 location | `0x525B0000 + n` |
| Accuracy Star 4 location | `0x525C0000 + n` |
| Accuracy Star 5 location | `0x525D0000 + n` |

The old path/progressive formulas overlapped at song 128; completion/Encore overlapped
at song 255. The new families are disjoint across the supported count. All IDs are
positive signed-32-bit values, also safely inside AP's JavaScript-compatible integer
range. Numbered names retain minimum two-digit padding: 01, 99, 100, 1000.

There are 5,003 item names and 6,001 location names, including unused mode alternatives
and disabled star tiers. These are definitions, not active checks in every room.
The package remains below half of CommonClient's default 16 MiB message allowance.
The loaded-world collision test covers the pinned development environment; it does
not reserve these ranges against every external APWorld.

## Evidence and limits

**Runtime-verified, tester-confirmed:** the developer followed the short South Park
Theme sequence exactly and reported all expected results: installed APWorld startup,
progressive path access, native completion, reached stars, Encore/goal and reconnect
recovery. All applications were closed afterwards. This is manual tester confirmation,
without an independent log/ledger audit or a maximum-size performance claim.

**Source-confirmed:** the previous 50-song limit controlled YAML ranges, ID tables
and client check-list validation. The native bridge carries individual gameplay
events and attempt status, not the assigned AP catalog. No native change is needed.
The Songs number column now accommodates four digits.

**Local runtime-verified:** boundary tests cover 50/51, 127/128, 254/255 and 999/1,000,
with 1,001 rejected. All unlock modes generate and fill at 1,000 songs with five stars.
Real-server tests cover a 1,000-song grouped assignment, Song 1000 progressive access
and reconnect. These use synthetic metadata and simulated deliveries, not 1,000 native
playthroughs. The complete suite passed 287 tests, including eleven native harness tests.

Frozen stock AP 0.6.8/Python 3.13.15 also passed the 1,000-song room, grouped assignment,
Song 1000 progressive stages, same-mapping reconnect and a filtered GUI capture with
the four-digit number visible. The measured name package was 764,192 bytes. Initial
join including GUI creation took about 8.84 seconds on the recorded machine; this is
a smoke-test observation, not a controlled benchmark.

**Unverified:** full-table responsiveness at 1,000 rows, sustained gameplay overhead
at maximum assignment size, other machines and untested framework versions. Existing
UI rebuilding and repeated per-song access calculations remain; optimize only after
measurements justify it. The supported maximum is not a performance guarantee.
