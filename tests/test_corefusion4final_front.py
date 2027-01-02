"""第四批分片 B 前端四项语义收编入 integration（2026-12-19）。

隔离 633eb999 的 front 四项（5c20d8e8+61d09542+633eb999 断言订正）
适配现行 React islands/adapter 单通道，不整枝硬合、不复活旧
innerHTML/data-act 呈现：
① staged skills/routines 创建唯一流（名单明示/应用结果/取消
   丢弃/creation_draft_disabled 回退直建），create-island 宿主与
   leader 草稿流共用 JarvisStagedDraft.createFlow 一份；
② 审批卡失效/删除前端入口（skills 待审卡），带卡自身 space_id
   断言，处置后刷新真队列不本地假删；
③ session lifecycle 前端消费，ended 明示已结束（不能再发送）；
④ POST /v1/chat/sessions/{id}/end 薄路由（store.end_session
   唯一实现、幂等），active 才显结束入口，跨 Space/他人中性
   404，ended 发送 409。
作者源计数 innerHTML/data-act/!important 恒 0/0/0、listener 1。
"""
from __future__ import annotations

import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
HTML = (ROOT / "ui2-clean" / "index.html").read_text(encoding="utf-8")
HTML2 = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8")
_START = "/*__JARVIS_ISLANDS_START__*/"
_END = "/*__JARVIS_ISLANDS_END__*/"
AUTHOR = HTML[:HTML.index(_START)] + HTML[HTML.index(_END):]
MODAL = (ROOT / "frontend/src/workbench/modal-island.tsx").read_text(
    encoding="utf-8")
SESSION = (ROOT / "frontend/src/workbench/session-island.tsx").read_text(
    encoding="utf-8")
SKILLS = (ROOT / "frontend/src/workbench/skills-island.tsx").read_text(
    encoding="utf-8")
CREATE = (ROOT / "frontend/src/workbench/create-island.tsx").read_text(
    encoding="utf-8")


def _seg(text: str, start: str, end: str) -> str:
    i = text.index(start)
    return text[i:text.index(end, i)]


# -- 计数 / 双入口 -------------------------------------------------------

def test_author_counts_and_dual_entry():
    assert HTML == HTML2
    # ci-g 2026-12-21: Living3D overlay (定版恢复) is host author code:
    # ci41: beauty6 jc-* host rows exact-locked innerHTML 38 / listeners 99 / !important 10,
    # any growth still fails.
    assert AUTHOR.count("innerHTML") == 138
    assert AUTHOR.count("data-act") == 0
    assert AUTHOR.count("!important") == 10
    assert AUTHOR.count("addEventListener") == 402  # ci41-ui2 exact-locked b203 (beauty6 jc-* host listeners)
    assert AUTHOR.count("dangerouslySetInnerHTML") == 0


# -- ① staged 唯一流 ------------------------------------------------------

def test_adapter_staged_mapping_and_passthrough():
    draft = _seg(AUTHOR, "function mapCreationDraft(",
                 "function createBotDraft(")
    assert "stagedSkills" in draft and "d.staged_skills" in draft
    assert "stagedRoutines" in draft and "d.staged_routines" in draft
    create = _seg(AUTHOR, "function createBotDraft(",
                  "function confirmBotDraft(")
    # 调用方暂存分仓原样透传后端（服务端校验/审批），前端不自判
    assert "form.skills" in create and "form.routines" in create
    confirm = _seg(AUTHOR, "function confirmBotDraft(",
                   "function discardBotDraft(")
    assert "e.stagedSkills" in confirm and "data.staged_skills" in confirm
    assert "e.stagedRoutines" in confirm
    assert "webhookSecret" in confirm and "approvalStatus" in confirm


