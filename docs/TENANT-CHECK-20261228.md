# TENANT-CHECK 20261228

Tenant = Space isolation authority `src/common/space_value.py`.
Probe (temp dir only) proved residuals beside judged
space/company/redteam faces:

1. Percent-encoded shadow tenant ids (`alice%3aads`,
   `alice%2fbob`, `%2e%2e%2falice`, double-encoded) posed as
   tenants beside the bare id. Now refused; judgement
   delegates to grant authority `_encoded_shadow`.
2. Separator-split secrets (`s@k-`, `sk#-`, `sk+-`, `sk=-`,
   `sk~-` + token) rode ids/names. Separator set completed
   and separator-deleted variant judged.
3. Leading combining mark rode Space/company names.
   Delegates to grant `_leading_mark`; café kept.
4. Ownership synonym gaps (`x-tenant-id`, `x-space-id`,
   `namespace_id`, bare `scope`/`org`/`team`/`account`/
   `owner`, `user_id`/`customer_id`/`client_id`,
   `organization`/`customer`/`client`) read as no-Space
   global. Whole meta now refused fail-closed.

Guard `tests/test_tenant_check_20261228.py` red 4 -> green 4.
Narrow regression tenant+space/company/redteam-d 38 passed
`--noconftest` (high load, labelled; company-check-b 3 red
are sparse-tree sidecar baseline, same on unmodified tree).
Stock bad rows not rewritten/deleted. Unverified: CI
terminal, full conftest, resident old tree, Windows, real
accounts. Deployment: encoded tenant ids, separator-split
secret ids/names, leading-mark names, synonym ownership
meta refused from now on.
