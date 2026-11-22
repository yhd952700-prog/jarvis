"""S3-1 DEG (#10): degradation texts that mention Key/config must carry
the direct fill-Key entry.

Root cause locked by this file (measured 2026-11-22): the V1.5 W5
overlay matcher recognised only the two MockProvider no-Key strings
(2 of 20 inventoried degradation texts), and it scanned only the
workbench chat surface (.wb-msg) while the shell chat renders its
errors as .chat-error inside .chat-bubble.

This test is the anti-regression lock:
1. It extracts the ACTUAL matcher regex from the shipped overlay
   (console/theme/jarvis-theme.js, JT_KEY_DEGRADE_RE) and runs the
   full degradation inventory against it.
2. The inventory is built from the real backend constants and the
   real shell-dist error strings, so a new degradation text that
   mentions Key/config but falls outside the matcher fails here.
3. It pins the overlay's two chat surfaces (.wb-msg + .chat-error),
   the native-action de-duplication, and the fill-Key landing
   (settings 模型与 Key tab + #settings-models card).
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
OVERLAY = REPO / "console" / "theme" / "jarvis-theme.js"


def _overlay_regex() -> re.Pattern:
    src = OVERLAY.read_text(encoding="utf-8")
    m = re.search(r"JT_KEY_DEGRADE_RE\s*=\s*/(.+?)/i;", src, re.S)
    assert m, "JT_KEY_DEGRADE_RE not found in overlay"
    return re.compile(m.group(1))


def _shell_dist_texts() -> list[str]:
    """Degradation strings hard-coded in the shell (index) chunk."""
    hits = []
    for chunk in (REPO / "console" / "assets").glob("index-*.js"):
        text = chunk.read_text(encoding="utf-8", errors="ignore")
        for needle in (
            "模型额度已用完。请到「系统设置 → 模型与 Key」充值，或换一个还有额度的 Key 后重试。",
            "这个 Key 已被吊销或停用。请到「系统设置 → 模型与 Key」重新生成并填入新的 Key。",
            "连不上模型服务。请检查网络和「系统设置 → 模型与 Key」里的接口地址后重试。",
            "你还没有自己的模型 Key。请到「我的 Key」添加后重试。",
            "无权使用该模型配置：这个 Key 不在你的账号下。请到「我的 Key」添加你自己的模型，或换用有权限的模型后重试。",
            "模型不存在，请在「模型与 Key」里确认模型名",
        ):
            if needle in text:
                hits.append(needle)
    return hits


def _inventory() -> dict[str, str]:
    from src.ai.providers import (
        DEMO_MODEL_NOT_CONFIGURED_MESSAGE,
        GENERATION_FAILURE_MESSAGE,
        INVALID_KEY_MESSAGE,
        MODEL_NOT_CONFIGURED_MESSAGE,
        QUOTA_EXHAUSTED_MESSAGE,
        ProviderChainError,
    )
    from src.ai.llm_support import describe_model_failure

    inv = {
        "backend MODEL_NOT_CONFIGURED": MODEL_NOT_CONFIGURED_MESSAGE,
        "backend DEMO_MODEL_NOT_CONFIGURED": DEMO_MODEL_NOT_CONFIGURED_MESSAGE,
        "backend GENERATION_FAILURE": GENERATION_FAILURE_MESSAGE,
        "backend INVALID_KEY": INVALID_KEY_MESSAGE,
        "backend QUOTA_EXHAUSTED": QUOTA_EXHAUSTED_MESSAGE,
        "backend ProviderChainError": str(
            ProviderChainError(
                [
                    {"model": "m1", "reason": "额度不足或余额不足，请充值后重试", "kind": "quota_exhausted"},
                    {"model": "m2", "reason": "API Key 无效或已失效，请更新密钥", "kind": "invalid_key"},
                ]
            )
        ),
        "backend describe quota": "".join(describe_model_failure("insufficient quota")),
        "backend describe invalid key": "".join(describe_model_failure("401 invalid api key")),
        "backend describe not configured": "".join(describe_model_failure("not configured")),
        "backend collaboration block": (
            "没有配置模型，队员没法干活：请到「系统设置 → 模型与 Key」配置模型后再派"
        ),
        "api budget_exceeded": (
            "本次调用会超出当前额度，已暂停。在「模型与 Key」里调高上限，"
            "保存后立即生效，不用重启；也可以换一个更便宜的模型后重试。"
        ),
    }
    for text in _shell_dist_texts():
        inv[f"shell dist: {text[:18]}"] = text
    return inv


def test_shell_dist_inventory_found():
    # The shell error strings must actually exist in the shipped dist,
    # otherwise the inventory above silently shrinks.
    assert len(_shell_dist_texts()) >= 6


def test_every_key_config_degradation_text_matches_overlay_matcher():
    rx = _overlay_regex()
    inv = _inventory()
    missed = [name for name, text in inv.items() if not rx.search(text)]
    assert not missed, f"degradation texts with no fill-Key entry: {missed}"


def test_non_key_degradation_texts_do_not_match():
    # Four-state scope: no-net / local-not-started texts that never
    # mention Key/config carry their own action (retry / start the
    # local service); the Key entry must not be glued onto them.
    from src.ai.providers import (
        CONNECTION_FAILURE_MESSAGE,
        LOCAL_CONNECTION_FAILURE_MESSAGE,
    )

    rx = _overlay_regex()
    assert not rx.search(CONNECTION_FAILURE_MESSAGE)
    assert not rx.search(LOCAL_CONNECTION_FAILURE_MESSAGE)
    assert not rx.search("今天天气不错，适合出门走走。")


def test_overlay_scans_both_chat_surfaces_and_lands_on_key_face():
    src = OVERLAY.read_text(encoding="utf-8")
    assert 'querySelectorAll(".wb-msg")' in src
    assert 'querySelectorAll(".chat-error")' in src
    # native budget action / banner must not be duplicated
    assert "本次调用会超出当前额度" in src
    # landing: settings nav + 模型与 Key tab activation + card scroll
    assert 'navTo("系统设置"' in src
    assert "settings-models" in src
    assert "mp-tab" in src
    assert '"模型与 Key"' in src
    assert "去填 Key" in src


def test_settings_face_is_the_real_fill_key_face():
    # The landing target must exist in the shipped dist: the settings
    # chunk renders the #settings-models card titled 模型与 Key whose
    # body is the ModelManager (add/edit/test keys), and its tab
    # defaults to model-keys.
    found = False
    for chunk in (REPO / "console" / "assets").glob("Settings-*.js"):
        text = chunk.read_text(encoding="utf-8", errors="ignore")
        if "settings-models" in text and "模型与 Key" in text and "model-keys" in text:
            found = True
    assert found, "settings fill-Key face (#settings-models) not in dist"


def test_no_key_backend_reply_is_human_and_entry_eligible():
    from src.ai.providers import MockProvider

    text = MockProvider("mock", "mock").generate("你好")
    assert "请先配置模型密钥" in text
    assert _overlay_regex().search(text)


def test_default_generate_no_key_text_is_entry_eligible(monkeypatch):
    # NOTE (S3-5 naming sweep): the refusal text no longer names the
    # internal MockProvider class. Entry eligibility and the
    # describe_model_failure classifier both still match via the
    # 未配置 marker, which the new copy keeps; the seam test now pins
    # the new copy (tests/ai/test_execution_model_seam.py).
    import src.ai.llm_support as llm_support
    from src.ai.providers import MockProvider

    monkeypatch.setattr(
        llm_support, "resolve_execution_provider", lambda requester=None: MockProvider("mock", "mock")
    )
    with pytest.raises(llm_support.ModelUnavailable) as excinfo:
        llm_support.default_generate("你好")
    text = str(excinfo.value)
    assert "未配置" in text
    assert "MockProvider" not in text
    assert _overlay_regex().search(text)
    # The failure classifier must still bucket this as 模型未配置
    # (it matches on the 未配置 marker, not on the internal class name).
    from src.ai.llm_support import describe_model_failure

    assert describe_model_failure(text)[0] == "模型未配置"
