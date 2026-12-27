"""Single-source IPC contract parity (dual-engine fifth batch B).

The contract lives twice by necessity -- sidecar/src/protocol.ts and
src/dual_engine/protocol.py -- plus a dispatch switch in
sidecar/src/server.ts and call sites in src/dual_engine/*.py. These
tests fail if any of those surfaces drift: method set, error codes,
constants, envelope shape, spaceless-op list, statelessness (no
write methods / no fs writes in the sidecar), and the Node pin
surfaces + Windows staging hash gate (manifest is the one authority;
the workflow must read the hash from it, never hardcode a copy).
"""
from __future__ import annotations

import ast
import json
import re
from pathlib import Path

from src.dual_engine import protocol as py

ROOT = Path(__file__).resolve().parents[1]
TS_PROTOCOL = (ROOT / "sidecar/src/protocol.ts").read_text(encoding="utf-8")
TS_SERVER = (ROOT / "sidecar/src/server.ts").read_text(encoding="utf-8")


def _ts_method_schemas_block() -> str:
    start = TS_PROTOCOL.index("export const METHOD_SCHEMAS")
    end = TS_PROTOCOL.index("export const REQUEST_ENVELOPE_SCHEMA")
    return TS_PROTOCOL[start:end]


def _ts_methods() -> set[str]:
    block = _ts_method_schemas_block()
    # Top-level keys sit at two-space indent: `  handshake: {` /
    # `  "computer.lease": opMethod(1),`
    return set(re.findall(r'^  "?([a-z][a-z0-9_.]*)"?:', block, re.M))


