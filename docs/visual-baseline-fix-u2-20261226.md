# Visual baseline fix U2 (2026-12-26)
Shape unchanged (three zones / entries / keys untouched).
- Mobile computer drawer is a complete full-height sheet
  (fixed inset 0, own scroll, safe-area padding, close key in
  its header), never a 46dvh in-flow block truncating over the
  message stream or input row. Closing clears comp-open so the
  header 电脑 key reopens it.
- Mobile chat header: status only (K3), 电脑/员工资料 keys
  compact (ph-head-key, aria-label/title), name keeps its share
  and truncates with ellipsis instead of squeezing keys off.
Dual-end true-click evidence: jarvis-2.0-programme/fix-u2-20261226/.