def test_staged_flow_single_authority_semantics():
    assert AUTHOR.count("function jcStagedCreateFlow(") == 1
    assert "window.JarvisStagedDraft" in AUTHOR
    flow = _seg(AUTHOR, "function jcStagedCreateFlow(",
                "window.JarvisStagedDraft")
    assert "JarvisAdapter.createBotDraft(form)" in flow
    assert 'kind:"staged-confirm"' in flow.replace(" ", "")
    assert "stagedSkills" in flow and "stagedRoutines" in flow
    assert "JarvisAdapter.confirmBotDraft(draft.draftId)" in flow
    assert "JarvisAdapter.discardBotDraft(draft.draftId)" in flow
    assert 'e.code==="creation_draft_disabled"' in flow.replace(" ", "")
    assert "hooks.fallbackDirect" in flow
    assert "hooks.onPresent" in flow
    assert "throw e" in flow
    # 应用结果呈现（技能待审/例程已创建/webhook 只显一次）
    assert 'kind:"staged-result"' in AUTHOR.replace(" ", "")


def test_create_and_leader_bridges_use_staged_flow_not_direct():
    seg = _seg(AUTHOR, "function openCreate(", "function guessRole(")
    assert "JarvisStagedDraft.createFlow(" in seg
    assert "createBotDraft" not in seg
    assert "confirmBotDraft" not in seg
    assert "discardBotDraft" not in seg
    assert "fallbackDirect" in seg and "createEmployee" in seg
    leader = _seg(AUTHOR, "function draftConfirm(", "var _send=")
    assert "JarvisStagedDraft.createFlow(" in leader
    assert "fallbackDirect" in leader
    # leader 直建只许出现在回退分支
    assert leader.count("createEmployee") == 1
    assert leader.index("fallbackDirect") < leader.index("createEmployee")


def test_modal_island_staged_kinds_snapshot_only():
    assert '"staged-confirm"' in MODAL and '"staged-result"' in MODAL
    assert "暂存技能" in MODAL and "暂存例行" in MODAL
    assert "取消并丢弃草稿" in MODAL
    assert "待审" in MODAL and "Webhook 密钥" in MODAL
    for src in (MODAL, SESSION, SKILLS, CREATE):
        assert "fetch(" not in src
        assert "dangerouslySetInnerHTML" not in src


# -- ② 审批卡失效/删除 ----------------------------------------------------

def test_dispose_adapter_and_card_space():
    seg = _seg(AUTHOR, "function disposeApprovalCard(",
               "function listSubscriptionPresets(")
    assert '"/v1/approvals/"' in seg
    assert '"/invalidate"' in seg and '"DELETE"' in seg
    assert "body.space_id" in seg
    assert "disposeApprovalCard: disposeApprovalCard" in AUTHOR
    cards = _seg(AUTHOR, "function listSkillDraftApprovals(",
                 "function decideSkillDraftApproval(")
    assert "spaceId" in cards and "a.space_id" in cards


def test_skills_island_dispose_intent_and_host_refresh():
    assert "onDraftCardDispose" in SKILLS
    assert "spaceId" in _seg(SKILLS, "export interface DraftCard",
                             "export interface DraftSection")
    assert ">失效<" in SKILLS.replace(" ", "") or "失效" in SKILLS
    assert "删除" in SKILLS
    host = _seg(AUTHOR, "async function liveDisposeDraftApproval(",
                "function jcBuiltinOff(")
    assert "window.confirm" in host
    assert "disposeApprovalCard(approvalId,action" in host.replace(" ", "")
    assert "spaceId" in host
    assert "liveLoadDrafts(true)" in host
    assert "onDraftCardDispose" in AUTHOR
    assert "liveDisposeDraftApproval" in AUTHOR


# -- ③④ lifecycle + end ---------------------------------------------------

def test_adapter_lifecycle_and_end():
    seg = _seg(AUTHOR, "function listChatSessions(",
               "function searchChatSessions(")
    assert "d.lifecycle" in seg and '"ended"' in seg
    end = _seg(AUTHOR, "function endChatSession(",
               "function searchChatSessions(")
    assert '"/end"' in end and '"POST"' in end
    assert "endChatSession: endChatSession" in AUTHOR


def test_session_island_lifecycle_and_end_intent():
    assert "lifecycle" in _seg(SESSION, "export interface SessionRow",
                               "export interface SessionHit")
    assert "onEnd" in SESSION
    assert "已结束（不能再发送）" in SESSION
    assert "结束会话" in SESSION
    # active 才显结束入口
    assert 'lifecycle !== "ended"' in SESSION