def test_method_set_single_source():
    py_methods = set(py.METHOD_SCHEMAS)
    assert _ts_methods() == py_methods
    dispatch_cases = set(re.findall(r'case "([a-z][a-z0-9_.]*)":', TS_SERVER))
    assert dispatch_cases == py_methods
    assert len(py_methods) == 359  # +usage.value (346th A) +checkpoint.value (345th A) +remote.value (344th A) +circuit.value (343rd A) +cost.value (342nd A) +budget.value (341st A) +voice.value (340th A) +speech.value (339th A) +price.value (338th A) +callback.value (337th A) +warning.value (336th A) +delivery.value (335th A) +rate.value (334th A) +timbre.value (333rd A) +pitch.value (332nd A) +volume.value (331st A) +bool.value (330th A) +count.value (329th A) +size.value (328th A) +duration.value (327th A) +ratio.value (326th A) +money.amount (325th A) +list.pagination (324th A) +security.expiry (323rd A) +pool.bounds (322nd A) +error.detail (321st A) +security.acl (320th A) +security.totp (319th A) +tech.api_debug (318th A) +tech.db_guard (317th A) +money.time (316th A) +space.legacy_claim (315th A) +security.upload_scan (314th A) +calendar.store (313th A) +office.esign (312th A) +life.household (311th A) +life.shopping (310th A) +email.rules (308th A) +opinion.monitor (307th A) +contract.review (306th A) +support.draft (305th A) +voice.simultaneous (304th A) +music.playlists (302nd A) +social.queue (303rd A) +agent.cli (301st A) +memory.cli (300th A) +backup.path_rewrite (299th A) +skill.binding (298th A) +rss.subscription (297th A) +correction.rules (296th A) +health.remind (295th A) +supplier.compare (294th A) +intel.report (293rd A) +model.registry (292nd A) +ai.distill_retrieval (291st A) +reasoning.chain_of_thought (290th A) +reasoning.deductive (289th A) +media.image_format (288th A) +desktop.firewall (287th A) +desktop.about (286th A) +music.metadata (285th A) +music.midi (284th A) +ops.ingest_job (283rd A) +ops.event_json_safe (282nd A) +ops.signal_coalesce (281st A) +ops.kernels_registry_lookup (280th A) +ops.kernels_init_shutdown (279th A) +ops.kernels_transition (278th A) +ops.kernels_drive_all (277th A) +ops.kernels_snapshot (276th A) +ops.kernels_lifecycle (275th A) +ops.alerts_list (274th A) +ops.owner_summary (273rd A) +data.competitor_watch (272nd A) +office.invoice_fields (271st A) +intel.recommend_intent (270th A) +intel.evaluate_plan (269th A) +security.phishing (268th A) +context.budget (267th A) +intel.decision (266th A) +life.trips (265th A) +cost_routing.grade (264th A) +avatar_id.validate (263rd A) +desktop.no_window_flags (262nd A) +listeners.remove (261st A) +alerts.sinks (260th A) +gateway.stop_log (259th A) +window.icon (258th A) +tray.icons (257th A) +upgrade.version (256th A) +html.text (255th A) +link.header (254th A) +web.extract (253rd A) +center.status (252nd A) +iso.time (251st A) +artifacts.cli (250th A) +search.tokens (249th A) +intel.correction (248th A) +build.info (247th A) +dependency.probe (246th A) +sqlite.no_mmap (245th A) +process.pid_probe (244th A) +system.metrics (243rd A) +hooks.dead_letter (242nd A) +stats.percentile (241st A) +batch.chunked (240th A) +window.sliding (239th A) +archive.dated (238th A) +text.decode (237th A) +life.care (236th A) +voice.turns (235th A) +office.business_card (234th A) +survey.analysis (233rd A) +feature.flags (232nd A) +text.table (231st A) +upload.resumable (230th A) +media.image_batch (229th A) +intel.graph_summary (228th A) +data.market_intel (227th A) +skill.library (226th A) +activity.rows (225th A) +computer.status (224th A) +connections.status (223rd A) +team.reconcile (222nd A) +adapter.catalog (221st A) +collab.edit (220th A) +edge.readiness (219th A) +topo.sort (218th A) +data.report (217th A) +data.anomaly (216th A) +life.study (215th A) +office.doc_comments (214th A) +office.meeting (213th A) +office.scheduling (212th A) +causal.world (211th A) +dr.readiness (210th A) +semver.judgement (209th A) +disk.full (208th A) +capacity.budget (207th A) +canary.gate (206th A) +multipart.form (205th A) +date.shape (204th A) +pkce.verifier (203rd A) +csv.guard (202nd A) +byte.format (201st A) +builtin.wrapper (200th A) +deep_research.tool (199th A) +plugin.tool (198th A) +media.tool (197th A) +research.tool (196th A) +code.runner (195th A) +file.tool (194th A) +memory.tool (193rd A) +knowledge.filetype (192nd A) +datetime.tool (191st A) +name.clean (190th A) +skill.frontmatter (189th A) +brand.judgement (188th A) +session.lifecycle (187th A) +voice.vad (186th A) +voice.stt (185th A) +voice.tts (184th A) +voice.audio_decode (183rd A) +voice.diarization (182nd A) +ocr.judgement (181st A) +voice.translate (180th A) +task.priority (179th A) +reminder.settings (178th A) +scheduler.daily_run (177th A) +scheduler.interval_chain (176th A) +scheduler.tick_trigger (175th A) +cost.anomaly_job (174th A) +intel.weekly (173rd A) +system.jobs (172nd A) +intel.budget (171st A) +barcode.decode (170th A) +llm.json (169th A) +pdf.render (168th A) +media.video (167th A) +media.image (166th A) +shell.cli (165th A) +github.digest (164th A) +suggest.c (163rd A) +cost.metering (162nd A) +chaos.drill (161st A) +brief.daily (160th A) +briefing.morning (159th A) +code.graph (158th A) +evaluation.llm_eval (157th A) +radar.ingest (156th A) +plan.steps (155th A) +reminders.cli (154th A) +solution.cli (153rd A) +org.cli (152nd A) +cost.cli (151st A) +research.deep (150th A) +content.patrol (149th A) +markdown.structure (148th A) +upgrade.file_manifest (147th A) +knowledge.chunk (146th A) +skill.draft_review (145th A) +skill.record (144th A) +skill.dependency (143rd A) +org.template (142nd A) +seo.structure (141st A) +org.snapshot (140th A) +scenario.validation (139th A) +registry.fields (138th A) +office.layout (137th A) +routine.config (136th A) +rebuttal.judgement (135th A) +perception.judgement (134th A) +difficulty.classify (133rd A) +model.failure (132nd A) +file.classify (131st A) +upstream.error (130th A) +team.summary (129th A) +employees.quality (128th A) +connectapps.summary (127th A) +projects.summary (126th A) +meetings.link (125th A) +plugins.list (124th A) +owner.entries (123rd A) +chat.nav (122nd A) +offline.status (121st A) +mcp.presets (120th A) +documents.limits (119th A) +ledger.judgement (118th A) +inbox.triage (117th A) +contract.expiry (116th A) +log.cluster (115th A) +teach.draft (114th A) +death.diagnosis (113th A) +memory.sleep (112th A) +evaluation.aggregate (111th A) +metrics.usage_spend (110th A) +metrics.task_dimensions (109th A) +metrics.anomaly_thresholds (108th A) +metrics.scenario_defaults (107th A) +forecast.presentation (106th A) +usage.report (105th A) +economy.billing (104th A) +skill.manifest (103rd A) +skill.usage (102nd A) +orchestration.aggregate (101st A) +assignment.select (hundredth A) +utf16.slice (ninety-ninth A) +briefing.speech (ninety-eighth A) +notify.shorten (ninety-seventh A) +export.safe_name (ninety-sixth A) +voice.subtitle_segments (ninety-fifth A) +selfmod.evidence (ninety-fourth A) +upgrade.console_contract (ninety-third A) +upgrade.separation (ninety-second A) +model.discovery (ninety-first A) +golden.regression (ninetieth A) +working.memory (eighty-ninth A) +decision.twin (eighty-eighth A)  +data.retention +job.execute +knowledge.abstention +runtime.agent +review.debate +license.assessment +version.change +intel.proposal +probation.gate +intel.capability +vendor.preset +forecast.series +stats.descriptive +artifacts.report +rate.judgement +evaluation.metrics +evaluation.agreement +ops.token_report +evaluation.report +fleet.status +radar.assessment +cost.anomaly +sizing.estimate +l10k.benchmark +planner.contract +key.limit +governance.dispatch +automation.gate +resource.steward +retention.policy +retention.planning +avatar.presentation +update.channel +update.policy +release.record +compat.matrix +support.ticket +plugin.migration +twa.status +voice.settings +goal.notify +push.ledger +ops.backend_d +ops.overview +ops.daily_summary +ops.balance_alerts +search.fusion +evidence.chain +dashboard.analytics +usage.grouping +ops.drilldown +ops.activity +ops.guard +ops.fleet +rss.status +connectivity.status +reasoning.params +model.pick +routing.quality +verification.verdict +roster.payload +local.model +status.render +health.judgement +benchmark.judgement +layout.ratios +knowledge.gate +verification.checklist +delegation.registry +golden.gate +alert.rule +deletion.proof +breach.window +selfupgrade.state


