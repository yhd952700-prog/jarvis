# Visual baseline fix batch H (2026-12-26, items 24/25/27)
Shape unchanged (three zones, menu, entries, settings groups).
- 24: theme description now mentions follow-system
  (浅色为默认，深色可选，也可跟随系统自动切换).
- 25: notify row no longer carries misplaced 搜索/通知中心
  buttons; it states switches are per-employee and its one
  button goes to employee settings (real switches live in
  each employee's advanced config, backend-filtered).
- 27: usage soft-reminder card states the approved spend
  caps beside the monthly reminder ($5/employee/day +
  $1/task, verified src/ai/budget.py DEFAULT_LIMITS, caps
  unchanged) and that the monthly amount only reminds.
Measured dual-end true-click (evidence fix-h-20261226/):
pageerror 0, overflow 0 both ends.
