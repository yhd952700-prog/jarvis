# Gateway check — 2026-12-26

Read-only audit, slug gateway-check, claim 927890e7d24562b1.
Baseline integration 92b720731.
No process killed, no restart, no quota probe, no
deletion, no benchmark, no config change, no public push.

## Measured (2026-12-26 20:06-20:07Z, host up 37 min)
- Listeners (all 127.0.0.1, loopback only): resident
  gateway 19052 (python pid 100089), e23-soak gateway
  9051 (python pid 99718), plus two node sidecar
  listeners 33075/40941. No gateway listener on a
  non-loopback address in this namespace.
- Resident 19052: /v1/health 200 in 109ms then 70ms,
  status degraded, version 2.0.2, commit fc32644c8
  (build 2026-12-23), ai_provider mock; missing
  optional modules rouge_score/sacrebleu/tantivy,
  none blocks readiness. /v1/ready 200 in 369ms then
  100ms, status ready with 2 warnings. This is the
  old 2026-12-23 tree, mock mode: none of the
  2026-12-26 local batches are in the resident tree
  until a pinned CI-green cutover, and no real model
  is connected, so ready here is not live end-to-end
  proof.
- e23-soak 9051: /v1/health 200 in 22ms then 17ms,
  status ok, version 1.0.0, ai_provider mock;
  /v1/ready 200 in 85ms then 65ms, status ready.
- Process ages at 20:07:10Z: supervisors old
  (e23-soak 2165s, resident-obs 1545s) but gateway
  children young (9051 178s RSS about 164Mi,
  19052 168s RSS about 187Mi) — both gateways
  restarted a few minutes before this check while
  supervisors survived; restart cause not
  investigated in this read-only line. Lifetime CPU
  about 6-8% each, no single runaway gateway.
- Host at check: load 16.56/17.11/12.27 then
  15.99/16.96/12.27. CPU pressure some avg10 41.45
  (avg60 55.76, avg300 70.77), full 0. IO some
  avg10 41.95, full 16.23. Memory some avg10 6.38,
  full 1.96; RAM available 5025Mi of 7997Mi, swap
  387Mi of 1023Mi used. /home/hatch available 43G,
  71%; /tmp tmpfs 512M, 26M used. Claims 683,
  running 7 including this line and the ci-watch
  singleton. YHD-* worktree dirs 102.
- Gateway latency under this load (health/ready
  17-369ms) is a load-confounded snapshot, not a
  performance baseline.

## Conclusion
Both gateways answer health/ready 200 on loopback
and neither is a runaway process, but the resident
gateway is still the 2026-12-23 fc32644c8 tree in
mock mode — ready does not mean current code or a
real model. CPU pressure binds (load about 16
against about 1.5 shared CPU, CPU some avg300
70.77); IO is the real secondary bottleneck (some
avg10 41.95, full 16.23); memory is mild (some
avg10 6.38, available about 5.0Gi). Gateway
restart cause, host-level state outside this
namespace, cgroup limits, user quota ceiling, and
CI terminal are unverified, no probe.

## Ruling (unchanged standing discipline)
Keep 6 genuine lines, stagger heavy work; resident
cutover, full regression, and other heavy work wait
for sustained load < 4 (5-minute average). Resident
upgrade stays pinned-green only: rehearsal, backup,
cutover, rollback — not executed in this line.
