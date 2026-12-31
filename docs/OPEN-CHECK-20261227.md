# Open check 2026-12-27

Residual open surfaces judged fail-closed via sole authority
`src/common/open_value.py` (loopback delegates to
`loopback.is_loopback_host`). Close/shutdown/halt/stop/cancel/
interrupt/estop/timeout/signal/watch/monitor/supervisor/reload/
refresh/exit/quit/boot/startup covered surfaces not redone;
probe first.

True defects fixed:
1. Model-settings target crashed on container/int `base_url`,
   opened `javascript:`/external/bad-port/userinfo bases as the
   settings page, container model id rode into evidence/log.
   Only bounded loopback http(s) base, judged model id.
2. `open_model_settings` fake-opened on empty URL (opener called
   with "") and on opener returning False/"false"; non-callable
   opener/clipboard crashed into error path. Empty/refused is
   not opened, only callable True/None is success.
3. Chat open-view navigated on container text repr, tampered
   page phrases iterated as text chars, container title rode
   into reply, garbage plan/page crashed. Judged text/phrases/
   title, matched only real True, known page only.
4. Repair dialog `_open_url` passed any scheme/container to
   callback/webbrowser, `_copy_text` took garbage, garbage
   existing dialog crashed re-open. Judged loopback URL/text,
   only real dialog re-fronted, broken window rebuilt.
5. Desktop `_with_web_mode`/`_console_url`/
   `_published_console_url` crashed or rode container/external
   URLs; `_open_url` loaded garbage into native/browser.
   Judged loopback only, garbage unavailable.
6. `_open_in_browser` ignored `webbrowser.open` False (fake
   success) and crashed on tampered `_labels`, logged exception
   text. False surfaces unavailable, label judged, type only.

Guards `tests/test_open_check_20261227.py` red 6 -> green 6;
regression desktop-repair + chat-nav + guards 33 passed,
3 red pre-existing static-assets expectation (stash before/after
same red, `--noconftest` high load; terminal state by CI);
ruff F,E9 clean.

Unverified: CI terminal, full conftest, resident old tree,
Windows real machine browser/native open. Stock bad rows not
rewritten (deletion needs Hughes approval).
