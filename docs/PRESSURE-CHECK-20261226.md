# Host pressure (PSI) check — 2026-12-26

Read-only audit, slug pressure-check, claim d1b1f94ac92e0f0d.
Baseline integration 3d117230b.
No process killed, no quota probe, no deletion, no
benchmark, no config change, no public push.

## Measured (UTC, host recently restarted)
- 20:01:08Z: up 31 min, load 5.21/8.54/8.17.
  CPU pressure some avg10 73.54 / avg60 67.27 /
  avg300 68.74, full 0. IO some avg10 20.73 /
  avg60 26.11 / avg300 29.40, full avg10 1.89 /
  avg60 3.66 / avg300 3.77. Memory some avg10 5.07 /
  avg60 5.72 / avg300 5.91, full avg10 0.40 /
  avg60 0.79 / avg300 0.80. RAM 7.8Gi, available
  4.8Gi, swap 268Mi of 1.0Gi used. /home/hatch
  150G, available 44G, 70%; /tmp tmpfs 512M,
  27M used, 6%.
- 20:01:27Z: load 4.09/8.06/8.03. CPU some avg10
  71.84, full 0; IO some avg10 33.08, full 2.97;
  memory some avg10 6.74, full 0.55.
  procs_running 3, procs_blocked 2; available
  5051Mi. vmstat 1s: r 9-10, b 1, si/so 0,
  cpu id 25-42, wa 5-10, st 1-2.
- 20:01:41Z (14s later): load 3.70/7.85/7.95.
  CPU some avg10 60.19, full 0; IO some avg10
  31.45, full 7.07; memory some avg10 6.77,
  full 1.25. procs_running 3, procs_blocked 0;
  available 5176Mi, swap flat 268Mi.
  PSI total deltas over the 14s window: CPU some
  +7.70s stall (about 55% of wall), IO some
  +3.93s (28%), IO full +1.23s (8.8%), memory
  some +0.94s (6.7%), memory full +0.30s (2.2%),
  CPU full +0. Worktrees 100 registered; claims
  666, running 8 including this line, heartbeats
  fresh.

## Conclusion
CPU pressure binds: some avg10 60-74 across the
window, avg60/avg300 near 66-69, more than half
the wall clock stalled on CPU in the delta window,
while load 1-min fell 5.21 to 3.70 only because
the restart burst is draining — 5/15-min load
still about 7.9. IO is the real secondary
bottleneck (some about 31-33, full spiking to
7.07 avg10; write queueing under parallel lines).
Memory pressure is mild (some about 6.7, full
0.4-1.25, MemAvailable about 4.8-5.2Gi, swap
flat, si/so 0): not a reason to widen the line
cap. Disk space/user quota next (44G available,
71%). Host-level pressure outside this namespace
unverified; cgroup cpu.max/io.max unreadable
here, unverified, no probe; user quota ceiling
unverified; CI terminal unverified.

## Ruling (unchanged standing discipline)
- Keep 6 genuine lines max; refill on completion, never idle
  until Jarvis delivery; stagger heavy work.
- Heavy/full-suite/resident-cutover work waits for load < 4
  sustained (check 5-min too, not 1-min alone) and CPU
  pressure some avg10 well below the 60-74 band seen here.
- Light --noconftest testing under overload is labelled as
  such; terminal proof remains CI. Judge memory by
  MemAvailable, not free; no quota probe.
