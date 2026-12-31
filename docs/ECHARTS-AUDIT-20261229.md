# ECharts audit (queue 129, 2026-12-29)

apache/echarts, ~68k stars (queue snapshot). Licence
Apache-2.0 (LICENSE/NOTICE public-source verified, Copyright
The Apache Software Foundation; d3/zrender subcomponents
BSD-3-Clause, SBOM itemised if adopted). Direct code use
permitted with notices; this batch learned design only, no
code copied, not installed/run/cloned. Trade is just one job
Jarvis does, not a core.

## Three piles
- Already stronger: approval gate/outbound always asks,
  Space isolation, no default model, spend caps, telemetry
  off, shape locked, mascot family as-is, Three.js sole 3D
  engine pinned judgement, whiteboard scene judgement.
- Missing, learned and landed: chart option admission
  `render_value.judged_chart_option/chart_option_may_render`
  sole authority -- named Space (wildcard refused),
  canvas/svg renderer, registered series types only,
  1..100000 data points, option is data not code (function
  formatter refused), remote dataset needs owner approval,
  dispose planned, garbage reads None never renders.
- Not learned: whole ECharts as second chart/UI authority
  before selection, custom series JavaScript, GL/WebGL
  chart pack as default, unpinned theme/map packs, remote
  dataset default-on.
- Registered triggers: theme registry admission, map
  GeoJSON admission, visualMap scale judgement, export
  provenance, pending real chart wiring.

## Seven hats / self-mockery / promise / blind draw
Owner-double: no chart to look at yet. Opponent author:
68k stars rendering in production. Evidence judge: guard
green only, no wiring. Maintainer in a year: registry
must grow by review, not by paste. Red team: formatter
code and remote dataset refused. Paying customer: will
not pay for a judgement. Wild dog: can tell nothing is
installed. Promise: real chart wiring rechecked at real
backend switch, estimate 2026-12-31 to 2027-01-02 on the
wall unchanged, this batch does not repay it. Blind draw:
gauge at 100000 points renders, 0 points and wildcard
series refused by name.
