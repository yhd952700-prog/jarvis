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
  (115) baseline CLOSED 2026-12-25: all 115 tag pins SHA-pinned
  (12 actions, tag resolved via GitHub API, annotated tags
  dereferenced, tag kept as trailing comment; Dependabot
  github-actions maintains SHAs; guard
  tests/test_zizmor_action_pin_guard.py). cache-poisoning (7)
  remains OPEN - zizmor gate is not yet blocking.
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

## Continuation 2026-12-25 (trigger-73 slice A, baseline 477da4e15)

Method: per-item trigger recheck against tree evidence at baseline
477da4e15 (git ls-tree/grep over pyproject, oss-registry, workflows,
sdk/, skills/; none of the 47 named trigger items was present in
dependencies/registry/workflows before this slice). Counting honesty:
the 2026-12-23 whitehat journal names 11 trigger items in its first
table and 36 named items/groups in the extension trigger summary =
47 named of the stated 73. The remaining 26 extension items were
never enumerated in the journal; they are NOT invented here and stay
trigger-queued pending recovery of the detailed table.

### Trigger met, integrated this slice (3, dev/CI non-blocking)
- DevSkim 1.0.103 (MIT): trigger was POC + false-positive measure,
  then CI non-blocking tier. Tree evidence: sdk/csharp (13 .cs),
  sdk/java (20 .java), sdk/kotlin in tree, zero CI coverage of any
  SDK. Integrated .github/workflows/whitehat-trigger73.yml devskim
  job (pinned dotnet tool, analyze sdk/ only, continue-on-error) +
  oss-registry shipped=false. Baseline FP rate unmeasured until
  first CI run; semgrep/bandit/codeql stay the SAST layer.
- ApplicationInspector 1.10.5 (MIT): trigger was third-party
  component/skill intake or upgrade. Tree evidence: 107 skills,
  434 registry components, extraction batches landing 2026-12-25.
  Integrated same workflow (pinned, analyze skills/ + sdk/,
  continue-on-error) + registry shipped=false. Complements SBOM.
- SpotBugs 4.10.5 (LGPL-2.1): trigger was a JVM component existing;
  sdk/java + sdk/kotlin are in tree. LGPL = external CI tool only:
  pinned tgz download + sha256 check inside the job, separate
  process over compiled sdk/java classes, never vendored, never a
  pom dependency, never shipped; registry shipped=false with
  acknowledged reason. Find Security Bugs (LGPL-3.0) not added.
- Guard: tests/test_whitehat_trigger73_guard.py (5 tests: non-blocking
  + least-privilege + SHA pins, version pins + own-tree scan scope,
  SpotBugs never a dependency, registry shipped=false + LGPL
  acknowledged, trigger surfaces exist). Local sparse-tree run
  2026-12-25: new guard + existing whitehat CI guard 9 passed
  (baseline before change: 4 passed). No dotnet/java/maven on this
  host, so tool execution itself is CI-only and unverified locally.

### Trigger surface exists but dedup/authority already covers it (7)
- Presidio / NeMo Guardrails: PII filtering and runtime guardrails
  exist as own authorities (src/knowledge/pii.py,
  src/common/redaction.py v6, property tests). A second PII/guardrail
  stack needs an evidenced gap first; none evidenced this slice.
- Renovate (AGPL): hosted Dependabot integrated 2026-12-25 covers
  the update-automation trigger; Renovate stays register-only.
- TruffleHog (AGPL): gitleaks is the blocking secret-scan authority
  (ci.yml, baseline-registered); external-subprocess trigger =
  evidenced gitleaks false negative, none evidenced.
- rage: age already integrated via pyrage 1.3.0 (backup encryption
  sole authority); trigger dissolved, not re-added.
- Ory: no-account/no-login-wall is a standing product decision;
  identity-stack trigger dissolved unless that decision changes.
- OpenBao: own secret store/vault crypto authorities in tree
  (src/security/secret_store.py, vault_crypto.py); external vault
  deployment trigger not met. HashiCorp Vault (BSL) reject stands.

