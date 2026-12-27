# LIBS-CHECK 20261227

Scope: standalone libs/jarvis-core residual faces (config/health/
logging/metrics/retry + package surface); circuit_breaker was
judged by breaker-check and not redone. The package is installed
on its own (src zero-import), so shape judgement lives in the
package sole authority `jarvis_core/_value.py`; modules delegate.

Defects fixed (probe-proven):
1. retry: attempts 0/negative/bool/10**9, negative/NaN/inf waits,
   wait_max<wait_min, base<=0 and jitter="false" all accepted;
   jitter flag was ignored entirely. Now judged (ValueError),
   jitter=True uses wait_random_exponential for real.
   safe_execute returned an unawaited coroutine as fake success;
   async/non-callable now TypeError, awaitable results closed.
2. metrics: start_metrics_server accepted True/0/-1/99999/"8000"/
   None/80.5 ports and double-start crashed raw. Now judged port,
   once per port (True started / False already running).
3. health: latency_ms hard-coded fake numbers (1.2/0.5/2.1/3.4),
   error str(e)/etcd stderr raw (DSN/secret ride-along),
   all_checks="false" truthy. Now measured latency, error is the
   exception type name only, garbage flag fails closed to all.
4. config: hard-coded postgres/redis passwords and secret_key
   defaults, host 0.0.0.0, prometheus_port colliding with server
   port 8000, algorithm/port/expiry unjudged. Now empty credential
   defaults (env-supplied), loopback host, prometheus 9100,
   judged ports/algorithm allowlist (none refused)/expiry bounds.
5. logging: no level parameter, garbage could not be refused.
   Now judged level allowlist, format_exc_info processor added.
6. package surface: no __init__.py (README `from jarvis_core
   import configure_logging` failed) and pyproject console script
   pointed at nonexistent jarvis_core.main. Lazy __init__ exports
   added, main() entry implemented.

Residuals: libs/jarvis-core remains a standalone duplicate
surface (deletion needs Hughes list approval, not done here);
health postgres probe still imports src.integrations (pre-existing
standalone break, judged error surface only); stored bad rows
read-judged, not rewritten or deleted. Unverified: CI terminal,
full conftest, resident old tree, real tenacity/prometheus/
structlog/pydantic-settings in this venv (missing; guards use
signature-faithful fakes), Windows real machine.
