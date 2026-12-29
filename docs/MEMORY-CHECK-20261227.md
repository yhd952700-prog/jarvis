# Memory residual check — 2026-12-27

Episodic/meta (20261226 b), curated/sleep/watchdog (c), working-memory
dual and account-memory sweep not redone. Residual surface:
`src/knowledge/memory.py` MemoryItem / InMemoryBackend / Mem0Backend /
MemoryManager write faces. Judgement stays in the sole authority
`src/common/memory_value.py` (extended: judged_metadata,
judged_access_count, judged_embedding; flag delegated to
upgrade_value via judged_flag).

Probe-proven defects fixed: container content/metadata (secret
included) stored and persisted, bare-string tags, NaN/inf importance,
container id / non-item crashes, cross-user update hijacking another
user's item, garbage access_count crashing get, string tier / garbage
dates crashing format/export, `use_mem0="false"` enabling mem0,
garbage backend accepted, one bad persisted row killing the whole
load (bad-first lost every good row), secret metadata riding export.

Guards `tests/test_memory_check_20261227.py` red 6 -> green 6.
Regression: knowledge-memory + memory guards b/c run `--noconftest`
under high load; 4 knowledge-memory failures are pre-existing
persist-dir state pollution without conftest isolation (stash
before/after same reds; each passes isolated with a fresh
MEMORY_PERSIST_DIR). Sparse worktree lacks root `error_types.py`;
local runs used a /tmp stub on PYTHONPATH, terminal proof is CI.

Unverified: CI terminal, full conftest, resident old tree, live
mem0/model memory loop, Windows real machine. Not pushed public,
no tags. Stock bad rows are skipped/read-cleaned, not rewritten or
deleted (Hughes approved deletion; backup + list + CI-green round
still required, not done in this line).

## Memory-check-b residual — dual-engine memory contracts

Episodic/meta, curated/sleep/watchdog, knowledge-memory write
faces (above), working-memory dual judgement semantics and
account-memory sweep not redone. Residual surface: the four
dual-engine memory contract adapters — memory tool, memory
CLI, memory sleep, working memory
(`src/dual_engine/memory_tool_judgement.py`,
`memory_cli_judgement.py`, `memory_sleep.py`,
`working_memory.py`) envelope/build/unwrap/transport shapes.
Judgement stays in the sole authority
`src/common/memory_value.py` (extended:
judged_memory_space/method/params, memory_error_parts;
delegated to failure_value, no second copy). Memory CLI
gained the missing envelope_space_id for contract parity.

Probe-proven defects fixed (all four contracts): container
space_id str() repr (secret included) into the IPC envelope
and astronomical length accepted; unhashable method crashed
build_request, bare-string params crashed, secret-named
params rode into the request; non-mapping response/error
crashed unwrap_response while container error name/message
rode repr into the raised error; transport/sidecar
exceptions echoed raw text (secrets included); non-mapping
sidecar outcome crashed; container space/method/params rode
into the sidecar call. Garbage now fails closed: bounded
single-token space (else global_legacy), judged method and
params (secret keys dropped), neutral error parts, type-name
only exception text, malformed outcome refused.

Guards `tests/test_memory_check_b_20261227.py` red 16 ->
green 16. Regression: dual-engine memory cli/tool/sleep/
working + memory guards b/c/20261227, 45 passed, 3 red
pre-existing (stash before/after same reds: CliMemoryType
rename regex x2, sleep duplicate clusters), `--noconftest`
under high load, terminal proof is CI.

Unverified: CI terminal, full conftest, resident old tree,
live sidecar memory judgement, Windows real machine. Not
pushed public, no tags. Stock bad rows untouched (Hughes
approved deletion; backup + list + CI-green round still
required, not done in this line).

## Memory-check-c residual — memory kernel

Episodic/meta, curated/sleep/watchdog, knowledge-memory and
dual-engine memory contracts not redone. Residual surface:
`src/kernels/memory/__init__.py` MemoryKernel store/recall/
remember/scope_filter/stats/compress/delete/clear/legacy
list+claim and entry row round-trip. Judgement stays in the
sole authority `src/common/memory_value.py`.

Probe-proven defects fixed: container/huge space_id str()
repr (secret included) became a real Space bucket via explicit
arg and context; container key crashed persistence; bare-string
tags stored as text; garbage tier/scope/type crashed with
AttributeError/KeyError; recall bare-string tags crashed,
garbage scope/tier_filter crashed; tampered access_count/tags
crashed stats/recall; compress garbage tier/max_entries;
legacy list garbage limit crashed, claim container space
became repr bucket. Garbage now fails closed: judged identity
space (explicit garbage refused, context garbage legacy),
judged key/tier/scope/type/tags, read faces return None/[]
on garbage, tampered rows/entries read-cleaned.

Guards `tests/test_memory_check_c_20261227.py` red 6 -> green 6.
Regression guards + kernel memory + compression 46 passed,
1 red pre-existing without conftest (stash before/after same
red: global-kernel helper state), `--noconftest` under high
load, terminal proof is CI.