### Trigger not met, stay queued (named, with trigger)
- deepsec (Apache-2.0): major-version / high-risk module deep audit
  with model budget; no such event scheduled. Strix (Apache-2.0):
  pre-formal-package isolated staging pentest; no formal package, no
  public staging (infra/staging is a local test contract, CD exits 1
  by design). Nuclei/Katana (MIT): own pre-release surface beyond
  localhost; none. Ghidra: unknown binary / formal-package anomaly;
  none evidenced (bundled binaries are known upstreams). osquery:
  authorised local posture check; not requested, no resident agent.
  Atomic Red Team (MIT): isolated disposable Windows VM; none.
  Giskard (Apache-2.0): RAG/multi-turn formal launch; vector store
  exists but no launch, garak/promptfoo already cover red-team.
  Purple Llama: runtime-guardrail project POC (CodeShield/
  LlamaFirewall MIT parts only; Llama Guard weights are Llama
  Community License, separate review); no new guardrail project.
- Bearer (ELv2, non-OSS): internal trial scan only, never
  distributed; dedup vs semgrep/bandit/codeql, no gap evidenced.
  Infer: native/C++ surface is one spike file (spikes/hatchet/
  v4shim.c); JVM side now covered by SpotBugs baseline. GUAC /
  Dependency-Track / Witness: multi-artifact formal release
  pipeline; none. mitmproxy: external diagnostic need; none, CA
  never silently installed. testssl.sh (GPL) / SSLyze (AGPL):
  public TLS endpoint; TLS in tree is local self-signed PWA cert
  only (scripts/gen_local_cert.py). AFL++ (AGPL): parser fuzz
  targets do not exist yet (ClusterFuzzLite queue owns that first).
  Velociraptor (AGPL) / Hayabusa / Sysmon+sysmon-modular (Sysmon
  proprietary, user-installed, MIT config only) / Wazuh (GPL) /
  MobSF (AGPL): DFIR, Windows-event, server and mobile domains not
  open (no android/ios tree, no K8s/helm/terraform in tree).
  Frida: authorised own-app observation need; none. libsodium /
  Tink / step-ca: crypto/internal-CA form change; own vault crypto
  + local cert cover current form, pick-one-not-both stands.
  Suricata/Zeek (GPL) + ET Open: network sensor form; none.
  Splunk/Azure detection content: SIEM conversion self-test; no
  SIEM. Param Miner / Backslash / BChecks: depend on proprietary
  Burp; authorised external use only, licence text review first.
  BBOT (AGPL): authorised recon scope locked; no public asset
  surface, active modules stay off.

### Unnamed remainder (26 of 73)
Extension trigger count was 62 with only 36 named in the journal
summary. The 26 unnamed items cannot be rechecked per-item without
the detailed table and are not guessed here; they remain
trigger-queued. Recovery of the detailed 147-item table (or a fresh
named enumeration) is the unblocker.

### True defects
None found in trigger scope this slice. Noted gap (not a defect):
sdk/java, sdk/csharp, sdk/kotlin had zero CI coverage before this
slice; the three baselines above are the first coverage and are
non-blocking until their findings are triaged.

### Unverified (this slice)
GitHub CI run of whitehat-trigger73.yml (first DevSkim FP baseline,
ApplicationInspector match counts, SpotBugs sha256 + findings,
ubuntu runner dotnet/java/maven availability); Windows real machine;
full test suite (host disk quota full, sparse-tree targeted guards
only: 9 passed); the 26 unnamed trigger items.

## Continuation 2026-12-25 (hacker-trigger C slice, baseline 477da4e15)

### SkillSpector vs Cisco skill-scanner: one chosen, one rejected
Trigger met: the external skill extraction batch is done (ECC
current-stack 21 audited, 20 extracted; hacker 5 extracted), so the
pre-extraction security-scan gate is no longer hypothetical. Both
upstreams rechecked 2026-12-25 from PyPI wheel metadata (read-only;
neither wheel installed or run this slice -- see Unverified):
- SkillSpector 2.14.0 (NVIDIA, Apache-2.0): pure-Python wheel,
  requires Python >=3.12 (this repo pins 3.12), static pattern
  checks plus optional LLM semantic analysis, risk scoring, local
  directory / zip / repo targets. Advanced since the 2026-12-23
  audit snapshot (2.13.x), actively maintained. Heavy dev-only
  dependency tail (langchain/langgraph/boto3/tree-sitter/yara) --
  acceptable only because it never enters runtime or the shipped
  package, same terms as garak.
