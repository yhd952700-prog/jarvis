# JARVIS Computer sidecar (Node engine, dual-engine core)

Hughes ruling 2026-12-19: "要带双引擎" -- Node sidecar introduced;
TS cores are ported and run for real, not just borrowed as models.
Core first, Space after: upstream logic is not trimmed for Space
adaptation; Space/approval fields are a guard layer over the core.

## Authority split (single truth, no patch overlap)

| Concern | Authority |
|---|---|
| Persistent state | Python `ComputerLeaseRegistry` (SQLite) only. This process is stateless: no DB, no second ledger. |
| Lifecycle transitions | Rakazo core in `src/rakazo/` (lifecycle/recovery/idle/wake/replacement/execution-lease/computer-state/screen-lease). Python has no duplicate transition table. |
| Approval face | OpenMausBot core in `src/openmausbot/` (computer-asks, permission-command, safety-floor + gate, computer-ask). `enterprise/` and `license-*` are never ported. |
| Space/approval guard | Both engines: Python validates company/space/bot + per-Space switch (default off) + always-ask kinds; `src/approval.ts` independently re-validates. Either refusing = refusal. |
| Sidecar down | Fail closed. Python refuses transitions/actions; no Python fallback copy exists. |

Upstream orchestration that needs the Rakazo/OpenMausBot monorepo
(Prisma CAS writes, provider calls, message store, job queue) is
injected as deps or performed by the Python registry persisting this
engine's verdicts; every decision function is ported verbatim and
noted per file. cua-driver / cloud terminal enablement still awaits
Hughes and is not enabled here.

## Runtime

- Node >= 24, zero third-party dependencies. Native TypeScript
  type-stripping runs the `.ts` sources directly (erasable syntax
  only -- no enums/namespaces/parameter properties). Verified on
  Node v24.22.1.
- Transport: stdio newline-delimited JSON-RPC 2.0 (chosen over
  localhost HTTP: no port to secure, no token to store/leak, pipe
  lifetime == process lifetime). Supervisor:
  `src/computer/sidecar_client.py` (spawn/health/timeout/emergency
  stop/crash fail-closed/restart).
- Tests: `node --test test/` (or `npm test`).
