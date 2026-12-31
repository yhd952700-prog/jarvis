# NO-VISUAL-CHANGE ci18-frontend 20261226

Shape-neutral CI repair, no visual change intended:
- tail listeners routed through JarvisClean single dispatch and the
  channel-connect modal built with DOM APIs (same classes, text,
  buttons, focus behaviour);
- calendar day click wired via wrapper data-date (the previous
  day-click prop was a type error and runtime no-op without the
  interaction plugin; month grid and 当天日程 rendering unchanged);
- command palette dialog lazy-loads with the secondary chunk, its
  entry button rendering is byte-for-byte the same JSX in
  menus-island;
- one redundant !important removed from .jc-apps-grid[hidden]
  (specificity already wins; hidden state unchanged).

Local visual gate shots (desktop1440/mobile390 empty+create)
目检 normal, search button present both ends, pageerrors [].
Diff vs ci17 baseline is the already-merged beauty6 b39/b40 shape
plus local font difference; baseline follows from the next CI
frontend-gate-screenshots artifact (ci-watch), threshold 0.001
unchanged.
