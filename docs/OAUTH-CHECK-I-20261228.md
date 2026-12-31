# OAUTH-CHECK-I 2026-12-28

Scope: OAuth residual new shapes; oauth first/b/c/d/e/f/h and
pkce judged surfaces not redone. Probes temp-only, fake values.
Judgement stays in the sole authority `src/common/oauth_value.py`,
delegating encoded-variant/shadow-key judgement to catalog,
namespace/filler judgement to principal_names, secret-label
judgement to session, leet folding to threat.

## Defects (probe-proven) and fixes

1. Variant/injection identities rode beside the bare identity:
   `alice⁄bob`, `agent∶alice`, `alice;bob`, `alice|bob`,
   `alice,bob`, `alice?bob`, `alice#bob`, `alice=20bob`,
   `alice。bob`, `alice‐bob`, namespace synonyms
   `subject:`/`login:`/`chief:`, Khmer filler. Now refused;
   URN/URL client ids, `oauth:` secret names, café keep.
2. Leet reserved authorize params rode: `st@te`,
   `code_ch@llenge`, `c0de_challenge`, `redirect_ur1` in
   extra params and pre-loaded authorization URLs; entity
   keys (`st&#97;te`) split on their own separators and
   escaped judgement. Now refused.
3. Entity/QP shadow keys rode known-field and discovery
   dicts: `access&#95;token`, `access=5ftoken`, `iss&#117;er`,
   `issue=72`, encoded duplicates `foo`/`f=6fo`. Now the
   whole dict refuses.
4. Leet/variant-colon secret labels and QP secrets rode
   extra params, error messages and endpoint queries:
   `p@ssword <value>`, `token∶ <value>`, `=73k-...`,
   `?x==73k-...`. Now refused; `password manager` prose keeps.
5. Variant endpoint identities rode: `vault。example.com`
   host, `。。/` `..;/` `..⁄` `%2e%2e%5c` traversal
   segments. Now refused, never rewritten; loopback
   redirect keeps.
6. Encoded declaration vocabulary read as phantom beside the
   true word: `c&#111;de`, `S&#50;56`, `S=50=35=36`;
   token scope rode `read;write` / `re&#97;d`; filler-only
   opaque state/code rode. Now refused / scope reads none.

## Verification

Guard `tests/test_oauth_check_i_20261228.py` red 6 -> green 6.
Narrow regression oauth all batches 54 passed, pkce batches
23 passed (`--noconftest`, high load; terminal state is CI).
Ruff F,E9 clean. Premerge script not in sparse tree, not run.
Tests zero deleted.

## Residual / deployment notes

Stock bad rows not rewritten or deleted (Hughes-approved
deletion needs backup + list + CI-green round; no data
deleted here). Variant/injection client/secret identities,
leet reserved params, entity/QP shadow keys, leet/QP secret
labels, variant endpoint hosts/traversal and encoded
declaration vocabulary now refuse. Unverified: CI terminal,
full conftest, resident old tree, Windows real machine,
real vendor account.
