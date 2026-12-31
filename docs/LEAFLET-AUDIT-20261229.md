# Leaflet audit (queue 132, 2026-12-29)

Object: Leaflet/Leaflet, approx 46k stars (queue snapshot),
~42KB interactive map library: tile layers ({z}/{x}/{y} URL
template), vector layers, markers, GeoJSON, attribution /
layer / scale controls, SVG or Canvas vectors, fractional
zoom. Trade is only one job Jarvis does, not a core.

Licence: BSD-2-Clause (Copyright (c) 2010-2026 Volodymyr
Agafonkin; Copyright (c) 2010-2011 CloudMade), verified via
public sources reproducing the LICENSE text; retain notices
to use code directly. Tiles and map data are NOT covered by
the library licence: tile terms require visible attribution
and forbid bulk download/prefetch; plugins each own licence,
SBOM itemised. This batch learned design only, copied no
code, installed/ran/cloned nothing, touched no real account
or location.

## Three piles
- Already stronger: approval gate / outbound always asks,
  Space isolation, no default model, spend caps, telemetry
  default off, shape locked, mascot family as-is, chart /
  whiteboard / text-diagram judgements, artifact rule: no
  CDN map tiles, use Meta map services.
- Missing and worth learning (landed): map tile/layer
  admission judgement `render_value.judged_map_layer /
  map_layer_may_render`, sole authority (checked existing
  render/map judgements first, none existed, no double
  write) - named Space, registered tile source only
  (meta_maps / osm_standard / owner_tile_server /
  offline_pack; arbitrary tile URL and CDN tiles refused),
  attribution always shown, zoom 0-19 ordered, markers
  <=10000, precise location needs owner approval, bulk
  prefetch refused, dispose planned, garbage None.
- Not learning: whole Leaflet as second map/UI authority
  (selection first), arbitrary tile URL templates, hiding
  attribution, bulk tile download/prefetch/offline scraping,
  unpinned plugins, precise-location logging.
- Registered triggers: tile-source registry pinning/terms
  review, GeoJSON feature admission, marker clustering
  budget, offline pack provenance, pending real map wiring.

## Seven hats / self-mockery / promise / blind draw
Owner-double cannot use a judgement to see a map; opponent
author ships maps for millions; evidence judge accepts only
guard green, not connection; maintainer in a year inherits
another judgement brick; red team notes arbitrary tile URLs
would leak viewport/location; paying customer pays nothing
for a judgement; roadside wild dog sees no map. Promise:
real map wiring rechecked with real-backend switch,
estimate 2026-12-31 to 2027-01-02 on wall unchanged, this
batch does not repay. Blind draw seed132: boundary
zoom19/markers10000 renders, oversize markers and CDN tile
source refused by name (guard covered).

## Mockery (60 methods, every completion, incl working methods)
Method 2: theirs renders maps for millions, Jarvis repaid
a judgement, real map not connected to owner daily use,
owner cannot see one map today. Method 1: approx 46k stars
BSD-2 install-and-render vs CI red / real backend not
connected / Windows unverified / no formal package /
Release zero - old four all owed. Working methods: first
line stopped leaving only a journal, takeover adds one more
judgement brick, judgement mountain posing as progress,
ci-watch report still owed. Method 23: theirs downloads
and runs, Jarvis download points at air. Method 29: maps
same level as booking flights, chatting, trade - none truly
connected.

## Verification / unverified
Guard red ImportError then green 5; narrow regression
leaflet+echarts+mermaid 15 passed (--noconftest labelled,
terminal state per CI); ruff F,E9 clean. Unverified: CI
terminal, full conftest, real map/tile wiring, real
location, Windows real machine, upstream runtime, Hughes
visual check, LICENSE verbatim from repo file.
