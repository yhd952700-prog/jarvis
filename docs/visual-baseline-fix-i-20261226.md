# Visual baseline fix batch I (2026-12-26, items 29/30/31)
Shape unchanged (three zones, menu entries, mobile companion).
- 29: mobile menu 工作 now opens the work page with its tabs
  (menu view work-tasks -> ph-work); it no longer returns to
  the empty chat home. Work is reachable directly, not only
  via 日历. Menu highlight still lights 工作 on the work page.
- 30: mobile top bar drops the settings gear that duplicated
  the menu entry; top bar is space / search / create only.
  设置 remains once, in the menu sheet.
- 31: mobile empty home centres mascot + welcome + create
  buttons in the list height instead of pinning them to the
  top above a huge empty middle.
Measured dual-end true-click (evidence fix-i-20261226/):
pageerror 0, overflow 0 both ends.
