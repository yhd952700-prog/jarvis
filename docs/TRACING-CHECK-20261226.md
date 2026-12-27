# TRACING-CHECK 20261226

Scope: residual tracing surfaces not covered by reliability-check
(`src/reliability/tracing.py` span/otel shapes), trail-check (audit
trail) or tracking-check (git tracking): `src/observability/tracing.py`
(OTel authority) + `src/ai/observability.py` (TraceContext/observe/
recent ring). Probe first; new sole authority
`src/common/tracing_value.py` (labels delegate `metrics_value`).

## True defects fixed
1. `create_span` container name/scope and garbage kwargs rode/crashed
   the business path; attributes carried `api_key` plaintext,
   container and NaN values into the exporter. Now name/scope judged,
   unknown kwargs dropped, attributes bounded with sensitive values
   redacted and container/NaN/surrogate dropped; span-creation
   failure falls back to no-op. `_NoopSpanContextmanager`
   set_attribute unhashable key / set_attributes non-dict crashed.
2. `track_ai_operation` container operation/model labels and
   NaN/string duration poisoned/crashed metrics; judged labels +
   finite duration, whole path fail-soft.
3. `setup_tracing`/`setup_metrics`/`_env_endpoint` accepted
   credentialed (`user:pass@`), `file:`/`javascript:` and container
   endpoints (egress + credential ride). Judged endpoint: http/https
   or bare host[:port][/path], no userinfo/query/fragment; garbage
   reads no endpoint / setup refused. Injected exporter/reader paths
   unchanged. Service name judged.
4. `_scrub_url_value`: bad-port URL returned original with userinfo
   password; `otp`/`pin`/`pwd`/`code` query values rode; IPv6
   brackets dropped. Authority scrub: malformed authority dropped
   whole, short sensitive markers match by key part, IPv6 kept.
5. `instrument_fastapi_app` garbage app (list/None/int) would crash
   WeakSet membership in an OTel environment; judged first, honest
   False.
6. `src/ai/observability`: `recent_traces(0)` returned everything,
   negative returned wrong slice, string/NaN limit crashed;
   `get_logger` container name repr rode into logger name;
   `TraceContext.set` container/CRLF ids rode into logs (forging);
   `observe` garbage level crashed after a successful call,
   container status repr rode into outcome/log; `_redact_for_repr`
   masked only plain strings (list/int/nested `auth` values and
   depth>4 secrets rode). All judged via tracing_value; sensitive
   values masked whole at any type/depth.

## Verification
Guard `tests/test_tracing_check_20261226.py` red 5 -> green 6;
regression guard + test_observability + tracing api contract +
reliability tracing 14 passed 11 skipped (`--noconftest`, local
tools-venv lacks OTel SDK so SDK paths skip; CI terminal is proof);
ruff F,E9 clean; premerge-gate recorded in journal.

Residual: stored bad rows not rewritten (deletion needs Hughes
approval); CI terminal/full conftest/resident old tree/real OTLP
collector unverified (endpoint supplied by deployment, Hughes
connects accounts after install).
