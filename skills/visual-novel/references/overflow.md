- Ren'Py 8.6.2 is the current stable release (2026-11-26; 8.6 moved to SDL3 and raised the iOS,
  macOS and mobile GPU minimums): https://www.renpy.org/latest.html. Preference defaults
  (`text_cps = 0`, `afm_time = 15`, `skip_unseen = False`):
  https://www.renpy.org/doc/html/preferences.html. `lint --error-code` and `test`:
  https://www.renpy.org/doc/html/cli.html; test exit status:
  https://www.renpy.org/doc/html/testcases.html.
- inklecate exits 1 on compile errors; `-s` only prints story stats (no JSON, exit 0 even on
  errors) (inklecate/CommandLineTool.cs in https://github.com/inkle/ink, ink 1.2.1).
- inkjs 2.4.0 typings: `Continue()`, `canContinue`, `currentChoices`, `currentTags`,
  `ChooseChoiceIndex()`, `state.ToJson()`, `state.LoadJson()`.
- Yarn Spinner for Unity 3.3.2 is the latest release (2026-11-17,
  https://github.com/YarnSpinnerTool/YarnSpinner-Unity/releases/tag/v3.3.2);
  `DialogueRunner.Dialogue.CurrentNode` (refs §4) still exists in it.
- Reading speed and words-per-hour figures are rough design estimates.