def test_client_call_literals_subset_of_contract():
    called: set[str] = set()
    for path in (ROOT / "src/dual_engine").glob("*.py"):
        text = path.read_text(encoding="utf-8")
        called |= set(re.findall(r'\.call\(\s*"([a-z]+\.[a-z_]+)"', text))
        # backend-five21: contract modules bind IPC name in CoreContract
        called |= set(re.findall(
            r'ipc_method="([a-z]+\.[a-z_]+)"', text))
    assert called, "expected IPC call literals in src/dual_engine"
    assert called <= set(py.METHOD_SCHEMAS), called - set(py.METHOD_SCHEMAS)


def test_error_codes_mirror():
    ts_block = TS_PROTOCOL[
        TS_PROTOCOL.index("export type ErrorCode"):
        TS_PROTOCOL.index("export class RpcError")]
    ts_codes = set(re.findall(r'"([A-Z][A-Z_]+)"', ts_block))
    assert ts_codes == {code.value for code in py.ErrorCode}


def test_constants_mirror():
    def ts_int(name: str) -> int:
        match = re.search(rf"export const {name} = ([\d_ *]+);", TS_PROTOCOL)
        assert match, name
        return int(eval(match.group(1).replace("_", "")))  # noqa: S307

    assert ts_int("PROTOCOL_VERSION") == py.PROTOCOL_VERSION
    assert ts_int("MAX_BODY_BYTES") == py.MAX_BODY_BYTES
    assert ts_int("TIMESTAMP_WINDOW_MS") == py.TIMESTAMP_WINDOW_MS
    assert f'export const SIDECAR_VERSION = "{py.SIDECAR_VERSION}"' in TS_PROTOCOL
    assert f'export const RPC_PATH = "{py.RPC_PATH}"' in TS_PROTOCOL
    assert f'export const SIGNATURE_HEADER = "{py.SIGNATURE_HEADER}"' in TS_PROTOCOL
    for name, value in (
        ("MIN_NODE_VERSION", py.MIN_NODE_VERSION),
        ("MAX_NODE_VERSION_EXCLUSIVE", py.MAX_NODE_VERSION_EXCLUSIVE),
        ("PINNED_NODE_VERSION", py.PINNED_NODE_VERSION),
    ):
        rendered = ", ".join(str(part) for part in value)
        assert f"export const {name}" in TS_PROTOCOL
        assert f"[{rendered}]" in TS_PROTOCOL, name


