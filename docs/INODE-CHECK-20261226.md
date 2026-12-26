# Host inode check — 2026-12-26

Read-only audit, slug inode-check, claim d2cb4983a8157251.
Baseline integration 3693fecbc.
No process killed, no quota probe, no deletion, no config
change, no public push.

## Measured (UTC, host recently restarted)
- 19:54:27Z: up 25 min, load 4.42/7.73/7.28.
  /home/hatch is btrfs (/dev/mapper/rv, 150G, used 102G,
  available 45G, 70%): df -i reports 0 inodes total/used/
  free because btrfs allocates inodes dynamically — there
  is no fixed inode ceiling to exhaust; stat -f confirms
  files=0/ffree=0 on btrfs and on the overlay root.
  tmpfs mounts are the only fixed-inode filesystems and
  all sit at 1%: /tmp 219 of 1023721 used, /run 113 of
  819200, /dev/shm 1 of 409600, /dev 28 of 65536.
  Kernel caches: dentry-state 338074 total / 297527
  unused, inode-state 412744 in use / 40039 unused —
  cache, reclaimable under memory pressure, not a limit.
  Workspace top level 1040 entries, 83 YHD-* worktree
  dirs, memory top level 46 entries. Memory 7997 MB,
  available 5201 MB, swap used 284 MB. CPU pressure
  some avg10 73.19, IO some avg10 34.05 full 2.64,
  memory some avg10 7.01 full 0.53.

## Conclusion
inodes not bottleneck in this namespace: the main disk
(btrfs) has no fixed inode limit, every fixed-inode tmpfs
is at 1% use, and kernel dentry/inode caches are
reclaimable. What binds on disk is space/user quota
(45G available, 70% used; Errno 122 history), not inode
count — creating many small files (worktrees, journals)
cannot hit an inode wall here, it can only consume
space. Load about 4.4/7.7/7.3 with CPU pressure about 73
points to shared-host CPU contention (about 1.5 CPU
quota), IO secondary, memory mild. Host-level inodes
outside this namespace unverified; user quota ceiling
unreadable here, unverified, no probe; CI terminal
unverified.

## Ruling (unchanged standing discipline)
- Keep 6 genuine lines max; refill on completion, never idle
  until Jarvis delivery; stagger heavy work.
- Heavy/full-suite/resident-cutover work waits for load < 4
  sustained (check 5-min too, not 1-min alone).
- Light --noconftest testing under overload is labelled as
  such; terminal proof remains CI. Large temporaries on main
  disk, never 700MB+ in /tmp; no quota probe.
