# visual-baseline beauty5 batch22 2026-12-26
Hughes: workbench not symmetric enough + follow-system theme
(approved 2026-12-26). Measured 1440x900 on batch21 fixed name:
left column content inset 8/12/16 mixed vs right zone 16;
bc-sec (tasks/results) horizontal padding 0, text flush to card
border (jc-comp 16); composer comp-in padding-left 12 right 8,
gap 4 (top rows gap 8); comp-toggle top/right 14 (top rows 16);
side-foot notify key height 57 (menu/apps 44).
Fixed, shape unchanged (zone widths/entries untouched):
left inset unified 16 (roster/badge/owner/foot), bc-sec padding
12/16, comp-in padding 8/8 gap 8 (phone padding 4/4 gap 8),
comp-toggle 16/16, notify key height 44.
After (dual-end real click): roster/badge/owner x16 w239,
foot 16/114/211 (right inset 16), bell 44, toggle [1380,16]
right inset 16, bc-sec head inset 17 (border+16), overflow 0,
pageerror 0. Theme select adds Follow system; system dark/light
emulation flips live both ends, manual light overrides.
Evidence: jarvis-2.0-programme/beauty5-batch22-20261226/
(batch22-results.json + screenshots). CI Frontend Gates final judge.
