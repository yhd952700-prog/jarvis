"""候选首批16未建4诚实守卫（2026-12-24，C片登记+守卫）。

未建4：短视频剪辑（CAP-10 暂缓，存量仅 Ken Burns 推镜）、直播助手
（待 Hughes 需求+账号触发）、作曲（生成式权重许可未清未集成，
solutions/industry/music/music_producer.py 只是角色/流程模板）、
混音（pedalboard GPL-3.0 拒绝嵌入）。

守卫口径：四项触发条件未满足前，网关不得出现冒充已建的假路由，
依赖清单不得悄悄引入被拒/未清的引擎。openapi.yaml 是仓库唯一
机器可读契约，且有 test_openapi_contract_freshness 守卫保证它与
运行时网关路由一致，故断言契约即断言运行时面。任一触发条件满足
并真集成时，先更新登记表与本守卫，再加路由/依赖，不得反序。
"""
from __future__ import annotations

from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent

# 段级匹配：路径按 '/' 切段，段等于令牌或以「令牌-」「令牌_」开头
# 才算命中，避免 /v1/reminders/deliveries 这类含 live 子串的合法
# 路由误报。
FORBIDDEN_SEGMENTS = (
    "music",        # 作曲/混音冒充面
    "live",         # 直播助手
    "livestream",
    "mixing",       # 混音
    "compose",      # 作曲
    "video-edit",   # 短视频剪辑
    "short-video",
)

# 被拒（GPL）或权重许可未清的引擎不得进入依赖清单。
FORBIDDEN_DEPS = ("pedalboard", "magenta", "musicgen", "audiocraft",
                  "demucs", "basic-pitch", "basic_pitch")


def _fake_routes(paths) -> list[str]:
    hits = []
    for path in paths:
        for segment in path.split("/"):
            seg = segment.strip("{}").lower()
            if any(seg == tok or seg.startswith(tok + "-")
                   or seg.startswith(tok + "_")
                   for tok in FORBIDDEN_SEGMENTS):
                hits.append(path)
                break
    return hits


def test_openapi_contract_has_no_unbuilt_fake_routes():
    spec = yaml.safe_load((REPO / "openapi.yaml").read_text(encoding="utf-8"))
    paths = list((spec.get("paths") or {}).keys())
    assert len(paths) > 100, "openapi.yaml 路径数异常，守卫前提不成立"
    assert _fake_routes(paths) == [], (
        "未建4（短视频/直播/作曲/混音）触发条件未满足，"
        "网关不得出现冒充已建的假路由；真集成前先更新登记表与本守卫")


def test_fake_route_matcher_actually_bites():
    fake = ["/v1/music/compose", "/v1/live/start", "/v1/livestream/rooms",
            "/v1/mixing/render", "/v1/compose/song",
            "/v1/video-edit/clip", "/v1/short-video/make"]
    assert _fake_routes(fake) == fake
    legit = ["/v1/reminders/deliveries",
             "/v1/reminders/deliveries/{delivery_id}/ack",
             "/v1/health", "/v1/media/video-generate"]
    assert _fake_routes(legit) == []


def test_forbidden_engines_absent_from_dependency_manifests():
    for name in ("pyproject.toml", "requirements.txt"):
        text = (REPO / name).read_text(encoding="utf-8").lower()
        for dep in FORBIDDEN_DEPS:
            assert dep not in text, (
                f"{name} 出现 {dep}：pedalboard GPL 拒绝嵌入、"
                "生成式作曲权重许可未清，触发条件满足并登记前不得引入")
