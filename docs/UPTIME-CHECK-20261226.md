# Host uptime check — 2026-12-26

Read-only audit, slug uptime-check, claim 156e1a54171241db.
Baseline integration cf26b1adc.
No process killed, no quota probe, no deletion, no
benchmark, no config change, no public push.

## Measured (UTC, host recently restarted)
- Boot time 2026-12-26T19:29:27Z (btime in /proc/stat;
  wtmp begins 19:29:38Z, still running, no later reboot
  record in this namespace).
- 20:05:09Z: up 35 min (2142s in /proc/uptime),
  load 25.13/18.36/12.03, 0 users.
- 20:05:12Z: uptime 2145.78s, load 24.48/18.33/12.05,
  13 running of 584 threads. CPU pressure some
  avg10 76.06 / avg60 83.84 / avg300 78.15, full 0.
  IO some avg10 21.76, full 1.56. Memory some
  avg10 4.08, full 0.19. Claims 674, running 7
  including this line and the ci-watch singleton,
  heartbeats 0.1-7.4 min, no fake-running residue.
  Worktrees 104 registered. /home/hatch 150G,
  available 44G, 71%; /tmp tmpfs 512M, 26M used, 6%.
- 20:05:33Z: up 36 min (2166.21s), load
  21.88/18.12/12.12, 17 running of 598 threads.
  CPU pressure some avg10 80.79 / avg60 82.94 /
  avg300 78.31, full 0. IO some avg10 46.09,
  full 1.25. Memory some avg10 7.48, full 0.06.
  RAM available 5051Mi of 7997Mi; swap 467Mi of
  1023Mi used.
- Oldest processes track boot: systemd and
  systemd-journal 2154s, hatch daemon 2148s
  (RSS about 686Mi), hatch-execd 2099s. The e23-soak
  supervisor is 2068s old and the resident-obs
  supervisor 1448s old, but both gateway children
  are young: 127.0.0.1:9051 gateway about 84s and
  resident 127.0.0.1:19052 gateway about 73s at
  20:05:33Z — the supervisors survived, the gateway
  processes restarted about a minute before this
  check. Cause of that gateway restart was not
  investigated in this read-only line; do not infer
  a host reboot from it, boot time above is single.

## Conclusion
Uptime itself is not a bottleneck and not evidence
of stability: the host has only been up about
36 minutes since the 19:29:27Z boot, and load rose
into the 22-25 range within that window. CPU pressure binds (some avg10 76-81, avg60/300
near 78-84, load 1-min above 21 against about
1.5 shared CPU); IO is the real secondary
bottleneck (some avg10 up to 46.09); memory is
mild (some avg10 4.08-7.48, available about
5.1Gi). A short uptime with this load means the
restart burst has not drained and heavy work must
still wait; it does not justify widening the line
cap. Host-level uptime/restart cause outside this
namespace unverified; cgroup limits unreadable
here, unverified, no probe; user quota ceiling
unverified; CI terminal unverified.

## Ruling (unchanged standing discipline)
- Keep 6 genuine lines max; refill on completion, never idle
  until Jarvis delivery; stagger heavy work.
- Heavy/full-suite/resident-cutover work waits for load < 4
  sustained (check 5-min too, not 1-min alone) and CPU
  pressure some avg10 well below the 76-81 band seen here.
- Light --noconftest testing under overload is labelled as
  such; terminal proof remains CI. Judge memory by
  MemAvailable, not free; no quota probe.
