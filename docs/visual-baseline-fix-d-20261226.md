# Visual baseline — fix batch D (2026-12-26)

34-item 1,3,5,6,7,9,10. Shape unchanged (three zones, bottom
bar entries, popup shells all stay).

- 1: desktop bottom-bar three keys same height 52px, icon
  then label same order (apps label was above its icon),
  menu mascot 24px in the foot (was 40px squished with the
  label at the viewport edge).
- 3: connect-local pill compact (align-self flex-start, not
  full-width banner); owner-summary offline line no longer
  repeats the same unconnected fact below it. Reading and
  read-failure states still shown.
- 5: roster empty state org-chain card removed; org page
  keeps the reporting chain once.
- 6: boot scene plain words （正在打开工作台 / 已准备好）,
  no backend tech text in the family scene.
- 7: menu popup explicitly top:auto + height:max-content
  (sized to its five items like notify/apps).
- 9: space popup before any CEO: build-space disabled with
  先创建 CEO，再建空间.
- 10: notify empty state: 待审批、任务结果和提醒会出现在这里.

Evidence: programme workspace fix-d-20261226/ (probe.py,
results.json, desktop/mobile home/menu/notify/space jpg).