def test_envelope_shape_mirror():
    ts_block = TS_PROTOCOL[
        TS_PROTOCOL.index("export const REQUEST_ENVELOPE_SCHEMA"):
        TS_PROTOCOL.index("function typeMatches")]
    ts_required = set(re.findall(
        r'required: \[([^\]]+)\]', ts_block)[0].replace('"', "").split(", "))
    assert ts_required == set(py.REQUEST_ENVELOPE_SCHEMA["required"])
    ts_props = set(re.findall(r"^    ([a-z_]+): \{", ts_block, re.M))
    assert ts_props == set(py.REQUEST_ENVELOPE_SCHEMA["properties"])


def test_spaceless_op_methods_mirror():
    # opMethod(0) == _op_method(0): only lifecycle/approval.face may
    # carry an empty params space (guard then refuses space_missing
    # or serves the spaceless info ops).
    ts_zero = set(re.findall(r'"([a-z.]+)": opMethod\(0\)',
                             _ts_method_schemas_block()))
    py_zero = {
        name for name, schema in py.METHOD_SCHEMAS.items()
        if schema["params"].get("properties", {}).get(
            "space_id", {}).get("minLength") == 0
    }
    assert ts_zero == py_zero == {"computer.lifecycle", "approval.face"}


def test_sidecar_stateless_no_write_surface():
    write_apis = (
        "writeFile", "appendFile", "createWriteStream", "mkdir",
        "rmSync", "renameSync",
    )
    offenders = []
    for path in (ROOT / "sidecar/src").rglob("*.ts"):
        if path.name.endswith(".test.ts"):
            continue
        text = path.read_text(encoding="utf-8")
        for api in write_apis:
            if api in text:
                offenders.append(f"{path.relative_to(ROOT)}:{api}")
        # unlink as a call/member (fs surface), not as a bare
        # judgement keyword: governance-dispatch's tool-category
        # rules legitimately contain the word as data.
        if re.search(r"\bunlink\s*\(|\bunlinkSync\b|\.unlink\b", text):
            offenders.append(f"{path.relative_to(ROOT)}:unlink")
        # truncate as the fs API (bare/member/import name or a
        # *truncate* call), not as a substring of judgement data:
        # cost-anomaly's rows_truncated fact and "truncated" prose
        # are not a write surface (same rule as unlink above).
        if re.search(
            r"\btruncate\b|\btruncateSync\b|\bftruncate(?:Sync)?\b"
            r"|\w*[Tt]runcate\w*\s*\(",
            text,
        ):
            offenders.append(f"{path.relative_to(ROOT)}:truncate")
    assert offenders == []


