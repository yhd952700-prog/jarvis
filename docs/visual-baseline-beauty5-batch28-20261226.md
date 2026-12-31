# visual-baseline beauty5 batch28 2026-12-26
Hughes: beautification must cover all windows and all buttons
together; clicking inside must not look odd. Shape unchanged
(entries/positions untouched). This batch closes batch23
weird-list items 5/12/13 in measurable part: line-height, gap
and padding literals were the next literal-tier holdouts
(mainly Living3D/boot injected windows) while radius/font-size/
font-weight/shadow/letter-spacing/opacity/z-index are tokenised.
Measured on batch27 head: line-height literals 1 (11), 1.4,
1.5, 1.6 (2), 1.7 (3), 0 (2, image containers kept); gap
literals 6/8/10/12/14px; padding literals incl 24/16/8px and
half-step 6/7/10/11/13/14/15/18/26px in injected windows.
Fixed: line-height -> lh-flat (new tier, =1) / lh-snug /
lh-normal / lh-relaxed (1.6/1.7 near tier merged), gap and
padding -> sp-1..sp-6 tiers (half steps merged down to the
nearest tier, no overflow risk; 0 kept). Zero numeric literals
remain for the three properties in ui2-clean/index.html
(guard-pinned). design/tokens.json regenerated (147 vars).
Evidence: jarvis-2.0-programme/beauty5-batch28-20261226/
(batch28 results + screenshots). CI final judge.
Registered remaining (batch23 list 7-9,11,13): duplicate
entries/copy, empty-panel next steps, employee card fields,
legacy naming, create/org/connect/settings/calendar/skills
windows.
