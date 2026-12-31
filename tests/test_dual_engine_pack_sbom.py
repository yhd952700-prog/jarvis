"""双引擎第二批 B：sidecar 入安装包清单 + 总 SBOM/NOTICES + Node 钉版。

钉住四件事，任一漂移即红：
* Node 钉版面统一为 24.24.0（满足 Rakazo ^24.24）：manifest /
  sidecar package.json engines / .nvmrc / sidecar/.nvmrc /
  toolchain PINNED；本机 v24.22.1 差距如实登记，不假称已升。
* sidecar 入 payload 组装机制（stage_payload.copy_sidecar）与
  17 项必备文件清单（diagnostics/PS1/NSI/stage 四处同步由
  test_installer_required_files 钉住，这里钉内容在位）。
* compliance/DUAL-ENGINE-SBOM.json（bundled）并入总 SBOM：
  generate_sbom 派生 7 件、union 无重复（cpython 不重复追加），
  verify 对缺失/重复 fatal；NOTICES 第 8 节双处在位。
* copy_sidecar 真复制：源码入树、测试文件不入、Node 运行时
  缺失时 Windows 口径 fail-closed、暂存版不符拒绝。
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PIN = "24.24.0"
_OFFICIAL_LICENSE_HEAD = (
    "Node.js is licensed for use as follows:\n\n\"\"\"\n"
    "Copyright Node.js contributors. All rights reserved.\n")


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _manifest() -> dict:
    return json.loads(
        (ROOT / "packaging/dual-engine-manifest.json").read_text(
            encoding="utf-8"))


def test_node_pin_surfaces_unified():
    manifest = _manifest()
    assert manifest["node"]["version"] == PIN
    assert manifest["node"]["engines"] == ">=24.24.0 <25"
    assert "24.22.1" in manifest["node"]["local_gap"]  # 本机差距如实登记
    package = json.loads(
        (ROOT / "sidecar/package.json").read_text(encoding="utf-8"))
    assert package["engines"]["node"] == ">=24.24.0 <25"
    assert not package.get("dependencies")
    assert (ROOT / ".nvmrc").read_text(encoding="utf-8").strip() == PIN
    assert (ROOT / "sidecar/.nvmrc").read_text(
        encoding="utf-8").strip() == PIN
    toolchain = _load("pack_toolchain", "packaging/toolchain.py")
    assert toolchain.PINNED["node"] == PIN
    assert PIN in (ROOT / "packaging/TOOLCHAIN.md").read_text(
        encoding="utf-8")
    # sidecar 版本/入口与 manifest、协议常量同口径（旧 0.1.0/dist 已订正）
    assert manifest["sidecar"]["version"] == package["version"] == "1.0.0"
    assert manifest["sidecar"]["entry"] == "sidecar/src/server.ts"
    assert manifest["bundling"]["status"] == "bundled"
    assert manifest["bundling"]["formal_package_built"] is False


def test_root_sbom_contains_dual_engine_union_no_duplicates():
    gen = _load("pack_generate_sbom", "scripts/generate_sbom.py")
    dual = gen.dual_engine_components()
    assert len(dual) == 356  # 346th A usage-value judgement + 345th A checkpoint-value judgement + 344th A remote-value judgement + 343rd A circuit-value judgement + 342nd A cost-value judgement + 341st A budget-value judgement + 340th A voice-value judgement + 339th A speech-value judgement + 338th A price-value judgement + 337th A callback-value judgement + 336th A warning-value judgement + 335th A delivery-value judgement + 334th A rate-value judgement + 333rd A timbre-value judgement + 332nd A pitch-value judgement + 331st A volume-value judgement + 330th A bool-value judgement + 329th A count-value judgement + 328th A size-value judgement + 327th A duration-value judgement + 326th A ratio-value judgement + 325th A money-amount judgement + 324th A pagination judgement + 323rd A expiry judgement + 322nd A pool-bounds judgement + 321st A error-detail judgement + 320th A acl judgement + 319th A totp judgement + 318th A tech-api-debug judgement + 317th A tech-db-guard judgement + 316th A money-time judgement + 315th A global-legacy judgement + 314th A upload-scan judgement + 313th A calendar-store judgement + 312th A office-esign judgement + 311th A life-household judgement + 310th A life-shopping judgement + openclaw agent-loop-payload + 308th A paperclip email-rules judgement + 307th A paperclip opinion-monitor judgement + 306th A paperclip contract-review judgement + 305th A paperclip support-draft judgement + 304th A paperclip simultaneous judgement + 303rd A paperclip social-queue judgement + 301st A paperclip agent-cli judgement + 300th A paperclip memory-cli judgement + 299th A paperclip path-rewrite judgement + 298th A paperclip skill-binding judgement + 297th A paperclip rss-subscription judgement + 296th A paperclip correction-rules judgement + 295th A paperclip life-health-remind judgement + 294th A paperclip supplier-compare judgement + 293rd A paperclip intel-report judgement + 292nd A paperclip model-registry judgement + 291st A paperclip ai-distill-retrieval judgement + 290th A paperclip reasoning-chain-of-thought judgement + 289th A paperclip reasoning-deductive judgement + 288th A paperclip image-format judgement + 287th A paperclip desktop-firewall judgement + 286th A paperclip desktop-about judgement + 285th A paperclip audio-metadata judgement + 284th A paperclip midi judgement + 283rd A paperclip ingest-job judgement + 282nd A paperclip event-json-safe judgement + 281st A paperclip signal-coalesce judgement + 280th A paperclip kernels-registry-lookup judgement + 279th A paperclip kernels-init-shutdown judgement + 278th A paperclip kernels-transition judgement + 277th A paperclip kernels-drive-all judgement + 276th A paperclip kernels-snapshot judgement + 275th A paperclip kernels-lifecycle judgement + 274th A paperclip alerts-list judgement + 273rd A paperclip owner-summary judgement + 272nd A paperclip competitor-watch judgement + 271st A paperclip invoice-fields judgement + 270th A paperclip intel-recommend-intent judgement + 269th A paperclip intel-evaluate-plan judgement + 268th A paperclip phishing judgement + 267th A paperclip context-budget judgement + 266th A paperclip intel-decision judgement + 265th A paperclip life-trips judgement + 264th A paperclip cost-routing judgement + 263rd A paperclip avatar-id judgement + 262nd A paperclip no-window-flags judgement + 261st A paperclip listener-remove judgement + 260th A paperclip alert-sinks judgement + 259th A paperclip stop-log judgement + 258th A paperclip window-icon judgement + 257th A paperclip tray-icons judgement + 256th A paperclip upgrade-version judgement + 255th A paperclip html-text judgement + 254th A paperclip link-header judgement + 253rd A paperclip web-extract judgement + 252nd A paperclip center-status judgement + 251st A paperclip iso-time judgement + 250th A paperclip artifacts-cli judgement + 249th A paperclip search-tokens judgement + 248th A paperclip correction judgement + 247th A paperclip build-info judgement + 246th A paperclip dependency-probe judgement + 245th A paperclip sqlite-no-mmap judgement + 244th A paperclip pid-probe judgement + 243rd A paperclip system-metrics judgement + 242nd A paperclip dead-letter judgement + 241st A paperclip percentile judgement + 240th A paperclip batch chunking judgement + 239th A paperclip sliding window judgement + 238th A paperclip dated archive judgement + 237th A paperclip text decode judgement + 236th A paperclip life care judgement + 235th A paperclip voice turns judgement + 234th A paperclip business card judgement + 233rd A paperclip survey analysis judgement + 232nd A paperclip feature flags judgement + 231st A paperclip text table judgement + 230th A paperclip resumable upload judgement + 229th A paperclip image batch judgement + 228th A paperclip graph summary judgement + 227th A paperclip market intel judgement + 226th A paperclip skill library judgement + 225th A openmausbot activity rows judgement + 224th A rakazo computer status judgement + 223rd A paperclip connections status judgement + 222nd A paperclip team reconcile judgement + 221st A paperclip adapter catalog judgement + 220th A paperclip collab edit judgement + 219th A paperclip edge readiness judgement + 218th A paperclip topo sort judgement + 217th A paperclip data report judgement + 216th A paperclip data anomaly judgement + 215th A paperclip life study judgement + 214th A paperclip office doc-comments judgement + 213th A paperclip office meeting judgement + 212th A paperclip office scheduling judgement + 211th A paperclip causal world judgement + 210th A paperclip dr readiness judgement + 209th A paperclip semver judgement + 208th A paperclip disk full judgement + 207th A paperclip capacity budget judgement + 206th A paperclip canary gate judgement + 205th A paperclip multipart form judgement + openclaw vendor slice A typebox+libphonenumber-js vendored dependencies + 204th A paperclip date shape judgement + 203rd A paperclip pkce verifier judgement + 202nd A paperclip csv guard judgement + 201st A paperclip byte format judgement + 200th A paperclip builtin wrapper judgement + 199th A paperclip deep research tool judgement + 198th A paperclip plugin tool judgement + 197th A paperclip media tool judgement + 196th A paperclip research tool judgement + 195th A paperclip code runner judgement + 194th A paperclip file tool judgement + 193rd A paperclip memory tool judgement + 192nd A paperclip knowledge filetype judgement + 191st A paperclip datetime tool judgement + 190th A paperclip name clean judgement + 189th A paperclip skill frontmatter judgement + 188th A paperclip brand judgement + 187th A paperclip session-lifecycle judgement + 186th A paperclip vad judgement + 185th A paperclip stt judgement + 184th A paperclip tts judgement + 183rd A paperclip audio-decode judgement + 182nd A paperclip diarization judgement + 181st A paperclip ocr judgement + 180th A paperclip voice-translate judgement + 179th A paperclip task-priority judgement + 178th A paperclip reminder-settings judgement + 177th A paperclip daily-run judgement + 176th A paperclip interval-chain judgement + 175th A paperclip tick-trigger judgement + 174th A paperclip cost-anomaly-job judgement + 173rd A paperclip intel-weekly judgement + 172nd A paperclip system-jobs judgement + 171st A paperclip intel-budget judgement + 170th A paperclip barcode judgement + 169th A paperclip llm-json judgement + 168th A paperclip pdf-render judgement + 167th A paperclip media-video judgement + 166th A paperclip media-image judgement + 165th A paperclip shell-cli judgement + 164th A paperclip github-digest judgement + 163rd A paperclip suggest-C judgement + 162nd A paperclip cost metering judgement + 161st A paperclip chaos drill judgement + 160th A paperclip daily brief judgement + 159th A paperclip morning briefing judgement + 158th A paperclip code graph judgement + 157th A paperclip llm eval judgement + 156th A paperclip radar ingest judgement + 155th A paperclip plan steps judgement + 154th A paperclip reminders cli judgement + 153rd A paperclip solution cli judgement + 152nd A paperclip org cli judgement + 151st A paperclip cost cli judgement + 150th A paperclip deep research judgement + 149th A paperclip content patrol judgement + 148th A paperclip markdown structure judgement + 147th A paperclip upgrade file manifest judgement + 146th A paperclip knowledge chunk judgement + 145th A paperclip skill draft review judgement + 144th A paperclip skill record judgement + 143rd A paperclip skill dependency judgement + 142nd A paperclip org template judgement + 141st A paperclip seo structure judgement + 140th A paperclip org snapshot judgement + 139th A paperclip scenario validation judgement + 138th A paperclip registry field judgement + 137th A paperclip office layout judgement + 136th A paperclip routine config judgement + 135th A paperclip rebuttal judgement + 134th A paperclip perception judgement + 133rd A paperclip difficulty judgement + 132nd A paperclip model failure judgement + 131st A paperclip file classify + 130th A paperclip upstream error + 129th A paperclip team summary + 128th A paperclip employee quality + 127th A paperclip connect-apps summary + 126th A paperclip project summary + 125th A paperclip meeting link + 124th A paperclip plugin list + 123rd A paperclip owner entries + 122nd A paperclip chat nav + 121st A paperclip offline status + 120th A paperclip mcp preset + 119th A paperclip document limits + 118th A paperclip ledger judgement + 117th A paperclip inbox triage + 116th A paperclip contract expiry + 115th A paperclip log cluster + 114th A paperclip teach draft + 113th A paperclip death diagnosis + 112th A paperclip memory sleep + 111th A paperclip evaluation aggregate + 110th A paperclip usage spend + 109th A paperclip task dimensions + 108th A paperclip anomaly thresholds + 107th A paperclip scenario defaults + 106th A paperclip forecast presentation + 105th A paperclip usage report + 104th A paperclip economy billing + 103rd A paperclip skill manifest + 102nd A paperclip skill usage + 101st A paperclip aggregate result + hundredth A paperclip assignment select + ninety-ninth A openclaw utf16 slice + ninety-eighth A paperclip briefing speech + ninety-seventh A paperclip notify shorten + ninety-sixth A paperclip safe name + ninety-fifth A paperclip subtitle segments + ninety-fourth A paperclip selfmod evidence + ninety-third A paperclip console contract + ninety-second A paperclip separation audit + ninety-first A paperclip model discovery + ninetieth A paperclip golden regression + eighty-ninth A paperclip working memory + eighty-eighth A paperclip decision twin + eighty-seventh A paperclip backup retention + eighty-sixth A paperclip selfupgrade state + eighty-fifth A paperclip breach window + eighty-fourth A paperclip deletion proof + eighty-third A paperclip alert rule + eighty-second A paperclip golden gate + eighty-first A hermes delegation registry + eightieth A paperclip verification checklist + seventy-ninth A paperclip knowledge gate + seventy-eighth A rakazo layout ratios + seventy-seventh A paperclip benchmark judgement + seventy-sixth A paperclip health judgement + seventy-fifth A paperclip status render + seventy-fourth A paperclip local model + seventy-third A paperclip roster payload + seventy-second A paperclip verification verdict + seventy-first A paperclip routing quality + seventieth A paperclip model pick + sixty-ninth A paperclip reasoning params + sixty-eighth A paperclip connectivity status + sixty-seventh A paperclip rss status + sixty-sixth A paperclip ops fleet + sixty-fifth A paperclip ops guard + sixty-fourth A paperclip ops activity + sixty-third A paperclip ledger drilldown + sixty-second A paperclip usage grouping + sixty-first A paperclip dashboard analytics + sixtieth A paperclip evidence chain + fifty-ninth A paperclip search fusion + fifty-eighth A paperclip balance alerts + fifty-seventh A paperclip daily summary + fifty-sixth A paperclip ops overview + fifty-fifth A paperclip backend-d status + fifty-fourth A paperclip push ledger + fifty-third A paperclip goal notify + fifty-second A paperclip voice settings + fifty-first A paperclip twa status + fiftieth A paperclip plugin migration + forty-ninth A paperclip support ticket + forty-eighth A paperclip compat matrix + forty-seventh A paperclip release record + forty-sixth A paperclip update policy + forty-fifth A paperclip update channel + forty-fourth A paperclip avatar presentation + forty-third A paperclip retention planning + forty-second A paperclip retention policy + forty-first A paperclip resource steward + fortieth A paperclip automation gate + thirty-ninth A paperclip governance dispatch + thirty-eighth A paperclip key limit + thirty-seventh A paperclip planner contract + thirty-sixth A paperclip l10k benchmark + thirty-fifth A paperclip sizing estimate + thirty-fourth A paperclip cost anomaly + thirty-third A paperclip radar assessment + thirty-second A paperclip fleet status + thirty-first A paperclip evaluation report + thirtieth A paperclip ops token report + twenty-ninth A paperclip agreement metrics + twenty-eighth A paperclip evaluation metrics + twenty-seventh A paperclip rate judgement + twenty-sixth A paperclip artifact report + twenty-fifth A paperclip descriptive stats + twenty-fourth A paperclip series forecast + twenty-third A paperclip vendor preset + twenty-second A paperclip intel capability + twenty-first A paperclip probation gate + twentieth A paperclip intel proposal + nineteenth C jarvis-go-engine + nineteenth A paperclip version change + agno/crewai review debate split registration (v4-review, nineteenth merge form fix) + eighteenth A paperclip license assessment + seventeenth A paperclip knowledge abstention + sixteenth A hermes data retention + fifteenth A paperclip audit reconcile + fourteenth A paperclip bot patrol + thirteenth A rakazo reminder time + twelfth A rakazo natural schedule + eleventh A paperclip workflow definition + node + sidecar + 五家移植件 + rakazo idle/wake + rakazo routines schedule + paperclip budget policy + rakazo account email + rakazo member policy + rakazo message pages + hermes skill draft + openmausbot skill package plan
    data = json.loads(
        (ROOT / "docs/compliance/sbom-cyclonedx.json").read_text(
            encoding="utf-8"))
    names = [c["name"] for c in data["components"]]
    assert len(names) == len(set(names)), "总 SBOM 组件名重复"
    by_name = {c["name"]: c for c in data["components"]}
    assert by_name["node"]["version"] == PIN
    assert by_name["node"]["licenses"][0]["license"]["id"] == "MIT"
    assert by_name["jarvis-node-sidecar"]["version"] == "1.0.0"
    # cpython 只登记一次（native），dual-engine 不重复追加
    assert names.count("cpython") == 1
    assert by_name["cpython"]["version"] == _manifest()["python"]["version"]
    for component in dual:
        assert by_name[component["name"]]["version"] == component["version"]
    assert gen.verify(ROOT / "docs/compliance/sbom-cyclonedx.json") == 0


def test_sbom_verify_rejects_missing_or_duplicate_dual(tmp_path):
    gen = _load("pack_generate_sbom2", "scripts/generate_sbom.py")
    data = json.loads(
        (ROOT / "docs/compliance/sbom-cyclonedx.json").read_text(
            encoding="utf-8"))
    missing = dict(data, components=[
        c for c in data["components"] if c["name"] != "node"])
    path = tmp_path / "missing.json"
    path.write_text(json.dumps(missing), encoding="utf-8")
    assert gen.verify(path) == 1
    duplicate = dict(data, components=data["components"] + [
        next(c for c in data["components"] if c["name"] == "node")])
    path.write_text(json.dumps(duplicate), encoding="utf-8")
    assert gen.verify(path) == 1
    # append 幂等：对已并入的 SBOM 再追加字节不变
    candidate = tmp_path / "sbom.json"
    candidate.write_bytes(
        (ROOT / "docs/compliance/sbom-cyclonedx.json").read_bytes())
    gen.append_dual_engine_components(candidate)
    assert candidate.read_bytes() == (
        ROOT / "docs/compliance/sbom-cyclonedx.json").read_bytes()


def test_notices_section8_both_surfaces():
    for rel in ("packaging/third-party-notices.template.txt",
                "docs/compliance/THIRD-PARTY-NOTICES.txt"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "## 8. 双引擎（Node sidecar）随包组件" in text, rel
        assert "Node.js 24.24.0" in text, rel
        assert "runtime-node/LICENSE" in text, rel
    notices = _load("pack_notices", "packaging/third_party_notices.py")
    assert notices.DUAL_ENGINE_MARKERS


def test_copy_sidecar_stages_sources_and_registration(tmp_path):
    stage = _load("pack_stage_payload", "packaging/stage_payload.py")
    app = tmp_path / "app"
    app.mkdir()
    info = stage.copy_sidecar(app, require_node_runtime=False)
    assert info["status"] == "bundled"
    assert info["node_pinned"] == PIN
    assert (app / "sidecar/src/server.ts").is_file()
    assert (app / "sidecar/package.json").is_file()
    assert (app / "sidecar/NOTICE.md").is_file()
    assert not list((app / "sidecar").rglob("*.test.ts")), "测试文件不入包"
    # Payload 完整性：暂存集恰为源非测试全集（全部 sidecar TS，
    # 含 budget-policy.ts），新核心漏入包即红（第六批 C）。
    def relset(root):
        return {
            path.relative_to(root).as_posix()
            for path in root.rglob("*")
            if path.is_file() and not path.name.endswith(".test.ts")
        }

    assert relset(app / "sidecar") == relset(ROOT / "sidecar")
    assert "src/budget-policy.ts" in relset(app / "sidecar")
    assert info["sidecar_files"] == len(relset(app / "sidecar"))
    assert (app / "packaging/dual-engine-manifest.json").is_file()
    registration = json.loads(
        (app / "compliance/DUAL-ENGINE-SBOM.json").read_text(
            encoding="utf-8"))
    assert registration["status"] == "bundled"
    assert "sidecar/src/server.ts" in stage._INSTALL_REQUIRED_PATHS
    assert "runtime-node/node.exe" in stage._INSTALL_REQUIRED_PATHS
    # Eighth C: LICENSE/manifest/SBOM join the installed required
    # list (13 -> 16, four surfaces in sync; nineteenth C
    # go-engine binary -> 17).
    for rel in ("runtime-node/LICENSE",
                "packaging/dual-engine-manifest.json",
                "compliance/DUAL-ENGINE-SBOM.json"):
        assert rel in stage._INSTALL_REQUIRED_PATHS, rel
    assert len(stage._INSTALL_REQUIRED_PATHS) == 35  # B09 restic三件+B15 activepieces三件+agent-desktop三件 (16->19->22->25, AM installer_hash 同步漏钉)


def _fake_go_pe(path):
    import struct

    header = bytearray(512)
    header[0:2] = b"MZ"
    struct.pack_into("<I", header, 0x3C, 0x80)
    header[0x80:0x84] = b"PE\0\0"
    struct.pack_into("<H", header, 0x84, 0x8664)
    struct.pack_into("<H", header, 0x98, 0x20B)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(bytes(header) + b"\0" * (600 * 1024))
    return path


def test_copy_sidecar_windows_runtime_fail_closed(tmp_path):
    stage = _load("pack_stage_payload2", "packaging/stage_payload.py")
    app = tmp_path / "app"
    app.mkdir()
    # 暂存目录为空：Windows payload 口径必须中止，不出无 Node 的包
    with pytest.raises(SystemExit, match="Node"):
        stage.copy_sidecar(
            app, require_node_runtime=True,
            node_runtime_dir=tmp_path / "empty",
            go_engine_bin=_fake_go_pe(
                tmp_path / "bin" / "jarvis-go-engine.exe"))
    # 非 exe 的 `node` 只能靠 --version 字符串自证（脚本可冒充钉版
    # v24.24.0）：正式包唯一认版门是官方 node.exe SHA256，一律拒绝。
    staging = tmp_path / "node-runtime"
    staging.mkdir()
    (staging / "LICENSE").write_text(_OFFICIAL_LICENSE_HEAD, encoding="utf-8")
    if sys.platform == "win32":
        pytest.skip("Windows 上需真 node.exe 暂存，另行真机验证")
    (staging / "node").write_text(
        "#!/bin/sh\necho v24.24.0\n", encoding="utf-8")
    (staging / "node").chmod(0o755)
    with pytest.raises(SystemExit, match="node.exe"):
        stage.copy_sidecar(
            app, require_node_runtime=True, node_runtime_dir=staging,
            go_engine_bin=_fake_go_pe(
                tmp_path / "bin" / "jarvis-go-engine.exe"))
    assert not (app / "runtime-node/node").exists()