def test_node_pin_surfaces_single_value():
    manifest = json.loads(
        (ROOT / "packaging/dual-engine-manifest.json").read_text(
            encoding="utf-8"))
    pin = manifest["node"]["version"]
    assert pin == ".".join(str(p) for p in py.PINNED_NODE_VERSION)
    assert (ROOT / ".nvmrc").read_text().strip() == pin
    assert (ROOT / "sidecar/.nvmrc").read_text().strip() == pin
    package = json.loads(
        (ROOT / "sidecar/package.json").read_text(encoding="utf-8"))
    assert pin in package["engines"]["node"]
    toolchain = (ROOT / "packaging/toolchain.py").read_text(encoding="utf-8")
    assert f'"node": "{pin}"' in toolchain
    # Every declared pin surface exists on disk.
    for surface in manifest["node"]["pin_surfaces"]:
        assert (ROOT / surface.split()[0]).is_file(), surface


def test_windows_ci_hash_gate_reads_manifest_not_copy():
    workflow = (ROOT / ".github/workflows/windows-installer.yml").read_text(
        encoding="utf-8")
    manifest = json.loads(
        (ROOT / "packaging/dual-engine-manifest.json").read_text(
            encoding="utf-8"))
    pin = manifest["node"]["version"]
    assert f'node-version: "{pin}"' in workflow
    # Staging gate reads the official hash from the manifest (single
    # authority) and fails closed; no hardcoded hash copy to drift.
    assert "official_sha256" in workflow
    assert "Get-FileHash" in workflow
    official = manifest["node"]["official_sha256"]["win-x64/node.exe"]
    assert official not in workflow
    # Eleventh C: staged LICENSE hash gate reads the manifest
    # registration too, never a hardcoded copy.
    assert "license_sha256" in workflow
    assert manifest["node"]["license_sha256"] not in workflow
    # Twelfth C: artifact runtime-node set is relative-path exact
    # (not name-only) and payload LICENSE is hash-checked
    # directly against the payload manifest registration.
    assert "runtimeRoot" in workflow
    assert "payloadLicenseActual" in workflow
    assert "$payloadManifest.node.license_sha256" in workflow
    assert re.fullmatch(r"[0-9a-f]{64}", official)
    # Sidecar cores run on the pinned runtime before bundling, and
    # the workflow publishes no Release by itself.
    assert 'node --test "sidecar/src/**/*.test.ts"' in workflow
    assert "action-gh-release" not in workflow
    assert "gh release" not in workflow


