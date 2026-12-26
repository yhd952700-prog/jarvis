# Particle boot preview — 14 mascot family (2026-12-26)

Status: preview only. Formal boot animation unchanged; replacing it
needs Hughes approval after seeing the preview.

- Hughes correction: particles converge into the 14 mascot family
  (7x2 family sheet), not a single egg mascot.
- Preview deliverable (single-file, self-contained, no CDN):
  `JARVIS-14吉祥物粒子开机预览.html` in your_files, 147,561B,
  md5 7d87b2c0. Canvas particles with depth scale + slight rotation,
  3s, skippable, replay, prefers-reduced-motion shows family directly,
  low-spec density 900 vs 2600 particles.
- Verified: headless Chromium, 14 images, pageerror 0, skip works,
  mid/end screenshots in programme evidence dir.
- Mature open-source candidates audited in chat 2026-12-26:
  dsh-deepsea-intro (borrow choreography only, unauthenticated route
  risk, never install as-is), danlex/particles MIT,
  three-particles MIT. Zero new dependencies in this batch; a formal
  adoption must update this register + NOTICE/SBOM same round.
- Zero new dependencies. No upstream code copied.
