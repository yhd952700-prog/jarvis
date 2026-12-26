# Host cache check — 2026-12-26

Read-only audit, slug cache-check, claim e70daff5ddf9b784.
Baseline integration 2ffea54c6.
No process killed, no quota probe, no deletion, no
drop_caches, no config change, no public push.

## Measured (UTC, host recently restarted)
- 19:57:47Z: up 28 min, load 13.12/10.68/8.55.
  RAM 7.8Gi: used 3.4Gi, free 126Mi, buff/cache 4.9Gi,
  available 4.4Gi (MemAvailable 4628052 kB of MemTotal
  8189768 kB). Cached 4515380 kB, Buffers 180 kB,
  SReclaimable 584876 kB, SUnreclaim 357076 kB,
  SwapCached 80700 kB, Dirty 18732 kB, Writeback 0.
  Low free is page cache doing its job, not exhaustion:
  about 4.5Gi is reclaimable on demand. Memory pressure
  some avg10 5.79 / full 0.70 (mild); CPU pressure some
  avg10 63.40, IO some avg10 25.77 / full 3.29.
  dentry-state 247098 total / 205437 unused, inode-state
  361907 / 63287 unused — reclaimable kernel caches,
  not a ceiling. Swap 1.0Gi, 277Mi used.
- CPU caches (AMD EPYC 9D25, 4 vCPU visible, shared
  quota about 1.5 CPU): L1d 48KiB/core, L1i 32KiB/core,
  L2 1MiB/core, L3 32MiB shared, no L4. Cache sizes are
  hardware-fixed; the binding limit is shared CPU quota,
  not cache capacity. Cache hit rates / perf counters
  not measured in this namespace, unverified.
- User cache dirs: ~/.cache 1.3G total — uv 585M,
  pip 397M, ms-playwright 287M, gh 43M, rest about 1M.
  /tmp/node-compile-cache 1.9M, pytest-of-root 4.1M.
  /home/hatch 150G, used 102G, available 45G, 70%;
  /tmp tmpfs 512M, 8.9M used, 2%. The 1.3G user cache
  is under 3% of available disk and is rebuildable
  download cache, not unique data; nothing deleted.
- Claims 654, running exactly 6 including ci-watch
  singleton and this line; worktrees 95 registered.

## Conclusion
cache not bottleneck on any face measured: page cache
4.5Gi reclaimable with MemAvailable 4.4Gi and mild
memory pressure; kernel dentry/inode caches mostly
unused and reclaimable; CPU caches hardware-fixed
while shared CPU quota binds; user cache 1.3G against
45G available. What binds overall remains shared-host
CPU (load about 13 on about 1.5 CPU quota), IO
secondary, disk space/user quota next. Host-level
cache outside this namespace unverified; user quota
ceiling unreadable here, unverified, no probe; CI
terminal unverified.

## Ruling (unchanged standing discipline)
- Keep 6 genuine lines max; refill on completion, never idle
  until Jarvis delivery; stagger heavy work.
- Heavy/full-suite/resident-cutover work waits for load < 4
  sustained (check 5-min too, not 1-min alone).
- Light --noconftest testing under overload is labelled as
  such; terminal proof remains CI. Do not drop caches or
  delete user cache to chase free memory — free is not
  the metric, MemAvailable is; no quota probe.
