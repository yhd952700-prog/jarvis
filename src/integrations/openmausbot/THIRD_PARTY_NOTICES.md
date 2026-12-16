# Third-party notices — OpenMausBot design ports (F line)

This package contains a design / contract port (behaviour
re-implemented for Jarvis from the F-line preparation documents; no
upstream code copied verbatim, no upstream code executed, upstream
source not checked out beyond root-level plain-text license reading)
of:

- Project: OpenMausBot (milind-soni/OpenMausBot)
- Copyright: Copyright 2026 Milind Soni and OpenMausBot contributors
  (upstream root NOTICE, retained here)
- Upstream basis registered in preparation docs: DESIGN.md creation
  flow (New bot + /setup interview) (creation_draft.py)
- License: Apache License, Version 2.0, with one carve-out stated in
  upstream LICENSING.md: everything under the upstream
  ``enterprise/`` directory is source-available under a separate
  enterprise license, not Apache-2.0. That directory was never
  checked out, read, run, or used as a design basis for this port,
  and nothing from it is included here.
- Redistribution must include the full Apache-2.0 license text,
  retain copyright/attribution notices and the upstream NOTICE,
  and mark changed files as modified (Apache-2.0 section 4). The
  full license text is not yet bundled in this package because this
  flag-off design port is not redistributed; bundling it verbatim
  from the upstream LICENSE is a required step before any
  distribution.
- Trademark: the OpenMausBot and MausBot names and the mascot are
  trademarks of Supamaus Software Private Limited (upstream
  LICENSING.md); Apache-2.0 grants no trademark rights. The name is
  used here only for source attribution; no name, logo, mascot,
  body asset, or brand font is used as Jarvis branding. Jarvis
  mascot family 01-14 and the Jarvis body are unchanged.

## Upstream NOTICE (retained in summary)

The upstream root NOTICE records that OpenMausBot was relicensed
from MIT to Apache-2.0 with contributor consent, and lists bundled
third-party components under their own licenses (among others T3
Code, Cache Tax, hermes-official-plugins, hpke-js, psychoscript,
WebRTC, Simple Icons, Lobe Icons, models.dev, OpenCode, Puppeteer,
Hermes Agent, MiniMock, Lucide, noVNC, Vexa, Open Bot Avatar).
None of those components, and no upstream code, is included in this
package; this attribution summary is retained so the NOTICE
obligation travels with any future redistribution, at which point
the upstream NOTICE must be reproduced in full.

## Modification record

- creation_draft.py: the zero-form one-sentence entry is adapted to
  the Jarvis confirmation gate — a draft allocates no employee_id,
  binds no model/permissions, and only confirmation calls the single
  Registry employee_create entry point (injected callback); avatar
  choice is mascot family 01-14, body 00 not selectable; advanced
  settings are reference keys only, secrets are rejected. No
  Registry write, storage, or Runtime wiring in this package.
  Flag JARVIS_OPENMAUSBOT_CREATION_DRAFT_ENABLED, default OFF.
- Dependencies introduced: none (Python standard library only).
- Vendored / third_party components introduced: none.