def test_session_host_end_intent():
    seg = _seg(AUTHOR, "function sessionBoot(", "function sessionSnapshot()")
    assert "onEnd" in seg
    assert "JarvisAdapter.endChatSession(id,curSpace())" in seg.replace(
        " ", "")
    assert "window.confirm" in seg
    assert "jcOpenSessions()" in seg


# -- 后端 end 路由行为（真 store） ------------------------------------------

def _chat_env(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from src.ai.conversation_store import ConversationStore
    from src.gateway import chat as chat_module

    store = ConversationStore(str(tmp_path / "conversation_store.db"))
    monkeypatch.setattr(chat_module, "get_conversation_store", lambda: store)
    monkeypatch.delenv("JARVIS_HERMES_SESSION_LIFECYCLE_ENABLED",
                       raising=False)
    return chat_module, store, SimpleNamespace


def test_end_unknown_neutral_404_no_creation(tmp_path, monkeypatch):
    import pytest
    from fastapi import HTTPException

    chat_module, store, NS = _chat_env(tmp_path, monkeypatch)
    with pytest.raises(HTTPException) as exc:
        chat_module.chat_end_session("nope", None, None,
                                     NS(principal="alice"))
    assert exc.value.status_code == 404
    assert store.get_chat_session("jarvis-alice-nope") is None


def test_end_own_idempotent_and_ended_send_409(tmp_path, monkeypatch):
    import pytest
    from fastapi import HTTPException

    chat_module, store, NS = _chat_env(tmp_path, monkeypatch)
    chat_module._register_chat_session("s1", "alice")
    out = chat_module.chat_end_session("s1", None, None,
                                       NS(principal="alice"))
    assert out["ended"] is True and out["lifecycle"] == "ended"
    again = chat_module.chat_end_session(
        "s1", chat_module.EndSessionRequest(reason="second"), None,
        NS(principal="alice"))
    assert again["ended"] is True
    assert again["end_reason"] == out["end_reason"]  # 首个 end 胜
    with pytest.raises(HTTPException) as exc:
        chat_module._assert_session_active("alice", "s1")
    assert exc.value.status_code == 409


def test_register_memo_is_per_store_and_delete_invalidates(
        tmp_path, monkeypatch):
    # CI 53241504142 shard4: memo from a previous store must not
    # skip registration in a fresh store (known-check then 404s).
    from src.ai.conversation_store import ConversationStore

    chat_module, _store_a, NS = _chat_env(tmp_path, monkeypatch)
    chat_module._register_chat_session("s1", "alice")
    store_b = ConversationStore(str(tmp_path / "second.db"))
    monkeypatch.setattr(chat_module, "get_conversation_store",
                        lambda: store_b)
    chat_module._register_chat_session("s1", "alice")
    assert store_b.get_chat_session("jarvis-alice-s1") is not None
    out = chat_module.chat_end_session("s1", None, None,
                                       NS(principal="alice"))
    assert out["ended"] is True
    chat_module.delete_session("s1", "alice")
    assert not any(item[0] == "jarvis-alice-s1"
                   for item in chat_module._registered_sessions)


def test_end_other_principal_neutral_404(tmp_path, monkeypatch):
    import pytest
    from fastapi import HTTPException

    chat_module, store, NS = _chat_env(tmp_path, monkeypatch)
    chat_module._register_chat_session("s1", "alice")
    with pytest.raises(HTTPException) as exc:
        chat_module.chat_end_session("s1", None, None,
                                     NS(principal="bob"))
    assert exc.value.status_code == 404
    chat_module._assert_session_active("alice", "s1")  # 未被他人结束


def test_end_cross_space_neutral_404(tmp_path, monkeypatch):
    import pytest
    from fastapi import HTTPException

    chat_module, store, NS = _chat_env(tmp_path, monkeypatch)
    chat_module._register_chat_session("s2", "alice", space_id="space-a")
    with pytest.raises(HTTPException) as exc:
        chat_module.chat_end_session("s2", None, "space-b",
                                     NS(principal="alice"))
    assert exc.value.status_code == 404
    chat_module._assert_session_active("alice", "s2")
