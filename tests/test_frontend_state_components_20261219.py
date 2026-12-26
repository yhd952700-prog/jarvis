"""Unified state components (fe-suggest-a 片2, 2026-12-19).

Sole authority: frontend/src/workbench/state-island.tsx
(LoadingSkeleton / EmptyState / ErrorRetry / LiveBannerView).
Islands must not hand-roll loading/empty/error-retry surfaces;
offline banner is the existing #liveBanner single channel with
real online/offline events; no second notification channel.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WB = ROOT / "frontend" / "src" / "workbench"
INDEX = (ROOT / "ui2-clean" / "index.html").read_text(encoding="utf-8")
STATE = (WB / "state-island.tsx").read_text(encoding="utf-8")


def test_state_island_sole_authority_components():
    for name in ("LoadingSkeleton", "EmptyState", "ErrorRetry",
                 "useOnlineStatus", "LiveBannerView", "mountLiveBanner"):
        assert f"export function {name}" in STATE
    # shadcn/Radix form, MIT, no new dependency
    assert "shadcn" in STATE and "MIT" in STATE
    assert 'role="alert"' in STATE and 'role="status"' in STATE
    assert "jc-skeleton" in INDEX and "prefers-reduced-motion" in INDEX


def test_offline_real_events_single_banner_channel():
    # Online judgement is owned solely by host JarvisPwa
    # (fe-suggest2-c); state-island subscribes, never reads itself.
    assert "JarvisPwa" in STATE and "onChange" in STATE
    assert "navigator.onLine" not in STATE
    assert 'addEventListener("online"' not in STATE
    # host forwards to the component; old hand-written DOM is gone
    assert "mountLiveBanner" in INDEX
    assert "liveRetry" not in INDEX
    assert '$("#liveBannerText").textContent' not in INDEX
    # retry = host single reconnect channel
    assert "onRetry:function(){liveBoot()}" in INDEX


def test_islands_use_shared_state_no_handrolled_surfaces():
    users = ["apps-island.tsx", "cards-island.tsx", "files-island.tsx",
             "model-usage-island.tsx", "islands.tsx", "computer-island.tsx",
             "org-stage-island.tsx", "task-island.tsx", "skills-island.tsx",
             "notify-island.tsx", "room-island.tsx", "session-island.tsx",
             "settings-island.tsx", "profile-island.tsx"]
    for f in users:
        src = (WB / f).read_text(encoding="utf-8")
        if f == "notify-island.tsx":
            # 美化层批准形态：通知空态为居中 jc-nempty（铃铛图标+
            # 文案），等强钉死该唯一空态面，不许再手写第二套。
            assert src.count('className="jc-nempty"') == 1, f
            assert 'data-jc-state="empty"' in src, f
            assert "暂无通知" in src and "待审批、任务结果和提醒会出现在这里" in src, f  # fix批D项10
        else:
            assert 'from "./state-island"' in src, f
        assert 'className="empty-state"' not in src, f
    # no second toast/notification channel created here
    code = "\n".join(l for l in STATE.splitlines()
                     if not l.strip().startswith("//"))
    assert "toast" not in code.lower()
    entry = (WB / "entry.ts").read_text(encoding="utf-8")
    assert "mountLiveBanner" in entry
