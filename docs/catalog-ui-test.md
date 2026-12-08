# Catalog UI review

Candidate: **0.4.4**. Keep Rocksmith closed. This is a disconnected client test: no AP
server, native rebuild/deployment, song playthrough or exclusion tool is required.
Scanner, loader, cache, saved folder and assignment behavior are unchanged.

## Install and start

1. Close Archipelago clients and launcher. Install `dist/rocksmith.apworld` using the
   launcher's Install APWorld action, then restart the launcher.
2. In Git Bash, open the installed client without telemetry:

   ```bash
   "C:/ProgramData/Archipelago/ArchipelagoLauncher.exe" "Rocksmith 2014 Client" -- --no-telemetry
   ```

3. Stay disconnected and open Catalog. Your usual cached catalog may load automatically.
   Confirm the loaded/not-loaded state, song and arrangement counts, and that Advanced
   Details starts collapsed. Counts describe the library, not room-filtered eligibility.

## Load a catalog

1. Click **Load Catalog File…** and select:

   ```text
   C:\Users\Admin\Documents\RocksmithArchipelago\Rocksmith2014-Archipelago\build\catalog-ui\sample-catalog.json
   ```

   Choosing Load Catalog in the dialog should immediately load it. There is no second
   Load button on the main page. Expect 3 songs, 3 playable arrangements and 3 records.
2. Open Advanced Details. Check loaded path, scan cache destination, diagnostics, the
   editable installation folder and catalog-file override. The loaded path should point
   to the sample. Close/open the section and resize the window; use vertical scrolling
   when necessary. Normal Catalog controls should remain readable.
3. In the advanced Catalog file override, enter this path and click **Load Path**:

   ```text
   C:\Users\Admin\Documents\RocksmithArchipelago\Rocksmith2014-Archipelago\build\catalog-ui\invalid-catalog.json
   ```

   Expect a load-error warning and no active catalog. This preserves the existing loader
   behavior for invalid/incomplete files; it does not silently keep a failed load active.
4. Restore the valid sample using Load Catalog File or the advanced override. Confirm
   the warning is replaced by a ready/success state and the 3/3/3 counts return.
5. Open the file chooser and Cancel without selecting a file. The active catalog should
   remain unchanged. No AP room assignments are created while disconnected.

## Scan and cancel

1. Click **Change Folder…**, select the actual folder containing Rocksmith2014.exe and
   choose Use Folder. The folder name should update without starting a scan. If no folder
   was set, Scan Installed Songs can also prompt for one before starting.
2. With the sample loaded and Rocksmith closed, click **Scan Installed Songs**. Expect
   an operation status/progress line, activity indicator and Cancel button. Competing
   load/scan/folder controls should be disabled during the operation.
3. While it is scanning, click Cancel. Wait for cancellation to finish. Expect the activity
   indicator to disappear, controls to become available and the sample catalog to remain
   loaded. If the scan finishes before cancellation, note that and try this step again.
4. Start another scan and let it finish. Expect your full catalog to load automatically
   from the existing scan-cache destination. Check the summary and the loaded/cache paths
   under Advanced Details. No numerical percentage is claimed by the activity indicator;
   the text shows progress supplied by the existing scanner.
5. Close/reopen the client with the same command. Confirm the full cached catalog and
   saved installation folder restore. Close the client and launcher when done.

Send feedback on summary clarity, layout, dialogs, errors, progress/cancel and anything
unexpected. A failed or cancelled scan should preserve the previously loaded catalog;
an explicitly invalid file load clears it as before. Scanning/loading does not reroll
existing room assignments. No exclusions or new catalog filtering controls are included.

## Recorded validation

All 200 packaged tests passed in 61.929 seconds, including six new summary/status tests
and the existing scanner, catalog control, assignment, progression and Release bridge
tests. Live GUI checks passed on the development runtime and isolated stock AP 0.6.8 /
frozen Python 3.13.15. They cover chooser loading, advanced paths, cached summary counts,
busy controls, success/error/cancel states, scan-failure preservation and narrow layout.
Folder selection and the scan-with-no-folder prompt were exercised on the stock runtime.

Local GUI scan outcomes were controlled using the existing scanner boundary; the automated
scanner tests also cover real encrypted archive reading. Temporary fixtures, logs and
screenshots are ignored in build/catalog-ui/.

**Runtime-verified, tester-confirmed — December 8, 2026:** the developer followed this
complete sequence exactly and everything worked as expected. This includes sample loading,
advanced paths, invalid-file errors and recovery, chooser cancellation, folder selection,
scan cancellation, a real full installed-library scan, and cached catalog/folder restoration
after restarting the installed 0.4.4 client. The client and launcher were closed afterward.
No AP server or game playthrough was part of this test. This is the tester's report;
no independent full-scan log audit was performed in this documentation update.
