# Third-party notices — Paperclip ports (F line)

This package contains behaviour adapted (re-implemented for Jarvis, no
upstream code copied verbatim, no upstream code executed) from:

- Project: Paperclip (paperclipai/paperclip)
- Pinned upstream commit: 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
- Upstream paths: packages/shared/src/types/budget.ts,
  packages/shared/src/validators/budget.ts,
  packages/shared/src/constants.ts (budget enums)
- Upstream NOTICE: none present at repository root at the pinned commit
  (recorded as "none"; if upstream adds one, retain it verbatim here).
- Trademark: the Paperclip name is used only for source attribution,
  not as a Jarvis brand. No Paperclip Cloud hosting, paid services, or
  proprietary paths are taken.

## MIT License

Copyright (c) 2025 Paperclip AI

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

## Modification record

- budget_policy.py: upstream budget policy / summary / incident shapes
  and validator bounds re-implemented as pure Python dataclasses;
  scopes company/agent/project become Jarvis global/agent/department
  keyed by immutable IDs (names never relationship keys); evaluation
  is read-only metering — hard_stop produces a reported status, an
  incident suggestion record, and an approval recommendation, and
  never pauses or blocks anything (enforcement requires integration
  review and Hughes acceptance); feature flag
  JARVIS_PAPERCLIP_BUDGET_ENABLED defaults OFF; zero new dependencies;
  no DB schema, server routes, UI, adapters/plugins, or Cloud paths
  taken.

## Batch 2 (feature/f-hp2-port)

- account_handle.py: behaviour adapted (TypeScript-to-Python code-level
  rewrite, not a verbatim copy, no upstream code executed) from
  packages/shared/src/account-handle.ts at the same pinned commit
  76e93e69032b5e95ea6023fbfba7c8f02b5ffb77; upstream tests
  packages/shared/src/account-handle.test.ts (its final case references
  the validators/secret.ts schema of another module; only the semantic
  constraint is carried, that module was not ported).
- LICENSE.txt in this package is the upstream root LICENSE copied
  verbatim (md5 31cc2759948d61013f84ef7935e74560, verified against
  `git show HEAD:LICENSE`); upstream NOTICE: none at repository root.
- Flag JARVIS_PAPERCLIP_ACCOUNT_HANDLE_ENABLED default OFF; not wired
  into the Runtime main path, account creation, or any credential
  store. Dependencies introduced: none.

## Wiring (feature/f-wire)

- account_handle.py wired into Model Hub account handling
  (src/model_hub/service.py: advisory public account_handle + insert
  guard), flag still default OFF, rollback = unset
  JARVIS_PAPERCLIP_ACCOUNT_HANDLE_ENABLED. budget_policy remains
  unwired. License/NOTICE/SBOM unchanged; no new dependencies.
- Soak (feature/f-soak): Model Hub wiring fails open on any port
  error (advisory field absent / pre-wire creation); a definite
  unsafe-handle verdict still fails closed. Flag still default OFF.
