# MATCH-CHECK 2026-12-28

Match residual new shapes; glob a/b/c/d judged faces not redone.
Probe temp-only first, all proved. 24 opponents mockery on until
they call us perversely ruthless (Hughes order).

## Defects fixed
1. Brace expansion, partial globstar segments, collating/
   equivalence classes, negated POSIX classes, class
   intersection and backslash-escaped classes written to
   protect silently matched nothing or far less; all read
   protected in src/common/path_glob.py. Literal brace and
   whole-segment globstar keep working.
2. POSIX classes were ADS-truncated at their colon and read
   malformed for every path; classes now really match.
3. 8.3 short names and reserved device + extension spellings
   named the protected file unprotected, both directions, in
   path_glob and (delegating) validation basename judgement.
4. Repeated globstar tails left the base itself unprotected.
5. Encoded, shadow-separator and env-expansion spellings read
   unprotected; glob judgement refuses them. Real percent /
   dollar names keep.
6. Basename brace/POSIX patterns silently matched nothing
   under fnmatch; braces expand, POSIX classes translate.
7. Brace-expanded curl words, POSIX/negated-class glob names,
   fullwidth and trailing-dot/ADS spellings escaped the
   upload-flag owner match.

## Verification
Guard tests/test_match_check_20261228.py red 6, green 6;
narrow regression glob a/b/c/d + guard 29 passed, archive
d/e + validation + path-c 25 passed, command + upload-b 11
passed (--noconftest labelled, CI terminal is authority);
ruff F,E9 clean; premerge script not in tree, honestly not
run; tests zero deletions.

## Residual / deployment
Stock bad rows read-side refusal only, not rewritten/deleted
(Hughes approved deletion: backup + list + CI-green round).
Brace / partial-globstar / collating / escaped-class patterns
now read protected (over-protect, fail closed). Encoded /
shadow / env glob spellings refuse.
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real accounts.
