# Grant check h (2026-12-28)

Scope: permission-centre grant/rule shadow spellings; grant
a-g and consent a-c/f/g faces not redone. Probe temp only.

Defects (probe-proven): stored fullwidth category/action/state
read denied beside the real grant; a stored fullwidth/homoglyph
`delete: deny` rule never matched the real delete lookup, so
the deny was lost, and a fullwidth decision was dropped; a
dict-subclass `items()` hook fabricated a granted row; a
fullwidth agent-id filter missed the real agent and a
Cyrillic homoglyph carried a lookalike identity.

Fix (`src/common/permission_value.py`, sole authority):
operation/category/action/state/decision shadow-fold to one
identity (Chinese operations kept, uppercase GRANTED still
denied per the fail-closed case gate), exact containers only,
agent/claim ids NFKC one identity with homoglyph refused.

Guard `tests/test_grant_check_h_20261228.py` red 3 -> green 3.
Stored bad rows not rewritten/deleted. Unverified: CI
terminal, full conftest, resident old tree, Windows, real
accounts.
