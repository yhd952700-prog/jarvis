# Host process check — 2026-12-26

Read-only audit, slug proc-check, claim bca4d03dd12e886d.
Baseline integration 0c572e0a9. No process killed, no quota probe,
no deletion, no config change, no public push.

## Measured (UTC, host recently restarted)
- 19:48:46Z: up 19 min, load 13.30/9.67/7.19. Visible in this
  namespace: 37 processes, 147 threads; states R 8, S 28 (plus
  the ps pipeline itself), zombie 0, D-state 0. Kernel
  procs_running 13, procs_blocked 0. Top lifetime-average CPU:
  short-lived python workers about 33/30% (elapsed 6-14 s),
  hatch daemon 29.7% (elapsed 19 min, RSS about 637 MB),
  resident python about 4.5/3.9% (RSS about 203/165 MB).
  ps %CPU is a lifetime average, not an instantaneous sample.
  CPU pressure some avg10 82.89, IO some avg10 22.34 full 0.40,
  memory some avg10 3.87. pid_max 4194304, ulimit -u 27881,
  file-nr allocated 8843.
- 19:48:56Z: load 13.48/9.83/7.27. Visible 33 processes,
  156 threads; states R 4, S 29, D 1 (transient), zombie 0.
  procs_running 6, procs_blocked 1. CPU pressure some avg10
  81.67. Claims 623, running 6, heartbeat ages 0.4-13.3 min
  (no fake-running residue). YHD-* worktree dirs 71.
  Memory 7997 MB total, available 3213 MB, swap used 276 MB.

## Conclusion
processes not bottleneck by count in this namespace: only about
33-37 visible processes and about 150 threads, no zombies, at
most one transient D-state, far below pid/user limits. Load
about 13 against only 4-8 visible runnable processes, with CPU
pressure about 82, points to CPU contention largely outside
this namespace (shared host, about 1.5 CPU quota) plus the
genuine parallel lines, not a runaway local process: top
consumers are short-lived workers and the hatch daemon, none
single-process runaway. CPU is still the primary bottleneck,
IO secondary, memory mild. Host-level processes outside this
namespace unverified; cgroup pids/cpu limits unreadable here,
unverified, no probe; CI terminal unverified.

## Ruling (unchanged standing discipline)
- Keep 6 genuine lines max; refill on completion, never idle
  until Jarvis delivery; stagger heavy work.
- Heavy/full-suite/resident-cutover work waits for load < 4
  sustained (check 5-min too, not 1-min alone).
- Light --noconftest testing under overload is labelled as
  such; terminal proof remains CI. Large temporaries on main
  disk, never 700MB+ in /tmp; no quota probe.
