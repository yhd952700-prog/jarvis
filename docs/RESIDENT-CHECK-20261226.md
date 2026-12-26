# Resident check — 2026-12-26

Read-only audit, slug resident-check, claim 7d12df363cd7297a.
Baseline integration 565269b74.
No process killed, no restart, no quota probe, no
deletion, no benchmark, no config change, no public push.
No secret values read; only safe env keys named below.

## Measured (2026-12-26 20:08-20:09Z, host up 39-40 min)
- Resident gateway: 127.0.0.1:19052 only (loopback),
  python pid 100089, cwd YHD-resident-obs-20261223,
  HEAD fc32644c8 (build 2026-12-23), version 2.0.2.
  fc32644c8 is an ancestor of integration 565269b74,
  1437 commits behind it at check: none of the
  2026-12-26 local batches run in the resident tree
  until a pinned CI-green cutover.
- Supervision: process_supervisor pid 30116 (age
  1682s at 20:09:27Z) parents gateway pid 100089
  (age 304s, RSS about 204Mi); node sidecar pid
  103267 (age 257s, RSS about 117Mi) is the gateway
  child. Supervisor old, gateway child young: the
  gateway restarted minutes before this check while
  the supervisor survived; restart cause not
  investigated in this read-only line.
  ensure-resident-gateway.sh is the idempotent
  watchdog layer (flock, health check, 180s boot
  window under supervisor, setsid launch); it pins
  TREE=YHD-resident-obs-20261223, PORT=19052,
  HOST=127.0.0.1, JARVIS_PORT_AUTO_SWITCH=0,
  data/logs under resident-obs-20261223/.
- Health/ready: /v1/health 200 in 110ms then 25ms,
  status degraded, ai_provider mock (no real model
  connected); missing optional modules
  rouge_score/sacrebleu/tantivy, none blocks
  readiness; dual_engine_sidecar healthy.
  /v1/ready 200 in 273ms then 298ms, status ready
  with 2 warnings; audit_store healthy, 8029 total
  events, 0 failures, coverage about 0.9995.
  Ready here is not live end-to-end proof: old tree,
  mock mode, no real model.
- Resident state on disk: data 15M, logs 3.3M
  (supervisor.log about 3.4M, current), audit_store.db
  about 7.5M updated 20:07Z; death-reports holds 492
  entries, latest 20:04Z (gateway pid 30817 death
  20:03:34Z) — restart churn is recorded, not silent.
  backup.key present (value not read).
- Host at check: load 8.00/14.06/11.70 then
  6.30/13.39/11.52 then 5.04/12.54/11.29 (1-minute
  falling, 5/15-minute still about 12-14).
  CPU pressure some avg10 80.11 (avg300 73.39),
  full 0. IO some avg10 16.43, full 0.31.
  Memory some avg10 4.47, full 0.07; RAM available
  4683Mi of 7997Mi, swap 356Mi of 1023Mi used.
  /home/hatch available 43G, 72%; /tmp tmpfs 512M,
  28M used. Worktrees 113 registered at 20:09Z.
- Gateway latency under this load (health 25-110ms,
  ready 273-298ms) is a load-confounded snapshot,
  not a performance baseline.

## Conclusion
The resident gateway is supervised, loopback-only,
answering health/ready 200 with a healthy audit
chain, but it is still the 2026-12-23 fc32644c8
tree in mock mode, 1437 commits behind integration
565269b74 — ready does not mean current code or a
real model. CPU pressure binds (CPU some avg10
80.11 against about 1.5 shared CPU); IO is
secondary at this snapshot (some avg10 16.43);
memory is mild (some avg10 4.47, available about
4.7Gi). Gateway restart cause, host-level state
outside this namespace, cgroup limits, user quota
ceiling, and CI terminal are unverified, no probe.

## Ruling (unchanged standing discipline)
Keep 6 genuine lines, stagger heavy work; resident
cutover, full regression, and other heavy work wait
for sustained load < 4 (5-minute average). Resident
upgrade stays pinned-green only: rehearsal on
19053, backup, cutover by ensure-script TREE/VENV,
rollback — not executed in this line.