Unverified: CI terminal, full conftest, resident old tree,
live graph/mem0, Windows real machine. Not pushed public,
no tags. Stock bad rows read-cleaned/skipped, not rewritten
or deleted (Hughes approved deletion; backup + list +
CI-green round still required, not done in this line).

## memory-check-d 20261227

Residual exact/secret/unbounded shapes in the sole authority
`src/common/memory_value.py` itself; episodic/meta,
curated/sleep/watchdog, knowledge-memory write faces,
dual-engine memory contracts and kernels/memory not redone.
Probe first (temp only), all proven before fixing.

Defects fixed: evil str/list/dict/int/float subclass hooks
fabricated goal/identity/tags/context/amounts; secret-shaped
and bidi (Cf/Cs/Zl/Zp, Cc except newline/tab) text, identity,
id and tag items rode into storage/presentation; id was
unbounded (200k chars); giant ints crashed float conversion
in bytes/interval/timestamp/score/duration/embedding
(OverflowError); garbage cap/default/lo/hi widened bounds or
crashed; clean_context accepted camelCase sensitive keys
(apiKey/accessToken/passwd), secret values under innocent
keys, evil subclass values, 200k-key breadth and shared-DAG
expansion. Now exact types only, raw length before strip,
secret shape delegates to `session_value.secret_shaped_text`,
caps/defaults judged, context node+char budgets with
1000-key breadth, sensitive keys normalised (camel/separator
insensitive). Legit multiline content, bare-string/set tags,
numeric-string score and normal values preserved.

Guards `tests/test_memory_check_d_20261227.py` red 5 ->
green 6. Narrow regression guards a/b/c/d + value guards +
dual-engine memory cli/tool/sleep/working 49 passed, 1 red
pre-existing (sleep duplicate clusters, stash baseline same
red), `--noconftest` under high load, terminal proof is CI.
knowledge-memory/memory-check-a tests could not collect in
the sparse tree (missing root `error_types.py`, pre-existing
environment). Ruff F,E9 clean; premerge script not in sparse
tree, not run, stated honestly. Tests zero deletion.

Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, live mem0/model memory loop. Not
pushed public, no tags. Stock bad rows read-cleaned/skipped,
not rewritten or deleted (Hughes approved deletion; backup +
list + CI-green round still required, not done in this line).

## memory-check-e 20261227

Residual exact/secret/unbounded shapes in the sole authority
`src/common/memory_value.py` (a-d judged surfaces not redone;
probe first, temp dir only). Fixed: CGJ/variation-selector
invisible identity suffixes split shadow spellings while
ZWNJ/ZWJ legitimate name/emoji joiners were rejected;
`judged_str_list` sorted unbounded sets and kept duplicate/
50k-char items; context sensitive-key variants (x-api-key,
auth, bearer, cookie, session, otp) rode along and
normalised duplicate keys both presented; Arabic-digit and
underscore score strings parsed silently; empty/astronomical
embeddings accepted; far-future (year 9999) memory timestamps
accepted (now past + 300s skew). Legit author/tokenizer keys,
emoji VS16, numeric-string score and normal embeddings kept.

Guards `tests/test_memory_check_e_20261227.py` red 4 ->
green 4. Narrow regression guards b/c/c26/d/e + guard file
40 passed (`--noconftest` under high load, terminal proof is
CI); memory-check-a file cannot collect in the sparse tree
(missing root `error_types.py`, pre-existing). One d fixture
synchronised to dedupe semantics (cap assertion unchanged).
Ruff F,E9 clean; premerge script not in sparse tree, not run,
stated honestly. Tests zero deletion.

Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, live mem0/model memory loop. Not
pushed public, no tags. Stock bad rows read-cleaned/skipped,
not rewritten or deleted (Hughes approved deletion; backup +
list + CI-green round still required, not done in this line).

## memory-check-g 20261228 shadow/invisible/consistency

f stopped twice before any code, so this residual was never done;
a-e judged surfaces not redone. Probe first (temp only), all hit:
fullwidth/human:/namespace/ADS/percent-encoded/Windows/traversal/
edge-dot identities were each their own memory bucket beside the
bare name (recall/delete for alice never saw the shadow bucket);
PUA/unassigned glyphs and leading combining marks rode text,
identity and context; split secret (`s.k-<token>`) rode body text,
context and str_list past the exact scan; fullwidth/homoglyph
sensitive keys rode context; case/fullwidth shadow duplicates rode
str_list and context/metadata; -0.0 rode timestamp, embedding and
context floats.

Fix in sole authority `src/common/memory_value.py`: identity/id
delegate grant authority + casefold (one bucket), edge/double dots
refused; shadow glyph/leading mark/split secret delegate grant
(windowed scan for long bodies); sensitive-key and duplicate
folding delegate principal shadow fold, first spelling wins;
-0.0 normalised. Legit café/中文/llama3:8b/uuid/author keys kept.

Guards `tests/test_memory_check_g_20261228.py` red 6 -> green 6.
Narrow regression guards b/c/c26/d/e/guard/g 46 passed
(`--noconftest` under high load, terminal proof is CI; two guard
reds were sparse-tree missing docs, green after sparse add).
Ruff F,E9 clean. Tests zero deletion.

