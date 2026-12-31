# Preview check 2026-12-26

Scope: preview residual faces around the static preview server
(web-check already judged `preview_server` itself; not redone):
local preview tool wrappers (`src/ai/tools_local.py`), transmission
preview notice (`src/gateway/e11_capabilities.py`), model discovery
preview echo (`src/gateway/model_hub_api.py`). Probes first.

## True defects and fixes

New sole shape authority `src/common/preview_value.py` (text/idle/id
judgement delegates to `web_value`).

1. Tool wrappers echoed container repr: `root={"token": ...}`,
   container entry/idle/handle were `str()`-ified into error text
   (sensitive fields riding). Now judged, rejected without echo;
   idle bool/NaN/inf/huge/container rejected (numeric text kept).
2. Explicit empty/garbage preview handle (`""`, `[]`, `0`, `False`)
   silently widened to stop-ALL. Now rejected; only no handle at
   all keeps stop-all semantics.
3. Transmission preview: control characters in host rode into the
   notice, huge `message_chars` echoed verbatim, tampered payload
   (model_construct) repr-rode host/provider and `"false"`/`1`
   include flags counted as true, custom-endpoint garbage fields
   echoed / one garbage row killed the egress view. Now host is
   judged (garbage reads unregistered ""), count capped, only real
   True counts, endpoint rows cleaned/skipped per row.
4. Discovery preview echoed caller base_url verbatim including
   userinfo password and `?api_key=` query; tampered body crashed
   on `.strip`, non-dict discovery result crashed on spread. Now
   base_url is credential-stripped before discovery and echo
   (clean URL echoes verbatim, existing contract), adapter/protocol/
   key shapes judged, non-dict result reads honest
   `invalid_discovery_result`.

## Residual / unverified

Stock bad rows are not rewritten (deletion needs Hughes approval).
CI terminal state, full conftest, resident old tree, real accounts
(Hughes connects after installing) unverified.
