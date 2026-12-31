# Digest check 20261227

Scope: daily/evening/missed routine digests + skill share package
digest. Hash/checksum/market-intel/manifest judged surfaces not redone.

True defects (new sole authority `src/common/digest_value.py`,
hash shape delegates to `hash_value`):
1. Garbage `next_run_at` (string/inf/huge) or non-dict row crashed
   the whole daily digest; evening same class. Now judged epoch
   [0, 2100], dict rows only, garbage rows skipped.
2. `enabled="false"` missed routine notified as missed. Now only
   real True / int 1 counts enabled.
3. Garbage `now` crashed missed digest; container name/result text
   rode into summary. Now invalid clock skips, bounded real text only.
4. Share `_package_digest` KeyError on missing fields and hashed
   garbage path/sha/size (container secret path produced a digest).
   Now judged rows, garbage reads empty digest, never matches.

Guards red 4 -> green 4. Regression skill_share 10 passed
(1 pre-existing frontend failure, stash-verified), missed-digest
failures pre-existing local venv missing croniter. `--noconftest`
high load; CI terminal unverified.