- Cisco skill-scanner 2.3.4 (Apache-2.0): actively released,
  default analysers need no key, CLI/pre-commit/SDK. Rejected:
  pulls litellm (a second model-routing authority next to Model
  Hub), a fastapi/uvicorn server surface, magika/oletools/pdfid,
  and ships a compiled manylinux wheel (Windows dev install
  unproven). Registered in oss-registry as the rejected
  alternative; revisit only if SkillSpector maintenance stops or a
  Cisco-only analyser gap is evidenced. One scanner authority.
Integrated: pyproject dev extra pin skillspector==2.14.0 +
oss-registry shipped=false + scripts/skill_scan_gate.py (pin
enforced, local paths only, remote targets refused, provider API
keys stripped from the child env, LLM analysis off unless the
operator passes explicit scanner args) + guard test
tests/test_skill_scan_gate_guard.py (red 2 failed/4 passed before
the pin/registry/doc landed, green after; see test record in the
slice report). No high-risk licence embedded: Apache-2.0 dev tool
only, not runtime, not shipped.

### hacker 17 remaining triggers (recheck 2026-12-25)
Done before this slice: Addy doubt/constraint-driven, anthropics
skill-creator/mcp-builder, humanizer (5 extracted). Done this
slice: SkillSpector/Cisco choice above. Remaining 11, none newly
triggered:
- Cloudflare security-audit (MIT): trigger = formal-package
  release or major security-surface change. No formal package
  exists; not installed, not run. Queue stands.
- impeccable detector (Apache-2.0): trigger = frontend delivery
  gate under the single UI owner. Backend slice does not touch
  the workbench; queued to the UI owner, detector CLI only, no
  hook/telemetry/live mode ever.
- ui-ux-pro-max (MIT): trigger = non-workbench new UI. None
  opened; never auto-trigger on the fixed workbench.
- ds4 (MIT): trigger = large-memory Mac/CUDA host plus a local
  DeepSeek want, then a head-to-head against llama.cpp. No such
  host evidenced (no nvidia-smi on this host); not installed.
- vouch (MIT): trigger = public-repo contribution spam. None
  evidenced; repo-governance tool, never product code.
- Borrow-design only, no code (7): Trail of Bits (CC-BY-SA,
  share-alike never embedded), EveryInc compound, karpathy-skills
  (no LICENSE file), last30days, simonw/llm, autoresearch (no
  LICENSE file), openai security-best-practices (deprecated
  directory). Designs already borrowed where useful; no text or
  code copied this slice.
- Reject (1): nanochat stands (data/weights terms, no product
  need).

### ECC trigger-129 remainder (108 after current-stack 21)
Current-stack 21 were audited 2026-12-25 (20 extracted,
frontend-a11y rejected as duplicate of accessibility). The other
108 rechecked per item against tree evidence (107 skill dirs in
skills/; no kubernetes/terraform/vue/nuxt/prisma/nextjs/bun/
react-native in pyproject/frontend/sidecar/compose manifests;
postgres/redis only optional infra mentions, not authorities).
No bulk extraction this slice: extraction stays with the single
skill owner to avoid a second skill authority. Verdicts:
- Trigger met, queued to the single skill owner (18):
  agent-eval, architecture-decision-records,
  benchmark-methodology, contract-first, conventional-commit-review,
  code-tour, cost-tracking, docs-governance,
  generating-python-installer, module-regression,
  opensource-pipeline, prompt-caching-strategy, rules-distill,
  skill-comply, skill-host-compat, skill-stocktake,
  token-budget-advisor, web-perimeter-owasp-2025-audit.
  (Skill-library governance trio skill-comply/host-compat/stocktake
  is the direct follow-on of the extraction batches; the rest map
  to live surfaces: golden-task eval, DECISIONS governance, perf
  budget, spend caps, Windows installer, OSS queue itself.)
- UI-owner queue, backend slice does not extract (13):
  dashboard-builder, design-system, frontend-design-direction,
  frontend-slides, liquid-glass-design, make-interfaces-feel-better,
  motion-advanced, motion-foundations, motion-patterns, plan-canvas,
  react-performance, ui-canvas, ui-demo.
- Stack/integration not open (21): bun-runtime, exa-search,
  fal-ai-media, flox-environments, google-workspace-ops,
  jira-integration, kubernetes-patterns, mailtrap-email-integration,
  nextjs-turbopack, nutrient-document-processing, nuxt4-patterns,
  postgres-patterns, prisma-patterns, react-native-patterns,
  redis-patterns, terraform-patterns, tinystruct-patterns, ui-to-vue,
  videodb, vue-patterns, x-api. (exa-search also conflicts with
  the free-search ruling; postgres/redis triggers need them to
  become primary authorities first.)
