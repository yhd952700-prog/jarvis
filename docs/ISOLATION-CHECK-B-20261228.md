# ISOLATION-CHECK-B 20261228

Isolation = Space isolation authority `src/common/space_value.py`.
Probe (temp dir only) proved residuals beside judged
isolation/space/company/tenant/redteam faces:

1. Entity/escape/QP-encoded canonical keys (`space&#95;id`,
   `&#115;pace_id`, `space\u005fid`, `space\x5fid`,
   `space=5Fid`) shadowed `space_id` in ownership meta and
   stored rows, and `theme&#95;color` twinned `theme_color`
   in layouts. Canonical-key decoding delegates to the
   protocol and threat authorities; `discount%` kept.
2. Filler glyphs (Hangul/Braille blank/object-replacement)
   rode office layout text and nested keys as invisible
   shadow twins. Judgement delegates to the path filler
   authority; real layout text kept.
3. Quoted-printable secrets (`=73k-` + token) rode Space
   names/ids, layouts and file-map paths. Decoding delegates
   to the threat authority, secret judgement stays with the
   grant/session authorities; prose kept.
4. Slug/ref/uuid/guid/code ownership keys (`space_slug`,
   `tenant_ref`, `company_uuid`, `space_code`) and
   pod/cluster/vault ids read as no-Space global. Whole meta
   refused fail-closed.
5. Entity/injection/edge ids (`alice&ampbob`,
   `alice&copybob`, `alice;bob`, `alice,bob`, `.alice`,
   `alice..bob`, `[alice]`, ideographic-stop spelling) posed
   as Spaces beside the bare id. Entity judgement delegates
   to grant, shape/edge judgement to principal_names;
   `alice.bob`/`AT&T`/café kept.
6. Layout dict face scanned unbounded garbage keys (200k
   keys ~7s) while row/meta faces cap at 1000. Layout keys
   capped at 1000, refused past the cap.

Guard `tests/test_isolation_check_b_20261228.py` red 6 ->
green 6. Narrow regression isolation a/b + space b/c/d +
tenant + company b/c/d 42 passed, redteam d/n/p 16 passed,
`--noconftest` (high load, labelled; terminal state by CI).
Ruff F,E9 clean. Premerge script not in sparse tree, not run.
Stock bad rows not rewritten/deleted. Unverified: CI
terminal, full conftest, resident old tree, Windows, real
accounts. Deployment: encoded canonical keys, filler layout
text, QP secrets, slug/ref/uuid/code/pod/cluster/vault
ownership meta, entity/injection/edge Space ids and
>1000-key layouts refused from now on.
