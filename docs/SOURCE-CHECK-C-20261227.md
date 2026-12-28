# SOURCE-CHECK-C 20261227 — source residual shadow shapes

Scope: source residual shadow/invisible/consistency shapes
across the pipeline source face (`pipeline_value`) and RSS
source face (`rss_value` + rss_monitor caller). Source-check
pipelines/sources, source-check-b RSS verdicts and evidence
sources are not redone. Probes temp dirs only, all hit:
fullwidth/homoglyph/filler/pure-punctuation identities beside
the canonical one, giant-int `float()` crashes, evil subclass
hooks, shadow config/mapping/header keys, alias paths,
unbounded node refs (200k scan hung), shared-DAG deep-copy
expansion, RSS shadow space/text/ledger shapes.

Fixes (sole authorities `pipeline_value` / `rss_value`;
shadow folding delegates to `principal_names`, split-secret/
unsafe to `audit_value`, path components to `path_value`):

1. Identity canonicalisation: pipeline name/node id and RSS
   space/text canonicalise fullwidth/NFD/NBSP to one identity;
   homoglyph-mixed, filler/noncharacter, pure-punctuation,
   reserved (`role:`/`principal:`/`human:`/`global_legacy`/
   `__unassigned__`) and secret-shaped labels refuse. Legit
   café/★/Chinese/pure-non-Latin names keep.
2. Numeric exactness: count/batch/status/duration/started/
   timeout/interval judge exact types with bounds before any
   `float()`; giant ints and evil hooks refuse, -0.0
   normalises, future pipeline starts refuse.
3. Shadow keys: config name/stages/type and mapping/header
   keys read by canonical spelling; shadow/case duplicates
   with conflicting values refuse instead of one silently
   winning; evil str keys never run hooks.
4. URL/path/text/enum: source/RSS link hosts canonicalise,
   homoglyph-mixed hosts and filler/noncharacter/space shapes
   refuse; pipeline paths judge every segment through the
   Windows-alias authority (ADS/reserved/trailing dot/
   fullwidth separator refuse, `../` and absolute keep);
   body text keeps its spelling (SQL literals) but exact
   type and unsafe shapes refuse; fullwidth enums read the
   member, homoglyph enums refuse.
5. Record copy budget: node/char budgets refuse shared-DAG
   expansion instead of hanging; exact containers, canonical
   keys, shadow-duplicate keys refuse, -0.0 normalises,
   datetime/Decimal/bytes data scalars keep.
6. RSS ledger/fetch: shadow sections are corrupt (preserve
   file, never read empty), shadow-duplicate row keys refuse,
   identity fields canonicalise with first-wins dedupe,
   future/giant timestamps drop, -0.0 normalises; fetch
   headers canonical-dedupe first-wins and secret-named/
   secret-shaped headers drop. Display text drops filler/
   noncharacter and secret-shaped text redacts (unredactable split spellings read empty).
7. Callers store judged values: APISource url/data_key,
   FileSource json_path, DatabaseSource query/connection and
   canonical column names, rss_monitor judged subscription
   id/space comparisons.

Verification: guard red (4+ failed, DAG expansion hung) ->
green 7 passed; narrow regression in journal
(`--noconftest`, high-load label, CI terminal authoritative);
ruff F,E9 in journal.

Residual: stock bad rows read-cleaned/skipped, not rewritten
or deleted (Hughes approved deletion; backup + list + CI
green round, this line deleted no data). Deployment note:
fullwidth identities now canonicalise to one identity;
reserved/pure-punctuation/homoglyph source names, spaces and
ids refuse. Unverified: CI terminal, full conftest, resident
old tree, Windows real machine, real API/DB/feed servers.
