# Vendored runtime dependencies (no node_modules)

Source copies of the two npm dependencies the vendored OpenClaw cores
import, shipped with the app tree (`src/`) so the runtime never needs
`node_modules` or a registry install. Consumers import them by
relative path (mechanical adaptation, same class as the `.js` -> `.ts`
specifier rewrite in `vendor/openclaw/`); bare `typebox` /
`libphonenumber-js` specifiers must not reappear (payload gate).

| Package | Version | License | Vendored subset |
|---|---|---|---|
| typebox | 1.4.5 | MIT (Haydn Paterson) | `build/**` closure of entries `.`, `./guard`, `./compile`, `./error`, `./schema`, `./value`, `./system` (`.mjs` + sibling `.d.mts`) + `package.json` |
| libphonenumber-js | 1.13.17 | MIT (@catamphetamine); `LICENSE.Apache` covers the upstream metadata | `./min` + `./min/metadata` closure (`.js`) + `min/index.d.ts`, `metadata.min.json.d.ts`, `types.d.ts`, `package.json` |

Not vendored (unused by the cores): typebox `./format` / `./type`
entries; libphonenumber-js `./max` / `./mobile` / full metadata and
all CJS (`.cjs`) builds. Adding a consumer of those means extending
this registered set in the same batch (manifest + SBOM + NOTICES +
payload gate tree hash), never an npm install at runtime.

Provenance: official registry tarballs, sha512 integrity identical to
the pins formerly in `../../package-lock.json`
(typebox `sha512-cRcb2hVtmv4XEQlXpKsEHYAjCHMKrhl1DFnCR50JiqUsd54OGkipWGgeedUVbAzBlbIFnQN9AULbcIe2mRuVnA==`,
libphonenumber-js `sha512-V92dxRHhYTsHF5B6IjR8rtKW6qL7xKuERPFFqZt7XQl8A+NikbwEzjhxGpM+R6JnWjaL7/wokWSdTG/eyYAscQ==`).
License texts verbatim in `../licenses/`. Registration:
`packaging/dual-engine-manifest.json` `vendored_dependencies`,
`compliance/DUAL-ENGINE-SBOM.json` components `typebox` /
`libphonenumber-js`, NOTICES section 8. The payload gate
(`packaging/dual_engine_payload.py` `vendored_deps_problems`) pins
each tree by file count + tree sha256 (sorted `relpath\0file-sha256`
lines), rejects `node_modules`, bare specifiers and unresolved
relative imports.

Placement: beside the consumer, not in the sidecar payload. The
OpenClaw cores are not wired into the sidecar yet (`agent.step`
stays 503 `runtime_not_wired`, Python loop retained); shipping the
deps into `sidecar/` now would be unregistered dead code under its
zero-dependency / reachability gates. When the cores move into the
sidecar, this registered set moves with them.