def test_contract_ci_covers_all_dual_engine_tests():
    """The contract workflow must run every dual-engine test file.

    Sixth batch C gap: the pytest list named 5 of 12
    test_dual_engine_*.py files -- budget.policy (new in fifth A),
    gate, security, routines, idle, computer contract and the Space
    suites could drift without this workflow ever running them.
    Enumerate from disk so a new test file fails here until CI
    lists it (no silent coverage hole).
    """
    workflow = (ROOT / ".github/workflows/dual-engine-contract.yml").read_text(
        encoding="utf-8")
    on_disk = sorted(
        path.name for path in (ROOT / "tests").glob("test_dual_engine_*.py"))
    assert on_disk, "no dual-engine tests found"
    for name in on_disk:
        assert f"tests/{name}" in workflow, (
            f"{name} not run by dual-engine-contract CI")
    # SBOM/NOTICES surfaces the pack-sbom tests read must also
    # trigger the workflow, or compliance drift merges untested.
    for surface in ("docs/compliance/sbom-cyclonedx.json",
                    "docs/compliance/THIRD-PARTY-NOTICES.txt",
                    "packaging/third-party-notices.template.txt",
                    "scripts/generate_sbom.py"):
        assert surface in workflow, surface
    # Seventh C: packaging/installer surfaces the staging tests read
    # must trigger the workflow, and every triggered test file must
    # actually run (installer/toolchain tests triggered but never
    # ran -- a silent coverage hole of the same class).
    # Eighth C: the real Windows build consumes jarvis.iss (not
    # the NSI), smoke/venv-prep/upgrade-manager and the locked
    # dependency surfaces; changes there must trigger this gate.
    for surface in ("installer/jarvis.iss",
                    "packaging/smoke_payload.py",
                    "packaging/prepare_release_venv.ps1",
                    "src/upgrade/manager.py",
                    "pyproject.toml", "uv.lock"):
        assert workflow.count(f'"{surface}"') == 2, surface
    for surface in ("packaging/build_windows_installer.ps1",
                    "packaging/make_release.py",
                    "packaging/verify_payload_clean.py",
                    "packaging/third_party_notices.py",
                    "packaging/TOOLCHAIN.md",
                    "installer/jarvis-setup.nsi",
                    "Install-Jarvis.ps1",
                    "src/desktop/diagnostics.py"):
        assert workflow.count(f'"{surface}"') == 2, surface
    # Tenth C: post-install hash / upgrade archive / build
    # manifest / install-lifecycle surfaces and the manifest
    # version-authority test must trigger and run -- the latter
    # went red at the seventh/eighth exactification unseen
    # because this workflow neither triggered on nor ran it.
    for surface in ("src/common/install_manifest.py",
                    "src/upgrade/archive.py",
                    "packaging/build_info.py",
                    "scripts/acceptance/install_lifecycle_e2e.ps1",
                    "tests/test_packaging_version_authority_equivalence.py"):
        assert workflow.count(f'"{surface}"') == 2, surface
    # Eleventh C: the ui2 packaging test reads both ui2 trees;
    # changes there must trigger this workflow (it runs the test).
    for surface in ("ui2-clean/**", "ui2-workbench/**"):
        assert workflow.count(f'"{surface}"') == 2, surface
    # Thirteenth C: generate_sbom derives the root SBOM from
    # requirements.txt and the per-family integration SBOM /
    # license / notice registrations, and third-party notices
    # read packaging/licenses -- changes there must trigger this
    # workflow or compliance drift merges untested.
    for surface in ("requirements.txt",
                    "src/integrations/*/SBOM-*.json",
                    "src/integrations/*/LICENSE.txt",
                    "src/integrations/*/NOTICE.txt",
                    "src/integrations/*/THIRD_PARTY_NOTICES.md",
                    "packaging/licenses/**"):
        assert workflow.count(f'"{surface}"') == 2, surface
    # Fourteenth C: the Python adapter call sites the contract
    # suites import (member/email policy, rakazo email/message
    # adapters, paperclip budget, hermes skill draft) must
    # trigger this workflow like the tasks/gateway/workflow/
    # computer call sites already did -- drift there merged
    # without the contract ever running.
    for surface in ("src/company_space/member_policy.py",
                    "src/company_space/email_policy.py",
                    "src/company_space/roles.py",
                    "src/integrations/rakazo/email_typo.py",
                    "src/integrations/rakazo/organization_domains.py",
                    "src/integrations/rakazo/message_pages.py",
                    "src/integrations/paperclip/budget_policy.py",
                    "src/integrations/hermes/skill_draft.py"):
        assert workflow.count(f'"{surface}"') == 2, surface
    # Fifteenth C: enumerate every Python caller importing the
    # dual-engine adapters from disk -- estop/loopback/computer/
    # gateway-health/routines call sites were missing from the
    # trigger surface while sibling callers were listed, and a
    # new caller must fail here until CI triggers on it.
    callers = sorted(
        path.relative_to(ROOT).as_posix()
        for path in (ROOT / "src").rglob("*.py")
        if "src/dual_engine/" not in path.as_posix()
        and "dual_engine" in path.read_text(
            encoding="utf-8", errors="replace"))
    assert callers, "no dual-engine Python callers found"
    for surface in callers:
        assert workflow.count(f'"{surface}"') == 2, surface
    # Sixteenth C: the pytest harness itself and the license
    # inventory derivation (DUAL-ENGINE-SBOM append items feed
    # compliance/LICENSE-INVENTORY) must trigger and run --
    # inventory drift merged untested while the SBOM trigger
    # fired a workflow that never ran its test.
    for surface in ("tests/conftest.py",
                    "scripts/license_inventory.py",
                    "compliance/LICENSE-INVENTORY.json",
                    "compliance/LICENSE-INVENTORY.md",
                    "tests/w5_platform/test_e21_license_inventory.py"):
        assert workflow.count(f'"{surface}"') == 2, surface
    # Seventeenth C: surfaces the run list reads/imports that
    # never triggered this workflow -- BEFORE-INSTALL text
    # (ui2 packaging test), the IPC framing authority and
    # principal-names/guard imports of the dual-engine
    # suites, and the desktop entry required-file surface.
    for surface in ("installer/assets/BEFORE-INSTALL.txt",
                    "src/common/http11_framing.py",
                    "src/common/principal_names.py",
                    "src/computer/guard.py",
                    "scripts/jarvis_desktop.py"):
        assert workflow.count(f'"{surface}"') == 2, surface
    run_list = workflow.split("-m pytest", 1)[1]
    for name in ("test_installer_required_files.py",
                 "test_toolchain_pins.py",
                 "test_installer_hash_check.py",
                 "test_packaging_ui2_workbench.py",
                 "test_sidecar_convergence.py",
                 "test_packaging_version_authority_equivalence.py"):
        assert f"tests/{name}" in run_list, name
    assert "tests/w5_platform/test_e21_license_inventory.py" \
        in run_list
    # Eighteenth C: the run list is one shell command joined by
    # backslash continuations -- a missing continuation left
    # the license-inventory line as its own command (never run
    # by pytest) while every substring check above still
    # passed. Every listed test line but the last must continue.
    run_lines = [
        line.strip() for line in run_list.splitlines()
        if line.strip().startswith("tests/")]
    assert run_lines, "contract CI pytest run list is empty"
    for line in run_lines[:-1]:
        assert line.endswith("\\"), (
            f"contract CI run list line lacks continuation: {line}")


