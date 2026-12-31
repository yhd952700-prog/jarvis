# Visual baseline fix batch K2 (2026-12-26, connected 4,5,6)
Shape unchanged (three zones, menu entries, mobile companion).
- 4 health probe stays pure-memory bounded (snapshot reads,
  0.5s refresh timeout); guard pins it, no visual change.
- 5 dead background calls stopped: federation has no backend
  route, settings line now honestly reads 尚未接通 instead of
  firing a silent 404 every load; rss/mail are Space-scoped,
  with no Space selected they show 先选空间 and make no
  request (was silent 404/422); subsystems 503 report remains
  presented as the real state, not a read failure.
- 6 permission/approval lines keep last known values across
  roster refresh/employee switch (permLastKnown cache), first
  load only shows 同步中… until real values land.
