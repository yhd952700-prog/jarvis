"""backend-five22 分片 B：近重复语义面继续收敛等价与负测。

AST 归一化全扫（12750 个 >=6 行函数、179 重复组）逐组核对后收敛：
1. Moonshot/DeepSeek 两 provider 的 _post/chat/chat_stream/generate
   逐字复制（仅 label/env/默认 base/capabilities 不同）收
   providers._OpenAIChatCompletionsMixin，公开类名全保留。
2. integrations 纯单调用 try/True/except/False 22 处（five21
   _delete_bool 只收了 delete_* 命名面，remove_*/assign_*/update_*/
   带 params 的 wordpress delete_* 等漏网）收 base_adapter
   _call_bool 单权威，_delete_bool 委托之；带日志的 jira
   delete_attachment 刻意分离。
3. gateway/main 五个 env 秒数（warning+clamp 下限）收
   env_parse.env_clamped_float；auth 两个 TTL 收 env_int
   warn_logger 扩展（parse_float+clamp+warning 同口径）。
4. intel/store list_* 六处收 _list_by_repo；personal_context
   delete_fact/preference 收 _delete_profile_entry；model_hub
   get_* 四处收 _get_row；artifacts_for_execution/goal 收
   _artifacts_for；cost weekly/monthly 收 _period_cost；team
   reject/cancel 收 _terminate_task；local_handlers 三个
   next_daily_* 收 _next_daily_run。
5. figma get_team_components/styles、asana add/remove_dependency、
   alert_push emit_bot_anomaly/patrol、metrics fence 十个
   try/except-pass 包装、portable_export _fsync_dir（=atomic_write
   fsync_directory）、skills/skill_packages _rollback_record
   各收单权威，公开名全保留。

刻意分离：dual_engine 20 模块 build_request/default_client 等
7 行包装（five21 已收本体，包装是公开名绑定面）、routines/
security/series_forecast/computer 契约变体（历批登记）、
gateway _caller_scope/_owners_for/_validated_space_id 与
calendar delete account_ids（Space/账号面分片 A）、approvals
approve/reject 与 plans approve/reject（审批判定面）、
knowledge_context _env_float（warning 文案不同且无 clamp）、
process_supervisor _env_float/_env_int（fail-fast 抛错）、
kernels mark_action_denied/failed（两信号语义平行、docstring
即契约）、channels/email_rules 路径包装（已走 resolve_store_path
唯一权威，包装是绑定面）、monday archive_*（GraphQL mutation
字符串逐字面、构造模板有改写风险）、connections drafts
（账号过滤面）、selfmod confirm_*（owner 门面）。
"""
from __future__ import annotations