Deployment: shadow identity spellings now fold to one bucket or
refuse (explicit `global_legacy` spelling refused; the bucket is
the empty space), identity casefolds, shadow sensitive keys and
split-secret text now drop/refuse.

Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, live mem0/model memory loop. Not pushed
public, no tags. Stock bad rows read-cleaned/skipped, not
rewritten or deleted (Hughes approved deletion; backup + list +
CI-green round still required, not done in this line).

## memory-check-h 20261228 encoded keys / blank glyphs / shadow enum

Memory a-g + recall a-b judged surfaces not redone. Probe first
(temp only), all hit: encoded sensitive context keys
(`%74oken`, `&#116;oken`, `\u0074oken`, nested `%61pi_key`) rode
context/metadata, and an encoded duplicate key (`a` beside
`%61`) rode as a second payload; 1000 garbage/sensitive prefix
rows ate the context cap and hid the real key behind them;
blank glyphs (Hangul/Khmer fillers, Braille blank U+2800,
U+3164, U+FFA0) rode body text/str_list/context as invisible
second spellings; shadow/case/fullwidth enum spellings
(`SUCCESS`, fullwidth success) crashed the write/read face
while recall already folded them; an all-zero embedding rode
as a fake vector (cosine against it is undefined);
jwt/signature/csrf/dsn/database_url/connection_string keys
rode context.

Fix in sole authority `src/common/memory_value.py`: encoded
key identity delegates to the protocol authority
(`_decoded_fold_key`) for both sensitive judgement and
duplicate folding (lone `100% coverage` keeps its spelling);
context dict scan is bounded at 10000 rows and collects up to
1000 valid keys past a garbage prefix; blank glyphs refused
in `_unsafe`; `judged_enum` shadow-folds value/name like
recall, a fold matching two members is ambiguous and refuses;
all-zero embedding reads as no embedding; sensitive synonyms
added. Legit Korean/Chinese text kept.

Guards `tests/test_memory_check_h_20261228.py` red 6 -> green 6.
Narrow regression h/g/e/guard + recall a/b 28 passed / 1 red
(known baseline: knowledge `filters="gpu"` ci40 no-extra-
filters vs first-batch guard, untouched file; `--noconftest`
under high load, terminal proof is CI). Ruff F,E9 clean.
Premerge script not in sparse tree, not run, honest. Tests
zero deletion.

Deployment: encoded sensitive/duplicate context keys now
drop/fold, blank-glyph text refuses/drops, shadow enum
spellings read the same member, zero embedding reads none,
jwt/signature/csrf/dsn/connection keys drop from context.

Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, live mem0/model memory loop, real
accounts. Not pushed public, no tags. Stock bad rows
read-cleaned/skipped, not rewritten or deleted (Hughes
approved deletion; backup + list + CI-green round still
required, not done in this line).

## memory-check-i 2026-12-28

Residual new shapes (a-h + recall a-b judged surfaces not
redone; probe temp only, fake values, all hit): synonym/leet
sensitive keys (magic_link/invite_code/reset_code/
verification_code/p@ssword/passw0rd/t0ken/s3cret/api-k3y)
rode context/metadata; combining overlay identity
(a+U+0336lice) rode identity/text/context key beside alice
and won dedup; wrapped/trailing-variant shadow keys
([author]/author。) were a second key identity beside exact;
wrapped/leet enum spellings ([success]/success。/succ355)
read unknown on write and recall faces, stock terminal rows
lost; fullwidth numeric score/duration (０.９/９) read the
default/zero; 100 unsafe list rows ate the context list cap
and hid the real row; variant-punctuation tag (alice•bob)
never matched alice.bob recall and split dedup.

Fix in sole authority `src/common/memory_value.py`: sensitive
key judgement delegates to privacy `_is_plaintext_field`;
overlay judgement delegates to principal
`overlay_mark_refused` (combining accents keep); shadow key
identity strips wrapping/trailing-variant spelling before
protocol decoded fold (my-key/my_key keep distinct); enum
and recall enum delegate to retention `shadow_word`;
score/duration string numbers NFKC-fold before parsing;
context list scans bounded 10000 and collects 100 judged
rows past a garbage prefix (legitimate None keeps place);
`recall_fold` folds catalog variant punctuation to a dot and
str_list dedup uses it.

Guards `tests/test_memory_check_i_20261228.py` red 7 ->
green 7. Narrow regression and ruff recorded in journal
(`--noconftest` under high load, terminal proof is CI).
Premerge script not in sparse tree if absent, honest.
Tests zero deletion.

Deployment: synonym/leet sensitive keys now drop from
context/metadata, overlay identity/text/keys refuse/drop,
wrapped shadow keys fold to the exact key, wrapped/leet
enum spellings read the true member, fullwidth numeric
score/duration read the true number, garbage list prefixes
hide no real row, variant tags match canonical recall.

Unverified: CI terminal, full conftest, resident old tree,
Windows real machine, live mem0/model memory loop, real
accounts. Not pushed public, no tags. Stock bad rows
read-cleaned/skipped, not rewritten or deleted (Hughes
approved deletion; backup + list + CI-green round still
required, not done in this line).
