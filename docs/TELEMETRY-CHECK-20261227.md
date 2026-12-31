# TELEMETRY-CHECK 20261227

Scope: third-party telemetry-off enforcement residual surfaces —
headroom trim/offline env (`src/ai/context_compression.py`), mem0
telemetry pin (`src/knowledge/memory.py`), Graphiti telemetry pin
(`src/kernels/memory/graph.py`), jcode subprocess env
(`src/ai/tools/jcode_tool.py`); observability/metrics/tracing/
monitor/avatar already-judged surfaces not redone (avatar telemetry
verified hard-off under garbage input). Probe first, defects
reproduced before fixing. New sole shape authority
`src/common/telemetry_value.py`.

## True defects fixed

1. **Trim finder exact-package leak**: only submodules were stubbed,
   so `headroom.telemetry` itself fell through to the real loader
   once its stub was evicted; substring matching also stubbed
   unrelated `mycopilotx` and flagged `headroom.telemetry_evil`.
   Exact/dotted/segment judgement now.
2. **Real forbidden module pre-loaded = fail-open**: a real
   `headroom.telemetry` imported before the trim stayed live and
   the engine compressed anyway. Engine now refuses to load
   (fail-closed) when any real forbidden module is present, before
   and after importing headroom.
3. **mem0/Graphiti pre-imported with telemetry frozen on**: the env
   pin arrived too late and the backend was handed out / opened
   anyway. Positive evidence of a frozen-on telemetry constant now
   refuses the backend. Absence of evidence is not proof of off —
   the env pin before first import remains the primary gate.
4. **Membership `"false"` opened the Space original store**:
   truthy-string checker results (and the default checker's
   `bool(...)`) granted retrieval. Only a real True counts;
   garbage ids never reach the checker.
5. **Engine result garbage escaped never-raises**: container text
   crashed `compress_tool_output`, container/NaN tokens and
   `lossless="false"` rode into outcome/audit, garbage
   `min_chars` (str/NaN/bool) crashed or disabled the threshold,
   non-callable/raising audit broke successful outcomes, non-dict
   store rows crashed get/evict, container put/get shapes crashed
   or rode. All judged; audit failure never breaks the outcome;
   non-text input no longer repr-rides into the outcome.
6. **Error text riding**: headroom load error and Graphiti open
   errors carried exception text into status/logs/messages. Type
   name only now.
7. **jcode env garbage rode**: container PATH/LANG/proxy/api_key
   values entered the subprocess env, container provider_key_var
   crashed the regex, container home/workdir crashed. Judged env
   text with defaults, neutral ValueError; `JCODE_NO_TELEMETRY=1`
   unchanged.

## Verification

Guard `tests/test_telemetry_check_20261227.py` red 10 -> green 11.
Regression: context-compression + jcode 60 passed (`--noconftest`
under load; CI terminal is the final word). Ruff F,E9 clean.

Residual: stored bad rows are skipped/cleaned on read, not
rewritten (deletion needs Hughes approval); CI terminal / full
conftest / resident old tree / Windows real machine / real
headroom/mem0/graphiti installs unverified.
