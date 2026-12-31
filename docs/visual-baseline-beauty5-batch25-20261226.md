# visual-baseline beauty5 batch25 2026-12-26
Hughes: beautification must cover all windows and all buttons
together; clicking inside must not look odd. Shape unchanged
(entries/positions untouched). This batch closes batch23
weird-list items 4/10/12 in measurable part:
- Disabled opacity .45 (set-btn/queue-acts/jf-select-item)
  -> global tier .55; cursor default -> not-allowed.
- Focus outline outliers amber (ls-actor/jc-menu) and ink3
  (msg-acts) -> focus-ring single source (19 uses).
- Icon stroke msg-acts 1.8 -> 1.9 (menu nav + svg majority).
- Dead size rules removed, effective size unchanged:
  msg-acts 28px, emoji-tabs 28/32px, mobile msg-acts
  ctl-sm were all overridden by ctl (44) rules; now the
  ctl rules are the single source both ends.
- Conflicting shells single source, effective style kept:
  p35-note dashed/approval shell removed (paper shell was
  effective); jc-apps-row duplicate shell removed and its
  mobile media rule moved after the base shell so mobile
  padding/gap actually take effect.
Evidence: jarvis-2.0-programme/beauty5-batch25-20261226/
(batch25 results + screenshots). CI final judge.
Registered remaining (batch23 list 7-9,11,13): duplicate
entries/copy, empty-panel next steps, employee card fields,
legacy naming, create/org/connect/settings/calendar/skills
windows.
