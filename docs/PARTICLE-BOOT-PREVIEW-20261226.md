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

## Second version preview (2026-12-26, Hughes: v1 too stiff)
- Hughes: each of the 14 family should have its own work; learn
  choreography from Pokemon openings (symbol ring, staggered entrances,
  split small scenes, final group freeze) — choreography only, no
  copied characters or music. Several versions to be made, Hughes
  decides which is best.
- Deliverable: `JARVIS-14吉祥物粒子开机预览-第二版.html` in
  your_files, 148,440B, md5 f83d8863, single-file no CDN.
  Particle ring -> 14 mascots pop in staggered, each labelled with
  its work (CEO/lead/engineer/finance/support/design/copy/data/ops/
  QA/warehouse/translation/research/assistant) and bobbing/swaying
  motion -> group freeze + JARVIS. Skippable, replay,
  prefers-reduced-motion, low-spec density. Preview only.
- Verified: headless Chromium, 14 cards in, caption in, pageerror 0,
  replay+skip ok, mid/end screenshots boot-v2-20261226/.

## Third version preview (2026-12-26, Hughes: make several versions, he decides)
- Deliverable: `JARVIS-14吉祥物粒子开机预览-第三版.html` in
  your_files, 151,865B, md5 4fc29d7c, single-file no CDN.
  CSS 3D office: back wall with windows, perspective floor, two desk
  rows at different depths, 14 mascots at desks each with own work;
  camera push-in + orbit (rotateY sweep) over ~4.2s, floating
  particles, group freeze + JARVIS. Day/night follows local time
  (06:00-18:00 day) with manual toggle; night shows moon, stars and
  desk lamps. Skippable, replay, prefers-reduced-motion, low-spec
  particle density. Preview only; formal boot unchanged.
- Verified: headless Chromium, 14 desks in, 14 images loaded, caption
  in, pageerror 0, day/night toggle flips, replay+skip ok,
  screenshots boot-v3-20261226/{mid,end,toggled}.png eyeballed.

## Fourth version preview (2026-12-26, Hughes: make several versions, he decides)
- Deliverable: `JARVIS-14吉祥物粒子开机预览-第四版.html` in
  your_files, 158,099B, md5 81c4526e, single-file no CDN.
  Builds on the third version 3D office: per-mascot status chips
  (working / waiting approval / done / resting) appear after the
  entrances, CEO report bubble with time-of-day greeting counts the
  states, then the office morphs seamlessly into a workbench
  three-zone skeleton (roster with status dots, chat with the same
  report, task panel). Status data in the preview is demo data and
  labelled as such on screen; a formal version must bind real task
  state, never fake busy. Skippable, replay, day/night toggle,
  prefers-reduced-motion, low-spec particle density. Preview only;
  formal boot unchanged.
- Verified: headless Chromium, 14 desks in, 14 status chips in, CEO
  bubble text correct, workbench morph in, 22/22 images loaded,
  pageerror 0, replay resets, skip lands on workbench, screenshots
  boot-v4-20261226/{mid,end,toggled}.png eyeballed.

## Fifth version preview (2026-12-26, Hughes: Pokemon warmth fits Jarvis)
- Deliverable: `JARVIS-14吉祥物粒子开机预览-第五版.html` in
  your_files, 151,718B, md5 f41d5a66, single-file no CDN.
  Pokemon-style warm choreography only (no characters, scenes or
  music copied): 14-colour particle ring, mascots reassemble from
  particles one by one (the one Digimon technique Hughes approved
  borrowing), split-screen vignette bands (morning meeting corner /
  desk area / tea corner) each mascot doing its own work, time-of-day
  greeting, group freeze + JARVIS. No blocky 3D office (Hughes found
  the third version office ugly). Hover wave, click jump. Skippable,
  replay, prefers-reduced-motion, low-spec particle density.
  Preview only; formal boot unchanged; Hughes decides among versions.
- Verified: headless Chromium, 14 cards in, 3 vignette bands in,
  14 images loaded, caption in, greeting correct, overflow 0,
  pageerror 0, replay resets, skip lands freeze, click jump ok,
  screenshots boot-v5-20261226/{mid,end}.png eyeballed (greeting
  overlap fixed, re-verified).

## Five-version comparison page (2026-12-26)
- Deliverable: `JARVIS-开机五版对比.html` in your_files, 770,171B,
  md5 e47d7982, single-file no CDN; all five previews embedded as
  srcdoc iframes so each plays in place, with per-version replay and
  pick buttons. Recommendation recorded on page: fifth version
  (Pokemon warm choreography + particle reassembly, no blocky
  office). Hughes decides; formal boot unchanged.
- Verified: headless Chromium, 5 cards, 5 iframes, pageerror 0.

## Formal adoption: fifth version swapped in (2026-12-26)
- Hughes tentatively picked the fifth version and approved swapping
  it into the workbench. It is now the sole formal boot animation:
  source authority `frontend/src/workbench/boot-v5.js`
  (mountJarvisBootV5), built asset `assets/boot-v5.js` in both
  entries, loader and standalone builder point at it.
- The previous mascot-family override code is deleted (source and
  both built assets), not layered under the new one. Host contract
  unchanged: fallback mount first, boot-v5 replaces
  window.__JARVIS_BOOT_MOUNT__, skip/Esc, reduced-motion simple
  mode, real /v1/health status only, auto-enter workbench.
- Zero new dependencies. No upstream code copied; choreography
  learned from Pokemon openings, particle reassembly borrowed as
  a technique only.

## Batch A0: mascot images embedded (2026-12-26)
- Hughes screenshot of the fixed-name single file showed boot bands
  with broken-image icons and role-name alt text: mascotRecords was
  empty in his opening state because boot-v5 read the host page's
  avatar global, unavailable there (headless file:// had it, so
  earlier screenshots passed). Root cause: host dependency, not a
  missing asset file.
- Fix: the 14 mascot images (same webp data as the family avatar
  set, no redraw) are embedded as data URIs in the boot-v5 sole
  authority itself; the host-global and supplied-mascots paths are
  deleted. Boot is self-contained however the single file is
  opened. Shape unchanged; fixed-name file grows by the embedded
  images (~138KB).
- Verified: guard tests/test_boot_fix_a0_guards.py red 3 -> green;
  boot-only harness page with no host avatar global: 14/14 images
  loaded (naturalWidth > 0); fixed-name file true-open desktop +
  mobile screenshots, mascots visible, auto-enter workbench.
  Evidence: jarvis-2.0-programme/boot-fix-a0-20261226/.
