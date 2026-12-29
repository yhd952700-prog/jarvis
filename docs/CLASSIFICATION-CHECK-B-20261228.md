# classification-check-b 20261228

Residual classification shapes that read non-sensitive and could
reroute private data to the cloud; judgement stays in the sole
authority `src/common/router_value.py`.

- Gov caveats: noforn/orcon/originator_controlled/not_releasable,
  strictly_need_to_know, minimum_necessary, DoD distribution
  statements B-F (A unlimited), PAP red/amber, dual_use.
- Biometric/genomic/health/credit/court data compounds, PII
  expansion (personally_identifiable), protected-class data,
  unreleased merger/acquisition/layoff plans and financials.
- Foreign confidential marks (tajne/salainen/hemlig/gradert/
  vertrouwelijk/bizalmas/zaupno/povjerljivo/secretno RU/UA/DSP)
  and CJK no-copy/no-print/no-photo + personnel/payroll/client
  roster nouns.
- Approval-gated and consent-denied permission values
  (requires_approval/pending_approval/manual_review/no_consent/
  restricted_access) deny cloud/external permission.
- AI/LLM/model/inference and consent/opt-in permission keys
  denied, no-third-party-processing bool keys, and container
  keys (contains/data_types/categories/classifications/markings)
  carrying the declaration.

Negatives preserved: distribution_statement_a, genomic_research,
merger_news, approval_workflow, consent_form, opt_in_form,
model_access_tutorial, public container values, approved/true
permission values. Guard
`tests/test_classification_check_b_20261228.py` red 6 green 7;
narrow regression classification+sensitivity b-e+route+router-f
47 passed (--noconftest, high load; CI is terminal truth).
Stock bad rows not rewritten/deleted. Unverified: CI terminal,
full conftest, resident old tree, Windows, real accounts.
