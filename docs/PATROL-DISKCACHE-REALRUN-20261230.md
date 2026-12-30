# Patrol takeover83 diskcache real run (2026-12-30)

- diskcache 5.6.4 Apache-2.0 (LICENSE read, Copyright 2016-2022
  Grant Jenks), isolated target real install/run; direct dependency.
- Single exit `src/common/disk_cache.py` DiskCacheStore, JSONDisk-only.
- Measured pitfalls blocked: default Disk pickles arbitrary objects,
  NaN stored as invalid JSON token, negative expire silently accepted.
- Guard `tests/test_patrol_diskcache.py` red (module missing) then
  2 passed (--noconftest, isolated diskcache 5.6.4); blind draw 200
  roundtrips bad 0.
- Same-batch: pyproject/uv.lock/requirements/NOTICE/oss-registry/
  LICENSE-INVENTORY 366 unregistered 0/SBOM 1129 regenerated.
- Half-finished owed: daily/frontend entry not connected, public
  sync + CI green belong to line1, true-backend click not closed.