def _tuple_assign(rel: str, name: str) -> set[str]:
    tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        targets = []
        if isinstance(node, ast.Assign):
            targets = node.targets
        elif isinstance(node, ast.AnnAssign):
            targets = [node.target]
        if any(isinstance(x, ast.Name) and x.id == name for x in targets):
            return set(ast.literal_eval(node.value))
    raise AssertionError(f"{name} not found in {rel}")


def test_required_surfaces_cover_dual_payload():
    """Every required-file surface must carry the full dual-engine
    payload file set from the manifest (seventh C: build script,
    upgrade release and payload-hygiene gate each missed SBOM /
    LICENSE, so a tree missing them passed those gates)."""
    manifest = json.loads(
        (ROOT / "packaging/dual-engine-manifest.json").read_text(
            encoding="utf-8"))
    payload_files = {
        path for path in manifest["bundling"]["payload_paths"]
        if not path.endswith("/")}
    payload_files.add(manifest["sidecar"]["entry"])
    assert payload_files == {
        "go-engine/bin/jarvis-go-engine.exe",
        "runtime-node/node.exe", "runtime-node/LICENSE",
        "packaging/dual-engine-manifest.json",
        "compliance/DUAL-ENGINE-SBOM.json", "sidecar/src/server.ts"}
    assert payload_files <= _tuple_assign(
        "packaging/make_release.py", "REQUIRED_RELEASE_FILES")
    assert payload_files <= _tuple_assign(
        "packaging/verify_payload_clean.py", "REQUIRED_INSTALL_FILES")
    build = (ROOT / "packaging/build_windows_installer.ps1").read_text(
        encoding="utf-8")
    windows_ci = (
        ROOT / ".github/workflows/windows-installer.yml").read_text(
        encoding="utf-8")
    for rel in payload_files:
        assert rel.replace("/", "\\") in build, rel
        assert rel.replace("/", "\\") in windows_ci, rel
    # Eighth C: post-install required surfaces (diagnostics /
    # Install-Jarvis.ps1 / NSI / stage_payload 16-item list) must
    # carry the same payload set -- a tree missing LICENSE/manifest/
    # SBOM previously passed the installed self-check as complete.
    diagnostics = (ROOT / "src/desktop/diagnostics.py").read_text(
        encoding="utf-8")
    ps1 = (ROOT / "Install-Jarvis.ps1").read_text(encoding="utf-8-sig")
    nsi = (ROOT / "installer/jarvis-setup.nsi").read_text(
        encoding="utf-8")
    stage = (ROOT / "packaging/stage_payload.py").read_text(
        encoding="utf-8")
    for rel in payload_files:
        assert f'"{rel}"' in diagnostics, rel
        assert f'"{rel}"' in ps1, rel
        assert rel.replace("/", "\\") in nsi, rel
        assert f'"{rel}"' in stage, rel
    # Windows CI payload verification hashes the payload node.exe
    # against the manifest and the payload manifest against source
    # (existence alone let a corrupted/swapped payload ship).
    assert "payload node.exe SHA256" in windows_ci
    assert "payload dual-engine-manifest.json != source" in windows_ci


