"""Beauty6 b20: subscription login single entry, honest presets.

Audit (docs/SUBSCRIPTION-LOGIN-20261226.md): only ChatGPT has an
official third-party subscription flow (Sign in with ChatGPT plan
usage, own/dynamic client); Claude identity/linked-billing is not
subscription inference and Anthropic bars routing Pro/Max credentials
for third parties; Gemini has no official third-party subscription
quota flow. Presets must say so. UI: pending entries disabled with
visible reason, connected state visible, client-id field visible
(not buried in advanced), no duplicate refresh/disconnect actions.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ISLAND = (ROOT / "frontend/src/workbench/connect-island.tsx").read_text(encoding="utf-8")
INDEX = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
OAUTH = (ROOT / "src/model_hub/oauth.py").read_text(encoding="utf-8")
DOC = ROOT / "docs/SUBSCRIPTION-LOGIN-20261226.md"


def test_b20_preset_honesty():
    # ChatGPT: official endpoints + plan-usage scopes.
    assert "https://auth.openai.com/api/accounts/authorize" in OAUTH
    assert "https://auth.openai.com/api/accounts/oauth/token" in OAUTH
    assert "chatgpt.tokens.use.direct" in OAUTH
    # Claude/Gemini must not claim official subscription OAuth.
    for pid in ('id="claude"', 'id="gemini"'):
        seg = OAUTH[OAUTH.index(pid):OAUTH.index(pid) + 600]
        assert 'status="pending_official"' in seg, pid
    assert DOC.exists()
    doc = DOC.read_text(encoding="utf-8")
    for word in ("Authlib", "openid-client", "oidc-client-ts", "ChatGPT", "Claude", "Gemini"):
        assert word in doc, word


def test_b20_sub_ui_states_and_dedup():
    # Visible per-entry status text, pending disabled, connected label.
    assert "暂无官方订阅授权" in ISLAND
    assert "已登录" in ISLAND
    assert "supported === false" in ISLAND
    # Client-id field visible in the subscription card, not only advanced.
    assert ISLAND.index("应用 ID") < ISLAND.index("订阅高级设置")
    # No duplicate refresh/disconnect inside subscription card:
    # exactly one refresh + one disconnect label in the island
    # (the provider card below is the sole action surface).
    assert ISLAND.count("刷新订阅授权") == 1
    assert ISLAND.count("断开订阅") == 1
    # Host snapshot carries preset id for connected matching.
    assert "id:x.id" in INDEX.replace(" ", "")
