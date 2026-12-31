"""五家上游（F 线）SBOM/NOTICES 并入根级合规总清单的门禁。

真相源是每家的 ``src/integrations/<家>/SBOM-<家>.json`` +
``THIRD_PARTY_NOTICES.md`` / ``LICENSE.txt``（rakazo/openmausbot 另有
``NOTICE.txt``）。根清单两处必须命中五家，且重生不丢：

* ``docs/compliance/sbom-cyclonedx.json`` 含 42 个移植模块组件，
  由 ``scripts/generate_sbom.py`` 读取五家登记确定性追加；
  ``verify`` 对缺失/漂移 fatal。
* ``packaging/third-party-notices.template.txt``（生成源）与
  ``docs/compliance/THIRD-PARTY-NOTICES.txt``（随仓快照）均含
  第 7 节五家章节；生成器 ``_validate`` 校验五家标记在位。
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FAMILIES = ("hermes", "paperclip", "openclaw", "rakazo", "openmausbot")
EXPECTED_MODULES = 371  # -breach-window (Python adapter deleted shard44; TS authority sidecar/src/breach-window.ts, registration removed ci-cluster-shardB3)  # +usage-value-judgement (346th A) +checkpoint-value-judgement (345th A) +remote-value-judgement (344th A) +circuit-value-judgement (343rd A) +cost-value-judgement (342nd A) +budget-value-judgement (341st A) +voice-value-judgement (340th A) +speech-value-judgement (339th A) +price-value-judgement (338th A) +callback-value-judgement (337th A) +warning-value-judgement (336th A) +delivery-value-judgement (335th A) +rate-value-judgement (334th A) +timbre-value-judgement (333rd A) +pitch-value-judgement (332nd A) +volume-value-judgement (331st A) +bool-value-judgement (330th A) +count-value-judgement (329th A) +size-value-judgement (328th A) +duration-value-judgement (327th A) +ratio-value-judgement (326th A) +money-amount-judgement (325th A) +pagination-judgement (324th A) +expiry-judgement (323rd A) +pool-bounds-judgement (322nd A) +error-detail-judgement (321st A) +acl-judgement (320th A) +totp-judgement (319th A) +tech-api-debug-judgement (318th A) +tech-db-guard-judgement (317th A) +money-time-judgement (316th A) +global-legacy-judgement (315th A) +upload-scan-judgement (314th A) +calendar-store-judgement (313th A) +office-esign-judgement (312th A) +life-household-judgement (311th A) +life-shopping-judgement (310th A) +email-rules-judgement (308th A) +opinion-monitor-judgement (307th A) +contract-review-judgement (306th A) +support-draft-judgement (305th A) +simultaneous-judgement (304th A) +music-playlists-judgement (302nd A) +social-queue-judgement (303rd A) +agent-cli-judgement (301st A) +memory-cli-judgement (300th A) +path-rewrite-judgement (299th A) +skill-binding-judgement (298th A) +rss-subscription-judgement (297th A) +correction-rules-judgement (296th A) +life-health-remind-judgement (295th A) +supplier-compare-judgement (294th A) +intel-report-judgement (293rd A) +model-registry-judgement (292nd A) +ai-distill-retrieval-judgement (291st A) +reasoning-chain-of-thought-judgement (290th A) +reasoning-deductive-judgement (289th A) +image-format-judgement (288th A) +desktop-firewall-judgement (287th A) +desktop-about-judgement (286th A) +audio-metadata-judgement (285th A) +midi-judgement (284th A) +ingest-job-judgement (283rd A) +event-json-safe-judgement (282nd A) +signal-coalesce-judgement (281st A) +kernels-registry-lookup-judgement (280th A) +kernels-init-shutdown-judgement (279th A) +kernels-transition-judgement (278th A) +kernels-drive-all-judgement (277th A) +kernels-snapshot-judgement (276th A) +kernels-lifecycle-judgement (275th A) +alerts-list-judgement (274th A) +owner-summary-judgement (273rd A) +competitor-watch-judgement (272nd A) +invoice-fields-judgement (271st A) +intel-recommend-intent-judgement (270th A) +intel-evaluate-plan-judgement (269th A) +phishing-judgement (268th A) +context-budget-judgement (267th A) +intel-decision-judgement (266th A) +life-trips-judgement (265th A) +cost-routing-judgement (264th A) +avatar-id-judgement (263rd A) +no-window-flags-judgement (262nd A) +listener-remove-judgement (261st A) +alert-sinks-judgement (260th A) +stop-log-judgement (259th A) +window-icon-judgement (258th A) +tray-icons-judgement (257th A) +upgrade-version-judgement (256th A) +html-text-judgement (255th A) +link-header-judgement (254th A) +web-extract-judgement (253rd A) +center-status-judgement (252nd A) +iso-time-judgement (251st A) +artifacts-cli-judgement (250th A) +search-tokens-judgement (249th A) +correction-judgement (248th A) +build-info-judgement (247th A) +dependency-probe-judgement (246th A) +sqlite-no-mmap-judgement (245th A) +pid-probe-judgement (244th A) +system-metrics-judgement (243rd A) +dead-letter-judgement (242nd A) +percentile-judgement (241st A) +chunking-judgement (240th A) +windowing-judgement (239th A) +dated-archive-judgement (238th A) +text-decode-judgement (237th A) +life-care-judgement (236th A) +voice-turns-judgement (235th A) +business-card-judgement (234th A) +survey-analysis-judgement (233rd A) +feature-flags-judgement (232nd A) +text-table-judgement (231st A) +resumable-upload-judgement (230th A) +image-batch-judgement (229th A) +graph-summary-judgement (228th A) +market-intel-judgement (227th A) +skill-library-judgement (226th A) +activity-rows-judgement (225th A) +computer-status-judgement (224th A) +connections-status-judgement (223rd A) +team-reconcile-judgement (222nd A) +adapter-catalog-judgement (221st A) +collab-edit-judgement (220th A) +edge-readiness-judgement (219th A) +topo-sort-judgement (218th A) +data-report-judgement (217th A) +data-anomaly-judgement (216th A) +life-study-judgement (215th A) +office-doc-comments-judgement (214th A) +office-meeting-judgement (213th A) +office-scheduling-judgement (212th A) +causal-world-judgement (211th A) +dr-readiness-judgement (210th A) +semver-judgement (209th A) +disk-full-judgement (208th A) +capacity-budget-judgement (207th A) +canary-gate-judgement (206th A) +multipart-form-judgement (205th A) +date-shape-judgement (204th A) +pkce-verifier-judgement (203rd A) +csv-guard-judgement (202nd A) +byte-format-judgement (201st A) +builtin-wrapper-judgement (200th A) +deep-research-tool-judgement (199th A) +plugin-tool-judgement (198th A) +media-tool-judgement (197th A) +research-tool-judgement (196th A) +code-runner-judgement (195th A) +file-tool-judgement (194th A) +memory-tool-judgement (193rd A) +knowledge-filetype-judgement (192nd A) +datetime-tool-judgement (191st A) +name-clean-judgement (190th A) +skill-frontmatter-judgement (189th A) +brand-judgement (188th A) +session-lifecycle-judgement (187th A) +vad-judgement (186th A) +stt-judgement (185th A) +tts-judgement (184th A) +audio-decode-judgement (183rd A) +diarization-judgement (182nd A) +ocr-judgement (181st A) +voice-translate-judgement (180th A) +task-priority-judgement (179th A) +reminder-settings-judgement (178th A) +daily-run-judgement (177th A) +interval-chain-judgement (176th A) +tick-trigger-judgement (175th A) +cost-anomaly-job-judgement (174th A) +skills-guard (tier1-E) +task-dispatch (tier1-C) +intel-weekly-judgement (173rd A) +system-jobs-judgement (172nd A) +intel-budget-judgement (171st A) +barcode-judgement (170th A) +llm-json-judgement (169th A) +pdf-render-judgement (168th A) +media-video-judgement (167th A) +media-image-judgement (166th A) +shell-cli-judgement (165th A) +github-digest-judgement (164th A) +suggest-c-judgement (163rd A) +cost-metering-judgement (162nd A) +chaos-drill-judgement (161st A) +daily-brief-judgement (160th A) +morning-briefing-judgement (159th A) +code-graph-judgement (158th A) +llm-evaluation-judgement (157th A) +radar-ingest-judgement (156th A) +plan-steps-judgement (155th A) +reminders-cli-judgement (154th A) +solution-cli-judgement (153rd A) +org-cli-judgement (152nd A) +cost-cli-judgement (151st A) +deep-research-judgement (150th A) +content-patrol-judgement (149th A) +markdown-structure-judgement (148th A) +upgrade-file-manifest-judgement (147th A) +knowledge-chunk-judgement (146th A) +skill-draft-review-judgement (145th A) +skill-record-judgement (144th A) +skill-dependency-judgement (143rd A) +org-template-judgement (142nd A) +seo-structure-judgement (141st A) +org-snapshot-judgement (140th A) +scenario-validation-judgement (139th A) +registry-field-judgement (138th A) +office-layout-judgement (137th A) +routine-config-judgement (136th A) +rebuttal-judgement (135th A) +perception-judgement (134th A) +difficulty-judgement (133rd A) +model-failure-judgement (132nd A) +file-classify (131st A) +upstream-error (130th A) +team-summary (129th A) +employee-quality (128th A) +connect-apps-summary (127th A) +project-summary (126th A) +meeting-link (125th A) +plugin-list (124th A) +owner-entries (123rd A) +chat-nav (122nd A) +offline-status (121st A) +mcp-preset (120th A) +document-limits (119th A) +ledger-judgement (118th A) +inbox-triage (117th A) +contract-expiry (116th A) +log-cluster (115th A) +teach-draft (114th A) +death-diagnosis (113th A) +memory-sleep (112th A) +evaluation-aggregate (111th A) +usage-spend (110th A) +task-dimensions (109th A) +anomaly-thresholds (108th A) +scenario-defaults (107th A) +forecast-presentation (106th A) +usage-report (105th A) +economy-billing (104th A) +skill-manifest (103rd A) +skill-usage (102nd A) +aggregate-result (101st A) +assignment-select (hundredth A) +briefing-speech (ninety-eighth A) +notify-shorten (ninety-seventh A) +safe-name (ninety-sixth A) +subtitle-segments (ninety-fifth A) +selfmod-evidence (ninety-fourth A) +console-contract (ninety-third A) +separation-audit (ninety-second A) +model-discovery (ninety-first A) +golden-regression (ninetieth A) +working-memory (eighty-ninth A) +decision-twin (eighty-eighth A)  41 + data-retention + session_lifecycle + knowledge-abstention + license-assessment (eighteenth A) + version-change (nineteenth A) + intel-proposal (twentieth A) + probation-gate (twenty-first A) + intel-capability (twenty-second A) + vendor-preset (twenty-third A) + series-forecast (twenty-fourth A) + descriptive-stats (twenty-fifth A) + artifact-report (twenty-sixth A) + rate-judgement (twenty-seventh A) + evaluation-metrics (twenty-eighth A) + agreement-metrics (twenty-ninth A) + ops-token-report (thirtieth A) + evaluation-report (thirty-first A) + fleet-status (thirty-second A) + radar-assessment (thirty-third A) + cost-anomaly (thirty-fourth A) + sizing-estimate (thirty-fifth A) + l10k-benchmark (thirty-sixth A) + planner-contract (thirty-seventh A) + key-limit (thirty-eighth A) + governance-dispatch (thirty-ninth A) + automation-gate (fortieth A) + resource-steward (forty-first A) + retention-policy (forty-second A) + retention-planning (forty-third A) + avatar-presentation (forty-fourth A) + update-channel (forty-fifth A) + update-policy (forty-sixth A) + release-record (forty-seventh A) + compat-matrix (forty-eighth A) + support-ticket (forty-ninth A) + plugin-migration (fiftieth A) + twa-status (fifty-first A) + voice-settings (fifty-second A) + goal-notify (fifty-third A) + push-ledger (fifty-fourth A) + backend-d-status (fifty-fifth A) + ops-overview (fifty-sixth A) + daily-summary (fifty-seventh A) + balance-alerts (fifty-eighth A) + search-fusion (fifty-ninth A) + evidence-chain (sixtieth A) + dashboard-analytics (sixty-first A) + usage-grouping (sixty-second A) + ledger-drilldown (sixty-third A) + ops-activity (sixty-fourth A) + ops-guard (sixty-fifth A) + ops-fleet (sixty-sixth A) + rss-status (sixty-seventh A) + connectivity-status (sixty-eighth A) + reasoning-params (sixty-ninth A) + model-pick (seventieth A) + routing-quality (seventy-first A) + verification-verdict (seventy-second A) + roster-payload (seventy-third A) + local-model (seventy-fourth A) + status-render (seventy-fifth A) + health-judgement (seventy-sixth A) + benchmark-judgement (seventy-seventh A) + knowledge-gate (seventy-ninth A) + verification-checklist (eightieth A) + delegation-registry (eighty-first A) + golden-gate (eighty-second A) + alert-rule (eighty-third A) + deletion-proof (eighty-fourth A) + breach-window (eighty-fifth A) + selfupgrade-state (eighty-sixth A) + backup-retention (eighty-seventh A)


def _family_sbom(family: str) -> dict:
    path = ROOT / "src" / "integrations" / family / f"SBOM-{family}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _load_generate_sbom():
    spec = importlib.util.spec_from_file_location(
        "generate_sbom", ROOT / "scripts" / "generate_sbom.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_family_registrations_complete():
    total = 0
    for family in FAMILIES:
        pkg = ROOT / "src" / "integrations" / family
        assert (pkg / "LICENSE.txt").is_file(), family
        assert (pkg / "THIRD_PARTY_NOTICES.md").is_file(), family
        data = _family_sbom(family)
        assert data["upstream"]["repository"]
        assert data["upstream"]["commit"]
        for module in data["modules"]:
            total += 1
            assert (ROOT / module["jarvis_path"]).is_file(), module
            # 接线登记必填：wired_into 为路径列表或 null，状态非空。
            assert "wired_into" in module, module
            assert module["wired_into"] is None or isinstance(
                module["wired_into"], list), module
            assert module["wiring_status"], module
            for target in module["wired_into"] or []:
                assert (ROOT / target).is_file(), (module, target)
    assert total == EXPECTED_MODULES
    # Apache-2.0 两家必须保留上游 NOTICE 全文。
    for family in ("rakazo", "openmausbot"):
        assert (ROOT / "src" / "integrations" / family
                / "NOTICE.txt").is_file(), family


def test_hermes_skill_draft_live_paths_registered():
    """审计小项：skill_draft 真活路径全登记（不只安装预览）。"""
    data = _family_sbom("hermes")
    module = next(m for m in data["modules"]
                  if m["jarvis_path"].endswith("skill_draft.py"))
    assert module["wired_into"] == [
        "src/dual_engine/skill_draft.py",
        "src/gateway/skill_packages.py",
        "src/gateway/skill_draft_chain.py",
        "src/gateway/skills.py",
        "src/gateway/workbench.py",
    ]
    assert "JARVIS_SKILL_DRAFT_CHAIN_ENABLED" in module["wiring_status"]


def test_root_sbom_contains_five_upstream_components():
    data = json.loads(
        (ROOT / "docs" / "compliance" / "sbom-cyclonedx.json")
        .read_text(encoding="utf-8"))
    assert data["bomFormat"] == "CycloneDX"
    by_name = {c["name"]: c for c in data["components"]}
    seen = 0
    for family in FAMILIES:
        registration = _family_sbom(family)
        commit = registration["upstream"]["commit"]
        for module in registration["modules"]:
            stem = module.get("component_name") or Path(
                module["jarvis_path"]).stem
            component = by_name[f"{family}/{stem}"]
            seen += 1
            assert component["version"] == commit
            assert component["licenses"][0]["license"]["id"] in (
                "MIT", "Apache-2.0")
            refs = {r["type"]: r["url"]
                    for r in component["externalReferences"]}
            repo = registration["upstream"]["repository"]
            assert refs["vcs"] == f"https://github.com/{repo}"
            props = {p["name"]: p["value"]
                     for p in component["properties"]}
            assert props["liuhao:jarvis-path"] == module["jarvis_path"]
            assert props["liuhao:wiring-status"] == module["wiring_status"]
            assert props["liuhao:license-file"] == (
                f"src/integrations/{family}/LICENSE.txt")
    assert seen == EXPECTED_MODULES


def test_generate_sbom_verify_rejects_missing_ported(tmp_path):
    gen = _load_generate_sbom()
    assert len(gen.ported_components()) == EXPECTED_MODULES
    sbom = ROOT / "docs" / "compliance" / "sbom-cyclonedx.json"
    assert gen.verify(sbom) == 0
    data = json.loads(sbom.read_text(encoding="utf-8"))
    data["components"] = [
        c for c in data["components"] if c["name"] != "rakazo/email_typo"
    ]
    tampered = tmp_path / "sbom.json"
    tampered.write_text(json.dumps(data), encoding="utf-8")
    assert gen.verify(tampered) == 1


def test_append_ported_components_idempotent(tmp_path):
    gen = _load_generate_sbom()
    candidate = tmp_path / "sbom.json"
    candidate.write_bytes(
        (ROOT / "docs" / "compliance" / "sbom-cyclonedx.json").read_bytes())
    gen.append_ported_components(candidate)
    assert candidate.read_bytes() == (
        ROOT / "docs" / "compliance" / "sbom-cyclonedx.json").read_bytes()


def test_notices_template_and_snapshot_cover_five():
    template = (ROOT / "packaging" / "third-party-notices.template.txt") \
        .read_text(encoding="utf-8")
    snapshot = (ROOT / "docs" / "compliance" / "THIRD-PARTY-NOTICES.txt") \
        .read_text(encoding="utf-8")
    for text in (template, snapshot):
        assert "## 7. 上游移植模块" in text
        for family in FAMILIES:
            registration = _family_sbom(family)
            assert registration["upstream"]["repository"] in text, family
            assert registration["upstream"]["commit"] in text, family
            assert f"src/integrations/{family}/LICENSE.txt" in text, family
            assert f"src/integrations/{family}/SBOM-{family}.json" in text
        assert "src/integrations/rakazo/NOTICE.txt" in text
        assert "src/integrations/openmausbot/NOTICE.txt" in text
        # OpenMausBot enterprise/ carve-out 必须明示未包含。
        assert "enterprise/" in text
    # 生成器标记与模板同源：构建校验不会因缺五家而误报/漏报。
    spec = importlib.util.spec_from_file_location(
        "third_party_notices", ROOT / "packaging" / "third_party_notices.py")
    notices = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(notices)
    for marker in notices.PORTED_UPSTREAM_MARKERS:
        assert marker in template, marker
        assert marker in snapshot, marker


def test_module_registration_fields_complete():
    """审计：42 模块 license/notice/port_type 登记齐全且与实盘一致。

    license_file 必填且指向本家 LICENSE.txt；notice_file 显式登记：
    本家有 NOTICE.txt（Apache 两家）则指向它，无（MIT 三家）则为
    null，绝不缺字段含糊。port_type 必填（设计移植/行为移植/重写）。
    """
    for family in FAMILIES:
        pkg = ROOT / "src" / "integrations" / family
        for module in _family_sbom(family)["modules"]:
            assert module["license_file"].startswith(
                f"src/integrations/{family}/LICENSE.txt"), module
            assert "notice_file" in module, module
            if (pkg / "NOTICE.txt").is_file():
                assert module["notice_file"].startswith(
                    f"src/integrations/{family}/NOTICE.txt"), module
            else:
                assert module["notice_file"] is None, module
            assert module["port_type"], module


def test_wired_into_matches_actual_importers():
    """审计：wired_into 与实盘 import 一致，不多报不少报。

    实盘 import 方（src/ 下、移植包外）必须全部登记在 wired_into；
    wired_into 非 null 必须真有 import 方；wired_into 为 null 必须
    真无 import 方。company_space_api 是经 email_policy 的间接
    端点登记，允许登记但不直接 import。
    """
    src_texts = {
        str(p.relative_to(ROOT)): p.read_text(
            encoding="utf-8", errors="ignore")
        for p in (ROOT / "src").rglob("*.py")
    }
    indirect_ok = {"src/gateway/company_space_api.py"}
    for family in FAMILIES:
        for module in _family_sbom(family)["modules"]:
            if not module["jarvis_path"].startswith(
                    f"src/integrations/{family}/"):
                # Port living outside the family package (backend-five
                # batch1): wired_into targets must really reference the
                # ported module (dotted path or stem), not merely exist.
                dotted = module["jarvis_path"][len("src/"):-len(".py")] \
                    .replace("/", ".").removesuffix(".__init__")
                stem = Path(module["jarvis_path"]).stem
                assert module["wired_into"], module
                for target in module["wired_into"]:
                    if target.endswith(".html"):
                        continue
                    text = src_texts[target]
                    assert dotted in text or stem in text, (
                        module["jarvis_path"], target)
                continue
            stem = Path(module["jarvis_path"]).stem
            needle = f"integrations.{family}.{stem}"
            importers = {
                path for path, text in src_texts.items()
                if needle in text
                and not path.startswith(f"src/integrations/{family}/")
            }
            wired = set(module["wired_into"] or [])
            assert importers <= wired, (module["jarvis_path"], importers)
            assert wired - indirect_ok <= importers, (
                module["jarvis_path"], wired, importers)
            if module["wired_into"] is None:
                assert not importers, (module["jarvis_path"], importers)
                assert module["wiring_status"] == "unwired", module


def test_openclaw_package_docstring_current():
    """审计小项：OpenClaw 包 docstring 不再声称未接线/只有首模块。"""
    text = (ROOT / "src" / "integrations" / "openclaw" / "__init__.py") \
        .read_text(encoding="utf-8")
    assert "nothing is wired" not in text
    assert "First module" not in text
    assert "balanced_json is wired" not in text
    assert "balanced_json\nwas deleted" in text
    assert "utf16_slice is wired into channel outbound truncation" in text
    assert "channel_envelope into inbound dedupe" in text


def test_registration_contract_and_forbidden_paths():
    """登记口径（二批 C 定版）：jarvis_path 单一真实 .py 文件，多文件
    件 jarvis_paths 全集在盘，__init__ 件必有 component_name，组件名
    全局唯一；enterprise/ 与 license-* 永不登记为可用移植。"""
    names = set()
    for family in FAMILIES:
        for module in _family_sbom(family)["modules"]:
            jarvis_path = module["jarvis_path"]
            assert " " not in jarvis_path and jarvis_path.endswith(".py"), module
            assert (ROOT / jarvis_path).is_file(), module
            for extra in module.get("jarvis_paths") or []:
                assert (ROOT / extra).is_file(), (module, extra)
            if Path(jarvis_path).stem == "__init__":
                assert module.get("component_name"), module
            name = f"{family}/" + (
                module.get("component_name") or Path(jarvis_path).stem)
            assert name not in names, name
            names.add(name)
            for upstream_path in module.get("upstream_paths") or []:
                posix = upstream_path.replace("\\", "/")
                assert not posix.startswith("enterprise/"), module
                assert "/enterprise/" not in posix, module
                assert not Path(posix).name.startswith("license-"), module
    assert len(names) == EXPECTED_MODULES


def test_license_chains_retained():
    """逐件许可证链：Rakazo NOTICE 的 OpenMausBot/hermes-official-
    plugins 适配链、OpenMausBot Antigravity 声明与 MIT->Apache 改授、
    Paperclip/Hermes 子许可不假定全仓。"""
    rakazo_notice = (ROOT / "src/integrations/rakazo/NOTICE.txt").read_text(
        encoding="utf-8")
    rakazo_notices = (
        ROOT / "src/integrations/rakazo/THIRD_PARTY_NOTICES.md").read_text(
        encoding="utf-8")
    for text in (rakazo_notice, rakazo_notices):
        assert "OpenMausBot" in text and "grok-import" in text
        assert "hermes-official-plugins" in text
    maus_notice = (
        ROOT / "src/integrations/openmausbot/NOTICE.txt").read_text(
        encoding="utf-8")
    maus_notices = (
        ROOT / "src/integrations/openmausbot/THIRD_PARTY_NOTICES.md"
    ).read_text(encoding="utf-8")
    assert "Antigravity" in maus_notice
    assert "relicensed from the MIT" in maus_notice
    assert "Antigravity" in maus_notices
    assert "license-*.ts" in maus_notices
    assert "enterprise/" in maus_notices
    for family in ("paperclip", "hermes"):
        notices = (ROOT / "src" / "integrations" / family
                   / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
        assert "not assumed repo-wide" in notices, family


def test_five_upstream_master_list_in_sync():
    """根级总清单 FIVE-UPSTREAM-COMPLIANCE.md 与五家源包逐字同步，
    源包一改未重生成即红（防 12-17 遗留式漂移再发）。"""
    spec = importlib.util.spec_from_file_location(
        "build_five_upstream_compliance",
        ROOT / "scripts" / "build_five_upstream_compliance.py")
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    committed = (ROOT / "docs" / "compliance"
                 / "FIVE-UPSTREAM-COMPLIANCE.md").read_text(encoding="utf-8")
    assert builder.build() == committed


def test_notices_section7_identical_and_covers_every_module():
    """notices 模板（生成源）与随仓快照第 7 节逐字一致，且 20 件
    逐件在节内有条目（新移植只进一处即红）。"""
    template = (ROOT / "packaging" / "third-party-notices.template.txt") \
        .read_text(encoding="utf-8")
    snapshot = (ROOT / "docs" / "compliance" / "THIRD-PARTY-NOTICES.txt") \
        .read_text(encoding="utf-8")
    tpl7 = template[template.index("## 7. 上游移植模块"):]
    snap7 = snapshot[snapshot.index("## 7. 上游移植模块"):]
    assert tpl7 == snap7
    assert f"含 {EXPECTED_MODULES} 个移植模块" in tpl7
    for family in FAMILIES:
        for module in _family_sbom(family)["modules"]:
            marker = module["jarvis_path"]
            if Path(marker).stem == "__init__":
                marker = str(Path(marker).parent)
            assert Path(marker).name in tpl7, (family, module)
