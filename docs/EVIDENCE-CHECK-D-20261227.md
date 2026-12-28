# EVIDENCE-CHECK-D 20261227

Residual evidence consistency shapes; evidence a/b/c and claim
a/b judged surfaces not redone. Probe temp only first, all hit.
Judgement stays in sole authority `src/common/evidence_value.py`
(host class delegates discovery, Windows alias delegates
path_value, shadow spelling delegates audit_value).

## True defects fixed
1. Value substring: `100` inside `1000` (and `cat` inside
   `category`, `-100`) read supported. Now boundary-judged
   `value_in_excerpt` sole authority, wired into stored-run
   consistency and `_claim_facts`; CJK edges keep substring,
   `1,000`/`1000` still match.
2. Ancient fetched stamp (0001) and loopback/private/metadata
   source URLs (incl. mapped/aton/localhost spellings) read
   valid. Fetched stamps are modern-era; source URLs must
   classify public.
3. Garbage URL rode presentation (`javascript:`), garbage
   stance read neutral (counted supporting), garbage kind read
   web. URL cleared unless valid, stance fails closed as
   contradicting, kind reads empty and invalid. Caller
   `normalize_source` aligned.
4. Windows-alias file paths (`CON.txt`, ADS colon, trailing
   dot/space, fullwidth separator/reserved, punct-only segment)
   rode. Alias/shadow segment judgement refuses; Chinese and
   normal paths kept.
5. Same-value conflict entries fabricated a conflict, ghost
   source_ids rode, supported claims inside a conflict group
   stayed supported. Entries merge by normalized value, group
   needs >=2 distinct values, source_ids must reference judged
   sources, grouped supported claims read conflict, counts
   tally.
6. Stamp consistency compared strings: timezone offsets cleared
   a later checked_at and kept an earlier one; published after
   fetched rode. Parsed-instant comparison; published more
   than a day after fetched clears.
7. Homoglyph title rode, fullwidth publisher was a second
   identity, duplicate claim rows double-counted. Labels
   NFKC + shadow-spelling refusal, duplicate
   topic/text/value claims dedupe first-wins.
8. Verdict bool indices/counts rode (`[False, True] == [0, 1]`,
   `True == 1`). Exact-int judgement.

## Verification
Guard `tests/test_evidence_check_d_20261227.py` red 8 -> green 8.
Narrow regression evidence/claim batches + guard 51 passed
(`--noconftest` under load, CI terminal decides). Ruff F,E9
clean. Tests zero deleted.

Stock bad rows read-cleaned/skipped, not rewritten or deleted
(Hughes approved deletion needs backup + list + CI-green round;
this line deleted no data). Deployment: private/loopback
source URLs and ancient fetched stamps no longer valid
evidence; garbage stance reads contradicting; invalid URLs
clear on normalize/read.
Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, real account/network fetch.