- Domain not open / frozen / Hughes-gated (23): brand-discovery,
  brand-voice, competitive-platform-analysis,
  competitive-report-structure, crosspost, customer-billing-ops,
  finance-billing-ops, growth-log, investor-materials,
  investor-outreach, lead-intelligence, manim-video,
  marketing-campaign, master-agreement-generator,
  metric-reconciliation, ml-adoption-playbook, production-scheduling,
  remotion-video-creation, short-video-distribution,
  social-graph-ranker, social-publisher, video-editing,
  visa-doc-translate. (Video items stay frozen under Scheme B;
  publishing items stay postponed; billing/investor items need
  Hughes business triggers.)
- Dedup-first, second-authority risk (33): agent-self-evaluation,
  api-connector-builder, automation-audit-ops, benchmark,
  benchmark-optimization-loop, brownfield-retrospective, canary-watch,
  connections-optimizer, content-hash-cache-pattern,
  data-scraper-agent, data-throughput-accelerator, deep-research,
  enterprise-agent-ops, hexagonal-architecture, i18n-sync,
  inherit-legacy-style, intent-driven-development, issue-review,
  latency-critical-systems, living-docs-governance, messages-ops,
  plankton-code-quality, product-capability, product-lens,
  project-flow-ops, recursive-decision-ledger,
  regex-vs-llm-structured-text, research-ops, santa-method,
  security-bounty-hunter, story-lifecycle, test-collaboration,
  unified-notifications-ops. (Each overlaps a live authority --
  eval harness, connect-apps, approval, memory, DECISIONS,
  doubt-driven review -- extraction only after a named gap is
  evidenced, one authority per responsibility.)
Counts: 18 + 13 + 21 + 23 + 33 = 108. No item extracted this
slice; queue registration is the deliverable, per slice rules.

### NVIDIA triggers (recheck 2026-12-25)
Already done: garak dev pin, Nemotron Model Hub registration,
3 skills extracted, NOCA whole-package reject with design gates
borrowed. No trigger newly met; this host has no NVIDIA GPU
(no nvidia-smi), no formal package, video frozen:
- Decision/Content-Safety/Embed/Rerank small models: trigger =
  local GPU POC against existing judgement/embedding authorities.
  Not met; weights stay register-only, never bundled.
- NeMo Guardrails detectors: trigger = evidenced guardrail gap.
  None evidenced; Colang runtime never (second dialogue engine).
- Parakeet/Canary: trigger = English-meeting transcription
  speedup request. None; Chinese stays faster-whisper. Magpie
  TTS / Sortformer same trigger family.
- OpenShell: trigger = untrusted coding-agent isolation pilot
  (jcode) opened. Not opened; Windows WSL2-only upstream;
  policy authority stays Jarvis. Design borrowed, not installed.
- cuOpt/RAPIDS/TensorRT-LLM: trigger = NVIDIA GPU plus
  logistics-optimisation / big-data / local-large-model need.
  None met; CPU authorities (duckdb, llama.cpp extra) stand.
- Curator/Data Designer/Model Optimizer/datasets: trigger =
  real fine-tune or quantisation run. None; CC-BY-SA and
  Data-Agreement subsets stay excluded regardless.
- Cosmos: trigger = video-understanding/generation domain plus
  large VRAM. Video frozen, no GPU; Cosmos Policy non-commercial
  reject stands.
- Proprietary rejects stand: NIM production, CUDA/cuDNN/
  TensorRT SDK, DLSS, Maxine, Omniverse Kit, Riva -- never
  bundled, user-machine runtimes only.

### True defects
None found in this slice's scope. The scan-gate harness is new
code; its guard tests cover pin/registry consistency, remote
target refusal, key stripping and inventory counting.

### Unverified (C slice)
SkillSpector first baseline run over own skills/ NOT done: the
downloaded wheels (skillspector 2.14.0, cisco 2.3.4) hit the
execution-risk check, and host user disk quota is exhausted
(worktree checkout failed Errno 122; this slice committed via git
plumbing). Install + static baseline run + CLI surface
confirmation need coordinator approval and quota headroom; until
then the gate is non-blocking and no scan pass is claimed.
Windows real machine, CI run of the new dev pin (lock regen by
merge coordinator), full test suite (targeted guard only), ECC
queued-18 extraction (single skill owner), GPU items.