def test_post_assembly_dual_gate_surfaces():
    """Ninth C: gates after stage_payload only checked existence
    (smoke checked nothing dual-engine at all), so a swapped
    node.exe / tampered manifest pair / leaked sidecar test /
    extra runtime-node binary passed the whole local chain.
    smoke, verify, make_release and windows CI must all run the
    one dual_engine_payload check (CI: SBOM identity + exact
    runtime-node set), and the contract workflow must trigger on
    the probe-tree builder and the shared gate module."""
    smoke = (ROOT / "packaging/smoke_payload.py").read_text(
        encoding="utf-8")
    assert "check_dual_engine_payload" in smoke
    assert '"dual_engine_payload"' in smoke
    verify = (ROOT / "packaging/verify_payload_clean.py").read_text(
        encoding="utf-8")
    assert "check_dual_engine_payload" in verify
    assert '"runtime-node/"' in verify  # secret scan skips the binary
    make_release = (ROOT / "packaging/make_release.py").read_text(
        encoding="utf-8")
    assert "check_dual_engine_payload" in make_release
    stage = (ROOT / "packaging/stage_payload.py").read_text(
        encoding="utf-8")
    entry_block = stage.split("entry_files = {", 1)[1].split("}", 1)[0]
    for rel in ("runtime-node/LICENSE",
                "packaging/dual-engine-manifest.json",
                "compliance/DUAL-ENGINE-SBOM.json"):
        assert rel in entry_block, rel
    windows_ci = (
        ROOT / ".github/workflows/windows-installer.yml").read_text(
        encoding="utf-8")
    assert "payload DUAL-ENGINE-SBOM.json != source" in windows_ci
    assert "runtime-node payload set != node.exe + LICENSE" in windows_ci
    # Tenth C: artifact sidecar content (not just set) and payload
    # LICENSE identity against the staged official file.
    assert "sidecar payload content != source" in windows_ci
    assert "payload runtime-node LICENSE != staged official LICENSE" \
        in windows_ci
    workflow = (ROOT / ".github/workflows/dual-engine-contract.yml") \
        .read_text(encoding="utf-8")
    for surface in ("packaging/dual_engine_payload.py",
                    "packaging/build_release.py"):
        assert workflow.count(f'"{surface}"') == 2, surface


def test_forbidden_state_write_methods_mirror():
    """State-write methods are refused by name on both sides of the
    contract (B-15 anti double-write, gov takeover D): the TS and
    Python sets must be identical and disjoint from METHOD_SCHEMAS,
    and the server must check the set before schema lookup so the
    refusal is explicit, not an unknown-method shrug."""
    block = TS_PROTOCOL[
        TS_PROTOCOL.index("FORBIDDEN_STATE_WRITE_METHODS"):
        TS_PROTOCOL.index("REQUEST_ENVELOPE_SCHEMA")]
    ts_forbidden = set(re.findall(r'"([a-z]+\.[a-z_]+)"', block))
    assert ts_forbidden == set(py.FORBIDDEN_STATE_WRITE_METHODS)
    assert not (ts_forbidden & set(py.METHOD_SCHEMAS))
    assert "FORBIDDEN_STATE_WRITE_METHODS.has(method)" in TS_SERVER
    assert "js.syntax_check" in (
        ROOT / "sidecar/src/job.ts").read_text(encoding="utf-8")
