# Third-party notices — OpenClaw design ports (F line)

This package contains a design / contract port (behaviour
re-implemented for Jarvis from the F-line preparation documents; no
upstream code copied verbatim, no upstream code executed, upstream
source not checked out beyond root-level plain-text license reading)
of:

- Project: OpenClaw (openclaw/openclaw)
- Upstream basis registered in preparation docs: multi-channel
  inbound/outbound abstraction, session routing and session lock
  (channel_envelope.py)
- Upstream THIRD_PARTY_NOTICES.md exists at the repository root and
  registers incorporated/adapted code; none of that code is included
  in this package. Before any redistribution that incorporates
  upstream code, that file must be reviewed item by item and
  retained.
- Trademark: MIT grants no trademark rights. The OpenClaw name is
  used only for source attribution, not as a Jarvis brand; no logo,
  mascot, or brand font is used.

## MIT License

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

## Modification record

- channel_envelope.py: unified channel message shape re-implemented
  as in-memory Jarvis routing/dedupe/receipt bookkeeping — routing
  keys channel_id + channel_account_id + external_message_id,
  external sender as routing key only (no auto-create, no widened
  authorization), employee_id + session_id + request_id lock,
  external_message_id idempotent dedupe, delivery receipts where
  submitted is not delivered and no receipt means unknown. No real
  channel, no network, no Runtime wiring, no second scheduler.
  Flag JARVIS_OPENCLAW_CHANNEL_ENABLED, default OFF.
- Dependencies introduced: none (Python standard library only).
- Vendored / third_party components introduced: none.

## Code-level true port (feature/f-true-port, 2026-12-16)

- balanced_json.py: code-level rewrite (TypeScript -> Python) of
  packages/normalization-core/src/balanced-json.ts @ 66c4daa, read as
  plain text only (not checked out, not executed, not imported). The
  source file carries no copyright header; the upstream root
  THIRD_PARTY_NOTICES.md was checked and does not mention
  balanced-json or normalization-core. Stack scan, quoted-string /
  escape handling, skip_quoted_openers mode, opener restriction, and
  index contract carried over item by item. Flag
  JARVIS_OPENCLAW_BALANCED_JSON_ENABLED, default OFF; not wired into
  any channel, parser, or Runtime path.
- LICENSE.txt: verbatim copy of the upstream root MIT LICENSE
  (true copy, license text only), also reproduced above.

## Code-level true port batch 2 (feature/f-true2-port, 2026-12-16)

- utf16_slice.py: code-level rewrite (TypeScript -> Python) of
  packages/normalization-core/src/utf16-slice.ts @ 66c4daa, read as
  plain text only (not checked out, not executed, not imported). The
  source file carries no copyright header; the upstream root
  THIRD_PARTY_NOTICES.md does not mention utf16-slice or
  normalization-core. Surrogate-pair boundary rules, negative-index
  handling, and truncation semantics carried over item by item on
  UTF-16 code units (utf-16-le/surrogatepass) to keep the JS index
  contract exact. Flag JARVIS_OPENCLAW_UTF16_SLICE_ENABLED, default
  OFF; not wired into any channel, parser, or Runtime path.
- LICENSE.txt: verbatim copy of the upstream root MIT LICENSE
  (true copy, license text only; md5 re-verified against upstream
  this batch).

## Wiring (feature/f-wire)

- balanced_json.py wired into the planner LLM-output parser
  (src/ai/planner/parser.py), flag JARVIS_OPENCLAW_BALANCED_JSON_ENABLED
  still default OFF, rollback = unset it. channel_envelope and
  utf16_slice remain unwired. License/NOTICE/SBOM unchanged; no new
  dependencies.
- Soak (feature/f-soak): planner wiring walks balanced fragments to
  the first that parses as a JSON object (prose braces no longer win
  over the plan) and fails open to the regex path on any port error;
  flag still default OFF at that time.
- Channel wiring (feature/openclaw-utf16-channel-wire): utf16_slice
  wired into channels outbound truncation, channel_envelope into
  inbound dedupe; flags default OFF at that time.
- Core fusion (2026-12-19, Hughes directive): all three flags
  default ON after per-module precheck negative tests; explicit
  0/false/no/off rolls back each module. channel_envelope dedupe
  completed as a bounded LRU claim table (claim/complete/release,
  completed-only eviction) replacing the caller's whole-table
  reset; durable inbox dedupe is the restart second line.
  balanced_json candidate selection prefers plan-shaped objects.
  utf16 approval-card assembly preserves the approval-id tail.
  No new dependencies, no upstream code copied, channels
  themselves stay closed until Hughes opens them.

## Backend-five batch 3 (2026-12-19)
- src/computer/sandbox_policy.py: pure algorithms rewritten from
  src/agents/sandbox/{bind-spec,mount-plan,validate-sandbox-security,
  sanitize-env-vars}.ts @ 66c4daa (no TS copied), wired as the single
  sandbox validation layer for plugins/sandbox and Computer.
  No new dependencies; LICENSE.txt unchanged verbatim copy.

## Backend-five batch 11 (2026-12-19) — balanced_json retired

- balanced_json.py DELETED (owner-line delete-or-rewire decision,
  backend-five11 shard D): its sole consumer src/ai/planner/parser.py
  was deleted in backend-five3 as a duplicate planning surface;
  production LLM-output JSON extraction is
  src/ai/llm_support.parse_json_payload (raw_decode scan) as the sole
  authority. Ten-check (dynamic import / reflection / config /
  plugin / event / route / migration / external / worker / build)
  found zero production consumers -- only its own tests, this
  package's re-export, and compliance registration. SBOM entry
  removed in the same change; the historical records above remain
  as history. No other module, license text, or dependency changed.

## Dual-engine ninety-ninth batch A: utf16 slice core (2026-12-21)
- sidecar/src/utf16-slice.ts: UTF-16-safe slicing/truncation
  judgement after packages/normalization-core/src/utf16-slice.ts
  @ 66c4daa2e1182e05f4b58a4629e603a9e7b3ce5b (MIT; root LICENSE
  MIT, no enterprise/ee paths). IPC utf16.slice with
  global_legacy envelope guard (payload
  space_id/utf16_slice_space_id cross-space claim
  refused); registered port judgement preserved
  verbatim (80000-case differential parity vs deleted Python, 0
  mismatches).
+ OpenClaw dual-engine utf16 slice — MIT，commit
  66c4daa2e1182e05f4b58a4629e603a9e7b3ce5b，判定移植于
  sidecar/src/utf16-slice.ts（上游
  packages/normalization-core/src/utf16-slice.ts，
  上游源码未检出未复制，根 LICENSE MIT，
  无 enterprise/ee 路径）；
  UTF-16 安全切片/截断判定（尾随高代理避让、
  负索引单位计数、代理对不劈开、floor 限额、
  超限判定、marker 预留与 rstrip，
  旧怪类型错误序）
  自 Python integrations/openclaw/utf16_slice.py 移入本核
  （Python 适配 src/dual_engine/utf16_slice.py，
  原文与 UTF-16 编解码留
  Python，仅 typed facts 进 IPC，原文不进；
  global_legacy 信封），
  Python 判定已删、核心不可用 fail-closed
  （RuntimeError，不编造截断结果；
  渠道调用方既有 fail-open 回原文不变）
  （80000 例差分对拍 0 不一致）。
  许可证文本：src/integrations/openclaw/LICENSE.txt。
