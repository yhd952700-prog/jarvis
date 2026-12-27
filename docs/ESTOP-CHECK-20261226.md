# ESTOP-CHECK 20261226

Scope: `src/automation/estop.py` residual faces (automation verdict /
clean_hotkeys and hotkey combo/attempts/wait already judged, not redone).
New sole authority `src/common/estop_value.py`.

Defects proved by probe and fixed:
1. `HotkeyRegistration(registered=True, combo=None/list/"garbage!!!"/""/int)`
   read registered with no valid combo. Now registered only with a
   judged `+`-joined key-token combo.
2. `unregister()` whose release returned False reported
   `unregistered: True`. Now only None/True releases; refusal keeps
   the registration and reports `unregister_refused`.
3. Modifier releaser returning False reported all modifiers released.
   Now per-key `release_refused` failures.
4. Constructor stored garbage registrar (123) / releaser ("x");
   `set_registrar` accepted garbage when unregistered. Now ctor
   raises ValueError, set_registrar returns False.
5. Empty hotkeys reported `all_combinations_unavailable`; now
   `no_hotkey_combinations_configured`.
6. Concurrent `register()` called the registrar 3 times; now
   serialized, registers once.

Residual: stored bad rows are cleaned on read, not rewritten
(deleting data needs Hughes approval). Unverified: CI terminal,
full conftest, resident old tree, Windows real hotkey.
