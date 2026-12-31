# Third-party notices — Activepieces piece-http connector (B-20 收编 2026-12-19)

This package executes, unmodified and as a subprocess, the official
npm package below. No upstream source is copied into this repository;
the package is fetched by npm into `runtime/node_modules/` (gitignored)
from the locked `runtime/package.json` / `runtime/package-lock.json`.

- Project: Activepieces (github.com/activepieces/activepieces),
  upstream HEAD 848823f verified 2026-12-17.
- Package: `@activepieces/piece-http` **0.13.8** (exact lock),
  integrity sha512-PbgiJDnms8JTSBQJFJeQfjN270HG6RB2ZQMD0a/raUYGAeI0Gxu1DLdPApoZH+EJRAkm1dk4bE5S75ghPuxELg==
- Upstream path: `packages/pieces/core/http` — Community Edition side.
- Licence: MIT Expat. The upstream root LICENSE licenses everything
  outside `packages/ee/` and `packages/server/api/src/app/ee` under
  MIT; the `ee/` tree is subscription-licensed and is **not** used,
  copied, or merged here. Full root licence text: `LICENSE.txt`.
- The published bundle is self-contained (no npm dependencies);
  bundled third-party licence attributions inside the bundle
  (mime-types, formdata-polyfill, ws — all MIT) are retained in the
  bundle itself.
- Excluded by design: `@activepieces/piece-cloud-oauth2` (not
  installed), Activepieces cloud, telemetry (bundle string scan found
  no telemetry/posthog/cloud-oauth2 code; subprocess env also sets
  DO_NOT_TRACK=1), and the full Activepieces server/worker sidecar
  (needs Postgres/Redis/Docker — not adopted; piece execution
  goes through the JARVIS connect_apps single channel, and
  Activepieces is not a Workflow/Tenant authority here).
- Trademark: MIT grants no trademark rights. The Activepieces name
  is used only for source attribution, not as a Jarvis brand; no
  logo or mascot is used.
