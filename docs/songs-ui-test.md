# Songs UI review

Candidate: **0.4.3**. Progression, goal rules, assignment/storage, catalog scanning and
RSMods telemetry are unchanged. This is a presentation-only test; leave Rocksmith closed.
No native rebuild, deployment, song playthrough or catalog rescan is needed.

## Review the selected B layout using the existing save

The tester confirmed the complete 0.4.1 UI sequence passed and closed the client,
launcher and server. They subsequently selected B: lock left, completion right.
Reinstall the updated APWorld and use the same server/client commands below to reopen
the existing saved room.
Keep its prior progress; do not delete the save or repeat the diagnostic award commands.

Check this short list:

1. Columns run left to right: lock icon with no header, number only
   with no header, Song/Artist, Arrangement, completion icon with no header. No Goal
   column or per-row status text remains.
2. The number is no longer repeated as Song Check beneath the artist. Gold and purple
   row backgrounds still distinguish goal and optional songs.
3. South Park Theme retains the open-lock and completed-check icons earned in the
   previous test. Row details still explain both independent statuses and its access item.
4. Search/filter/sort controls remain above the table; counts and the legend sit below it.
   Try a filter and Reset, and resize the window to check alignment and footer readability.
5. Close/reopen the client and confirm the same assignment/status icons. Close client,
   launcher and server when finished, then send further visual feedback.

Locked rows have dimmer text/icons and darker goal/optional backgrounds. They remain
clickable for details, and completion remains independently visible on the right. The
chosen layout is recorded in `build/songs-ui/comparison-split-icons.png`; comparison
artifacts are ignored, and the client has no alternate-layout setting.

The complete sequence below is retained for a fresh room. Its initial-state expectations
do not apply to the existing save after the previous successful test.

## Install and open the fresh room

1. Close Archipelago clients/launcher and any previous server. Use the launcher's
   Install APWorld action to install `dist/rocksmith.apworld`, then restart the launcher.
2. From the repository root in Git Bash, start the prepared server:

   ```bash
   cd /c/Users/Admin/Documents/RocksmithArchipelago/Rocksmith2014-Archipelago
   py -3.13 tools/dev.py --apworld dist/rocksmith.apworld server build/songs-ui/output/AP_03581121637946654734.zip --host 127.0.0.1 --port 38281
   ```

3. In another Git Bash terminal, start the installed client with its small catalog
   explicitly supplied before connection:

   ```bash
   "C:/ProgramData/Archipelago/ArchipelagoLauncher.exe" "Rocksmith 2014 Client" -- \
     --catalog "C:/Users/Admin/Documents/RocksmithArchipelago/Rocksmith2014-Archipelago/build/songs-ui/catalog.json" \
     --connect 127.0.0.1:38281 \
     --slot SongUITest \
     --no-telemetry
   ```

   No password. Telemetry is intentionally disabled in this UI-only test. Do not connect
   with the full cached catalog first: first-join assignment remains immutable.

## Review the Songs tab

Wait for assignment readiness, then open Songs. Expected primary Lead rows:

| Check | Song | Access | Check status | Goal |
| --- | --- | --- | --- | --- |
| 01 | 18 And Life — Skid Row | Unlocked | Not completed | Goal song, gold |
| 02 | South Park Theme — Primus | Locked | Not completed | Optional, purple |
| 03 | All I Wanna Do — Splashh | Locked | Not completed | Optional, purple |

1. Check that gold/purple row backgrounds and the left lock/right completion icons are readable.
   The table has no Goal column, status text, Access header or number header. The number
   has its own column rather than appearing beneath the artist. The bottom summary initially reads
   1/3 unlocked, 0/3 completed and goal 0/1. Default order is Ready first.
2. Search `south`, then search by artist and by `Song 02 Unlock`. Check the results.
   Try a query with no matches; Reset should restore all rows.
3. Try Unlocked/Locked, Completed/Incomplete and Goal songs/Optional songs filters.
   Combine filters, then Reset. Try each sort order. Filtering must not change any
   song's access, completion or goal status; totals refer to the complete assignment.
4. Select South Park Theme's row. Details should show the separate states, its
   `Song 02 Unlock` access item and technical IDs. Close it. Open Diagnostics and
   check the original connection/mapping/telemetry information is available there.
5. Resize narrower and wider. At narrow widths, use the horizontal scrollbar to reach
   the last columns. Header and rows should remain aligned. Use vertical scrolling
   if the table is taller than its available area.

## Verify live independent updates

In the **server console**, enter:

```text
/send_location SongUITest Song Check 02
```

South Park Theme should show a closed lock at the left and a completion check at the right,
retaining its muted purple Optional background. Its reward may unlock another song;
that is normal. This optional clearance must not finish the goal. Check the Completed
filter includes it.

Then enter:

```text
/send SongUITest Song 02 Unlock
```

South Park Theme should show an open lock at the left and a completion check at the right,
with normal text/background brightness and without awarding its check again.
The corresponding filters and row details should reflect the change.

Close/reopen the client using the same launch command. Confirm assignments and states
restore, and that colors/icons still match. Close the client and stop the server with
`/exit`. Send feedback on layout, readability, controls and anything that behaved oddly.
Do not repeat the earlier gameplay/goal test for this presentation pass.

## Recorded local validation

All 194 Python/AP tests passed, including six new read-only presentation cases and the
Release bridge/progression regressions. A real Kivy window against a temporary AP server
passed filters/reset, row details, independent status updates, narrow layout and
disconnect handling. The final packaged UI passed the same check on isolated stock
Archipelago 0.6.8 / frozen Python 3.13.15, including icon-color assertions. These local
checks used a separate unsaved server and did not change the tester's existing room saves.
Evidence and screenshots are under ignored `build/songs-ui/`.

**Tester-confirmed first pass:** the developer followed the complete 0.4.1 UI sequence
exactly and everything worked as expected; client, launcher and server were closed.
**Final layout, local runtime-verified:** all 194 tests passed. Development and packaged
stock-0.6.8 GUI checks verified the selected split layout, numeric-only number cells, no
Song Check subtitle, footer placement, muted locked text, clickable details and independent
live status updates. **Tester-selected:** B after screenshot comparison. A separate manual
run of the final layout remains unverified; the initial complete UI sequence is verified
as stated above. Progression and presentation-model state derivation were unchanged.

Pre-commit cleanup removed an unused text-color constant and consolidated the final
layout documentation. The APWorld was rebuilt; all 194 packaged tests passed again in
59.744 seconds, including the Release bridge harness. No visual behavior changed.
