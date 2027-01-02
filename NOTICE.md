# Third-party notices

Third-party components included in or adapted into this repository remain
under their own licenses; see the NOTICE / THIRD_PARTY_NOTICES files in
src/integrations/* and packaging/licenses/, and
compliance/LICENSE-INVENTORY.json (459 locked packages) for the
full inventory; docs/compliance/THIRD-PARTY-NOTICES.txt is the
build-time payload snapshot.

本仓库包含第三方开源组件，各组件分别适用其自身的许可证；完整清单见 compliance/LICENSE-INVENTORY.json（459 个锁定包）
与 packaging/licenses/ 目录；docs/compliance/THIRD-PARTY-NOTICES.txt
为构建期 payload 快照。
本文件不改变、也不限制您依这些许可证享有的权利。

zxing-cpp (Apache License 2.0) and pypdfium2 / PDFium
(BSD-3-Clause / Apache License 2.0): barcode decoding and PDF
page rendering run through the unmodified upstream wheels;
pypdfium2's bundled native dependency licenses ship inside its
wheel (dist-info/licenses). See oss-registry.yaml entries
zxing-cpp / pypdfium2.

humanize (MIT, Copyright (c) 2010-2020 Jason Moiron and Contributors):
human-readable size/relative-time formatting runs through the
unmodified upstream wheel (src/common/human_format.py).

rapidfuzz (MIT, Copyright (c) 2020-present Max Bachmann,
Copyright (c) 2011 Adam Cohen): fuzzy string matching runs through
the unmodified upstream wheel (src/common/fuzzy_match.py).

ftfy (Apache-2.0, Robyn Speer / Luminoso; dependency wcwidth
MIT): mojibake text repair runs through the unmodified upstream
wheel (src/common/text_repair.py).

natsort (MIT, Seth Michael Larson / natsort contributors): natural
sort order runs through the unmodified upstream wheel
(src/common/natural_sort.py).

pathvalidate (MIT, Copyright (c) 2016-2025 Tsuyoshi Hombashi):
safe filename generation runs through the unmodified upstream wheel
(src/common/filename_sanitize.py).

holidays (MIT, Vacanza Team and individual contributors): public
holiday calendar runs through the unmodified upstream wheel
(src/common/holiday_calendar.py).

pytimeparse2 (MIT, Copyright (c) 2021 Sergey Klyuykov): human
duration text parsing runs through the unmodified upstream wheel
(src/common/duration_parse.py).

babel (BSD-3-Clause, Copyright (c) 2013-2026 by the Babel Team):
localized date/currency/decimal display formatting runs through
the unmodified upstream wheel (src/common/locale_format.py).

parse (MIT, Copyright (c) 2012-2019 Richard Jones): reverse-format
template field extraction runs through the unmodified upstream
wheel (src/common/template_parse.py).

send2trash (BSD-3-Clause, Copyright (c) 2017 Virgil Dupras): OS
trash/recycle-bin moves run through the unmodified upstream wheel
(src/common/os_trash.py).

psutil (BSD-3-Clause, Giampaolo Rodola): host/process metrics
sampling runs through the unmodified upstream wheel
(src/common/system_metrics.py).

flashtext (MIT, Copyright (c) 2017 Vikash Singh): keyword
extraction/replacement runs through the unmodified upstream wheel
(src/common/keyword_extract.py).

pypinyin (MIT, Copyright (c) 2016 mozillazg, 闲耘): Chinese-to-pinyin
conversion runs through the unmodified upstream wheel
(src/common/pinyin_convert.py).

python-slugify (MIT, Copyright (c) Val Neekman @ Neekware Inc.):
slug generation runs through the unmodified upstream wheel
(src/common/slug_text.py).

inflect (MIT License): English plural/singular nouns and
number-to-words run through the unmodified upstream wheel
(src/common/english_inflect.py).

sortedcontainers (Apache License 2.0, Copyright 2014-2019
Grant Jenks): sorted list/dict containers run through the
unmodified upstream wheel (src/common/sorted_container.py).

intervaltree (Apache License 2.0): interval overlap queries run
through the unmodified upstream wheel
(src/common/interval_overlap.py).

keyring (MIT), nh3 (MIT OR Apache-2.0), tantivy (MIT) and
duckdb (MIT, analytics extra only): OS keychain custody, HTML
sanitization, full-text search and read-only usage analytics run
through the unmodified upstream wheels. See oss-registry.yaml
entries keyring / nh3 / tantivy / duckdb.

ddgs (MIT) and primp (MIT): general web search runs through the
unmodified upstream wheels. See oss-registry.yaml entries ddgs / primp.

graphifyy (Apache-2.0 AND MIT, codegraph extra, bundled in the
release lock): code knowledge graph runs through the unmodified
upstream CLI. See oss-registry.yaml entry graphifyy.

headroom-ai (Apache License 2.0, context-compression, bundled):
tool-output context compression runs through the unmodified upstream
wheel (pinned 0.46.0, installed --no-deps with an explicit minimal
dependency manifest; proxy/wrap/MCP surfaces are not used). Headroom
Copyright 2025 Headroom Contributors; its NOTICE (tiktoken/pydantic
MIT and other third-party attributions) ships inside the wheel
(dist-info/licenses/NOTICE) and is retained as-is. See
oss-registry.yaml entry headroom-ai and
docs/compliance/headroom-trim-audit-20261220.md.

LGPL-2.1 组件例外（明示）：本软件对反向工程的限制（无论见于 LICENSE
还是随附的最终用户许可文本）不适用于 LGPL-2.1 组件（adodbapi、
libiconv）。您有权修改 libiconv 并按
packaging/licenses/LGPL-SOURCE-OFFER.txt 的步骤重新链接、替换使用；
为调试此类修改而进行的反向工程、反编译或反汇编不受本软件许可限制。
LGPL-2.1 组件的源码获取方式见同一 SOURCE-OFFER 文件。

Rakazo (Apache License 2.0): `ui2-clean/foundation.inline.js` adapts
`packages/chat-ui/src/text-direction.ts`,
`packages/ui-web/src/copy-text.ts` (writeClipboard/copyBySelection), and
`packages/chat-ui/src/table-utils.ts` (tableToCsv/neutralizeFormula) from
Rakazo commit 1cf4ae3349e602973d8212eb30edb941a26698b3. Changes: TypeScript
types stripped, React hook and Rakazo desktop bridge dropped, mounted as
`JarvisClean.textDirection` / `copyText` / `tableCsv`; tableCsv cells are
stringified for numeric/boolean columns. Rakazo's own NOTICE (OpenMausBot /
hermes-official-plugins attributions for its agent-import code) does not
apply to the adapted files above, which contain none of that code.
Rakazo computer core (Apache License 2.0, 2026-12-19): `sidecar/src/computer-lease.ts` and `sidecar/src/computer-recovery.ts` adapt `packages/adapters/src/computers/computer-execution-lease.ts`, `computer-recovery.ts`, and `packages/core/src/computers/computer-state.ts` (RELEASED_CONTROL) from Rakazo commit 1cf4ae3349e602973d8212eb30edb941a26698b3. Changes: Prisma/Postgres queries re-expressed as pure verdict functions over caller-supplied snapshots (Python owns SQLite persistence), JARVIS Space/switch verdicts and registry lifecycle graph added, lease decisions deleted from Python so the TS core is the single authority. Rakazo NOTICE chain retained per compliance/DUAL-ENGINE-SBOM.json.
OpenMausBot computer approval face (Apache License 2.0, 2026-12-19): `sidecar/src/approval/` (computer-asks/computer-ask/safety-floor/safety-floor-gate) and `sidecar/src/security/permission-command.ts` port OpenMausBot commit a6a2b8b (enterprise/ excluded), converged into the single dual-engine sidecar in backend five-fusion batch 4; see sidecar/NOTICE.md.
OpenMausBot（前端组件逻辑移植，2026-12-19）：`ui2-clean/foundation.inline.js`
中 JarvisClean.ui 的 picker-placement / menu-keys / bottom-follow /
bot-unread 四个模块适配自 OpenMausBot
（https://github.com/milind-soni/OpenMausBot）commit
a6a2b8b4fdf373ea6032f90d59f5c62b00feaa11 的
src/lib/picker-placement.ts、src/lib/menu-keys.ts、src/lib/bottom-follow.ts、
src/lib/bot-unread.ts，及 src/components/SidebarBotMenu.tsx 的菜单实测钳位/
焦点管理行为。OpenMausBot Copyright 2026 Milind Soni and OpenMausBot
contributors，依 Apache License 2.0 授权（许可证全文
https://www.apache.org/licenses/LICENSE-2.0）。其 enterprise/ 目录为专有
许可，未读、未用、未包含。OpenMausBot 名称与吉祥物为其权利人商标，
本项目未使用。
## Paperclip (MIT)

Portions of `frontend/src/workbench/org-layout.ts` (organization-chart
layout, edge routing and hierarchy judgement, adapted from
`ui/src/pages/org-chart/layout.ts` and `server/src/services/agents.ts`)
and of `ui2-clean/index.html` (currency/token formatting, adapted from
`ui/src/lib/utils.ts`) are derived from Paperclip
at commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77, under the MIT License:

MIT License

Copyright (c) 2025 Paperclip AI
## Hermes Agent (Nous Research)

Portions of `ui2-clean/hermes.inline.js` (inlined into
`ui2-clean/index.html` / `ui2-workbench/index.html`) are adapted from
Hermes Agent, https://github.com/NousResearch/hermes-agent, commit
f475d8c (`apps/shared/src/fuzzy.ts`,
`apps/shared/src/reconnect-backoff.ts`,
`apps/desktop/src/lib/markdown-section.ts`,
`apps/desktop/src/lib/markdown-code.ts`, and the composer IME
Enter-guard pattern from `apps/desktop`). TypeScript types were
stripped for the single-file frontend; the logic is otherwise
unchanged. Licensed under the MIT License:

MIT License

Copyright (c) 2025 Nous Research
## OpenClaw (MIT)

Portions of the ui2 workbench gateway-connection resilience code
(retry/backoff supervisor, reconnect jitter band, inbound-silence
watchdog, non-recoverable-error reconnect pause, connect
single-flight shape) are adapted from OpenClaw
(commit 66c4daa: packages/retry/src/index.ts,
packages/gateway-client/src/protocol-client.ts,
packages/gateway-client/src/reconnect-policy.ts,
ui/src/api/gateway.ts, ui/src/api/gateway-heartbeat-policy.ts).

MIT License

Copyright (c) 2026 OpenClaw Foundation

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

Employee profile island (2026-12-19): `frontend/src/workbench/profile-island.tsx`
adapts the sectioned bot profile/settings structure of OpenMausBot
`src/components/bot-panel/DetailsTab.tsx` / `SettingsPage.tsx` (commit
a6a2b8b4fdf373ea6032f90d59f5c62b00feaa11, Apache License 2.0, Copyright 2026
Milind Soni and OpenMausBot contributors; enterprise/ not read or used) and
Rakazo `apps/web/src/pages/shell/bots/bot-settings-sections.tsx` /
`apps/web/src/lib/bots/bot-profile-patch.ts` (commit
1cf4ae3349e602973d8212eb30edb941a26698b3, Apache License 2.0), and the budget
summary shape of Paperclip `ui/src/pages/AgentBudgetsPanel.tsx` (commit
76e93e69032b5e95ea6023fbfba7c8f02b5ffb77, MIT License, Copyright (c) 2025
Paperclip AI). Hermes Agent profiles and OpenClaw agents memory panel were
audited for form only; no code copied from either.

Terminal + files islands (2026-12-19, fe3): `frontend/src/workbench/terminal-island.tsx`
extracts the persistent-session / scrollback / follow-scroll / history-recall
logic of the Hermes terminal surface (commit f475d8c5, MIT License, Copyright
(c) 2025 Nous Research; Electron IPC not carried over).

xterm.js (MIT License, Copyright (c) 2017-2019 The xterm.js authors,
Copyright (c) 2014-2016 SourceLair Private Company, Copyright (c) 2012-2013
Christopher Jeffrey): `@xterm/xterm` 6.0.0 and `@xterm/addon-fit` 0.11.0
(npm dependencies of `frontend/`) build the lazy terminal presentation chunk
`ui2-clean/assets/xterm-terminal.js` (synced to `ui2-workbench/assets/`),
dynamic-imported same-origin from /ui2 only when the right-zone terminal
face opens. Presentation only: the backend contract remains argv
request/response with per-command approval, not a pty stream; typed input
routes through the existing approval gate. Licence full text:
`docs/compliance/licenses/Xterm-MIT.txt`; SBOM/registry entries in
`docs/compliance/sbom-cyclonedx.json`, `docs/compliance/THIRD-PARTY-NOTICES.txt`
and `oss-registry.yaml`.

TanStack Virtual (MIT License, Copyright (c) 2021-present Tanner Linsley)
and Anser (MIT License, Copyright (c) 2012-26 Ionică Bizău):
`@tanstack/react-virtual` 3.15.4 (+ `@tanstack/virtual-core` 3.22.2) and
`anser` 2.4.0 (npm dependencies of `frontend/`) build the lazy log viewer
chunk `ui2-clean/assets/log-viewer.js` (synced to `ui2-workbench/assets/`),
dynamic-imported same-origin from /ui2 only when a log face opens
(settings audit log / task execution log modal). Virtual scrolling and
ANSI SGR parsing are the mature cores; lines are sanitized structured
snapshots rendered as text nodes. Licence full texts:
`docs/compliance/licenses/TanStackVirtual-MIT.txt`,
`docs/compliance/licenses/Anser-MIT.txt`; SBOM/registry entries in
`docs/compliance/sbom-cyclonedx.json`,
`docs/compliance/THIRD-PARTY-NOTICES.txt` and `oss-registry.yaml`.
`frontend/src/workbench/files-island.tsx` adapts the artifact-card presentation
of Paperclip artifacts (commit 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77, MIT
License, Copyright (c) 2025 Paperclip AI) and the preview-pane shape of
OpenMausBot file-viewers (commit a6a2b8b4fdf373ea6032f90d59f5c62b00feaa11,
Apache License 2.0, Copyright 2026 Milind Soni and OpenMausBot contributors;
enterprise/ not read or used).

focus-trap 8.2.6 and tabbable (MIT License, Copyright (c) 2015
David Clark and focus-trap contributors): `frontend/src/workbench/
a11y.tsx` uses focus-trap (npm dependency) as the sole focus-trap
authority for workbench dialogs (initial focus, Tab cycling,
nested-trap pause/resume, focus restore to the opener).

uPlot (MIT License, Copyright (c) 2022 Leon Sorokin):
`frontend/src/workbench/model-usage-island.tsx` loads uPlot 1.6.32
(npm dependency) with a dynamic import to draw the settings usage
charts (daily / by-model / by-bot); structural chart CSS in
`ui2-clean/index.html` is adapted from uPlot's stylesheet and
token-mapped. Full text: `packaging/licenses/uPlot-MIT.txt`.

uqr (MIT License, Copyright (c) Project Nayuki, Copyright (c) 2023
Anthony Fu) and Fuse.js (Apache License 2.0): `uqr` 0.1.3 and
`fuse.js` 7.5.0 (npm dependencies of `frontend/`) build the lazy
assist chunk `ui2-clean/assets/assist.js` (synced to
`ui2-workbench/assets/`), dynamic-imported same-origin only when a
pairing code is shown (QR rendering of the existing one-time code)
or an @mention query is typed (fuzzy employee-name ranking). Full
texts: `docs/compliance/licenses/Uqr-MIT.txt`,
`docs/compliance/licenses/FuseJs-Apache-2.0.txt`.

copy-to-clipboard (MIT License, Copyright (c) 2017 sudodoki):
`copy-to-clipboard` 4.0.2 (npm dependency of `frontend/`) extends
the same lazy assist chunk as the sole clipboard writer (async
Clipboard API with execCommand fallback for non-secure contexts;
prompt fallback off) for session-record copy. Full text:
`docs/compliance/licenses/CopyToClipboard-MIT.txt`.

diff (BSD 3-Clause License, Copyright (c) 2009-2015 Kevin Decker)
and pinyin-pro (MIT License, Copyright (c) 2022-present zh-lx):
`diff` 9.0.0 and `pinyin-pro` 3.29.5 (npm dependencies of
`frontend/`) extend the same lazy assist chunk: unified-diff
parsing for selfmod proposal display and pinyin (full + initials)
keys for Chinese employee-name @mention search. Full texts:
`docs/compliance/licenses/Diff-BSD-3-Clause.txt`,
`docs/compliance/licenses/PinyinPro-MIT.txt`.

Workbox (MIT License, Copyright 2018 Google LLC): `frontend/src/sw.ts`
uses workbox-core / workbox-expiration / workbox-precaching /
workbox-routing / workbox-strategies 7.4.1 (npm, dependencies) to
build the workbench service worker `ui2-workbench/sw.js`. Workbox is
the sole caching/routing authority for the PWA shell; /v1 API traffic
is NetworkOnly and never cached.

React Flow (MIT): `ui2-clean/assets/org-flow.js` (synced to
`ui2-workbench/assets/org-flow.js`) bundles @xyflow/react 12.12.1 and
its @xyflow/system 0.0.84, zustand 4.5.7 and classcat 5.0.5
dependencies, dynamic-imported only when the organization surface
opens. MIT License, Copyright (c) 2019-2025 webkid GmbH
(@xyflow/react/@xyflow/system); zustand and classcat under their own
MIT licenses. Full texts ship in the npm packages and are registered
in oss-registry.yaml.
## Monaco Editor (MIT)

The workbench code preview/editor bundles Monaco Editor 0.58.0
(https://github.com/microsoft/monaco-editor) as a lazy-loaded ES
chunk (`ui2-clean/assets/monaco*.js`, mirrored to
`ui2-workbench/assets/` and served same-origin under
`/ui2/assets/`), under the MIT License:

MIT License

Copyright (c) 2016 - present Microsoft Corporation

Full text: docs/compliance/licenses/Monaco-MIT.txt. Language
support is trimmed to selected basic-languages definitions; file
content authority stays with the backend.
DOMPurify 3.5.0 (MPL-2.0 OR Apache-2.0, Copyright 2025 Dr.-Ing. Mario
Heiderich, Cure53) is bundled into the same Monaco chunk:
`frontend/vite.monaco.config.ts` aliases Monaco's vendored DOMPurify
copy to the declared `dompurify` 3.5.0 dependency (npm `overrides`
pins the transitive copy to the same version), so the shipped
sanitizer is the patched release, not Monaco's vendored 3.4.17.
i18next (MIT License, Copyright (c) 2024 i18next): `frontend/src/workbench/i18n.ts`
uses i18next 26.3.4 (npm, dependencies) as the sole i18n core for the
workbench zh-CN/en interface language; English resources live in
`frontend/src/workbench/locales/en.json`.

Graphiti (Apache License 2.0, Copyright Zep Software, Inc.) and
relate-db (Apache License 2.0): `graphiti-core[relate]==1.0.1` is a
declared runtime dependency providing the embedded temporal knowledge
graph backend under the memory kernel (`src/kernels/memory/graph.py`,
lazy import, telemetry disabled). The relate embedded driver runs
in-process; no Neo4j/FalkorDB server is bundled or contacted. Single
exit `src/common/graphiti_status.py` + clickable graphiti-check entry
(batch 12 memory division: mem0 extraction/recall, graphiti temporal
graph, hindsight client-only). Full license text:
https://www.apache.org/licenses/LICENSE-2.0

OpenTelemetry (Apache License 2.0, 2026-12-21): opentelemetry-api /
opentelemetry-sdk / opentelemetry-exporter-otlp /
opentelemetry-instrumentation-fastapi (and their opentelemetry-*
transitives) are the sole tracing authority
(src/observability/tracing.py). The gateway instruments FastAPI only
when OTEL_EXPORTER_OTLP_ENDPOINT is configured; no Collector/Jaeger
server is bundled. Full license text:
https://www.apache.org/licenses/LICENSE-2.0

Opik (Apache License 2.0, Copyright (c) Comet ML, Inc, wheel
LICENSE verbatim, 2026-12-19): Python SDK local heuristic
evaluation metrics only (src/evaluation/llm_eval.py); no Opik server
is bundled or run, tracking/analytics disabled. Full inventory in
docs/compliance/THIRD-PARTY-NOTICES.txt (build-time generated
from the shipped payload by packaging/third_party_notices.py).
SBOM winner batch 25 division: opik 2.5.16 (lock pin) proven
whole in Actions POC (official Equals/Contains/LevenshteinRatio/
IsJson/RegexMatch, track=False, telemetry hard-off, scoring the
whisper.cpp transcript), sole local heuristic metrics authority,
OTel sole tracing authority, status entry opik-check only,
not repaid QG owed.

a2a-sdk (Apache License 2.0, 2026-12-19): official Agent2Agent Python
SDK (a2aproject/a2a-python) 1.4.0 is the sole A2A protocol authority
for Jarvis-to-Jarvis federation (`src/federation/`); Agent Card and
SendMessage types come from the SDK, no hand-written protocol schema.
Transitive: google-api-core/proto-plus (Apache-2.0), json-rpc (MIT),
culsans/aiologic (ISC).
react-easy-crop (MIT License, Copyright (c) 2022 Valentin Hervieu):
`frontend/src/workbench/avatar-editor.tsx` uses react-easy-crop 6.2.5
(npm, frontend dependency; transitive normalize-wheel, BSD-3-Clause) as the
sole avatar crop/pan/zoom core, bundled into the workbench islands.
Its stylesheet rules are adapted into the single ui2 stylesheet;
runtime style injection is disabled.
Data table + calendar timeline (2026-12-19, fe-suggest-b): the sole
workbench data table (`frontend/src/workbench/data-table.tsx`, shared by
task / usage / audit) is built on TanStack Table
`@tanstack/react-table` 8.21.3 (with `@tanstack/table-core` 8.21.3;
npm dependencies, MIT License, Copyright
(c) 2016 Tanner Linsley); the calendar timeline
(`frontend/src/workbench/calendar-island.tsx`) is built on FullCalendar
`@fullcalendar/react` / `@fullcalendar/daygrid` / `@fullcalendar/list`
/ `@fullcalendar/core` 6.1.22 (npm dependencies, MIT License, Copyright
(c) 2021 Adam Shaw). Both are bundled into the islands build; no other
table or calendar implementation is used.
Rich text (react-markdown 10.1.0 MIT, remark-gfm 4.0.1 MIT,
lowlight 3.3.0 MIT, hast-util-to-jsx-runtime 2.3.7 MIT,
highlight.js 11.11.2 BSD-3-Clause; npm dependencies):
`frontend/src/workbench/rich-text.tsx` is the sole Markdown
rendering authority for chat / kind-card / task-review surfaces,
built as the lazy chunk `ui2-clean/assets/rich-text.js`
(614,237 bytes, gzip 158,809) and dynamic-imported same-origin
only when a rich surface first mounts; raw HTML is never rendered
(no rehype-raw; raw tags escaped as text), links/images/sources pass a fail-closed
http/https/mailto gate. License texts:
docs/compliance/licenses/{ReactMarkdown,RemarkGfm,Lowlight,
HastUtilToJsxRuntime}-MIT.txt and HighlightJs-BSD-3-Clause.txt.
Transitive unified/micromark/mdast/hast packages are MIT and are
recorded in frontend/package-lock.json.

downshift (MIT License, Copyright (c) 2017 PayPal):
`frontend/src/workbench/command-palette-island.tsx` uses downshift
9.6.0 `useCombobox` (npm, frontend dependency) as the command
palette core — keyboard navigation, highlighted index and ARIA
combobox/listbox wiring.

Radix UI primitives, cmdk and use-gesture (all MIT License, npm
dependencies of `frontend/`): `@radix-ui/react-popover` 1.4.1,
`@radix-ui/react-select` 2.5.1, `@radix-ui/react-switch` 1.4.6 and
`@radix-ui/react-tabs` 1.2.6 build the form island controls
(`frontend/src/workbench/form-island.tsx`); `cmdk` 1.1.1 builds the
command-palette and form combobox surfaces
(`frontend/src/workbench/command-palette-island.tsx`,
`frontend/src/workbench/form-island.tsx`); `@use-gesture/react`
10.3.1 builds the mobile island gesture handling
(`frontend/src/workbench/mobile-island.tsx`). Registered in
`docs/compliance/THIRD-PARTY-NOTICES.txt` section 4.

@tanstack/react-virtual (MIT License, Copyright (c) 2021-present
Tanner Linsley): `frontend/src/workbench/virtual-list.tsx` uses
@tanstack/react-virtual 3.15.4 (with @tanstack/virtual-core
3.22.2, npm, frontend dependency) as the sole virtual-rows
authority for the roster/chat/task lists — only visible rows are
mounted; the former roster show-more window and full-list renders
are deleted, no dual implementation.

File preview lazy chunk (2026-12-19, frontend suggestion B slice A):
`frontend/src/workbench/file-preview-chunk.tsx` is built as an
independent lazy ES chunk (`ui2-clean/assets/file-preview.js`,
synced to `ui2-workbench/assets/`) dynamic-imported only when a
PDF / spreadsheet / CSV preview opens; the first-screen islands
bundle carries none of it. It uses pdfjs-dist 6.5.438 (Apache
License 2.0, Mozilla PDF.js; worker emitted as the sibling asset
`file-preview-pdf.worker.js`), read-excel-file 9.3.32 (MIT
License, Copyright (c) 2018 gitlab.com/catamphetamine; transitive
fflate 0.8.4, saxen 12.1.0, unzipper-esm 0.13.3, worker-f 0.1.26,
all MIT) for .xlsx, and papaparse 5.7.2 (MIT License, Copyright
(c) 2015 Matthew Holt) for .csv -- all from npm, licences verified
in each package directory, full texts in
`docs/compliance/licenses/`. Bytes come only through the existing
JarvisAdapter.downloadFile channel (GET /v1/files/download); the
chunk parses those bytes and never fetches /v1 itself.
dnd-kit (MIT License, Copyright (c) 2021, Claudéric Demers):
`frontend/src/workbench/task-island.tsx`,
`frontend/src/workbench/org-stage-island.tsx`, and
`frontend/src/workbench/dnd-shared.ts` use @dnd-kit/core 6.3.1
(with @dnd-kit/accessibility 3.1.1 and @dnd-kit/utilities 3.2.2,
both MIT, and tslib 2.9.1, 0BSD) as the workbench's single
drag-and-drop authority: task cards drag onto employees/status
columns and employees drag onto Spaces, saving through the
existing backend faces. Full license text:
packaging/licenses/dnd-kit-MIT.txt.
Document generation and subtitle cores (2026-12-19, backend suggestion
batch D shard A): PDF generation uses ReportLab 4.5.1 (BSD-3-Clause,
Copyright (c) 2000-2025 ReportLab Inc.) via the single exit
`src/documents/generate.py`; XLSX generation uses openpyxl 3.1.5
(MIT License; transitive et-xmlfile 2.0.0, MIT); PPTX generation uses
python-pptx 1.0.2 (MIT License; transitive XlsxWriter 3.3.7,
BSD-2-Clause); SRT/VTT subtitle serialization uses pysubs2 1.9.1
(MIT License) via `src/voice/subtitles.py`. Speaker diarization uses
the already-registered sherpa-onnx (Apache-2.0) OfflineSpeakerDiarization;
its segmentation/embedding model files are not bundled. Licenses were
verified from the installed wheel METADATA; see oss-registry.yaml,
compliance/LICENSE-INVENTORY.md and docs/compliance/sbom-cyclonedx.json.
feedparser 6.0.14 (BSD-2-Clause, https://github.com/kurtmckee/feedparser)
is the sole RSS/Atom parsing authority for the subscription monitor
(`src/ai/rss_monitor.py`, capability-gap shard B); its only runtime
dependency feedparser-sgmllib 2.1.0 is PSF-2.0. Both are used
unmodified as installed packages; license texts ship with the
packages and are inventoried in compliance/LICENSE-INVENTORY.md.
jsonschema 4.26.0 (MIT, https://github.com/python-jsonschema/jsonschema)
is the sole JSON Schema validation authority (dual-engine IPC
contract and the text-tools json-schema entry, patrol-entry-wiring16);
used unmodified as an installed package.
vobject 0.9.13 (Apache-2.0, https://github.com/py-vobject/vobject)
is the sole vCard parsing authority for business-card import
(`src/office/business_card.py`, 2026-12-26 OSS replacement audit);
used unmodified as an installed package.

pyrage 1.3.0 (MIT License, https://github.com/woodruffw/pyrage) is the
sole backup-encryption authority (`src/backup/age_crypto.py`): Python
bindings for rage, the Rust implementation of age (age upstream
BSD-3-Clause). New backups are age-encrypted; legacy LHBAK1/LHBAK2
archives remain decrypt-only. Used unmodified as an installed package;
license text ships with the package and is inventoried in
compliance/LICENSE-INVENTORY.md.

Security gate tooling (2026-12-20, dev/CI only, not shipped): bandit
1.9.4 (Apache-2.0, https://github.com/PyCQA/bandit) static security
scan and pip-audit 2.10.1 (Apache-2.0,
https://github.com/pypa/pip-audit) dependency CVE scan are pinned in
the pyproject `dev` extra and locked in uv.lock (capability-gap P0-5);
Gitleaks 8.30.1 (MIT) secret scan runs as a pinned CI binary. All are
unified by scripts/security_gate.py as a blocking hard gate (local
leak_scan diff scan + CI gitleaks baseline); secret values are never
echoed (--redact). Trivy 0.77.0 (Apache-2.0,
https://github.com/aquasecurity/trivy) runs as a digest-pinned CI
image for the HIGH/CRITICAL filesystem gate. SBOM winner batch 9
(2027-01-01) re-verified both whole official usages (gitleaks
dir/git/stdin, trivy fs vuln/secret + config) in
security-scan-verify with single-exit status entries
(gitleaks-check / trivy-check); neither tool is shipped.
Transitive development dependencies are registered
in oss-registry.yaml.

json-repair 0.64.10 (MIT License, Copyright (c) Stefano Baccianella,
https://github.com/mangiucugna/json_repair) is the sole authority for
repairing malformed LLM JSON output (`src/common/llm_json.py`, niche
open-source line B shard A, 2026-12-20). Used unmodified as an
installed package with zero runtime dependencies; license text ships
with the package and is inventoried in
compliance/LICENSE-INVENTORY.md and docs/compliance/sbom-cyclonedx.json.

Three.js (MIT License, Copyright (c) 2010-2026 three.js authors):
`three` 0.188.0 (npm dependency of `frontend/`) builds the lazy
3D Living office chunk `ui2-clean/assets/living-3d.js` (synced to
`ui2-workbench/assets/`), dynamic-imported same-origin only when
the user opens the 3D office secondary view. Scene assets under
`assets/living3d/` are ported from
rogue-dev-studio/virtual-3d-agents-office (MIT; upstream
kantor-rpg MIT, PolyHaven CC0), licences in that directory.
Full text: `docs/compliance/licenses/ThreeJs-MIT.txt`.
SBOM winner batch 23 division: three 0.188.0 stays the sole
shipped 3D engine authority (package-lock pin r188,
render_value pinned revision, no second engine), proven
whole in Actions POC (headless scene graph, raycast,
animation, JSON roundtrip, dispose; real WebGL/GPU
NOT_VERIFIED); status entry three-check only.

React Three Fiber (MIT License, Copyright (c) 2019-2025
Poimandres, upstream LICENSE verbatim; npm tarball carries
the MIT licence field, no LICENSE file): `@react-three/fiber`
8.18.0 is a pinned preset only -- not a frontend dependency,
not bundled, installed or redistributed. SBOM winner batch
23 division: React renderer layer over three proven whole
in Actions POC via the official pmndrs headless renderer
`@react-three/test-renderer` 8.2.4 (MIT, same monorepo,
CI-only, never shipped), pairing react 18.3.1 (fiber/react
majors 8<->18); it does not become a second scene/UI
authority, declarative wiring needs a QG/Hughes ruling.
Status entry r3f-check only; installing and any run need
Hughes approval.

agent-desktop (Apache License 2.0, optional computer-control engine):
Copyright vercel-labs contributors. Used only as an external CLI
subprocess for semantic desktop observation/actions; not bundled.
See oss-registry.yaml entry agent-desktop.

OpenMausBot ACP driver design semantics (Apache License 2.0, 2026-12-26): `src/ai/tools/acp_driver.py` adapts the drivers/acp registry/capabilities/approval-matrix design face (enterprise/ not read or used); switch-off core subset.

Tesseract OCR (Apache License 2.0) and FFmpeg (LGPL-2.1-or-later
builds): optional external processes invoked on the user's own
machine when installed (src/ai/tools/oss_tools.py); neither binary
is bundled or redistributed. GPL FFmpeg builds are not shipped;
users who install one do so under that build's own licence.

yt-dlp (Unlicense): optional external process invoked on the user's
own machine when installed (src/ai/tools/oss_tools.py); not bundled
or redistributed. Download rule set by Hughes 2026-12-26: download
what Hughes asks; every download is recorded in the data directory.

OpenStreetMap data (ODbL, attribution shown in results), Piper
(MIT; voice models checked per-model, installed on demand, not
bundled), Apache ECharts 6.1.0 (Apache License 2.0, Copyright The
Apache Software Foundation; zrender 6.1.0 BSD-3-Clause, tslib
0BSD): whole official package pinned in frontend/package.json,
SSR SVG chart rendering via frontend/scripts/echarts-render.mjs
(face 6, chart.js not adopted), no CDN, caldav client (dual-licensed,
used under Apache License 2.0; existing calendar sync authority),
icalendar (BSD-2-Clause): iCalendar parsing/serialising in
src/documents/calendar_merge_job.py,
Argos Translate (MIT; language models installed on demand, never
auto-downloaded): optional tools in src/ai/tools/oss_tools.py,
default off, unavailable reported honestly when not installed.

markdown-it-py (MIT): Markdown rendering in
src/documents/markdown_job.py (docs html real job), direct use,
no code copied.

Pillow (HPND), ffprobe (FFmpeg LGPL build, external process only),
python-docx (MIT), openpyxl (MIT), SQLite (public domain, read-only
queries), Python standard library zipfile/urllib (PSF), libnotify
notify-send (LGPL, external process only): optional tools in
src/ai/tools/oss_tools.py (tools-ax), default off, unavailable
reported honestly when not installed.

Microsoft Playwright MCP (@playwright/mcp, Apache License 2.0):
optional MCP preset invoked via npx on the user's own machine when
the owner adds and enables it; not bundled or redistributed.

GitHub official MCP Server (github/github-mcp-server 2.4.2, MIT,
Copyright GitHub, Inc.): optional MCP preset run via the official
Docker image ghcr.io/github/github-mcp-server digest-pinned,
read-only by default, on the user's own machine; status single
exit src/common/github_mcp_status.py; not bundled or
redistributed, GitHub terms apply on use.

Keycloak (keycloak/keycloak 26.8.4, Apache License 2.0, CNCF
incubating): identity face winner over authentik (MIT core,
enterprise/ separate licence, loser not installed); optional
official Docker image quay.io/keycloak/keycloak exact tag
pin on the user's own machine; status single exit
src/common/keycloak_status.py; not bundled or redistributed,
no realm connected.

Infisical (Infisical/infisical v0.167.32, MIT Expat outside
ee/; ee/ enterprise licence never enabled, no LICENSE_KEY):
secrets face winner; optional official Docker image
infisical/infisical exact tag pin + PostgreSQL + Redis on
the user's own machine; status single exit
src/common/infisical_status.py; not bundled or
redistributed, no account or secret connected.

ntfy (Apache-2.0 path elected of the upstream dual
Apache-2.0/GPL-2.0 licence, binwiederhier/ntfy v2.41.0):
notify face winner; no GPL code taken, modified or
distributed; official Docker image digest pin, ephemeral
Actions fixture only (serve + HTTP publish/subscribe/poll
POC), status single exit src/common/ntfy_status.py; not
bundled or redistributed, no topic connected, real push
NOT_VERIFIED.

valkey (BSD-3-Clause, valkey/valkey 9.2.2; client
valkey-py 6.2.0 MIT, Copyright valkey-py contributors):
cache-server face winner over Redis server 8+ (AGPLv3,
restricted, never taken, not a fixture); official Docker
image digest pin, ephemeral Actions fixture only;
valkey-py exercised whole in CI via hash-pinned closure,
not shipped (redis-py MIT stays the shipped RESP client);
status single exit src/common/valkey_status.py; not
bundled or redistributed, no server connected, production
NOT_VERIFIED.

Restic (restic/restic 0.20.0, BSD 2-Clause): backup face
winner over rclone (MIT, loser not installed, would be a
second sync/backup authority); official single binary,
archive sha256 pinned in packaging/restic-manifest.json,
staged into runtime-restic/ with BSD-2 full text at
package build; status single exit
src/common/restic_status.py; no remote repo connected.

Polars (pola-rs/polars 2.2.0, MIT, Copyright (c) 2025
Ritchie Vink, Copyright (c) 2024 (Some portions) NVIDIA
CORPORATION & AFFILIATES, wheel licenses/LICENSE verbatim;
paid distributed layer Polars Nanook is a separate
product, never taken): dataframe / lazy query face
winner; official PyPI package exact pin in optional
dataframe extra, not in default bundle; status single
exit src/common/polars_status.py, entry polars-check; no
user data read. SBOM winner batch 18 division - whole
official lazy/SQL/parquet POC in Actions, duckdb stays
SQL analytics aggregation authority, zero deletion
honest, not repaid, QG owed.

duckdb (duckdb/duckdb 2.0.1, MIT, Copyright 2018-2026
Stichting DuckDB Foundation, wheel licenses/LICENSE
verbatim): SQL analytics aggregation authority over the
usage ledger, analytics extra only, single exit
src/common/analytics_query.py (sole import duckdb),
entry duckdb-check added batch 18; SQLite ledger stays
the only truth, duckdb aggregates in memory and never
writes a ledger. SBOM winner batch 18 division - whole
official SQL/quantile/parquet POC in Actions cross-
checked against polars totals, zero deletion honest,
not repaid, QG owed.

Cua computer-use interface (cua-computer 0.5.19, MIT, TryCua;
transitive cua-core MIT, mslex Apache-2.0, websocket-client
Apache-2.0): optional extra, status entry only, telemetry
hard-off env required before any import, live desktop control
approval-gated and not enabled.

Chrome DevTools MCP (chrome-devtools-mcp 1.17.0, BSD-3-Clause,
Copyright 2026 The Chromium Authors): optional MCP preset invoked
via npx, pinned, with usage statistics and CrUX disabled, network
headers redacted, JavaScript evaluation and file navigations off,
isolated profile; not bundled or redistributed. Face 4
(2026-12-31): official package whole-set true-run MCP
initialize + tools/list handshake (36 tools, no browser tool
call) via scripts/chrome_devtools_mcp_poc.py locally and in
tools-verify CI; preset stays default-disabled, enabling and
live browser control stay Hughes/approval-gated.

Promptfoo (promptfoo 0.128.0, MIT, Copyright (c) Promptfoo 2025):
dev-time LLM evaluation authority invoked via pinned npx,
telemetry hard-off (PROMPTFOO_DISABLE_TELEMETRY=1); not bundled
or redistributed. Face 5 (2026-12-31): deterministic assertion
suite eval/promptfoo/promptfooconfig.yaml (echo provider, no
model, no grader spend) run whole-set via the single exit
src/common/promptfoo_status.py from both the clickable
promptfoo-check entry (input run) and
scripts/promptfoo_eval_poc.py in tools-verify CI, replacing the
deleted self-built assertion-set judgement; model-graded
assertions still need Hughes-chosen grader + approval, and
evaluations run only on own/authorised targets.

DeepEval (deepeval 4.3.7, Apache-2.0, Confident AI): face-5
choose-one loser (judge-model default, posthog dependency,
cloud-platform default; metric face overlaps opik local metrics
and promptfoo llm-rubric), not installed, not bundled or
redistributed, no code copied; its preset module and
deepeval-check entry were deleted 2027-01-01 (batch 10) so
promptfoo stays the sole assertion authority.

Scrapling (scrapling 0.5.4, BSD-3-Clause, Copyright (c) 2024
Karim Shoair): optional dev-time web crawl preset, pinned,
status entry only; not bundled or redistributed, running a
crawl needs Hughes approval and own/authorised targets
only, stealth fetchers off.

DBOS (dbos 3.9.0, MIT, Copyright DBOS, Inc.): optional [dbos]
extra, sole durable checkpoint face src/workflow/durable.py
(engine/store stay workflow authority, no double-write);
JARVIS_DBOS_DURABLE default off, Conductor proprietary piece
never configured; hard transitive psycopg/psycopg-binary is
LGPL-3.0-only (dynamic linking, extra not in default payload;
fulfil LGPL duties before shipping it).
temporalio (MIT, 1.38.0, upstream LICENSE verbatim,
Copyright (c) 2022 Temporal Technologies Inc. All rights
reserved.): pinned preset only, status single exit
`src/common/temporal_status.py`, entry temporal-check; not
a direct runtime dependency, not bundled, no Temporal
server cluster installed, DBOS stays sole durable
checkpoint face and engine/store stay workflow authority.
SBOM winner batch 20 division - whole official
workflow/activity/signal/query/time-skipping POC in
Actions only, switching durable execution NOT_VERIFIED
pending QG/Hughes ruling, zero deletion honest, not
repaid, QG owed.

Crawl4AI (crawl4ai 0.9.7, Apache-2.0 plus attribution
requirement, unclecode): face-7 loser, not installed, no
status entry, no code copied; Scrapling is the sole crawl
face. Audit record docs/CRAWL4AI-AUDIT-20261229.md is
superseded by docs/OSS-FACE-REPLACEMENT-20261231.md face 7.

PaddleOCR (paddleocr 3.8.0, Apache-2.0, PaddlePaddle):
optional dev-time OCR preset, pinned, status entry only; not
bundled or redistributed, RapidOCR stays sole shipped OCR
authority, running OCR needs Hughes approval and
own/authorised documents only.

FunASR (funasr 1.5.0, MIT, Copyright (c) 2025 FunASR):
optional dev-time ASR preset, pinned, status entry only; not
bundled or redistributed, faster-whisper stays sole shipped
STT authority, running ASR needs Hughes approval and
own/authorised audio only.

LightRAG (lightrag-hku 1.5.8, MIT, Copyright (c) 2025
LightRAG Team): optional dev-time graph-RAG preset, pinned,
status entry only; not bundled or redistributed,
src/knowledge stays sole shipped RAG authority, running
retrieval needs Hughes approval and own/authorised
documents only.

LiteLLM (litellm 1.116.0, MIT core, Copyright (c) 2023
Berri AI; litellm/enterprise/ separately licensed, never
taken): optional dev-time model gateway preset, pinned,
status entry only; not bundled or redistributed,
src/ai/model_router stays sole shipped routing authority,
running routing needs Hughes approval and his own keys only.

RAGFlow (infiniflow/ragflow v1.1.0, Apache-2.0, infiniflow):
optional dev-time document RAG preset, pinned docker
image, status entry only; not bundled or redistributed,
PyPI ragflow is a 0.0.1 placeholder not the engine,
src/knowledge stays sole shipped RAG authority, running
retrieval needs Hughes approval and own/authorised
documents only.

Browser Use (browser-use/browser-use 1.0.12, MIT,
Copyright (c) 2024 Gregor Zunic): optional dev-time
browser-agent preset, pinned version, status entry only;
not bundled or redistributed, cdp-use stays the shipped
CDP exit, upstream telemetry defaults on so
ANONYMIZED_TELEMETRY=false is hard-required, running a
browser task needs Hughes approval and own/authorised
sites only.

REA (morluto/rea, npm rea-agents 7.2.0, MIT): optional
dev-time reverse-engineering preset, pinned version, status
entry only; not bundled, installed or redistributed (npm
unpacked about 210MB), upstream DISCLAIMER forbids
DRM/anti-cheat bypass, cloning and unauthorised targets,
running needs Hughes approval and own/authorised systems
only.

freefall (walidboulanouar/freefall, MIT): optional dev-time
desktop-agent preset, status entry only; not bundled,
installed or redistributed (whole-machine agent would be a
second authority, upstream 6 security advisories dated
2026-12-26), running needs Hughes approval and a fresh
advisory re-check.

OpenClaw (openclaw/openclaw, MIT): optional dev-time
whole-machine assistant preset, status entry only; not
bundled, installed or redistributed (its own gateway would
be a second authority, about 200MB binary and over 1GB
RAM), learn design and extract parts only, running needs
Hughes approval.

Hermes Agent (NousResearch/hermes-agent, MIT Copyright (c)
2025 Nous Research): optional dev-time whole-machine
assistant preset, status entry only; not bundled, installed
or redistributed (its own gateway would be a second
authority, installer pulls uv/Python/Node/ripgrep/ffmpeg/
MinGit), learn design and extract parts only, forks must
use their own Google OAuth client, running needs Hughes
approval.

OpenCode (anomalyco/opencode, MIT): optional dev-time
whole-machine coding-agent preset, status entry only; not
bundled, installed or redistributed (its own TUI/desktop/
server would be a second authority, npm package about
216MB), learn design and extract parts only, running needs
Hughes approval.

Orca (stablyai/orca, MIT): optional dev-time whole-machine
agent-development-environment preset, status entry only;
not bundled, installed or redistributed (its own ADE fleet/
desktop/mobile/remote runtime would be a second authority,
Linux AppImage about 352MB), learn design and extract parts
only, running needs Hughes approval.

DeepSeek Harness (deepseek-ai/deepseek-harness, MIT):
optional dev-time whole-machine agent-harness preset, status
entry only; not bundled, installed or redistributed (its own
plugin runtime/local Web UI/MCP import/computer use would be
a second authority, repository about 550MB, developer preview
with breaking changes), learn design and extract parts only,
running needs Hughes approval.

goose (aaif-goose/goose, Apache-2.0): optional dev-time
whole-machine local AI agent preset, status entry only;
not bundled, installed or redistributed (its own agent
loop would be a second authority), learn design and
extract parts only, running needs Hughes approval.

T3 Code (pingdotgg/t3code, MIT): optional dev-time
whole-machine coding-agent control plane preset, status
entry only; not bundled, installed or redistributed (its
control plane would be a second authority), learn design
and extract parts only, running needs Hughes approval.

Paperclip (paperclipai/paperclip, MIT): optional dev-time
whole-machine agent management app preset, status entry
only; not bundled, installed or redistributed (its agent
management would be a second authority), learn design and
extract parts only, running needs Hughes approval.

Rakazo (elie222/rakazo, Apache-2.0): optional dev-time
whole-machine Grok Bot alternative preset, status entry
only; not bundled, installed or redistributed (its own
bots/chosen model/sandbox workspace would be a second
authority, repository about 452MB), learn design and
extract parts only, running needs Hughes approval.

Agent-Reach (Panniantong/Agent-Reach, MIT): optional
dev-time internet-eyes part preset (one CLI to search and
read web/YouTube/GitHub/V2EX/social), status entry only;
not bundled, installed or redistributed, cookie channels
carry account-ban risk and stay off, installing and any
read need Hughes approval.

Horizon (Thysrael/Horizon, MIT): optional dev-time
news-radar part preset (AI-filtered daily news signal
briefing), status entry only; not bundled, installed
or redistributed, fetching and model calls stay off,
installing and any run need Hughes approval.

Deno (denoland/deno, MIT, Copyright 2018-2026 the Deno
authors, upstream LICENSE.md verbatim): optional dev-time
JS/TS runtime part preset, status entry only; not bundled,
installed or redistributed, code execution stays off,
installing and any run need Hughes approval.
SBOM winner batch 24 division: deno 2.9.10 (linux x64 zip
sha256 8ce63c0f pinned) proven whole in Actions POC
(TypeScript run with explicit --allow-read, permission-
denied fail-closed, deno check; optimum cross-checked
against node), but Node 24.24.0 (.nvmrc pin) stays the
sole JS/TS runtime authority -- no second runtime
authority, queue class 3 duplicate loser proven not
promoted; status entry deno-check only, not repaid QG owed.

Tauri (tauri-apps/tauri, Apache-2.0 OR MIT, LICENSE-MIT
verbatim Copyright (c) 2017 - Present Tauri Apps
Contributors): desktop-shell preset, CLI pin 2.13.1,
status entry tauri-check only; not bundled, installed or
redistributed, pywebview stays sole shipped desktop shell.
SBOM winner batch 26 division: official CLI init +
no-bundle build proven whole in Actions POC, no second
shell authority, not repaid QG owed.

NetBird (netbirdio/netbird, BSD-3-Clause verbatim
Copyright (c) 2022-2026 NetBird GmbH & AUTHORS): mesh
client preset, pin v0.86.1 (linux amd64 tarball sha256
c9a4aa27 pinned), status entry netbird-check only; not
bundled or redistributed. Licence boundary: management/,
signal/, relay/ and combined/ are AGPLv3 -- no NetBird
server is bundled or run. SBOM winner batch 26 division:
official client binary proven whole in Actions POC
(version/help surface, status fail-closed, no mesh
joined), not repaid QG owed.

Google Workspace CLI (googleworkspace/cli, Apache-2.0
verbatim Apache License Version 2.0 January 2004 in the
release tarball LICENSE): connect-apps preset, pin
v0.22.5 (linux x86_64 gnu tarball sha256 de78ecdb
pinned), status entry gws-check only; not bundled or
redistributed, community project not an officially
supported Google product. SBOM winner batch 27 division:
official binary proven whole in Actions POC (version/
help, drive+gmail schema, auth none, 401 fail-closed),
connect_apps stays sole connection/credential authority,
not repaid QG owed.

msgspec (msgspec/msgspec, BSD-3-Clause verbatim wheel
LICENSE, Copyright (c) 2021, Jim Crist-Harif): pinned
serialization preset 0.23.0, status entry msgspec-check
only; not bundled as a direct dependency, src zero
import. SBOM winner batch 28 division: proven whole in
Actions POC (Struct, json/msgpack, convert,
ValidationError), queue class-3 duplicate loser not
promoted, json_codec pydantic-core stays sole shipped
JSON authority, not repaid QG owed.

aiofiles (Tinche/aiofiles, Apache-2.0 verbatim wheel
LICENSE, NOTICE Copyright 2016 Tin Tvrtkovic): pinned
async-io preset 25.1.0, status entry aiofiles-check
only; transitive in uv.lock, src zero import. SBOM
winner batch 28 division: proven whole in Actions POC
(async open/iteration, ospath, tempfile), sync pathlib
+ atomic_write stay shipped file authority, queue
class 2, not repaid QG owed.

a2ui (a2ui-project/a2ui, Apache-2.0 verbatim wheel
source headers, Copyright 2024 Google LLC): pinned
agent-ui preset a2ui-core 0.10.0, status entry
a2ui-check only; not bundled, src zero import. SBOM
winner batch 29 division: proven whole in Actions POC
(BasicCatalog v1.0, surface lifecycle, INTEGRITY_ERROR),
locked workbench stays sole shipped UI authority,
queue class 2, not repaid QG owed.

ag-ui (ag-ui-protocol/ag-ui, MIT verbatim wheel LICENSE,
Copyright (c) 2025 Tawkit Inc. / Markus Ecker): pinned
agent-ui preset ag-ui-protocol 1.0.1, status entry
ag-ui-check only; not bundled, src zero import. SBOM
winner batch 29 division: proven whole in Actions POC
(typed events, EventEncoder SSE, ValidationError),
event_value stays sole event judgement authority,
queue class 2, not repaid QG owed.

assistant-ui (assistant-ui/assistant-ui, MIT verbatim npm
tarball LICENSE, Copyright (c) 2026 AgentbaseAI Inc.):
pinned chat-ui preset @assistant-ui/react 0.16.4, status
entry assistant-ui-check only; not bundled, src zero
import, Assistant Cloud not taken. SBOM winner batch 30
division: proven whole in Actions POC (useLocalRuntime,
Thread/Message/Composer primitives, append run, message
repository roundtrip), locked workbench stays sole
shipped UI authority, chat_value stays sole branch
judgement authority, queue class 2, not repaid QG owed.

anarlog (fastrepl/anarlog, MIT verbatim LICENSE,
Copyright (c) 2023-present Fastrepl, Inc., community
layer only; enterprise/** commercially licensed per
LICENSING.md, never taken): pinned meeting preset
desktop_v2.0.22, status entry anarlog-check only; not
bundled. SBOM winner batch 30 division: proven whole in
Actions POC (official CLI version/help/auth/capabilities,
doctor fail-closed, MCP tools/list), note_value stays
sole meeting-capture judgement authority, queue class 2,
not repaid QG owed.

astryx (meta/astryx, MIT verbatim npm tarball LICENSE in
@astryxdesign/cli, Copyright (c) 2026 Meta Platforms,
Inc.; lab unpublished, charts/vega canary-only never
taken): pinned design-system preset @astryxdesign/core
0.7.37, status entry astryx-check only; not bundled, src
zero import, no frontend dependency. SBOM winner batch
31 division: proven whole in Actions POC (Theme neutral
dark, Button/Badge/Card rendered, click run, CLI
component list), locked workbench stays sole shipped UI
authority, render_value stays sole component judgement
authority, queue class 2, not repaid QG owed.

caddy (caddyserver/caddy, Apache-2.0 verbatim LICENSE in
official linux amd64 tarball, Apache License Version 2.0
January 2004; xcaddy floating plugin builds never
taken): pinned HTTPS server preset v2.11.9, status entry
caddy-check only; not bundled. SBOM winner batch 31
division: proven whole in Actions POC (version,
list-modules, adapt, validate, loopback respond +
reverse_proxy, bad config fail-closed), proxy_value
stays sole HTTPS-exposure judgement authority, shipped
gateway stays sole server authority, queue class 2, not
repaid QG owed.

caveman (JuliusBrussee/caveman, Apache-2.0 verbatim npm
tarball LICENSE, NOTICE Copyright 2026 Julius Brussee;
LICENSING.md everything in repo Apache-2.0 from 3.0.0,
Caveman Cloud hosted service separate commercial never
taken): pinned context-compression preset
@caveman-ai/cli 5.1.0, status entry caveman-check only;
not bundled, src zero import. SBOM winner batch 32
division: proven whole in Actions POC (version JSON,
help, status, tools catalogue, setup --install
companion binaries checksum-verified, toon round-trip,
compress metering, unknown command refused),
context_value stays sole compression-fidelity judgement
authority, queue class 2, not repaid QG owed.

conductor (conductor-oss/conductor, Apache-2.0 verbatim
LICENSE at python-sdk v2.1.0, Apache License Version
2.0 January 2004; Orkes enterprise SaaS never taken):
pinned durable-workflow preset conductor-python 2.1.0,
status entry conductor-check only; not bundled. SBOM
winner batch 32 division: proven whole offline in
Actions POC (workflow builder SIMPLE+HUMAN tasks,
serialisation round-trip, TaskDef retry/timeout,
execute without server fail-closed), workflow_value
stays sole durable-resume judgement authority, shipped
scheduler stays sole workflow authority, queue class
2, not repaid QG owed.

excalidraw (excalidraw/excalidraw, MIT verbatim
upstream LICENSE at v0.18.1 Copyright (c) 2020
Excalidraw; npm tarball package.json license MIT, no
LICENSE file in tarball as read; Excalidraw+ hosted
collaboration never taken): pinned whiteboard preset
@excalidraw/excalidraw 0.18.1, status entry
excalidraw-check only; not bundled, not a frontend
dependency, src zero import. SBOM winner batch 33
division: proven whole in Actions POC (convert
elements, serialize/restore round-trip, scene version,
bounds, exportToSvg in jsdom), locked workbench stays
sole shipped UI authority, render_value stays sole
design-component judgement authority, queue class 2,
not repaid QG owed.

geopy (geopy/geopy, MIT verbatim wheel LICENSE
Copyright (c) 2006-2018 geopy authors): pinned
geocoding preset geopy 2.5.0, status entry geopy-check
only; not bundled, src zero import. SBOM winner batch
33 division: proven whole offline in Actions POC
(Point, geodesic + great_circle cross-checked vs
shipped geo_distance, units, Location, Nominatim
constructed no network, RateLimiter, bad coordinate
fail-closed), shipped geo_distance (GeographicLib)
stays sole geodesic authority, queue class 2, not
repaid QG owed.

google/skills (google/skills, Apache-2.0 verbatim
LICENSE at pinned commit
6b178b3d204f26def0ba36df99090e288b3ed469 Apache License
Version 2.0, January 2004; no NOTICE file in repo as
read): pinned agent-skills preset 6b178b3d204f, status
entry google-skills-check only; not bundled, src zero
import. SBOM winner batch 34 division: proven whole in
Actions POC (index 243, 245 SKILL.md frontmatter name
== directory, indexed files present, 9 plugin
manifests), skill_frontmatter stays sole frontmatter
authority, Jarvis skill library stays sole shipped
skill authority, no bulk cloud/ads import, queue
class 2, not repaid QG owed.

home-assistant (home-assistant/core, Apache-2.0 verbatim
wheel licenses/LICENSE.md Apache License Version 2.0,
January 2004; documentation CC BY-NC-SA and Nabu Casa
cloud subscription never taken): pinned home-automation
preset homeassistant 2026.12.4, status entry
home-assistant-check only; not bundled, src zero import.
SBOM winner batch 34 division: BLOCKED not installed,
exact-pinned closure carries orjson==3.13.0 Critical
CVE-2026-120506 no fixed release (run 53302275160
grype red), hash lock withdrawn, gate not lowered,
automation_value stays sole home automation admission
authority, queue class 2, not repaid QG owed.

last30days (mvanhorn/last30days-skill, MIT verbatim
LICENSE at pinned commit
0de4243f96007bffd973bafda4424f7a43fe607f MIT License
Copyright (c) 2026 Matt Van Horn; SKILL.md version
5.1.2 license MIT): pinned recent-research preset
0de4243f9600, status entry last30days-check only; not
bundled, src zero import. SBOM winner batch 35
division: proven whole in Actions POC (216 skill
files, 147 lib modules, 18 references, --mock
research run offline schema 1.4 window 30, no browser
cookies), research_value stays sole recent-signal
research admission authority, no bulk skill import,
no source login, queue class 2, not repaid QG owed.

leaflet (Leaflet/Leaflet, BSD-2-Clause verbatim npm
tarball LICENSE BSD 2-Clause License, Copyright (c)
2010-2023 Volodymyr Agafonkin, Copyright (c)
2010-2011 CloudMade; OpenStreetMap tile service never
taken): pinned map preset 1.9.4, status entry
leaflet-check only; not bundled, src zero import.
SBOM winner batch 35 division: proven whole in
Actions POC (jsdom map/marker/GeoJSON/bounds/
EPSG3857/distance, tile URL template without
fetching), locked workbench stays sole shipped UI
authority, geojson_summary stays sole GeoJSON
authority, geo_distance stays sole geodesic
authority, queue class 2, not repaid QG owed.

loguru (Delgan/loguru, MIT verbatim wheel LICENSE
MIT License Copyright (c) 2017; wheel sha256 pinned):
pinned logging preset 0.8.0, status entry loguru-check
only; not bundled, src zero import. SBOM winner batch
36 division: proven whole in Actions POC (serialize
JSON sink, bind extra, level filtering, file rotation
+ retention, exception capture), structlog stays sole
structured-logging authority, log_value stays sole
log-shape judgement, queue class 2, not repaid QG owed.

mermaid (mermaid-js/mermaid, MIT verbatim npm tarball
LICENSE The MIT License (MIT) Copyright (c) 2014 -
2026 Knut Sveidqvist; hosted Mermaid Chart never
taken): pinned diagram preset 13.0.0, status entry
mermaid-check only; not bundled, src zero import.
SBOM winner batch 36 division: proven whole in Actions
POC (jsdom parse flowchart + sequence, detectType,
render SVG, invalid parse rejects), locked workbench
stays sole shipped UI authority, render_value stays
sole design-component judgement, queue class 2, not
repaid QG owed.

miniskydive (MiG-NJU/MiniSkydive, Apache-2.0 verbatim
LICENSE Apache License Version 2.0 January 2004 at
pinned commit d1420dc022ccee2074): pinned
desktop-agent preset 0.2.1, status entry
miniskydive-check only; not bundled, src zero
import. SBOM winner batch 37 division: proven whole
in Actions POC (306 files at pin, 36 src modules
AST-compiled, official action parser parse-only, no
desktop action executed), screen_value stays sole
frame-send judgement authority, approval gate stays
sole execution authority, queue class 2, not repaid
QG owed.

obsidian-skills (obsidianmd/obsidian-skills, MIT
verbatim LICENSE MIT License Copyright (c) 2026
Steph Ango (@kepano) at pinned commit
43d0e1faa2c671b07264; proprietary Obsidian app and
paid Sync/Publish never taken): pinned skills
preset 1.2.4, status entry obsidian-skills-check
only; not bundled, src zero import. SBOM winner
batch 37 division: proven whole in Actions POC (30
files at pin, 7 skills frontmatter, plugin and
marketplace manifests, no vault touched), note_value
stays sole vault write admission authority, skill
catalogue stays sole shipped skill authority, queue
class 2, not repaid QG owed.

open-code-review (alibaba/open-code-review, Apache-2.0
verbatim LICENSE Apache License Version 2.0 January
2004 at pinned commit 1781368811e4f3f99): pinned
code-review preset 1.15.7, status entry
open-code-review-check only; not bundled, src zero
import. SBOM winner batch 38 division: proven whole
in Actions POC (1530 files at pin, 658 Go files,
official Node launcher/version tests, no LLM/review/
outbound run), agent_value judged_code_review_run
stays sole review admission authority, approval gate
stays sole outbound authority, queue class 2, not
repaid QG owed.

pansalegrand (PansaLegrand/open-source-skydive,
Apache-2.0 verbatim LICENSE Apache License Version
2.0 January 2004 plus NOTICE Copyright 2026 Open
Source Skydive contributors at pinned commit
13652944c9f6f952f): pinned desktop-agent preset
0.7.3-dev.14, status entry pansalegrand-check only;
not bundled, src zero import. SBOM winner batch 38
division: proven whole in Actions POC (462 files at
pin, 220 Rust files, official Node gate/align tests
17 pass, no desktop action executed), approval gate
stays sole execution authority, screen_value/
interrupt stays sole frame/interrupt judgement,
queue class 2, not repaid QG owed.

pendulum (sdispater/pendulum, MIT verbatim wheel
LICENSE Copyright (c) 2015 Sebastien Eustace,
wheel sha256 pinned in batch 39 POC): pinned
datetime preset 3.3.0, status entry pendulum-check
only; not bundled, src zero import. SBOM winner
batch 39 division: proven whole in Actions POC
(timezone-aware construct, UTC convert, ISO parse,
duration/diff arithmetic, invalid parse rejects),
shipped date_parse/iso_time (python-dateutil) stays
sole date/ISO parsing authority, queue class 2,
not repaid QG owed.

pyinstrument (joerick/pyinstrument, BSD-3-Clause
verbatim wheel LICENSE Copyright (c) 2014-2020,
Joe Rickerby and contributors, wheel sha256 pinned
in batch 39 POC): pinned profiler preset 5.1.4,
status entry pyinstrument-check only; not bundled,
src zero import. SBOM winner batch 39 division:
proven whole in Actions POC (Profiler over busy
function, text report with Samples, HTML report),
shipped performance/observability gates stay sole
performance judgement authority, queue class 2,
not repaid QG owed.

textual (Textualize/textual, MIT verbatim wheel
licenses/LICENSE MIT License Copyright (c) 2021
Will McGugan, wheel sha256 pinned in batch 40 POC):
pinned TUI preset 8.2.8, status entry textual-check
only; not bundled, src zero import. SBOM winner
batch 40 division: proven whole in Actions POC
(headless App compose Label+Button, run_test pilot
click, count/label update), shipped workbench stays
sole shipped UI authority and terminal_value stays
sole terminal judgement authority, queue class 2,
not repaid QG owed.

watchdog (gorakhargosh/watchdog, Apache-2.0 verbatim
wheel licenses/LICENSE Apache License Version 2.0,
January 2004 plus licenses/COPYING copyright lines,
wheel sha256 pinned in batch 40 POC): pinned
filesystem-watch preset 7.1.1, status entry
watchdog-check only; not bundled, src zero import.
SBOM winner batch 40 division: proven whole in
Actions POC (PollingObserver schedule/start,
created+modified temp-file events, stop/join clean),
shipped watch_value stays sole watchdog/monitor
shape judgement authority, queue class 2, not
repaid QG owed.

xmltodict (martinblech/xmltodict, MIT verbatim wheel
licenses/LICENSE Copyright (C) 2012 Martin Blech and
individual contributors plus Permission is hereby
granted, free of charge, wheel sha256 pinned in
batch 41 POC): pinned xml-dict preset 1.1.1, status
entry xmltodict-check only; not bundled, src zero
import. SBOM winner batch 41 division: proven whole
in Actions POC (parse attributes/repeated elements,
unparse round-trip, force_list, malformed rejected),
shipped xml_parse stays sole shipped XML parsing
authority, queue class 2, not repaid QG owed.

stitch-skills (google-labs-code/stitch-skills,
Apache-2.0 verbatim LICENSE Apache License Version
2.0, January 2004 at pinned commit 5f0a59a4):
pinned design-skills preset 1.0.0, status entry
stitch-skills-check only; not bundled, src zero
import. SBOM winner batch 41 division: proven whole
in Actions POC (111 files, 16 skills frontmatter,
3 plugin manifests, marketplace manifest), hosted
Stitch MCP/API key never taken, shipped skill
catalogue stays sole shipped skill authority and
approval gate stays sole outbound authority, queue
class 2, not repaid QG owed.

security-audit-skill (cloudflare/security-audit-skill,
MIT verbatim LICENSE MIT License Copyright (c)
2025-2026 Cloudflare, Inc. plus Permission is hereby
granted, free of charge at pinned commit ff8913ca):
pinned security-audit preset, status entry
security-audit-skill-check only; not bundled, src zero
import. SBOM winner batch 42 division: proven whole
in Actions POC (637 files, 85 skill files, SKILL.md
frontmatter, official validator tests 144 pass), no
audit/model run, shipped skill catalogue stays sole
shipped skill authority, security_evidence_value stays
sole evidence-shape authority and approval gate stays
sole outbound authority, queue class 2, not repaid
QG owed.

uptime-kuma (louislam/uptime-kuma, MIT verbatim
LICENSE MIT License Copyright (c) 2021 Louis Lam plus
Permission is hereby granted, free of charge at
pinned commit 5cd15a39): pinned uptime-monitor preset
2.5.14, status entry uptime-kuma-check only; not
bundled, src zero import. SBOM winner batch 42
division: proven whole in Actions POC (805 files, 109
notification-provider modules, official
monitor-conditions tests 21 pass), no
server/monitor/notification, shipped
monitor_value/health_value stay sole monitor/health
judgement authorities and approval gate stays sole
outbound authority, queue class 2, not repaid QG owed.

Ruff (astral-sh/ruff, MIT, Copyright (c) 2022 Charles
Marsh, 0.17.4 uv.lock dev pin): optional dev-time Python
linter/formatter part preset, status entry only; not
bundled or redistributed, lint/format stays off in the
product, installing and any run need Hughes approval.
SBOM winner batch 14 division: ruff is the Python
lint/format authority ([tool.ruff] single config);
whole official check/fix/format/rule usage proven in
Actions POC on temp fixtures.

uv (astral-sh/uv, MIT OR Apache-2.0, Copyright (c)
2025-2026 Astral Software Inc., Copyright (c) 2026
OpenAI, 0.14.0 wheel LICENSE-MIT/LICENSE-APACHE verbatim;
old Apache-2.0-only registration corrected batch 17):
Python package/project authority for the lock surface
(uv.lock, hash-pinned CI install), status entry only in
product; not bundled or redistributed. SBOM winner
batch 17 division - whole official init/lock/sync/run/
pip-list/compile POC in Actions on temp fixtures, pip
stays hash-pinned CI installer not a second resolver,
zero deletion honest, not repaid, QG owed.

vite (vitejs/vite, MIT, Copyright (c) 2019-present,
VoidZero Inc. and Vite contributors, 5.4.21 npm tarball
LICENSE.md verbatim, bundled-dependency licences noted
in tarball): frontend build authority, pinned
devDependency (package.json ^5.4.10, package-lock
5.4.21, every frontend build:* script), status entry
only in product; not bundled or redistributed. SBOM
winner batch 17 division - whole official build POC in
Actions on temp fixtures, rolldown stays
proven-not-switched, zero deletion honest, not repaid,
QG owed.

oxc (oxc-project/oxc, MIT, Copyright (c) 2024-present
VoidZero Inc. & Contributors, Copyright (c) 2023 Boshen,
oxlint 1.100.0): optional dev-time JavaScript/TypeScript
linter part preset, status entry only; not bundled or
redistributed. SBOM winner batch 15 division - proven
whole in Actions POC, not a second repo gate this batch,
biome stays the frontend lint/format authority until a
QG/Hughes gate ruling; not repaid, QG owed.

esbuild (evanw/esbuild, MIT,
Copyright (c) 2020 Evan Wallace, 0.28.2): vite minifier
authority, pinned
devDependency (vite configs minify: "esbuild"), status
entry only in product; not bundled or redistributed.
SBOM winner batch 16 division - whole official
bundle/minify/transform POC in Actions on temp fixtures,
vite stays frontend build authority, zero deletion
honest, not repaid, QG owed.

rolldown (rolldown/rolldown, MIT, Copyright (c)
2024-present VoidZero Inc. & Contributors, 1.6.0,
THIRD-PARTY-LICENSE in npm tarball): optional dev-time
JavaScript/TypeScript bundler part preset, status entry
only; not bundled or redistributed. SBOM winner batch 16
division - proven whole in Actions POC, not a second
bundler authority this batch, vite stays the frontend
build authority until a QG/Hughes switch ruling; not
repaid, QG owed.

OR-Tools (google/or-tools, Apache-2.0, upstream LICENSE
verbatim): optional dev-time optimization part preset
(CP-SAT/routing/scheduling), status entry only; not
bundled, installed or redistributed (wheel about 30MB
plus pandas/numpy/protobuf), installing and solver runs
need Hughes approval.
SBOM winner batch 24 division: ortools 9.15.6755 proven
whole in Actions POC (hash-pinned wheel closure, CP-SAT
OPTIMAL + GLOP linear cross-check, optimum agreed with
deno/node brute force), pinned preset only -- not a
runtime dependency, src zero ortools import, no solver
authority created, wiring needs a QG/Hughes ruling;
status entry ortools-check only, not repaid QG owed.

Biome (biomejs/biome, MIT OR Apache-2.0, Copyright (c)
2023 Biome Developers and Contributors, @biomejs/biome
2.6.12): frontend lint/format authority, pinned
devDependency (frontend/biome.json single config,
lint:biome script), status entry only in product; not
bundled or redistributed (platform binary about 86MB).
SBOM winner batch 15 division - whole official
check/format POC in Actions on temp fixtures, zero
deletion honest, not repaid, QG owed.

ty (astral-sh/ty, MIT, Copyright (c) 2025 Astral
Software Inc., 1.5.0): optional dev-time Python type
checker part preset, status entry only; not bundled or
redistributed (wheel about 18MB), installing and
type-check runs need Hughes approval. SBOM winner
batch 14 division: ty proven whole in Actions POC but
not a second repo gate this batch; mypy stays the
tools-verify type probe until a QG/Hughes ruling
switches the gate.

vLLM (vllm-project/vllm, Apache-2.0): optional dev-time
local LLM serving engine part preset, status entry only;
not bundled, installed or redistributed (wheel about
217MB), installing and model serving runs need Hughes
approval.

Ollama (ollama/ollama, MIT): optional dev-time local LLM
runner part preset, status entry only; not bundled,
installed or redistributed (linux asset about 1.76GB),
installing and model runs need Hughes approval. SBOM
winner batch 22 division: official v0.40.26 binary
(Copyright (c) Ollama, LICENSE verbatim) proven whole in
Actions POC (serve/pull/generate, tiny smollm:135m
SmolLM-135M Apache-2.0 weights CI-only, never bundled);
shipped provider layer stays sole model authority.

llama.cpp (ggml-org/llama.cpp, MIT): optional dev-time
local LLM inference engine part preset, status entry
only; not bundled, installed or redistributed (repo
about 571MB), installing and model runs need Hughes
approval. SBOM winner batch 22 division: official b13895
ubuntu-x64 binary (Copyright (c) 2023-2026 The ggml
authors, LICENSE verbatim) proven whole in Actions POC
(llama-server completing from the same sha256-pinned GGUF
blob ollama pulled); llama-cpp-python stays the optional
local-model extra, no second model authority.

ComfyUI (comfyanonymous/ComfyUI, GPL-3.0 restricted, no
code taken): optional dev-time node graph image/video
generation part preset, status entry only; not bundled,
installed or redistributed (repo about 113MB), design
only with permissive alternatives preferred, installing
and generation runs need Hughes approval.

OpenMausBot (milind-soni/OpenMausBot, Apache-2.0 core;
enterprise/ under a separate enterprise licence, never
taken): optional dev-time whole-machine Grok Bot
alternative preset, status entry only; not bundled,
installed or redistributed (its own bots/model/virtual
machine would be a second authority, repository about
1.28GB), learn design and extract parts only, running
needs Hughes approval.

HyperFrames parsers (@hyperframes/parsers 0.10.83, Apache-2.0,
HeyGen): optional composition HTML validator invoked via node
when installed, pinned; full CLI/render (puppeteer) not bundled
or redistributed, validation only.

CC Switch (farion1231/cc-switch, MIT, Copyright (c) 2025 Jason
Young): one MCP preset entry (context7) adapted from its
src/config/mcpPresets.ts into src/mcp_client/presets.py; the
desktop app itself is not bundled or redistributed. Context7
MCP (@upstash/context7-mcp 4.9.22, MIT, Copyright (c) 2021
Upstash, Inc.): optional MCP preset pinned and invoked via
npx on the user's own machine when the owner adds and enables
it; not bundled or redistributed. CodeGraph
(@colbymchenry/codegraph 1.6.7, MIT per package.json; the npm
tarball ships no LICENSE file): ran whole on a fixture in
batch 11 as code-graph choose-one evidence only, lost to
graphify, not installed, not bundled or redistributed.

Microsoft MarkItDown MCP (markitdown-mcp, MIT), Excel MCP Server
(haris-musa/excel-mcp-server, MIT), DuckDuckGo MCP Server
(nickclyde/duckduckgo-mcp-server, MIT): optional MCP presets
invoked via uvx on the user's own machine when the owner adds
and enables them; not bundled or redistributed.

arXiv MCP Server (blazickjp/arxiv-mcp-server, Apache License 2.0),
Wikipedia MCP Server (wikipedia-mcp, MIT), Calculator MCP Server
(githejie/mcp-server-calculator, MIT): optional MCP presets
invoked via uvx on the user's own machine when the owner adds
and enables them; not bundled or redistributed.

qrcode (BSD-3-Clause, Copyright (c) 2011-2024 Lincoln Loop and
contributors): QR PNG rendering for the qr batch job
(`src/documents/qr_job.py`), used unmodified as a library;
declared in pyproject.toml.

glom (BSD-3-Clause, Copyright (c) 2018, Mahmoud Hashemi):
nested-data path extraction for `src/common/nested_extract.py`,
used unmodified as a library; declared in pyproject.toml.

pint (BSD-3-Clause, Copyright (c) 2012 by Hernan E. Grecco and
contributors): physical-unit conversion for
`src/common/unit_convert.py`, used unmodified as a library;
declared in pyproject.toml.

deepdiff (MIT, Copyright (c) 2014 - 2026 Sep Dehpour (Seperman) and contributors): structural diff of nested data for
`src/common/data_diff.py`, used unmodified as a library;
declared in pyproject.toml.

astral (Apache-2.0, Copyright Simon Kennedy and contributors):
sun/moon position calculations for `src/common/sun_times.py`,
used unmodified as a library; declared in pyproject.toml.

zstandard (BSD-3-Clause, Copyright (c) 2016, Gregory Szorc):
zstd frame compression for `src/common/zstd_compress.py`,
used unmodified as a library; declared in pyproject.toml.

msgpack (Apache-2.0, Copyright (C) 2008-2011 INADA Naoki):
MessagePack binary serialization for `src/common/msgpack_codec.py`,
used unmodified as a library; declared in pyproject.toml.

xxhash (BSD-2-Clause, Copyright (c) 2014-2026, Yue Du):
fast non-cryptographic hashing for `src/common/fast_hash.py`,
used unmodified as a library; declared in pyproject.toml.

striprtf (BSD-3-Clause, Copyright (c) 2018, Joshy Cyriac):
RTF to plain text conversion for `src/common/rtf_text.py`,
used unmodified as a library; declared in pyproject.toml.

jsonpatch (BSD-3-Clause, Copyright (c) 2011 Stefan Kögl):
RFC 6902 JSON Patch make/apply for `src/common/json_patch.py`,
used unmodified as a library; declared in pyproject.toml.

distro (Apache-2.0, Copyright 2015-2023 Nir Soffer and contributors):
Linux distribution identification for `src/common/os_distro.py`,
used unmodified as a library; declared in pyproject.toml.

email-validator (Unlicense): email syntax validation for
`src/common/email_check.py`, used unmodified as a library;
declared in pyproject.toml.

jmespath (MIT, Copyright (c) 2013 Amazon.com, Inc. or its affiliates):
JMESPath JSON querying for `src/common/json_query.py`,
used unmodified as a library; declared in pyproject.toml.

jellyfish (MIT, Copyright (c) 2015 James Turk):
Phonetic encoding for `src/common/phonetic_code.py`,
used unmodified as a library; declared in pyproject.toml.

tldextract (BSD-3-Clause, Copyright (c) 2013-2026 John Kurkowski):
Public-suffix domain splitting for `src/common/domain_suffix.py`,
used unmodified as a library; declared in pyproject.toml.

cbor2 (MIT, Copyright (c) 2016 Alex Grönholm):
CBOR binary serialization for `src/common/cbor_codec.py`,
used unmodified as a library; declared in pyproject.toml.

dnspython (ISC, Copyright (C) Dnspython Contributors):
DNS name and record-type parsing for `src/common/dns_name.py`,
used unmodified as a library; declared in pyproject.toml.

base58 (MIT, Copyright (c) 2015 David Keijser):
Base58 encoding/decoding for `src/common/base58_codec.py`,
used unmodified as a library; declared in pyproject.toml.

sqids (MIT, Copyright (c) 2023-present Sqids maintainers):
Short ID generation from numbers for `src/common/short_id.py`,
used unmodified as a library; declared in pyproject.toml.

python-ulid (MIT, Copyright (c) 2017 Martin Domke):
Time-sortable ULID generation/parsing for
`src/common/sortable_id.py`, used unmodified as a library;
declared in pyproject.toml.

uniseg (MIT, Copyright (c) 2013-2024 Masaaki Shibata):
Grapheme-cluster segmentation for `src/common/grapheme_text.py`,
used unmodified as a library; declared in pyproject.toml.

py3langid (BSD-3-Clause, Modifications Copyright (c) 2021 Adrien
Barbaresi; Original code Copyright (c) 2011 Marco Lui):
Text language identification for `src/common/language_detect.py`,
used unmodified as a library; declared in pyproject.toml.

emoji (BSD-3-Clause, Copyright (c) 2014-2026 Taehoon Kim,
Kevin Wurster):
Emoji sequence identification and shortcode conversion for
`src/common/emoji_text.py`, used unmodified as a library;
declared in pyproject.toml.

jaconv (MIT, Copyright (c) 2014 Yukino Ikegami):
Japanese kana conversion for `src/common/kana_text.py`,
used unmodified as a library; declared in pyproject.toml.

lxml (BSD-3-Clause, Copyright (c) 2004 Infrae):
Hardened XML parsing for `src/common/xml_parse.py` and HTML text
extraction for `src/common/html_text.py`, used unmodified as a
library; declared in pyproject.toml.

croniter (MIT, Copyright (c) 2010-2025 the croniter authors):
Cron validity/matching/next-fire computation for
`src/tasks/routines.py` and `src/common/cron_next.py`, used
unmodified as a library; declared in pyproject.toml.

cron-descriptor (MIT, Copyright (c) 2016 Adam Schubert):
Cron expression human-readable description for
`src/common/cron_describe.py`, used unmodified as a library;
declared in pyproject.toml.

pygments (BSD-2-Clause, Copyright (c) 2006-2022 by the
respective authors):
Code syntax-highlight tokenisation for
`src/common/code_highlight.py`, used unmodified as a library;
declared in pyproject.toml.

geographiclib (MIT, Copyright (c) 2012-2025, Charles Karney):
WGS84 geodesic distance/bearing/destination for
`src/common/geo_distance.py`, used unmodified as a library;
declared in pyproject.toml.

networkx (BSD-3-Clause, Copyright (c) 2004-2026, NetworkX
Developers): Graph shortest path / topological order /
connected components for `src/common/graph_algo.py`, used
unmodified as a library; declared in pyproject.toml.

tinycss2 (BSD-3-Clause, Copyright (c) 2013-2020, Simon Sapin
and contributors): CSS stylesheet / declaration parsing for
`src/common/css_parse.py`, used unmodified as a library;
declared in pyproject.toml.

lz4 (BSD-3-Clause, Copyright (c) 2012-2013, Steeve Morin):
LZ4 frame compression for `src/common/lz4_compress.py`, used
unmodified as a library; declared in pyproject.toml.

brotli (MIT, Copyright (c) 2009, 2010, 2013-2016 by the Brotli
Authors): Brotli compression for `src/common/brotli_compress.py`,
used unmodified as a library; declared in pyproject.toml.

python-snappy (BSD-3-Clause, Copyright (c) 2011-2017, Andres
Moreira): Snappy raw-block compression for
`src/common/snappy_compress.py`, used unmodified as a library;
declared in pyproject.toml.

utm (MIT, Copyright (c) 2012-2017 Tobias Bieniek): UTM/WGS84
coordinate conversion for `src/common/utm_convert.py`, used
unmodified as a library; declared in pyproject.toml. SBOM
winner batch 43: 0.9.0 proven whole in Actions POC (wheel
sha256 76759228 pinned, 51R/56H round-trip, zone helpers,
out-of-range rejected), status entry utm-check only, status
exit imports nothing; utm_convert stays sole shipped UTM
authority and geo_distance sole geodesic authority, queue
class 2, not repaid QG owed.

hijridate (MIT, Copyright (c) Mohammed Alshehri): Hijri
(Umm al-Qura) / Gregorian date conversion for
`src/common/hijri_calendar.py`, used unmodified as a library;
declared in pyproject.toml.

fontTools (MIT, Copyright (c) 2017 Just van Rossum): font file
metadata parsing for `src/common/font_info.py`, used unmodified
as a library; declared in pyproject.toml.

sqlparse (BSD-3-Clause, Copyright (c) 2016, Andi Albrecht): SQL
text splitting/classification summary for
`src/common/sql_summary.py`, used unmodified as a library;
declared in pyproject.toml.

langcodes (MIT, Copyright (C) 2021 Robyn Speer): BCP 47
language-tag parsing/standardization for
`src/common/language_tag.py`, used unmodified as a library;
declared in pyproject.toml.

webcolors (BSD-3-Clause, Copyright (c) James Bennett, and
contributors): CSS/HTML color name/hex/RGB conversion for
`src/common/css_color.py`, used unmodified as a library;
declared in pyproject.toml. SBOM winner batch 43: 26.12.1
proven whole in Actions POC (wheel sha256 ebe6cfbd pinned,
name/hex/RGB/percent, CSS4 names 148, unknown rejected),
status entry webcolors-check only, status exit imports
nothing; css_color stays sole shipped CSS color authority,
css_parse sole stylesheet parsing authority and render_value
sole render judgement authority, queue class 2, not repaid
QG owed.

snowballstemmer (BSD-3-Clause, Copyright (c) 2001, Dr Martin Porter;
Copyright (c) 2004,2005, Richard Boulton; Copyright (c) 2013,
Yoshiki Shibukawa; Copyright (c) 2006-2025, Olly Betts): Snowball
word stemming for `src/common/word_stem.py`, used unmodified as a
library; declared in pyproject.toml.

filetype (MIT, Copyright (c) 2016 Tomas Aparicio): magic-byte
file-type detection for `src/common/file_sniff.py`, used
unmodified as a library; declared in pyproject.toml.

python-barcode (MIT, Copyright (c) 2017-2023 Hugo Osvaldo
Barrera et al; Copyright (c) 2010-2013 Thorsten Weimann):
barcode generation for `src/common/barcode_generate.py`, used
unmodified as a library; declared in pyproject.toml.

bibtexparser (MIT, Copyright (c) 2021 Michael Weiss): BibTeX parsing
for `src/documents/bib_job.py`, used unmodified as a library;
declared in pyproject.toml.

rispy (MIT, Copyright (c) 2024 rispy authors): RIS citation parsing
for `src/documents/ris_job.py`, used unmodified as a library;
declared in pyproject.toml.

nbformat (BSD-3-Clause, Copyright (c) 2001-2015 IPython Development
Team; Copyright (c) 2015- Jupyter Development Team): Jupyter
notebook parsing/validation for `src/documents/ipynb_job.py`, used
unmodified as a library; declared in pyproject.toml.

unidiff (MIT, Copyright (c) 2013 Matias Bordese): unified diff
parsing for `src/documents/patch_job.py`, used unmodified as a
library; declared in pyproject.toml.

python-hosts (MIT, Copyright (c) 2016-2023 Jon Hadfield): hosts
file parsing for `src/documents/hosts_job.py`, used unmodified as
a library; declared in pyproject.toml.

pylatexenc (MIT, Copyright (c) 2016 Philippe Faist): LaTeX parsing
for `src/documents/tex_job.py`, used unmodified as a library;
ruamel.yaml (MIT, Copyright (c) 2014-2026 Anthon van der Neut,
Ruamel bvba): round-trip YAML config editing for
`src/common/yaml_edit.py`, used unmodified as a library;
jieba (MIT, Copyright (c) 2013 Sun Junyi): Chinese word
segmentation for `src/common/zh_segment.py`, used unmodified
as a library;
wcwidth (MIT, Copyright (c) 2014 Jeff Quast): terminal display
width for `src/common/display_width.py`, used unmodified as a
library;
immutabledict (MIT, Copyright (c) 2020 Corentin Garcia):
hashable frozen mapping for `src/common/frozen_mapping.py`,
used unmodified as a library;
ordered-set (MIT, Copyright (c) 2012-2022 Elia Robyn Lake):
order-preserving unique for `src/common/ordered_unique.py`,
used unmodified as a library;
declared in pyproject.toml.
jsonlines (BSD-3-Clause, Copyright (c) 2016 wouter bolsterlee):
JSON Lines codec for `src/common/jsonl_codec.py`,
used unmodified as a library;
declared in pyproject.toml.
vulture (MIT, Copyright (c) 2012-2020 Jendrik Seipp):
dead-code scan for `src/common/dead_code_scan.py`,
used unmodified as a library;
declared in pyproject.toml.

orgparse (BSD-2-Clause, Copyright (c) 2012, Takafumi Arakaki): Org-mode
parsing for `src/documents/org_job.py`, used unmodified as a library;
declared in pyproject.toml.

mwparserfromhell (MIT, Copyright (C) 2012-2025 Ben Kurtovic):
MediaWiki wikitext parsing for `src/documents/mediawiki_job.py`, used
unmodified as a library; declared in pyproject.toml.

textile (BSD-3-Clause): Textile markup parsing for
`src/documents/textile_job.py`, used unmodified as a library;
declared in pyproject.toml.

fountain-parser (MIT, Copyright (c) 2026 Prevue Studios, Inc.):
Fountain screenplay parsing for `src/documents/fountain_job.py`,
used unmodified as a library; declared in pyproject.toml.

gedcom7 (MIT, Copyright (c) 2022 David Straub):
GEDCOM genealogy parsing for `src/documents/ged_job.py`,
used unmodified as a library; declared in pyproject.toml.

pygltflib (MIT, Copyright (c) 2018 Luke Miller):
glTF parsing for `src/documents/gltf_job.py`, used unmodified as a
library; declared in pyproject.toml.

numpy (BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0):
numeric computing and cosine similarity for `src/common/cosine.py`,
used unmodified as a library; declared in pyproject.toml.

wcmatch (MIT, Copyright (c) 2018 - 2026 Isaac Muse):
Protected-path glob matching for `src/common/path_glob.py`,
used unmodified as a library; declared in pyproject.toml.

numpy-stl (BSD-3-Clause, Copyright (c) 2016 Rick van Hattem):
STL mesh parsing for `src/documents/stl_job.py`, used unmodified as
a library; declared in pyproject.toml.

docutils (public domain / BSD-0-Clause, David Goodger and
contributors): reStructuredText parsing for
`src/documents/rst_job.py`, used unmodified as a library;
declared in pyproject.toml.

biopython (Biopython License Agreement, The Biopython
Contributors): MEDLINE parsing for `src/documents/nbib_job.py`,
used unmodified as a library; declared in pyproject.toml.

diskcache (Apache-2.0, Copyright 2016-2022 Grant Jenks):
persistent disk cache for `src/common/disk_cache.py`,
used unmodified as a library; declared in pyproject.toml.

h11 (MIT, Copyright (c) 2016-2020 Nathaniel J. Smith):
HTTP/1.1 framing for `src/common/http11_framing.py`,
used unmodified as a library; declared in pyproject.toml.

radon (MIT, Copyright (c) 2012-2017 Michele Lacchia):
cyclomatic complexity for `src/common/code_complexity.py`,
used unmodified as a library; declared in pyproject.toml.

torrent-parser (MIT, Copyright (c) 2017 - 2018 7sDream): torrent
bencode parsing for `src/documents/torrent_job.py`, used unmodified
as a library; declared in pyproject.toml.

lark (MIT, Copyright 2017 Erez Shinan):
EBNF grammar parsing for `src/common/grammar_parse.py`,
used unmodified as a library; declared in pyproject.toml.

gemtext (MIT, Copyright 2026 Dave Pearson): Gemtext parsing for
`src/documents/gemtext_job.py`, used unmodified as a library;
declared in pyproject.toml.
semver (BSD-3-Clause, Copyright 2013 Konstantine Rybnikov):
SemVer 2.0.0 parsing/comparison for `src/common/semver_compare.py`,
used unmodified as a library; declared in pyproject.toml.
sqlglot (MIT, Copyright 2026 Toby Mao): SQL dialect transpilation
for `src/common/sql_transpile.py`, used unmodified as a library;
declared in pyproject.toml.

sympy (BSD-3-Clause, Copyright 2006-2023 SymPy Development Team):
exact polynomial solving/factoring for
`src/common/symbolic_math.py`, used unmodified as a library;
declared in pyproject.toml.
creoleparser (MIT, Copyright Stephen Day): WikiCreole parsing for
`src/documents/creole_job.py`, used unmodified as a library;
declared in pyproject.toml. Its transitive dependencies Genshi
(BSD, Copyright 2006-2010 Edgewall Software) and six (MIT,
Copyright 2010-2024 Benjamin Peterson) are used unmodified.


cn2an (MIT, Copyright (c) 2017 Ailln): Chinese numeral and RMB
amount-in-words conversion for `src/common/chinese_numerals.py`,
used unmodified as a library; declared in pyproject.toml.
proces (MIT, Copyright (c) 2021 Ailln): cn2an transitive
dependency, used unmodified as a library.
opencc-python-reimplemented (Apache-2.0): Simplified/Traditional
Chinese conversion for `src/common/chinese_script.py`, used
unmodified as a library; declared in pyproject.toml.
openlocationcode (Apache-2.0): Plus Code encode/decode for
`src/common/plus_code.py`, used unmodified as a library;
declared in pyproject.toml.
all2md (MIT, Copyright (c) 2025 Tom Villani, Ph.D.): AsciiDoc parsing for
`src/documents/adoc_job.py`, used unmodified as a library;
declared in pyproject.toml. Its transitive dependencies mistune
(BSD-3-Clause, Copyright (c) 2014 Hsiaoming Yang) and tomli-w
(MIT) are used unmodified.
borax (MIT, Copyright (c) 2015-2025 kinegratii): Chinese lunar
calendar conversion for `src/common/lunar_calendar.py`, used
unmodified as a library; declared in pyproject.toml.
tinyobjloader (MIT AND ISC, Copyright (c) 2012-Present Syoyo
Fujita and many contributors; earcut ISC Copyright (c) 2015
Mapbox): Wavefront OBJ parsing for `src/documents/obj_job.py`,
used unmodified as a library; declared in pyproject.toml.
pangu (MIT, Copyright (c) 2013 Vinta): CJK/Latin text spacing
for `src/common/cjk_spacing.py`, used unmodified as a library;
declared in pyproject.toml.
id-validator (MIT, Copyright (c) 金小龙(jxlwqq)): China resident
ID validation for `src/common/china_id.py`, used unmodified as a
library; declared in pyproject.toml.
bibliography-io (MIT, Copyright (c) 2026 Gerit Wagner and Julian
Prester): EndNote tagged parsing for `src/documents/enw_job.py`,
used unmodified as a library; declared in pyproject.toml.
chinese-calendar (MIT, Copyright (c) 2017 Lirian Su): China
statutory workday/调休 calendar for `src/common/china_workday.py`,
used unmodified as a library; declared in pyproject.toml.
pygments-step (MIT, Copyright (c) 2026 AECVerge): STEP Part 21
lexing for `src/documents/step_job.py`, used unmodified as a
library; declared in pyproject.toml.
json5 (Apache-2.0, Copyright Dirk Pranke and contributors): JSON5
config parsing for `src/common/json5_parse.py`, used unmodified
as a library; declared in pyproject.toml.
price-parser (BSD-3-Clause, Copyright (c) Scrapinghub): raw-text
price extraction for `src/common/price_extract.py`, used unmodified
as a library; declared in pyproject.toml.
dateparser (BSD-3-Clause, Copyright (c) 2014 Scrapinghub):
natural-language date parsing for `src/common/date_natural.py`, used
unmodified as a library; declared in pyproject.toml.
CurrencyConverter (Apache-2.0, Alex Prengere): ECB historical
currency conversion for `src/common/currency_convert.py`, used
unmodified as a library; declared in pyproject.toml.
jinja2 (BSD-3-Clause, Copyright 2007 Pallets): sandboxed
text-template rendering for `src/common/template_render.py`, used
unmodified as a library; declared in pyproject.toml.
htmldate (Apache-2.0, Adrien Barbaresi): webpage publication-date
extraction for `src/common/html_date.py`, used unmodified as a
library; declared in pyproject.toml.
e2b (MIT, Python SDK 2.68.1; upstream repo Apache-2.0): cloud
sandbox status for `src/common/e2b_sandbox.py`, used unmodified as a
library; declared in pyproject.toml.
langfuse (MIT, Copyright (c) 2022 Finto Technologies, Python SDK
5.4.0, wheel licenses/LICENSE verbatim): LLM observability status
for `src/common/langfuse_status.py`, entry langfuse-check, used
unmodified as a library; server and ee/ enterprise code not
taken; declared in pyproject.toml.
SBOM winner batch 6 (2027-01-01) exercises the SDK whole official
usage in CI only; Prometheus server (Apache-2.0, v2.53.3 digest
pin) is likewise a CI fixture only, not bundled or shipped.
SBOM winner batch 19 division - langfuse stays LLM observability
SDK authority (OTel sole tracing authority), whole official
span/generation/score POC in Actions cross-checked against the
langgraph graph total, zero deletion honest, not repaid, QG owed.

langgraph (MIT, Copyright (c) 2024 LangChain, Inc., 1.3.6, wheel
licenses/LICENSE verbatim): pinned preset only, status single
exit `src/common/langgraph_status.py`, entry langgraph-check;
not a direct runtime dependency, not bundled by default, B-15
shadow loop stays deleted and src/ keeps zero langgraph imports,
Jarvis agent loop stays runtime authority. SBOM winner batch 19
division - whole official StateGraph/checkpoint/interrupt POC in
Actions only, switching the agent loop NOT_VERIFIED pending
QG/Hughes ruling, zero deletion honest, not repaid, QG owed.
pywhispercpp (MIT, Copyright (c) 2023 Abdeladim Sadiki, wheel
LICENSE verbatim, 1.5.3): whisper.cpp (MIT, Copyright (c)
2023-2026 The ggml authors, upstream LICENSE verbatim)/ggml
binding declared in the voice extra as the STT fallback behind
faster-whisper, status probe in
`src/common/whisper_cpp_status.py`, used unmodified as a library;
model weights not bundled; declared in pyproject.toml.
SBOM winner batch 25 division: pywhispercpp 1.5.3 proven whole
in Actions POC (sha256-pinned ggml-tiny.en model + official
jfk.wav sample transcribed in CI only), faster-whisper stays
sole shipped STT authority, whisper-cpp fallback only, no
second STT authority, not repaid QG owed.
livekit-api (Apache-2.0, 2.1.0) + livekit-protocol (Apache-2.0,
2.1.0) + types-protobuf (Apache-2.0): LiveKit room/token server
SDK declared in the voice extra, status probe in
`src/common/livekit_status.py`, used unmodified as libraries;
LiveKit agents framework not bundled; declared in pyproject.toml.
pymongo (Apache-2.0, 4.20.3): MongoDB connection-string parsing
for `src/common/mongo_uri.py`, used unmodified as a library;
declared in pyproject.toml.
asyncpg (Apache-2.0, 0.32.0): PostgreSQL DSN parsing for
`src/common/postgres_dsn.py`, used unmodified as a library;
declared in pyproject.toml.
altair (BSD-3-Clause, Copyright (c) 2015-2025 Vega-Altair
Developers, 6.4.0): Vega-Lite chart-spec generation for
`src/common/chart_spec.py`, used unmodified as a library;
declared in pyproject.toml. SBOM winner batch 13 division:
altair is the declarative spec authority only (ECharts stays
the tool-chart SSR renderer, uPlot the settings island,
chart.js lost face 6 uninstalled); clickable chart-spec
entry, whole official layered/transform usage proven in
Actions POC.
narwhals (MIT, Copyright (c) 2024 Marco Gorelli, 2.31.0):
altair transitive dependency, used unmodified as a library.
pika (BSD-3-Clause, Copyright (c) 2009-2021 Tony Garnock-Jones,
Gavin M. Roy, Pivotal Software, Inc and others, 1.5.2): AMQP URL
parsing for `src/common/amqp_url.py`, used unmodified as a
library; declared in pyproject.toml. SBOM winner batch 7
(2027-01-01) exercises the whole official client usage
(publisher confirms, exchange/queue/bind, publish/get/ack/nack)
in Actions against the MPL-2.0 RabbitMQ server official image
as an ephemeral digest-pinned fixture only -- server never
bundled or shipped.
kafka-python (Apache-2.0, 3.0.13): Kafka bootstrap parsing
for `src/common/kafka_bootstrap.py`, used unmodified as a
library; declared in pyproject.toml. SBOM winner batch 7
(2027-01-01) exercises the whole official client usage
(admin topics, producer, consumer poll/commit) in Actions
against the Apache-2.0 Apache Kafka official image as an
ephemeral digest-pinned fixture only.
nats-py (Apache-2.0, 2.17.0): NATS server URL parsing for
`src/common/nats_url.py`, used unmodified as a library;
declared in pyproject.toml. SBOM winner batch 5 (2027-01-01)
exercises the whole official client usage (pub/sub,
request/reply, JetStream) in Actions against the Apache-2.0
NATS server official image as an ephemeral fixture only.
faststream (Apache-2.0, 0.7.9, upstream LICENSE verbatim)
with fast-depends (MIT, Copyright (c) 2025 Pastukhov
Nikita, 3.1.0): typed message framework / AsyncAPI
generation for `src/common/faststream_spec.py`, entry
faststream-spec-check, used unmodified as a library;
declared in pyproject.toml. SBOM winner batch 20 division
- faststream stays typed messaging/AsyncAPI authority
(per-protocol clients and LocalScheduler + SQLite outbox
stay messaging truth), whole official typed
publish/subscribe + AsyncAPI POC in Actions cross-checked
against the temporal workflow total, zero deletion
honest, not repaid, QG owed.
minio (Apache-2.0, 7.2.20) with argon2-cffi (MIT, 25.1.0),
argon2-cffi-bindings (MIT, 26.2.0) and pycryptodome
(BSD-2-Clause/public domain, 4.8.1): S3 endpoint/bucket
validation for `src/common/minio_endpoint.py`, used
unmodified as a library; declared in pyproject.toml. This is
the Apache-2.0 client SDK only: the MinIO server is AGPL-3.0
(archived upstream) and is never taken or bundled; SBOM
winner batch 5 (2027-01-01) runs the whole official client
usage in Actions against an Apache-2.0 SeaweedFS S3 fixture.
Faker (MIT, Copyright (c) 2012 Daniele Faraglia, 40.83.0): seeded
fake test-data generation for `src/common/fake_data.py`, used
unmodified as a library; declared in pyproject.toml.
latex2mathml (MIT, 3.81.1): LaTeX math to MathML conversion for
`src/common/latex_mathml.py`, used unmodified as a library;
declared in pyproject.toml.
markdownify (MIT, Copyright 2012-2018 Matthew Tretter, 1.2.4):
pasted-HTML to Markdown conversion for
`src/common/html_markdown.py`, used unmodified as a library;
declared in pyproject.toml.
tomlkit (MIT, Copyright (c) 2018 Sebastien Eustace, 0.15.3):
TOML config editing with comments preserved for
`src/common/toml_edit.py`, used unmodified as a library;
declared in pyproject.toml.
docling-slim (MIT, Copyright The Docling Contributors, 2.159.2) and
docling-core (MIT, 2.110.0, declared directly 2026-12-31 guard34 --
the single exit imports docling_core.types.doc, previously only a
docling-slim transitive dependency):
DoclingDocument validation/render for `src/common/docling_doc.py`,
used unmodified as a library; slim base only, no torch/OCR/model
extras taken; declared in pyproject.toml. Its transitive
libraries pandas (BSD License) and typer (MIT, pinned <0.28
for docling-core and >=0.24 for specify-cli) are used
unmodified through it.
hindsight-client (MIT, Copyright (c) 2025 Vectorize AI, Inc.,
vectorize-io/hindsight): retain/recall/reflect client only, used
unmodified as a library; declared in pyproject.toml. The Hindsight
server is not bundled and the client is default off (batch 12 memory
division: no second memory truth beside the memory kernel); single
exit `src/common/hindsight_status.py` + clickable hindsight-check
entry probing only the owner-configured server's /version.
specify-cli / spec-kit (MIT, Copyright GitHub, Inc.): spec-driven
scaffolding CLI for the tools page, used unmodified; declared in
pyproject.toml speckit extra and bundled in the release lock. Its
transitive libraries typer (MIT), readchar (MIT), pathspec
(MPL-2.0, unmodified wheel), shellingham (ISC) and flatbuffers
(Apache-2.0, via onnxruntime) are used unmodified through it.
SBOM winner batch 27 division: official uv tool install +
specify init scaffold proven whole in Actions POC, single
exit spec_kit_status + spec-kit-check entry, Jarvis
task/plan flow stays runtime authority, not repaid QG owed.
pefile (MIT, Copyright (c) 2004-2024 Ero Carrera): Windows PE
inspection for `src/common/pe_inspect.py`, used unmodified as a
library; declared in pyproject.toml.
markitdown (MIT, Microsoft): document-to-Markdown conversion for
`src/common/markdown_convert.py`, used unmodified as a library
with pdf/docx/pptx extras; declared in pyproject.toml. Its
transitive libraries magika (Apache-2.0, Google), markdownify
(MIT), beautifulsoup4 (MIT), soupsieve (MIT), mammoth
(BSD-2-Clause), cobble (BSD), pdfminer-six (MIT) and pdfplumber
(MIT) are used unmodified through it.

cdp-use (MIT, Copyright (c) 2024 Browser Use, 1.4.5): CDP
protocol method/parameter knowledge for
`src/common/cdp_protocol.py`, used unmodified as a library,
offline check only, never connects to a browser; declared in
pyproject.toml. SBOM winner batch 13 division: cdp-use is the
offline protocol-knowledge authority only (Playwright stays
the sole browser engine, chrome-devtools-mcp the MCP preset,
full browser-use stealth stack not taken); clickable
cdp-method-check entry, official CDPClient send/register/
event proven in Actions POC against a local wire-format stub
(real Chrome NOT_VERIFIED).

tzfpy (MIT, Copyright (c) 2022 ringsaturn): offline lat/lon to IANA
timezone lookup for `src/common/tz_lookup.py`, used unmodified as a
library; declared in pyproject.toml.
parsel (BSD-3-Clause, Copyright Scrapy developers): HTML
CSS/XPath selector extraction for `src/common/html_select.py`,
used unmodified as a library; declared in pyproject.toml.
tinytag (MIT, Copyright (c) 2014-2026 Tom Wallroth, Mat
(mathiascode), et al.): audio metadata summary for
`src/common/audio_tag.py`, used unmodified as a library;
declared in pyproject.toml.
validators (MIT, Copyright (c) 2013-2026 Konsta Vesterinen):
IBAN/card-number validation for `src/common/payment_id.py`, used
unmodified as a library; declared in pyproject.toml.
ezdxf (MIT, Copyright (c) 2020 Manfred Moitzi): DXF tag parsing
for `src/documents/dxf_job.py`, used unmodified as a library;
declared in pyproject.toml.
tree-sitter-pod (Artistic-2.0, Copyright (c) 2000-2006, The Perl
Foundation; PyPI metadata says MIT, LICENSE file is Artistic-2.0):
POD grammar parsing for `src/documents/pod_job.py`, used unmodified
as a library; declared in pyproject.toml.
geojson (BSD-3-Clause, Copyright (c) 2007-2026, contributors of
geojson): GeoJSON parsing for `src/documents/geojson_job.py`,
used unmodified as a library; declared in pyproject.toml.
svgelements (MIT, Copyright (c) 2019 meerk40t): SVG parsing
for `src/documents/svg_job.py`, used unmodified as a
library; declared in pyproject.toml.
python-dotenv (BSD-3-Clause, Copyright (c) 2014, Saurabh Kumar):
.env parsing for `src/common/env_file.py`, used unmodified as a
library; declared in pyproject.toml.
pygrok (MIT, Copyright (c) 2014): Grok log parsing for
`src/documents/log_job.py`, used unmodified as a library;
declared in pyproject.toml.
multidict (Apache-2.0): case-insensitive multi-value HTTP headers
for `src/common/http_headers.py`, used unmodified as a
library; declared in pyproject.toml.

pyasn1 (BSD-2-Clause, Copyright (c) 2005-2020 Ilya Etingof):
ASN.1 DER encoding for `src/common/asn1_der.py`,
used unmodified as a library; declared in pyproject.toml.

platformdirs (MIT): platform user data base directory for
`src/common/platform_dirs.py`, used unmodified as a library;
declared in pyproject.toml.

portalocker (BSD-3-Clause): OS file-lock primitive for
`src/common/instance_lock.py`, used unmodified as a library;
declared in pyproject.toml.

limits (MIT): rate-limit counting strategies/storage for
`src/common/rate_counting.py`, used unmodified as a library;
declared in pyproject.toml.

jsonpointer (BSD-3-Clause): RFC 6901 JSON Pointer traversal for
`src/common/dot_path.py`, used unmodified as a library;
declared in pyproject.toml.

pybreaker (BSD-3-Clause): circuit-breaker state machine for
`src/common/circuit_breaking.py`, used unmodified as a library;
declared in pyproject.toml.

cachetools (MIT): in-memory LRU ordering/eviction for
`src/common/lru_cache.py` and TTL expiry/eviction for
`src/common/ttl_cache.py` (2026-12-31 OSS face swap, hand-written
TTL stamps/prune/FIFO deleted), used unmodified as a library;
declared in pyproject.toml.

segno (BSD-3-Clause): QR code generation for
`src/common/qr_generate.py` (and the TOTP setup QR), used
unmodified as a library; declared in pyproject.toml.

## Remaining locked packages (from compliance/LICENSE-INVENTORY.json)

Every package below is used unmodified as a library and declared in
pyproject.toml / requirements.txt; name, version and license are taken
from compliance/LICENSE-INVENTORY.json, the sole inventory authority.

- absl-py 2.5.1 (Apache-2.0)
- aiofile 3.12.3 (Apache-2.0)
- aiohappyeyeballs 2.7.1 (Python Software Foundation License)
- aiohttp 3.14.5 (Apache-2.0 AND MIT)
- aiohttp-retry 2.9.1 (Apache-2.0)
- aiosignal 1.4.0 (Apache Software License)
- aiosqlite 0.22.1 (MIT License)
- annotated-doc 0.0.7 (MIT)
- annotated-types 0.8.0 (MIT)
- anthropic 0.125.0 (MIT)
- anyio 4.16.0 (MIT)
- apprise 2.4.0 (BSD-2-Clause)
- apscheduler 3.11.4 (MIT)
- asgiref 3.13.0 (BSD License)
- attrs 26.1.0 (MIT)
- authlib 1.9.5 (BSD-3-Clause)
- bcrypt 5.0.0 (Apache Software License)
- beartype 0.23.1 (MIT License)
- boltons 26.2.0 (BSD-3-Clause)
- boto3-stubs 1.44.23 (MIT)
- botocore-stubs 1.43.126 (MIT)
- bottle 0.13.5 (MIT License)
- bracex 3.4 (MIT)
- caio 0.12.10 (Apache-2.0)
- certifi 2026.10.23 (Mozilla Public License 2.0 (MPL 2.0))
- charset-normalizer 3.5.3 (MIT)
- click 8.5.1 (BSD-3-Clause)
- cloudpickle 3.1.3 (BSD License)
- clr-loader 0.3.1 (MIT)
- colorama 0.4.6 (BSD License)
- comtypes 1.5.0 (MIT)
- connectrpc 0.14.0 (Apache-2.0)
- courlan 1.5.0 (Apache-2.0)
- cramjam 2.15.1 (MIT)
- cryptography 50.0.2 (Apache-2.0 OR BSD-3-Clause)
- cssselect 1.6.0 (BSD-3-Clause)
- cyclopts 5.4.2 (Apache-2.0)
- dataclasses-json 0.6.7 (MIT)
- defusedxml 0.7.1 (PSF-2.0)
- deprecated 3.0.1 (MIT)
- doclang 0.11.0 (Apache-2.0)
- docling-core 2.110.0 (MIT)
- docstring-parser 0.18.0 (MIT License)
- e2b-dockerfile-utils 0.1.2 (Apache-2.0)
- exceptiongroup 1.3.2 (MIT License)
- fastjsonschema 2.22.3 (BSD-3-Clause)
- fastmcp-slim 4.1.2 (Apache-2.0)
- filelock 4.3.3 (MIT)
- flexcache 0.3 (BSD-3-Clause)
- flexparser 0.4 (BSD-3-Clause)
- frostwork 0.2.2 (Apache-2.0)
- frozenlist 1.8.0 (Apache-2.0)
- google-auth 2.62.1 (Apache Software License)
- google-genai 3.0.0 (Apache-2.0)
- googleapis-common-protos 1.76.0 (Apache Software License)
- greenlet 3.5.6 (MIT AND PSF-2.0)
- griffelib 2.4.1 (ISC)
- grpcio 1.85.1 (Apache-2.0)
- h2 4.4.1 (MIT)
- hpack 4.2.0 (MIT)
- http-ece 1.2.3 (MIT)
- httpcore 1.0.9 (BSD-3-Clause)
- httpcore2 2.16.0 (BSD-3-Clause)
- httpx 0.28.1 (BSD-3-Clause)
- httpx2 2.16.0 (BSD-3-Clause)
- httpx2-jsfetch 1.0 (BSD-3-Clause)
- hvac 2.4.0 (Apache-2.0)
- hypothesis 6.170.15 (MPL-2.0)
- idna 3.20 (BSD-3-Clause)
- iniconfig 2.3.1 (MIT)
- jaraco-classes 3.4.0 (MIT License)
- jaraco-context 6.1.2 (MIT)
- jaraco-functools 4.6.0 (MIT)
- jeepney 0.9.0 (MIT)
- jiter 0.19.0 (MIT)
- joblib 1.6.0 (BSD-3-Clause)
- joserfc 1.8.0 (BSD License)
- jsonref 1.1.0 (MIT)
- jsonschema-path 0.5.0 (Apache Software License)
- jsonschema-specifications 2025.9.1 (MIT)
- jupyter-core 5.9.1 (BSD-3-Clause)
- mando 0.7.1 (MIT)
- markupsafe 3.0.4 (BSD-3-Clause)
- marshmallow 3.26.2 (MIT)
- mcp-types 2.3.0 (MIT License)
- mdurl 0.1.2 (MIT License)
- mem0ai 2.2.1 (Apache-2.0)
- meteorjson 3.13.0 (MPL-2.0 AND (Apache-2.0 OR MIT))
- more-itertools 11.2.1 (MIT)
- mpmath 1.3.0 (BSD)
- mypy-boto3-bedrock-runtime 1.44.8 (MIT)
- mypy-extensions 1.2.0 (MIT)
- nltk 3.10.4 (Apache-2.0)
- oauthlib 4.0.1 (BSD-3-Clause)
- odfpy 1.4.1 (Apache-2.0)
- olefile 0.47 (BSD-2-Clause)
- openai 2.54.0 (Apache-2.0)
- openapi-pydantic 0.6.0 (MIT License)
- opentelemetry-exporter-http-transport 0.66b2 (Apache-2.0)
- opentelemetry-exporter-otlp-common 0.66b2 (Apache-2.0)
- opentelemetry-exporter-otlp-proto-common 1.45.2 (Apache-2.0)
- opentelemetry-exporter-otlp-proto-grpc 1.45.2 (Apache-2.0)
- opentelemetry-exporter-otlp-proto-http 1.45.2 (Apache-2.0)
- opentelemetry-instrumentation-asgi 0.66b2 (Apache-2.0)
- opentelemetry-proto 1.45.2 (Apache-2.0)
- opentelemetry-semantic-conventions 0.66b2 (Apache-2.0)
- opentelemetry-util-http 0.66b2 (Apache-2.0)
- orderly-set 5.5.0 (MIT)
- pathable 0.6.0 (Apache Software License)
- phonenumberslite 9.0.46 (Apache-2.0)
- pluggy 1.7.0 (MIT License)
- posthog 7.91.0 (MIT)
- prometheus-client 0.26.0 (Apache-2.0 AND BSD-2-Clause)
- propcache 0.5.4 (Apache Software License)
- protobuf-py 0.7.0 (Apache-2.0)
- protobuf-py-ext 0.7.0 (Apache-2.0)
- protobuf-py-pure 0.7.0 (Apache-2.0)
- proxy-tools 0.1.0 (MIT License)
- py-key-value-aio 0.4.6 (Apache-2.0)
- py-vapid 1.9.6 (MPL-2.0)
- pyasn1-modules 0.4.2 (BSD License)
- pycasbin 2.8.0 (Apache-2.0)
- pycparser 3.12 (BSD-3-Clause)
- pycrdt 0.14.13 (MIT)
- pydantic-core 2.50.5 (MIT)
- pydantic-monty-client 1.6.0 (MIT License)
- pydantic-settings 2.16.4 (MIT)
- pyjwt 2.15.1 (MIT)
- pyobjc-core 13.0 (MIT)
- pyobjc-framework-cocoa 13.0 (MIT)
- pyobjc-framework-quartz 13.0 (MIT)
- pyobjc-framework-security 13.0 (MIT)
- pyobjc-framework-uniformtypeidentifiers 13.0 (MIT)
- pyobjc-framework-webkit 13.0 (MIT)
- pyotp 2.10.0 (MIT)
- pyparsing 3.3.4 (MIT)
- pyperclip 1.11.0 (BSD License)
- pyqwest 0.15.0 (MIT)
- pytest 9.2.0 (MIT)
- pytest-asyncio 1.5.0 (Apache-2.0)
- python-dateutil 2.9.0.post0 (BSD-3-Clause)
- python-frontmatter 1.3.0 (MIT)
- python-multipart 0.0.37 (Apache-2.0)
- python-utils 5.0.0 (BSD-3-Clause)
- pythonnet 3.2.1 (MIT)
- pytz 2026.6 (MIT License)
- pywebpush 2.5.0 (MPL-2.0)
- pywebview 6.2.1 (BSD License)
- pywin32 312 (Python Software Foundation License)
- pywin32-ctypes 0.2.3 (BSD-3-Clause)
- pywinauto 0.6.9 (BSD-3-Clause)
- pyyaml 6.0.5 (MIT)
- qdrant-client 1.20.0 (Apache-2.0)
- qtpy 2.4.3 (MIT)
- referencing 0.37.0 (MIT)
- regex 2026.5.9 (Apache-2.0 AND CNRI-Python)
- requests 2.34.2 (Apache Software License)
- requests-file 3.0.1 (Apache-2.0)
- requests-oauthlib 2.0.0 (BSD License)
- requests-toolbelt 1.0.0 (Apache Software License)
- restrictedpython 9.0 (ZPL-2.1)
- rich-rst 2.2.0 (MIT)
- rouge-score 0.1.2 (Apache-2.0)
- rpds-py 2026.9.1 (MIT)
- sacrebleu 2.6.0 (Apache-2.0)
- secretstorage 3.5.0 (BSD-3-Clause)
- sentry-sdk 3.1.0 (MIT)
- sherpa-onnx 2.0.4 (Apache-2.0)
- sherpa-onnx-core 2.0.4 (Apache-2.0)
- simpleeval 1.0.8 (MIT)
- sniffio 1.3.1 (Apache Software License)
- sqlalchemy 2.1.10 (MIT)
- sse-starlette 3.7.0 (BSD-3-Clause)
- starlette 1.10.0 (BSD-3-Clause)
- structlog 26.1.0 (MIT OR Apache-2.0)
- tabulate 0.10.0 (MIT)
- tenacity 9.1.4 (Apache-2.0)
- text-unidecode 1.3 (Artistic-1.0 OR GPL-2.0-or-later)
- tqdm 4.70.2 (MPL-2.0 AND MIT)
- trafilatura 2.4.0 (Apache-2.0)
- traitlets 5.16.1 (BSD-3-Clause)
- tree-sitter-bash 0.25.1 (MIT)
- tree-sitter-c 0.24.2 (MIT)
- tree-sitter-c-sharp 0.24.0 (MIT)
- tree-sitter-cpp 0.23.4 (MIT)
- tree-sitter-elixir 0.3.5 (Apache-2.0)
- tree-sitter-fortran 0.6.0 (MIT)
- tree-sitter-go 0.25.0 (MIT)
- tree-sitter-groovy 0.1.2 (MIT)
- tree-sitter-java 0.23.5 (MIT)
- tree-sitter-javascript 0.25.0 (MIT)
- tree-sitter-json 0.24.8 (MIT)
- tree-sitter-julia 0.23.1 (MIT)
- tree-sitter-kotlin 1.1.0 (MIT)
- tree-sitter-lua 0.5.0 (MIT)
- tree-sitter-objc 3.0.2 (MIT)
- tree-sitter-php 0.24.1 (MIT)
- tree-sitter-powershell 0.26.4 (MIT)
- tree-sitter-python 0.25.0 (MIT)
- tree-sitter-ruby 0.23.1 (MIT)
- tree-sitter-rust 0.24.2 (MIT)
- tree-sitter-scala 0.26.15 (MIT)
- tree-sitter-swift 0.7.4 (MIT)
- tree-sitter-typescript 0.23.2 (MIT)
- tree-sitter-verilog 1.0.3 (MIT)
- tree-sitter-zig 1.1.2 (MIT)
- truststore 0.10.5 (MIT)
- typeguard 4.8.0 (MIT)
- types-s3transfer 0.19.3 (MIT)
- typing-extensions 4.16.0 (PSF-2.0)
- typing-inspect 0.9.0 (MIT)
- typing-inspection 0.4.5 (MIT)
- tzdata 2026.6 (Apache-2.0)
- tzlocal 5.4.5 (MIT)
- uiautomation 2.0.29 (Apache-2.0)
- uncalled-for 0.6.1 (MIT License)
- urllib3 2.8.1 (MIT)
- uuid6 2025.0.1 (MIT)
- uvicorn 0.54.0 (BSD-3-Clause)
- w3lib 2.6.0 (BSD-3-Clause)
- watchfiles 1.3.0 (MIT License)
- webencodings 0.6.1 (BSD-3-Clause)
- websockets 17.4 (BSD-3-Clause)
- wrapt 2.5.2 (BSD-2-Clause)
- yarl 1.25.1 (Apache-2.0)

Danger JS (MIT) and pre-commit (MIT): PR companion rules
(dangerfile.js, danger@14.2.2 pinned in the rule file header) and
local hook configuration (.pre-commit-config.yaml) only; neither
engine is vendored or shipped in the product payload.

Presidio (presidio-analyzer/presidio-anonymizer 2.2.366, MIT, Copyright Microsoft): optional [presidio] extra, PII detection/anonymization single exit src/common/presidio_pii.py.
Langflow (langflow 1.14.1, MIT, Copyright Langflow/DataStax): optional [langflow] extra, visual workflow builder/runtime status single exit src/common/langflow_status.py; whole official set proven on Actions, not bundled in runtime.

python-tuf (tuf 7.0.1, MIT OR Apache-2.0, The Update Framework contributors) + securesystemslib 1.6.0 (MIT OR Apache-2.0): optional [tuf] extra, secure update metadata single exit src/upgrade/tuf_client.py.

OpenSandbox (opensandbox 1.3.2, Apache-2.0, The OpenSandbox Authors / AAIF): optional [sandbox] extra, self-hosted sandbox runtime single exit src/common/opensandbox_runtime.py; official server not bundled.

VoxCPM (voxcpm 2.0.3, Apache-2.0, Copyright OpenBMB) + VoxCPM-0.5B weights (Apache-2.0): optional [voxcpm] extra, TTS status single exit src/common/voxcpm_tts_status.py; whole official set proven on Actions, weights not bundled.
InvokeAI (invokeai 7.0.1, Apache-2.0, Copyright invoke-ai/InvokeAI contributors): optional [invokeai] extra, image status single exit src/common/invokeai_status.py; whole official set proven on Actions, model weights not bundled and carry their own licences.
Activepieces CE (ghcr.io/activepieces/activepieces:0.95.0, MIT core outside ee dirs, Copyright Activepieces contributors): automation platform status single exit src/common/activepieces_platform_status.py; whole official image proven on Actions only, not bundled, ee never enabled.
LLaMA-Factory (llamafactory 0.9.5, Apache-2.0, Copyright hiyouga/LlamaFactory contributors): optional [llamafactory] extra, fine-tune status single exit src/common/llamafactory_status.py; whole official set proven on Actions, model weights not bundled and carry their own licences.
Pi (pi-coding-agent 1.11.0, MIT, Copyright Earendil Inc.): coding-harness status single exit src/common/pi_harness_status.py; whole official npm set proven on Actions only, not bundled, model providers carry their own terms.
lark-cli (@larksuite/cli 1.0.102, MIT, Copyright Lark Technologies / larksuite contributors): Feishu channel-tooling status single exit src/common/feishu_cli_status.py; whole official npm set proven account-free on Actions only, not bundled, no real account connected, Feishu Open Platform terms apply on use.
discord.py (2.7.1, MIT, Copyright Rapptz and contributors): Discord channel status single exit src/common/chat_channels_status.py; whole official set proven account-free on Actions only, not bundled, no real account connected, Discord developer terms apply on use.
slack_sdk (3.53.0, MIT, Copyright Slack Technologies): Slack official SDK status single exit src/common/chat_channels_status.py; whole official set proven account-free on Actions only, not bundled, no real account connected, Slack API terms apply on use.
aiogram (3.34.0, MIT, Copyright aiogram contributors): Telegram channel status single exit src/common/chat_channels_status.py; whole official set proven account-free on Actions only, not bundled, no real account connected, Telegram Bot API terms apply on use.
OpenTelemetry Collector contrib (otel/opentelemetry-collector-contrib:0.167.0, Apache-2.0, Copyright The OpenTelemetry Authors): observability pipeline status single exit src/common/otel_collector_status.py; whole official image, Actions POC prepared not yet run, not bundled, no backend connected.

Pipecat (pipecat-ai 1.19.0, BSD-2-Clause, Copyright (c) 2024-2026, Daily): pinned preset only, status single exit `src/common/pipecat_status.py`, entry pipecat-check; not a direct runtime dependency, not bundled, shipped src/voice session pipeline stays sole realtime authority. SBOM winner batch 21 division - whole official Pipeline/PipelineWorker/WorkerRunner POC in Actions only, switching NOT_VERIFIED pending QG/Hughes ruling, zero deletion honest, not repaid.
LiveKit Agents (livekit-agents 1.9.8, Apache-2.0, Copyright 2023 LiveKit, Inc.): pinned preset only, status single exit `src/common/livekit_agents_status.py`, entry livekit-agents-check; not a direct runtime dependency, not bundled, livekit-api stays shipped room/token SDK and shipped voice pipeline stays sole realtime authority. SBOM winner batch 21 division - whole official Agent/ChatContext/function_tool POC in Actions only, room agent NOT_VERIFIED pending Hughes keys/approval, zero deletion honest, not repaid.

CI-only locked npm manifests (packaging/ci-npm-feishu-cli/package.json: @larksuite/cli 1.0.102, MIT, 7 locked packages; packaging/ci-npm-pi/package.json: @earendil-works/pi-coding-agent 1.11.0, MIT, 121 locked packages; packaging/ci-npm-tauri-cli/package.json: @tauri-apps/cli 2.13.1, Apache-2.0 OR MIT, 12 locked packages): GitHub Actions installs these CLIs with npm ci from the committed manifest+package-lock.json pairs (zizmor adhoc-packages remediation), never ad-hoc; not bundled in the product. Transitive packages remain under their own licenses as recorded per-package in each package-lock.json (MIT, Apache-2.0, BSD-3-Clause, ISC, BlueOak-1.0.0, 0BSD, Apache-2.0 OR MIT); the direct dependencies are registered in docs/compliance/sbom-cyclonedx.json (scope excluded, ci-npm lock provenance) and compliance/LICENSE-INVENTORY.json ci_npm_manifests.
