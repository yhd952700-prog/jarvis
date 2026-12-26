# Host thread check — 2026-12-26

Read-only audit, slug thread-check, claim de4a29853742e99e.
Baseline integration 278e51a2a. No process killed, no quota probe,
no deletion, no config change, no public push.

## Measured (UTC, host recently restarted)
- 19:50:59Z: up 21 min, load 11.50/10.57/7.87, loadavg runnable
  11/639. Visible in this namespace: 32 processes, 205 threads.
  Top thread counts: python 52, python 42, python 41 (D-state),
  hatch 24, two MainThread 7 each; the rest 1-2. Kernel
  procs_running 8, procs_blocked 1, ctxt 27523831 since boot,
  processes forked 84666. threads-max 55763, ulimit -u 27881,
  pid_max 4194304. CPU pressure some avg10 77.26, IO some
  avg10 28.20 full 1.96, memory some avg10 4.92 full 0.20.
  Memory 7997 MB total, available 2795 MB, swap used 286 MB.
  /home/hatch 150G, 46G available (69%); /tmp 28M/512M.
  YHD-* worktree dirs 74.
- 19:51:04Z: load 10.98/10.47/7.86, runnable 14/638. Visible
  threads 210; thread states R 8, S 198, D 5, Z 1 (process
  states R 4, S 33, D 2, Z 1, including the ps pipeline itself).
  procs_running 13, procs_blocked 0. CPU pressure some avg10
  75.45.

## Conclusion
threads not bottleneck by count in this namespace: about
205-210 visible threads across about 32 processes, far below
threads-max 55763 and ulimit -u 27881; the three largest
thread pools are python workers (52/42/41) and the hatch
daemon (24), no single runaway thread explosion. Load about
11 against only 8-14 kernel runnable, with CPU pressure about
75-77, points to CPU contention largely outside this
namespace (shared host, about 1.5 CPU quota) plus the genuine
parallel lines, not thread count. CPU is still the primary
bottleneck, IO secondary, memory mild. Host-level threads
outside this namespace unverified; cgroup pids/cpu limits
unreadable here, unverified, no probe; CI terminal unverified.

## Ruling (unchanged standing discipline)
- Keep 6 genuine lines max; refill on completion, never idle
  until Jarvis delivery; stagger heavy work.
- Heavy/full-suite/resident-cutover work waits for load < 4
  sustained (check 5-min too, not 1-min alone).
- Light --noconftest testing under overload is labelled as
  such; terminal proof remains CI. Large temporaries on main
  disk, never 700MB+ in /tmp; no quota probe.