import inspect
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _src(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


# ---------------------------------------------------------- providers
def test_openai_chat_completions_mixin_single_authority():
    from src.ai.providers import (
        DeepSeekProvider,
        MoonshotProvider,
        _OpenAIChatCompletionsMixin,
    )

    for cls in (MoonshotProvider, DeepSeekProvider):
        assert issubclass(cls, _OpenAIChatCompletionsMixin)
        for name in ("_post", "chat", "chat_stream", "generate",
                     "_payload_text"):
            assert name not in cls.__dict__, (cls, name)
            assert name in _OpenAIChatCompletionsMixin.__dict__
    assert MoonshotProvider._LABEL == "Moonshot"
    assert DeepSeekProvider._LABEL == "DeepSeek"
    assert MoonshotProvider._BASE_URL_ENV == "MOONSHOT_BASE_URL"
    assert DeepSeekProvider._BASE_URL_ENV == "DEEPSEEK_BASE_URL"
    m = MoonshotProvider("m", "model-x", api_key="k")
    d = DeepSeekProvider("d", "model-y", api_key="k")
    assert m._capabilities.max_context_tokens == 32768
    assert d._capabilities.max_context_tokens == 65536
    assert m.PROVIDER_KEY == "moonshot" and d.PROVIDER_KEY == "deepseek"


class _FakeResponse:
    status_code = 200

    def __init__(self, payload):
        self._payload = payload
        self.closed = False

    def json(self):
        return self._payload

    def close(self):
        self.closed = True


@pytest.mark.parametrize("cls_name,label,env", [
    ("MoonshotProvider", "Moonshot", "MOONSHOT_BASE_URL"),
    ("DeepSeekProvider", "DeepSeek", "DEEPSEEK_BASE_URL"),
])
def test_provider_chat_and_error_label(cls_name, label, env, monkeypatch):
    import src.ai.providers as providers
    from src.common import http_client

    cls = getattr(providers, cls_name)
    monkeypatch.delenv(env, raising=False)
    prov = cls("p", "model-x", api_key="k")
    seen = {}

    def fake_post(method, url, **kwargs):
        seen["url"] = url
        seen["json"] = kwargs["json"]
        seen["headers"] = kwargs["headers"]
        return _FakeResponse({
            "choices": [{"message": {"content": "hello"}}],
            "usage": {"prompt_tokens": 1, "completion_tokens": 2},
        })

    monkeypatch.setattr(http_client, "http_request", fake_post)
    assert prov.chat([{"role": "user", "content": "hi"}]) == "hello"
    assert seen["url"].endswith("/chat/completions")
    assert seen["json"]["model"] == "model-x"
    assert seen["json"]["stream"] is False
    assert seen["headers"] == {"Authorization": "Bearer k"}
    assert prov.generate("hi") == "hello"

    def fake_post_500(method, url, **kwargs):
        resp = _FakeResponse({"error": {"message": "boom"}})
        resp.status_code = 500
        return resp

    monkeypatch.setattr(http_client, "http_request", fake_post_500)
    with pytest.raises(Exception) as exc:
        prov.chat([{"role": "user", "content": "hi"}])
    assert label in str(exc.value)


# ------------------------------------------------------- integrations
def test_call_bool_single_authority():
    from src.integrations.base_adapter import BaseIntegrationAdapter

    assert "_call_bool" in BaseIntegrationAdapter.__dict__
    src = _src("src/integrations/base_adapter.py")
    delete_body = src.split("def _delete_bool")[1].split("def ")[0]
    assert "_call_bool" in delete_body
    # 22 处漏网纯调用面不再自带 try/True/except/False
    for rel in ("discord_adapter", "github_adapter", "jira_adapter",
                "salesforce_adapter", "shopify_adapter",
                "trello_adapter", "wordpress_adapter"):
        text = _src(f"src/integrations/{rel}.py")
        assert "_call_bool" in text, rel
    jira = _src("src/integrations/jira_adapter.py")
    # 带日志的 delete_attachment 刻意分离，仍自带日志
    assert "Failed to delete Jira attachment" in jira


def _bare_adapter(cls):
    adapter = object.__new__(cls)
    adapter._approval_gate = type("Gate", (), {"require": lambda self, *a, **k: True})()  # 自有门让行中央守卫（单测本体）
    return adapter


def test_call_bool_behavior_wordpress_trello_jira():
    from src.integrations.jira_adapter import JiraAdapter
    from src.integrations.trello_adapter import TrelloAdapter
    from src.integrations.wordpress_adapter import WordPressAdapter

    wp = _bare_adapter(WordPressAdapter)
    calls = []
    wp._api_call = lambda *a, **k: calls.append((a, k))
    assert wp.delete_post(7) is True
    assert calls[-1] == (("DELETE", "wp/v2/posts/7"), {"params": None})
    assert wp.delete_page(8, force=True) is True
    assert calls[-1] == (("DELETE", "wp/v2/pages/8"),
                         {"params": {"force": "true"}})
    assert wp.delete_comment(9) is True

    def boom(*a, **k):
        raise RuntimeError("down")

    wp._api_call = boom
    assert wp.delete_post(7) is False

    tr = _bare_adapter(TrelloAdapter)
    calls.clear()
    tr._api_call = lambda *a, **k: calls.append((a, k))
    assert tr.remove_label_from_card("c1", "l1") is True
    assert calls[-1] == (("DELETE", "cards/c1/idLabels/l1"), {})
    assert tr.add_member_to_card("c1", "m1") is True
    assert calls[-1] == (("POST", "cards/c1/idMembers"),
                         {"params": {"value": "m1"}})
    assert tr.remove_member_from_board("b1", "m1") is True
    assert tr.remove_member_from_card("c1", "m1") is True
    assert tr.add_label_to_card("c1", "l1") is True

    ji = _bare_adapter(JiraAdapter)
    calls.clear()
    ji._api_call = lambda *a, **k: calls.append((a, k))
    assert ji.assign_issue("K-1", "acc") is True
    assert calls[-1][0] == ("PUT", "rest/api/3/issue/K-1/assignee")
    assert ji.assign_issue("K-1", None) is True


# ------------------------------------------------------------- env
def test_env_clamped_float_and_ttl(monkeypatch):
    import logging

    from src.common.env_parse import env_clamped_float, env_int

    log = logging.getLogger("five22-test")
    monkeypatch.delenv("FIVE22_S", raising=False)
    assert env_clamped_float("FIVE22_S", 300.0, 0.0, logger=log) == 300.0
    monkeypatch.setenv("FIVE22_S", "12.5")
    assert env_clamped_float("FIVE22_S", 300.0, 0.0, logger=log) == 12.5
    monkeypatch.setenv("FIVE22_S", "-3")
    assert env_clamped_float("FIVE22_S", 300.0, 0.0, logger=log) == 0.0
    assert env_clamped_float("FIVE22_S", 60.0, 1.0, logger=log) == 1.0
    monkeypatch.setenv("FIVE22_S", "junk")
    assert env_clamped_float("FIVE22_S", 8.0, 0.0, logger=log) == 8.0
    monkeypatch.setenv("FIVE22_S", "  ")
    assert env_clamped_float("FIVE22_S", 8.0, 0.0, logger=log) == 8.0

    monkeypatch.setenv("FIVE22_TTL", "junk")
    assert env_int("FIVE22_TTL", 3600, minimum=60, maximum=86400,
                   parse_float=True, warn_logger=log) == 3600
    monkeypatch.setenv("FIVE22_TTL", "10.9")
    assert env_int("FIVE22_TTL", 3600, minimum=60, maximum=86400,
                   parse_float=True, warn_logger=log) == 60
    monkeypatch.setenv("FIVE22_TTL", "999999")
    assert env_int("FIVE22_TTL", 3600, minimum=60, maximum=86400,
                   parse_float=True, warn_logger=log) == 86400

    main_src = _src("src/gateway/main.py")
    assert main_src.count("env_clamped_float(") >= 5
    auth_src = _src("src/gateway/auth.py")
    assert "warn_logger" in auth_src


def test_gateway_main_scheduler_env_wiring():
    # gateway.main 导入链含 sync/pycrdt（venv 未装，基线既有），
    # 本测只核五处接线与默认值绑定，判定行为由 env_clamped_float 测覆盖。
    src = _src("src/gateway/main.py")
    for env, default, minimum in (
            ("JARVIS_SCHEDULER_RETRY_S", "300.0", "0.0"),
            ("JARVIS_SCHEDULER_RETRY_PAUSE_S", "5.0", "0.0"),
            ("JARVIS_WARMUP_GRACE_S", "10.0", "0.0"),
            ("JARVIS_SCHEDULER_GRACE_S", "8.0", "0.0"),
            ("JARVIS_SCHEDULER_START_TIMEOUT_S", "60.0", "1.0")):
        assert f'env_clamped_float("{env}", {default}, {minimum}' in src, env


# ------------------------------------------------------------ stores
def test_intel_list_by_repo(tmp_path):
    from src.intel.store import IntelStore

    store = IntelStore(str(tmp_path / "intel.db"))
    assert "_list_by_repo" in type(store).__dict__
    for name in ("list_licenses", "list_advisories", "list_gaps",
                 "list_proposals", "list_provenance", "list_changes"):
        assert getattr(store, name)() == []
        assert getattr(store, name)("https://example.invalid/r") == []
    store.close()


def test_personal_delete_single_authority(tmp_path):
    from src.ai.personal_context import PersonalContextManager

    assert "_delete_profile_entry" in PersonalContextManager.__dict__
    store = PersonalContextManager(str(tmp_path / "pc.db"))
    assert store.delete_fact("p1", "missing") is False
    assert store.delete_preference("p1", "missing") is False


def test_model_hub_get_row(tmp_path):
    from src.model_hub.store import ModelHubStore

    store = ModelHubStore(str(tmp_path / "mh.db"))
    assert "_get_row" in type(store).__dict__
    assert store.get_provider("nope") is None
    assert store.get_account("nope") is None
    assert store.get_model("nope") is None
    assert store.get_binding("nope") is None
    store.close()


def test_artifacts_for_single_authority(tmp_path):
    from src.artifacts.index import ArtifactIndex

    idx = ArtifactIndex(str(tmp_path / "art.db"))
    assert "_artifacts_for" in type(idx).__dict__
    assert idx.artifacts_for_execution("nope") == []
    assert idx.artifacts_for_goal("nope") == []
    assert idx.artifacts_for_execution("nope", latest_only=False) == []


def test_team_terminate_single_authority(tmp_path):
    from src.ai.team_store import TeamStore

    assert "_terminate_task" in TeamStore.__dict__
    src = inspect.getsource(TeamStore.reject_task)
    assert "_terminate_task" in src
    src = inspect.getsource(TeamStore.cancel_task)
    assert "_terminate_task" in src


def test_cost_period_single_authority():
    from src.cli.cost_commands import CostReportManager

    assert "_period_cost" in CostReportManager.__dict__
    # dual-engine 151A 后聚合/切片判定是 TS 权威（cost.cli），
    # _period_cost 直读 _cost_records 提事实，不再经 get_breakdown
    # 切片；按现行实形喂 10 个月记录（金额 0..9，每月 15 日各属
    # 不同 ISO 周），周/月两路同源断言末 N 期切片与合计。
    cmd = object.__new__(CostReportManager)
    cmd._cost_records = [
        {"date": f"2026-{i + 1:02d}-15", "category": "ai_provider",
         "amount": float(i), "details": {}}
        for i in range(10)
    ]
    weekly = cmd.get_weekly_cost(weeks=4)
    assert weekly["weeks"] == 4 and len(weekly["weekly"]) == 4
    assert weekly["total"] == round(sum(range(6, 10)), 2)
    monthly = cmd.get_monthly_cost(months=6)
    assert monthly["months"] == 6 and len(monthly["monthly"]) == 6
    assert monthly["total"] == round(sum(range(4, 10)), 2)
    assert list(monthly["monthly"]) == [
        f"2026-{m:02d}" for m in range(5, 11)]


def test_next_daily_run_single_authority():
    from datetime import datetime, timezone

    from src.tasks import local_handlers as lh

    assert hasattr(lh, "_next_daily_run")
    for name in ("next_daily_backup_run", "next_daily_retention_run",
                 "next_daily_memory_sleep_run"):
        assert "_next_daily_run" in inspect.getsource(getattr(lh, name))
    now = datetime(2026, 12, 19, 12, 0, tzinfo=timezone.utc)
    for fn, hm in ((lh.next_daily_backup_run, (3, 0)),
                   (lh.next_daily_retention_run, (3, 30)),
                   (lh.next_daily_memory_sleep_run, (3, 45))):
        nxt = fn(now)
        assert (nxt.hour, nxt.minute) == hm
        assert nxt > now.astimezone(nxt.tzinfo)


# ------------------------------------------------- figma/asana/alert
def test_figma_asana_alert_single_authority(tmp_path, monkeypatch):
    from src.integrations.asana_adapter import AsanaAdapter
    from src.integrations.figma_adapter import FigmaAdapter
    from src.tasks import alert_push

    assert "_get_team_library" in FigmaAdapter.__dict__
    assert "_set_dependency" in AsanaAdapter.__dict__
    assert hasattr(alert_push, "_emit_guarded")

    fig = _bare_adapter(FigmaAdapter)
    calls = []
    fig._api_call = lambda *a, **k: calls.append((a, k)) or {"ok": 1}
    assert fig.get_team_components("t1") == {"ok": 1}
    assert calls[-1] == (("teams/t1/components",),
                         {"params": {"page_size": 30}})
    assert fig.get_team_styles("t1", page_size=5, cursor="c") == {"ok": 1}
    assert calls[-1] == (("teams/t1/styles",),
                         {"params": {"page_size": 5, "cursor": "c"}})

    asa = _bare_adapter(AsanaAdapter)
    calls.clear()
    asa._api_call = lambda *a, **k: calls.append((a, k))
    assert asa.add_dependency("t1", "t2") is True
    assert calls[-1] == (("tasks/t1/addDependencies",),
                         {"data": {"data": {"depends_on": ["t2"]}},
                          "http_method": "POST"})
    assert asa.remove_dependency("t1", "t2") is True
    assert calls[-1][0] == ("tasks/t1/removeDependencies",)

    monkeypatch.setattr(alert_push, "_ledger_path",
                        lambda: tmp_path / "alert.json")
    alert_push._ATTEMPTED.clear()
    sent = []
    result = alert_push.emit_patrol_event(
        "e1", "title", "body", account="a1",
        sender=lambda payload, account: sent.append(payload) or {"sent": 1})
    assert result["status"] == "sent" and sent
    result2 = alert_push.emit_bot_anomaly(
        "bot1", "e2", "summary", account="a1",
        sender=lambda payload, account: {"sent": 1})
    assert result2["status"] == "sent"
    # sender 抛错时钩子兜底不抛（_emit_guarded 语义）
    def boom(payload, account):
        raise RuntimeError("down")
    alert_push._ATTEMPTED.clear()
    result3 = alert_push.emit_patrol_event(
        "e3", "t", "b", account="a1", sender=boom)
    assert isinstance(result3, dict) and "status" in result3


# ---------------------------------------------------- metrics/misc
def test_metrics_safe_single_authority():
    from src.observability import metrics

    assert hasattr(metrics, "_safe_metric")
    for name in ("set_fence_installed", "record_fence_install_failure",
                 "record_fence_denial", "observe_fence_enforce",
                 "set_fence_active_leases", "set_fence_epoch",
                 "record_fence_heartbeat_failure",
                 "record_fence_backend_error",
                 "record_fence_renew_failure",
                 "record_coordinator_admission_contention"):
        assert "_safe_metric" in inspect.getsource(getattr(metrics, name)), name
        getattr(metrics, name)(*(["x"] if name == "record_fence_denial"
                                  else [1] if name.startswith(("set_", "observe_"))
                                  else []))


def test_fsync_and_rollback_single_authority(monkeypatch):
    from src.common.atomic_write import fsync_directory
    from src.gateway import skill_packages, skills
    from src.portable_export import service as portable

    assert portable._fsync_dir is fsync_directory
    assert "label" in inspect.signature(
        skill_packages._rollback_record).parameters
    assert "_rollback_record" in inspect.getsource(skills._rollback_record)

    deleted = []
    removed = []

    class FakeStore:
        def delete(self, skill_id):
            deleted.append(skill_id)

    class FakeRuntime:
        def remove_package(self, skill_id):
            removed.append(skill_id)

    monkeypatch.setattr(skill_packages, "SkillRuntime", FakeRuntime)
    skills._rollback_record(FakeStore(), "sk1")
    assert deleted == ["sk1"] and removed == ["sk1"]
    skills._rollback_record(FakeStore(), "")
    assert deleted == ["sk1"]
