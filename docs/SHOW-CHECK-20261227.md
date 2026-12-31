# Show check 2026-12-27

Residual show/display surfaces judged fail-closed via sole
authority `src/common/show_value.py` (text delegates to
`open_value.judged_text`). Open/close/quit/tray/sanitize/
text-table/status-render covered surfaces not redone;
probe first.

True defects fixed:
1. Container provider/model/target/alert names rode into user
   copy via `str()` repr, secret fields included; overlong
   provider text shown whole; unknown event action shown as
   raw machine tail. Only bounded real text, unknown action
   reads 系统事件.
2. `enabled="false"` read 已启用; container enabled likewise.
   Only real True/False, None keeps legacy 可用, garbage 未知.
3. Non-mapping model/event/alert/health rows crashed display
   decorators; container health name crashed unhashable.
   Garbage rows read empty/unknown, never crash.
4. `technical_detail` echoed secret-named fields verbatim and
   container trace id rode into the 5xx body. Secret-named
   fields hidden recursively, machine fields kept, trace id
   bounded token only.
5. Native error page injected its title unescaped; container
   reason/owner crashed, garbage port crashed or read True/
   99999. Title/reason/owner judged+escaped, real port only.
6. `show="false"` showed the native window anyway; container
   console URL/session crashed load. Only real True shows,
   judged URL, dict session only.
7. Container tray instance key silently derived a class name
   from its repr; tampered menu items/disabled set crashed
   show-menu/label paths. Judged key, menu rows cleaned.

Guards `tests/test_show_check_20261227.py` red 6 -> green 6;
regression tray-check + client-split + guards 24 passed,
display task-error copy 1 passed (`--noconftest` high load;
terminal state by CI); ruff F,E9 clean.

Unverified: CI terminal, full conftest, resident old tree,
Windows real machine native window/tray show. Stock bad rows
not rewritten (deletion needs Hughes approval).
