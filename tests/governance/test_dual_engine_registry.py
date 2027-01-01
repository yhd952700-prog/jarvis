"""双引擎唯一权威守卫（治理接管分片 D，2026-12-19）。

Hughes 改裁「要带双引擎」：Python 主引擎（控制面+状态单一真相）
+ Node sidecar（无状态执行面）。本守卫锁登记制度本身：14 职责
逐项单引擎、状态每域一份且 owner 恒 python、RPC 契约逐项齐全、
存量 Node 面全部登记处置、sidecar 零依赖无数据库面。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

EXPECTED_DUTIES = {
    "registry", "runtime", "orchestrator", "memory", "session",
    "task", "workflow", "model_gateway", "provider", "computer",
    "connector", "permission", "approval", "event",
}
NODE_DUTIES = {"runtime", "computer", "connector"}


def _registry():
    from src.common.dual_engine_registry import (
        ANTI_OVERLAP_GUARDS, DUTIES, ENGINES, EXISTING_NODE_SURFACES,
        PACKAGING_LIFECYCLE, RPC_CONTRACT, STATE_TRUTH,
    )
    return (ENGINES, DUTIES, STATE_TRUTH, RPC_CONTRACT,
            ANTI_OVERLAP_GUARDS, EXISTING_NODE_SURFACES,
            PACKAGING_LIFECYCLE)


def test_14_duties_single_engine_each():
    engines, duties, *_ = _registry()
    assert set(duties) == EXPECTED_DUTIES
    assert len(duties) == 14
    for name, duty in duties.items():
        assert duty["engine"] in engines, name
        assert duty["label"] and duty["authority"], name
        assert duty["sidecar_may"] and duty["sidecar_must_not"], name
    node = {n for n, d in duties.items() if d["engine"] == "node_sidecar"}
    python = {n for n, d in duties.items() if d["engine"] == "python"}
    assert node == NODE_DUTIES, node
    assert len(python) == 11 and not (node & python)
    assert len(node) + len(python) == 14  # 14/14 单引擎


def test_node_duties_have_adoption_order():
    _, duties, *_ = _registry()
    for name in NODE_DUTIES:
        cands = duties[name].get("candidates") or []
        assert len(cands) >= 3, name
        assert cands[0].startswith("1 "), (name, cands)
    # 禁区随候选登记，不靠口头记忆
    blob = " ".join(c for n in NODE_DUTIES for c in duties[n]["candidates"])
    assert "enterprise/" in blob


def test_state_single_truth_python_owned():
    _, _, state, *_ = _registry()
    for domain in ("task", "session", "memory", "approval", "permission"):
        assert domain in state, domain
    for domain, entry in state.items():
        assert entry["owner"] == "python", domain
        assert entry["store"], domain
        assert entry["sidecar"] in (
            "none", "cache_readonly", "scratch_ephemeral"), domain


def test_rpc_contract_complete():
    _, _, _, rpc, *_ = _registry()
    for key in ("transport", "auth", "space_context", "idempotency",
                "timeout_deadline", "circuit_breaker", "backpressure",
                "version_handshake", "errors_audit", "credentials"):
        assert rpc.get(key), key
    # Space 信封守卫已执行（integration 现行），隔离负测收尾
    assert "fail-closed" in rpc["space_context"]
    from src.common.dual_engine_registry import SEQUENCING
    assert "核心移植" in SEQUENCING[2]
    assert SEQUENCING[-1].startswith("6 Space")
    assert "loopback" in rpc["transport"]
    assert "fail-closed" in rpc["auth"] or "fail-closed" in rpc["circuit_breaker"]


def test_anti_overlap_and_packaging_registered():
    *_, guards, surfaces, packaging = _registry()
    blob = " ".join(guards)
    for token in ("双账本", "双循环", "双监听", "双写", "双裁定", "双实现"):
        assert token in blob, token
    for key in ("node_pin", "bundle", "supervision", "logs",
                "upgrade_rollback", "sbom", "offline"):
        assert packaging.get(key), key
    assert "DUAL-ENGINE-SBOM" in packaging["sbom"]
    assert "24.24.0" in packaging["node_pin"]


def test_existing_node_surfaces_all_dispositioned():
    *_, surfaces, _packaging = _registry()
    for name in ("console_src", "frontend_lib", "js_sdk",
                 "activepieces_poc", "skill_runtime_node",
                 "mcp_node_allowlist", "ts_sidecar",
                 "hyperframes_validator"):
        assert name in surfaces, name
        assert surfaces[name]["evidence"] and surfaces[name]["disposition"], name


def test_no_unregistered_node_subprocess_surfaces():
    """src 内 Node 子进程入口必须已登记（禁影子 Node 路径）。

    sparse 检出时只扫在位文件；全树 CI 覆盖全部。登记例外：
    activepieces POC、skill_runtime 技能解释器、mcp 白名单、
    dual_engine supervisor（唯一 sidecar 宿主拉起面）。
    """
    registered = {
        "src/integrations/activepieces/adapter.py",
        "src/gateway/skill_runtime.py",
        "src/adapters/mcp/mcp_adapter.py",
        "src/common/dual_engine_registry.py",
        "src/dual_engine/supervisor.py",
        "src/common/hyperframes_status.py",
        "src/ai/tools/oss_tools.py",
    }
    pattern = re.compile(r"""which\(\s*["']node["']|node_bin\s*[:=]""")
    found = set()
    src = REPO / "src"
    if src.is_dir():
        for path in src.rglob("*.py"):
            if pattern.search(path.read_text(encoding="utf-8", errors="ignore")):
                found.add(str(path.relative_to(REPO)))
    assert found <= registered, found - registered


def test_sidecar_zero_deps_no_db_no_postinstall():
    """sidecar 零 npm 依赖契约：无 dependencies 即无 lockfile 需求；
    禁数据库持久依赖与 postinstall（随包 SBOM 登记 none）。"""
    pkg = REPO / "sidecar" / "package.json"
    if not pkg.is_file():
        return
    data = json.loads(pkg.read_text(encoding="utf-8"))
    deps = {}
    for field in ("dependencies", "devDependencies", "peerDependencies",
                  "optionalDependencies", "bundledDependencies"):
        deps.update(data.get(field) or {})
    assert deps == {}, deps
    scripts = data.get("scripts") or {}
    assert "postinstall" not in scripts
    manifest = json.loads(
        (REPO / "packaging" / "dual-engine-manifest.json").read_text(
            encoding="utf-8"))
    assert manifest["sidecar"]["npm_dependencies"].startswith("none")
    assert manifest["node"]["version"] == "24.24.0"


def test_dual_engine_one_domain_header_single_source():
    """治理一域 dual_engine 唯一 authority，X-Jarvis-Client 契约
    单源（预留，分片 A 接线计数），job 契约在唯一 TS 宿主，
    无第二 sidecar 目录。"""
    from src.common.dual_engine_registry import (
        GATEWAY_CLIENT_HEADER, SIDECAR_CLIENT_VALUE,
        SIDECAR_GATEWAY_HEADERS,
    )
    from src.common.governance_authority import AUTHORITY_REGISTRY

    assert "execution_loop" not in AUTHORITY_REGISTRY
    dual = AUTHORITY_REGISTRY["dual_engine"]
    auth = [k for k, v in dual.items() if v["role"] == "authority"]
    assert auth == ["python_gateway"], auth
    assert dual["node_sidecar"]["role"] == "execution"
    assert GATEWAY_CLIENT_HEADER == "X-Jarvis-Client"
    assert SIDECAR_GATEWAY_HEADERS == {
        GATEWAY_CLIENT_HEADER: SIDECAR_CLIENT_VALUE}
    assert not (REPO / "sidecar" / "node-engine").exists()
    job = REPO / "sidecar" / "src" / "job.ts"
    assert job.is_file()
    assert "js.syntax_check" in job.read_text(encoding="utf-8")
    # 状态写拒绝双侧镜像（parity 测试另锁全集）
    from src.dual_engine.protocol import FORBIDDEN_STATE_WRITE_METHODS
    assert "state.write" in FORBIDDEN_STATE_WRITE_METHODS
    for ts in (REPO / "sidecar" / "src").rglob("*.ts"):
        if ts.name.endswith(".test.ts"):
            continue
        assert GATEWAY_CLIENT_HEADER not in ts.read_text(
            encoding="utf-8"), ts


def test_method_count_claims_match_protocol_authority():
    """Registry/doc method counts must equal METHOD_SCHEMAS.

    Drift found 2026-12-31: registry runtime authority said 35 and
    the registry doc said 30 while the protocol authority (and the
    parity test) held 359. Any future ``N 方法`` claim in these two
    surfaces must move with the authority in the same batch.
    """
    from src.common.dual_engine_registry import DUTIES, EXISTING_NODE_SURFACES
    from src.dual_engine.protocol import METHOD_SCHEMAS

    expected = len(METHOD_SCHEMAS)
    surfaces = [str(DUTIES), str(EXISTING_NODE_SURFACES),
                (REPO / "docs" / "DUAL-ENGINE-REGISTRY.md").read_text(
                    encoding="utf-8")]
    claims = [int(n) for text in surfaces
              for n in re.findall(r"(\d+) 方法", text)]
    assert claims, "method-count claim missing from registry surfaces"
    assert set(claims) == {expected}, (claims, expected)
