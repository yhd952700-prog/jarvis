"""B13 分片2 守卫（2026-12-21）：B23/B25/B27 单权威钉。

- B23：presets/auto-pick/custom-preset 旧 /v1/models 面已删，
  Model Hub 等价面在位；生产调用方（console-src/ui2）零旧引用。
  旧 catalog CRUD/key-limits/onboard 仍在（账号域可见性与
  key_limits 无 Hub 等价，登记未清，不冒充 B23 全清）。
- B25：routines 模型单 store（tasks.routines）、网关只做 API、
  调度判定 TS 核心唯一、cron 日历匹配 croniter；无第二例程表。
- B27：委派登记单面（ai.delegation_registry，Hermes 移植模型 +
  TS 准入判定唯一），编排/团队/评审派活全经登记。
"""
from __future__ import annotations

import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _paths(router) -> set:
    return {getattr(r, "path", "") for r in router.routes}


def test_b23_old_presets_autopick_routes_deleted_hub_equivalents_present():
    from src.gateway.model_hub_api import router as hub
    from src.gateway.models import router as legacy

    legacy_paths = _paths(legacy)
    for gone in ("/v1/models/presets", "/v1/models/presets/custom",
                 "/v1/models/auto-pick", "/v1/models/auto-pick/settings"):
        assert gone not in legacy_paths, gone
    hub_paths = _paths(hub)
    for present in ("/api/v2/model-hub/presets",
                    "/api/v2/model-hub/presets/custom",
                    "/api/v2/model-hub/auto-pick",
                    "/api/v2/model-hub/auto-pick/settings"):
        assert present in hub_paths, present


def test_b23_production_callers_zero_old_presets_autopick():
    needle = re.compile(r"/v1/models/(presets|auto-pick)")
    for tree in ("console-src/src", "ui2-clean", "frontend/src"):
        base = ROOT / tree
        if not base.exists():
            continue
        for path in base.rglob("*"):
            if path.is_file() and path.suffix in (".ts", ".tsx", ".js", ".html"):
                if "generated" in path.parts:
                    continue
                assert not needle.search(path.read_text(encoding="utf-8", errors="ignore")), path


def test_b23_presets_payload_never_carries_key():
    from src.ai.vendor_presets import provider_presets_payload

    payload = provider_presets_payload()
    assert payload["presets"]
    assert all(p["api_key"] is None for p in payload["presets"])
    assert any(p["id"] == "openai_compatible" for p in payload["presets"])


def test_b25_routines_single_store_and_ts_judgement():
    src = ROOT / "src"
    tables = []
    for path in src.rglob("*.py"):
        text = path.read_text(encoding="utf-8", errors="ignore")
        if "CREATE TABLE IF NOT EXISTS routines" in text:
            tables.append(str(path.relative_to(ROOT)))
    assert tables == ["src/tasks/routines.py"], tables
    tasks = (src / "tasks/routines.py").read_text(encoding="utf-8")
    assert "default_client().missed_run(" in tasks  # TS 判定唯一
    gateway = (src / "gateway/routines.py").read_text(encoding="utf-8")
    assert "from src.tasks.routines import" in gateway
    assert "CREATE TABLE" not in gateway


def test_b27_delegation_single_registry_all_dispatch_registered():
    src = ROOT / "src"
    registries = []
    for path in src.rglob("*.py"):
        if re.search(r"^class DelegationRegistry\b",
                     path.read_text(encoding="utf-8", errors="ignore"), re.M):
            registries.append(str(path.relative_to(ROOT)))
    assert registries == ["src/ai/delegation_registry.py"], registries
    orchestration = (src / "ai/orchestration.py").read_text(encoding="utf-8")
    assert "delegation_registry.register(" in orchestration or \
        "self.delegation_registry.register(" in orchestration
    team = (src / "ai/team_service.py").read_text(encoding="utf-8")
    assert "register_dispatch" in team  # 经 TeamOrchestrator 预登记
    review = (src / "gateway/review_orchestration.py").read_text(encoding="utf-8")
    assert "delegation_registry" in review
