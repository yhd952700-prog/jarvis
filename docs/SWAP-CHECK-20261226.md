# Host swap check — 2026-12-26

Read-only audit, slug swap-check, claim 6da5be4a745eab4d.
Baseline integration dbf7352fb.
No process killed, no quota probe, no deletion, no
swapoff, no config change, no public push.

## Measured (UTC, host recently restarted)
- 19:59:28Z: up 30 min, load 9.32/10.11/8.58.
  RAM 7.8Gi: used 3.2Gi, free 179Mi, buff/cache 5.0Gi,
  available 4.6Gi (MemAvailable 4798716 kB of MemTotal
  8189768 kB). Swap 1.0Gi total, 268Mi used, 755Mi
  free; SwapTotal 1048572 kB, SwapFree 773216 kB,
  SwapCached 69844 kB. Sole swap device /dev/loop0
  partition 1024M, priority -1; no zram device.
  vm.swappiness 1 (near-minimum: kernel strongly
  prefers reclaiming page cache over swapping).
- No active swapping: vmstat 1s samples si 0 / so 0
  across three samples, swpd steady about 275352 kB;
  /proc/vmstat pswpin 0 / pswout 0 since boot despite
  268Mi marked used (resident swapped-out pages from
  early boot, not ongoing thrash). pgmajfault 173318
  is file-backed major faults, not swap-in.
  Second sample 20:00:02Z: available 5.1Gi, swap used
  269Mi, si/so still 0 — flat, not growing.
- Memory pressure some avg10 6.72 / full 0.86 (mild);
  CPU pressure some avg10 70.07, IO some avg10 37.20 /
  full 3.44. /home/hatch 150G, available 45G, 70%;
  /tmp tmpfs 512M, 17M used, 4%. Worktrees 98
  registered at sample time.

## Conclusion
swap not bottleneck: 268Mi of 1.0Gi used is static
residue with zero swap-in/swap-out since boot, si/so
0 in every sample, swappiness 1, MemAvailable
4.6-5.1Gi and mild memory pressure. Nothing is
thrashing; adding swap or raising swappiness would
change nothing while 5Gi of page cache is reclaimable
first. What binds overall remains shared-host CPU
(load about 9-10 on about 1.5 CPU quota), IO
secondary, disk space/user quota next. Host-level
swap outside this namespace unverified; user quota
ceiling unreadable here, unverified, no probe; CI
terminal unverified.

## Ruling (unchanged standing discipline)
- Keep 6 genuine lines max; refill on completion, never idle
  until Jarvis delivery; stagger heavy work.
- Heavy/full-suite/resident-cutover work waits for load < 4
  sustained (check 5-min too, not 1-min alone).
- Light --noconftest testing under overload is labelled as
  such; terminal proof remains CI. Do not swapoff, add
  swap, or tune swappiness to chase free memory — free is
  not the metric, MemAvailable is; no quota probe.
