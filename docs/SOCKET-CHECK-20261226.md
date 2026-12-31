# Host socket check — 2026-12-26

Read-only audit, slug socket-check, claim 0f1ba15c7277b988.
Baseline integration dc06ed737. No process killed, no quota probe,
no deletion, no config change, no connection opened, no external
probe, no public push.

## Measured (UTC, host recently restarted)
- 19:46:38Z: up 17 min, load 6.97/7.12/6.11.
  ss total 465; TCP 91 (estab 0, closed 87, orphaned 0,
  timewait 56). TCP states LISTEN 4, TIME-WAIT 56; UDP none;
  unix u_str 446, u_dgr 6. Listening TCP all on 127.0.0.1
  (ports 9051, 35587, 19052, 44043); UDP listening none.
  /proc/net/sockstat used 467, TCP inuse 4 orphan 0 tw 57,
  UDP/UDPLITE/RAW/FRAG 0, IPv6 all 0. somaxconn 4096,
  ephemeral range 32768-60999, file-nr allocated 8729,
  ulimit -n 4096. CPU pressure some avg10 77.97,
  IO some avg10 47.71 full 2.19.
- 19:46:44Z: load 7.30/7.19/6.14. ss total 467; TCP estab 0,
  closed 88, orphaned 0, timewait 57, LISTEN 4; unix u_str 456,
  u_dgr 7 (states ESTAB 447, LISTEN 12, UNCONN 1 at recount);
  sockstat unchanged. Claims 618, running 7 including ci-watch,
  heartbeats fresh.

## Conclusion
sockets not bottleneck in this namespace: no established TCP,
no orphans, TIME-WAIT about 57 against an ephemeral range of
32768-60999, listen backlog cap 4096, and the socket population
is dominated by about 460 unix sockets (local IPC). CPU is still
the primary bottleneck (pressure about 78), IO secondary
(about 48). Per-process socket ownership unverified (ss process
column empty in this namespace); host-level sockets outside this
namespace unverified; CI terminal unverified.

## Ruling (unchanged standing discipline)
- Keep 6 genuine lines max; refill on completion, never idle
  until Jarvis delivery; stagger heavy work.
- Heavy/full-suite/resident-cutover work waits for load < 4
  sustained (check 5-min too, not 1-min alone).
- Light --noconftest testing under overload is labelled as
  such; terminal proof remains CI. Large temporaries on main
  disk, never 700MB+ in /tmp; no quota probe.
