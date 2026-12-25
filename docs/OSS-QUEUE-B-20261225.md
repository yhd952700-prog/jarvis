# OSS queue B recheck 2026-12-25 (hacker / whitehat / ECC129 / NVIDIA)

Baseline integration/jarvis-2.0 4d4775cc5. Rule: trigger met -> isolated
POC/integrate (dev/CI first); high-risk licences never introduced
unilaterally; no UI, fixed-name, staging, releases/latest, enterprise.

## Done this slice (real POC + integration)
- zizmor 1.33.1 (MIT, whitehat suitable): isolated POC offline on own
  11 workflows = 253 findings before fix, 249 after (115 unpinned-uses high, 4
  template-injection, 7 cache-poisoning, rest lower). Integrated as
  pyproject dev extra pin + oss-registry shipped=false. True defect
  fixed: workflow_dispatch inputs templated into run blocks
  (multiuser-acceptance port_base, windows-installer version/old_ref)
  now pass via env:. Guard test forbids recurrence. unpinned-uses
  (115) and cache-poisoning (7) baseline remains OPEN - zizmor gate
  is not yet blocking; pinning 115 actions needs SHA verification
  batch, not done here, not claimed.
- hypothesis: ALREADY integrated before this slice (runtime dep
  >=6.100 for CI collection, registry MPL-2.0, policy property
  tests) - duplicate pin/registry entry caught by guard and
  removed. Added tests/test_redaction_property.py; POC with
  6.179.0 on redaction idempotence + realistic-email removal
  passed.
  Finding recorded, not fixed: exotic brace local-part email
  ({@A.AC shape) is not redacted; realistic emails are. Low risk,
  redaction owner to decide widening.

## hacker 17 (top-hacker 2026-12-23) trigger verdicts
- Extract-next-batch, trigger = next skill-extraction batch under
  single skill owner (not met this slice, queue): Addy
  doubt/constraint-driven, anthropics skill-creator/mcp-builder
  (dedup vs ECC49 first), humanizer 26 patterns (drop add-facts).
- SkillSpector vs Cisco skill-scanner (Apache-2.0): trigger = before
  next external skill extraction; choose ONE then. Not yet.
- Cloudflare security-audit: trigger = formal-package release or
  major security-surface change. Neither met (no formal package).
- impeccable detector: trigger = frontend delivery gate, UI owner
  queue; not this slice. ui-ux-pro-max: trigger = non-workbench new
  UI; none. ds4: trigger = large-memory Mac/CUDA + local DeepSeek
  want; none evidenced. vouch: trigger = public-repo contribution
  spam; none evidenced.
- Borrow-design only, no code (7): Trail of Bits CC-BY-SA, EveryInc
  compound, karpathy-skills no-LICENSE, last30days, simonw/llm,
  autoresearch no-LICENSE, openai security-best-practices.
- Reject: nanochat (data/weights terms, no product need).

## whitehat 174 (suitable47 / trigger73 / borrow26 / reject28)
- Already in CI (verified in workflows/pyproject): bandit,
  pip-audit, gitleaks, trivy, semgrep architecture gate, Playwright.
- Integrated this slice: zizmor; hypothesis already in (above).
- Suitable but NOT integrated, honest queue with blocker:
  Scorecard (needs non-blocking baseline + action SHA pin),
  ZAP (Docker DAST vs localhost instance, baseline first),
  YARA-X (rules licence per-set audit first),
  ClusterFuzzLite (Action SHA pin + fuzz targets first),
  PyRIT/AgentDojo/Cisco MCP Scanner (own-endpoint harness first),
  CodeQL (CLI terms, public repo only), ast-grep/Opengrep LGPL
  subprocess-only, cdxgen/OpenVEX/cargo-audit/govulncheck/
  Dependabot (supply-chain batch, dedup vs trivy/pip-audit),
  Kingfisher/secretlint (dedup vs gitleaks first),
  fast-check/Schemathesis/Jazzer.js/Atheris (target harness first),
  capa/Detect It Easy/LIEF (binary triage on demand),
  Zimmerman/Androguard/jadx/APKLeaks/ALEAPP/iLEAPP (mobile/forensic
  domain not open), Checkov-or-KICS/Kubescape/Polaris/OPA (no
  K8s/IaC surface), MASVS/MASTG CC-BY-SA checklist caution,
  Plaso subprocess, age/SOPS/minisign (age already backup authority;
  SOPS/minisign trigger = formal-package signing), anew/unfurl/gf,
  Bugcrowd VRT (finding taxonomy, optional).
- Trigger73 / borrow26 / reject28: triggers rechecked, none newly
  met (no public staging surface, no Linux/K8s form, no RAG launch,
  no formal package, no GPU, no mobile domain). AGPL/GPL items
  (Shannon, TruffleHog, Renovate, Velociraptor, Wazuh, MobSF,
  AFL++, Suricata/Zeek) stay external-only or rejected; none
  embedded. Attack-weaponisation rejects stand.

## ECC trigger-129
Already extracted: 4 + next-batch 45 (merged 2026-12-23). The 129
trigger items below: current stack (Python/TS/Vite/Go/Docker/
Alembic/GitHub) satisfies the stack trigger for roughly:
backend-patterns, coding-standards, database-migrations,
deployment-patterns, docker-patterns, fastapi-patterns,
frontend-a11y, frontend-patterns, git-workflow, github-ops,
golang-patterns, golang-testing, mcp-server-patterns,
python-patterns, python-testing, react-patterns, react-testing,
rust-patterns, rust-testing, typescript-patterns, vite-patterns.
Extraction itself is queued to the single skill owner with
per-item security scan + dedup vs existing 82 skills; bulk
extraction this slice would duplicate authorities. All other 129
items: domain/stack not open (video, finance ops, investor,
marketing, k8s/terraform/redis/postgres/prisma/nuxt/vue/bun/
nextjs/react-native, etc.) - trigger not met.
Full 129 list: agent-eval, agent-self-evaluation, api-connector-builder, architecture-decision-records, automation-audit-ops, backend-patterns, benchmark, benchmark-methodology, benchmark-optimization-loop, brand-discovery, brand-voice, brownfield-retrospective, bun-runtime, canary-watch, code-tour, coding-standards, competitive-platform-analysis, competitive-report-structure, connections-optimizer, content-hash-cache-pattern, contract-first, conventional-commit-review, cost-tracking, crosspost, customer-billing-ops, dashboard-builder, data-scraper-agent, data-throughput-accelerator, database-migrations, deep-research, deployment-patterns, design-system, docker-patterns, docs-governance, enterprise-agent-ops, exa-search, fal-ai-media, fastapi-patterns, finance-billing-ops, flox-environments, frontend-a11y, frontend-design-direction, frontend-patterns, frontend-slides, generating-python-installer, git-workflow, github-ops, golang-patterns, golang-testing, google-workspace-ops, growth-log, hexagonal-architecture, i18n-sync, inherit-legacy-style, intent-driven-development, investor-materials, investor-outreach, issue-review, jira-integration, kubernetes-patterns, latency-critical-systems, lead-intelligence, liquid-glass-design, living-docs-governance, mailtrap-email-integration, make-interfaces-feel-better, manim-video, marketing-campaign, master-agreement-generator, mcp-server-patterns, messages-ops, metric-reconciliation, ml-adoption-playbook, module-regression, motion-advanced, motion-foundations, motion-patterns, nextjs-turbopack, nutrient-document-processing, nuxt4-patterns, opensource-pipeline, plan-canvas, plankton-code-quality, postgres-patterns, prisma-patterns, product-capability, product-lens, production-scheduling, project-flow-ops, prompt-caching-strategy, python-patterns, python-testing, react-native-patterns, react-patterns, react-performance, react-testing, recursive-decision-ledger, redis-patterns, regex-vs-llm-structured-text, remotion-video-creation, research-ops, rules-distill, rust-patterns, rust-testing, santa-method, security-bounty-hunter, short-video-distribution, skill-comply, skill-host-compat, skill-stocktake, social-graph-ranker, social-publisher, story-lifecycle, terraform-patterns, test-collaboration, tinystruct-patterns, token-budget-advisor, typescript-patterns, ui-canvas, ui-demo, ui-to-vue, unified-notifications-ops, video-editing, videodb, visa-doc-translate, vite-patterns, vue-patterns, web-perimeter-owasp-2025-audit, x-api.

## NVIDIA triggers
Done earlier: garak dev pin, Nemotron Model Hub registration,
3 skills extracted. Rechecked triggers, none newly met:
Decision/Content-Safety/Embed/Rerank (no local GPU evidenced),
Guardrails detectors (no guardrail gap evidenced), Parakeet
(English-meeting speedup not requested; Chinese stays
faster-whisper), OpenShell (jcode isolation pilot not opened;
Windows WSL2 only), cuOpt/RAPIDS/TensorRT-LLM (no GPU/logistics
optimisation), Curator/Model Optimizer (no fine-tune), datasets
(no fine-tune/eval run), Cosmos (video frozen/no GPU).
NOCA whole-package reject stands; design gates already borrowed.
Weights licences (Open Model/OpenMDW/CC-BY) unchanged: register
only, never bundle. NIM/CUDA/DLSS proprietary rejects stand.

## Unverified
Windows real machine, CI run of new pins (lock regen by merge
coordinator), zizmor blocking gate, Scorecard/ZAP/YARA-X/
ClusterFuzzLite baselines, ECC/hacker extraction batch,
SkillSpector-vs-Cisco choice, GPU items, formal-package triggers.

## Continuation 2026-12-25 (whitehat-dev slice, baseline 3b7cd9b23)

### Done this slice
- Redaction true defect FIXED: exotic brace local-part email
  ({@A.AC / {user}@example.com) was not redacted and not flagged by the
  independent leak check. Root cause: email local-part class was only
  [A-Za-z0-9._%+-]. Fix: RFC 5322 dot-atom/atext full set (incl. Unicode
  letters for EAI locals) in src/common/redaction.py (both redact and
  leak layers, separately written), src/knowledge/pii.py and
  src/ai/distill.py (same narrow shape on redaction surfaces; extraction
  regexes in external_requests/survey/business_card deliberately left).
  REDACTION_VERSION 5 -> 6 (triggers legacy-log rescrub). Normal text
  guard cases (meet @ noon. / @pytest.mark.parametrize / version @ build)
  asserted unchanged. Property tests expanded to full atext alphabet
  (tests/test_redaction_property.py): red 3 failed/13 passed before,
  green 17 passed after (hypothesis 6.179.0, isolated).
- Schemathesis 4.36.5 (MIT) INTEGRATED dev-only: pyproject dev extra pin
  + oss-registry shipped=false + scripts/openapi_contract_fuzz.py harness
  (case generation from own openapi.yaml only, dry run, no network, no
  base URL, Case.call never invoked) + guard test
  tests/test_schemathesis_contract_guard.py. Isolated POC 2026-12-25:
  1138 operations parsed, 0 schema errors, sampled dry cases generated
  offline. Live-instance fuzzing not done (own localhost/staging only,
  separate authorised step).

### Remaining suitable items, per-item recheck (tree evidence 2026-12-25)
None of the following is present in pyproject/oss-registry/frontend or
sidecar package.json/workflows (grep-verified this slice) unless noted.
- fast-check (MIT): NOT integrated. Frontend has no test runner at all
  (devDeps = vite/typescript only, UI-owner surface); sidecar tests run
  on built-in node:test with a stated zero-third-party-dependency
  invariant and no lockfile/install step -- first devDep there is the
  sidecar owner's call. Trigger: TS test-harness adoption by UI/sidecar
  owner. Python side already covered by hypothesis.
- secretlint (MIT): NOT integrated, dedup. Secret scanning authority is
  gitleaks (ci.yml + ci-cd.yml, registry-listed) covering TS sources too;
  secretlint adds an npm install surface for the same job. Trigger:
  gitleaks gap evidenced on TS-specific secret shapes.
- ast-grep (MIT): NOT integrated. SAST authority is the semgrep
  architecture gate (ci.yml); pyproject mentions ast-grep-cli only as
  evaluated-not-needed for the compress pipeline. Trigger: a dangerous-
  pattern rule semgrep cannot express, owned as its own rule set.
- Opengrep (LGPL-2.1): register-only, subprocess-only if ever used;
  never linked/embedded in the MIT tree. Same trigger as ast-grep.
- YARA-X (BSD-3-Clause): NOT integrated. Rules licence per-set audit not
  done; integrating the engine without audited rules is an empty gate.
  Trigger: curated rule set with per-set licence evidence + skill-pack
  intake scanning need.
- ClusterFuzzLite (Apache-2.0): NOT integrated. Needs fuzz targets for
  untrusted-input parsers first, plus Action SHA pinning (zizmor
  unpinned-uses baseline of 115 still open -- adding another unpinned
  action worsens it). Hypothesis property tests cover the interim.
  Trigger: parser fuzz targets written + action pinning batch.
- ZAP (Apache-2.0): NOT integrated, no fake run. Needs Docker DAST
  baseline against a CI-localhost instance; no such baseline exists yet.
  Trigger: formal-package/staging surface + Docker baseline batch.
- PyRIT (MIT) / AgentDojo (MIT): NOT integrated. LLM red-team authority
  today is garak (dev pin); PyRIT/AgentDojo need an own-endpoint harness
  (multi-turn / tool-injection scoring) that does not exist yet, and
  would be a second/third red-team stack. Trigger: own-endpoint harness
  + RAG/multi-turn agent launch.
- Cisco MCP Scanner (Apache-2.0): NOT integrated. Overlaps the pending
  SkillSpector-vs-Cisco skill-scanner choice (hacker queue, choose ONE
  before next external skill extraction). Trigger: that choice made +
  MCP server intake surface.
- Kingfisher (Apache-2.0): NOT integrated, dedup vs gitleaks authority
  (validation/revocation features stay off by policy). Trigger: gitleaks
  false-negative evidence on own repo shapes.
- cdxgen (Apache-2.0): NOT integrated, dedup. SBOM authority is
  scripts/generate_sbom.py (cyclonedx-bom from pinned requirements,
  component-verified); a second SBOM generator = dual authority.
  Trigger: non-Python SBOM coverage gap evidenced (frontend/sidecar).
- OpenVEX (Apache-2.0): NOT integrated. No VEX consumer in tree; value
  appears with a formal-package vulnerability-disclosure flow.
  Trigger: formal package + VEX publishing decision.
- capa (Apache-2.0) / LIEF (Apache-2.0): NOT integrated. Binary triage
  on demand only; no unknown-binary intake evidenced. LIEF parse-only,
  never rewrite. Trigger: bundled exe/dll audit or suspicious plugin.
- age (BSD-3) / SOPS (MPL-2.0) / minisign (ISC): age already DONE via
  pyrage 1.3.0 (backup encryption sole authority, src/backup/age_crypto.py,
  registry-listed) -- not re-added. SOPS/minisign NOT integrated:
  trigger = formal-package signing/secrets-at-rest decision.
- anew / unfurl / gf (MIT, tomnomnom): NOT integrated. Recon utilities;
  Jarvis is local-first with no public asset surface to inventory.
  Trigger: own public staging/domain authorised inventory.
- Bugcrowd VRT (Apache-2.0): NOT integrated. Finding taxonomy only;
  no bounty programme / external findings intake exists. Trigger:
  security-findings intake process adopted.

### Unverified (this slice)
Windows real machine; CI run of new dev pin (lock regen by merge
coordinator); schemathesis against a live own instance; full test suite
(host high load, targeted tests only); pii/distill full module test
files (sparse-tree collection limits -- pattern-level direct checks
done, property suite green).
