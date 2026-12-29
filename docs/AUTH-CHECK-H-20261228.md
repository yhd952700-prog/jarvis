# AUTH-CHECK-H 2026-12-28

Scope: auth residual entity/injection/Unicode/QP/filler
identities, encoded shadow keys, sensitive synonyms, encoded
secrets, encoded token type. Prior auth a-g faces not redone;
probe temp-only fake values first, all hits. Judgement stays
sole authority `src/common/auth_value.py`; decoding delegates
protocol authority, homoglyph/filler tables delegate principal
authority, secret shape delegates distill authority, sensitive
synonyms delegate event authority. 24-house mockery stays on
until they mock us as ruthless (Hughes).

True defects fixed:
1. Entity/injection/Unicode-dot/hyphen/QP identities
   (`alice&ampbob`/`alice&copybob`/`alice;bob`/`alice|bob`/
   comma/question/hash/ideographic-dot/Unicode-hyphen/
   `alice=20bob`/`%61lice`/escape/middot/small-caps) rode
   issuer/scope/aud/jti/hash beside the bare name; encoded
   `&#97;dmin` rode beside `admin` as a second scope. Now
   refused; issuer URLs/`AT&T`/`read:docs`/`alice.bob` keep.
2. Invisible filler glyphs (Hangul/Braille blank/object
   replacement/Khmer) rode issuer/text/metadata as shadow
   spellings and satisfied password/secret length alone.
   Now refused; `fish & chips 100% coverage` keeps.
3. Encoded shadow keys (`s&#117;b`, `pass&#119;ord`,
   `pass%77ord`, `=70assword`) rode claims/metadata/payload
   extras beside the true reserved/sensitive fields. Now
   reserved/sensitive spellings drop in claims/metadata and
   refuse in payload extras.
4. Sensitive synonyms `database_url`/`connection_string`/
   `client_assertion` rode metadata verbatim. Now dropped;
   `country_code`/`author` keep.
5. QP/entity/percent/filler-split secrets (`=73k-...`,
   `sk&#45;...`, `sk%2d...`) rode metadata/claims/text.
   Now refused; `a=20b` prose keeps.
6. Encoded token type (`&#97;ccess`/`%72efresh`) read
   invalid phantom. Now decodes to the true word; encoded
   non-types still refuse.

Verification: guard `tests/test_auth_check_h_20261228.py` red 6
then green 6; narrow regression labelled in journal
(`--noconftest`, high-load, CI is terminal); ruff F,E9 clean;
premerge script not in sparse tree, not run, honest; tests
zero deletion.

Residual: stock bad rows not rewritten/deleted (Hughes approved
deletion needs backup+list+CI-green round; this line deleted no
data). Deployment: entity/injection/Unicode/QP/filler auth
identities and encoded secrets now refused, encoded reserved/
sensitive keys drop, encoded token type reads true word; stock
such rows read invalid. Unverified: CI terminal, full
conftest, resident old tree, Windows real machine, real
account.
