# Host load check B — 2026-12-26 (redispatch)

Read-only audit, slug load-check-b, claim e301fb06bf77a18e.
Baseline integration ce6346333. No process killed, no quota probe,
no deletion, no public push. Prior load-check slice was blocked at
worktree creation; this redispatch completes register + guard + CAS.

## Measured (UTC, host recently restarted)
- 19:33-19:34Z (prior slice): up ~4 min, load 15.18/11.53/4.88 ->
  11.56/11.00/4.88, CPU pressure some avg10 79.35%, mem avail
  5.4->4.9Gi, swap ~460Mi used, /home 49G avail, /tmp 21M/512M.
- 19:35:11Z: up 5 min, load 6.24/9.65/4.74, mem avail 4.4Gi,
  swap 434Mi, /home 150G 98G used 49G avail 67%, /tmp 22M/512M.
- 19:35:28Z: load 5.87/9.35/4.75; CPU pressure some avg10 86.06,
  memory some avg10 5.84, io some avg10 29.42; mem avail 4.9Gi.
  Top local procs: vite build ~35% CPU, hatch daemon ~28%,
  pytest --noconftest ~21%, gateway ~5% — contention is largely
  host-level (shared ~1.5 CPU, nproc 4, 7.8Gi RAM), not one runaway.
- 19:35:51Z: load 4.78/8.88/4.69, mem avail 4728Mi, swap 389Mi.
- 19:36:29Z: up 7 min, load 3.53/8.07/4.60 (1-min falling below 4,
  5/15-min still high from restart burst), CPU pressure some
  avg10 88.65, memory some avg10 4.32, io some avg10 16.63,
  mem avail 4.1Gi, swap 372Mi, /tmp 1.8M/512M.

## Lines / claims at check
Claims total 586: done 540, completed 27, superseded 5, failed 6,
running 8 (incl. this line and ci-watch singleton; heartbeat ages
0.2-12.1 min, none stale). Worktrees registered 57 at 19:35Z.

## Ruling (unchanged standing discipline)
- Keep 6 genuine lines max; refill on completion, never idle
  until Jarvis delivery; heavy work staggered.
- Heavy/full-suite/resident-cutover work waits for load < 4
  sustained (1-min alone dipping under 4 after a restart burst
  is not enough; check 5-min too).
- Light --noconftest testing under overload is labelled as such;
  terminal proof remains CI. Large temporaries on main disk,
  never 700MB+ in /tmp; no quota probe.
