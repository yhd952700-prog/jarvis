"""ci-cluster shard35: egress identity-module wording (CI 52734254767
test_ci46_egress_wording_not_secret_shaped).

Root cause: ci46 changed telegram.me/www.telegram.me/telegram.dog
entry wording because ``owner_value`` beside a host prefix read as a
labelled sender identity and the egress validator refused it.  Later
judgement drift in the secret authorities let the old wording pass
again, and t.me/wa.me/www.t.me entries reintroduced it -- validator
weakened by drift, wording regression invisible.  Fix is paired:
entries use the safe wording and egress_text_or_none refuses the
identity-module label token outright.
"""
import ast
from pathlib import Path

from src.common.registry_value import egress_text_or_none

_REPO = Path(__file__).resolve().parent.parent
_SRC = _REPO / "src" / "security" / "egress_registry.py"
_SAFE = "发送者标识前缀解析时剥离该主机前缀，本进程不请求"


def test_old_owner_value_wording_refused_safe_wording_keeps():
    for host in ("telegram.me", "t.me", "wa.me", "www.t.me"):
        assert egress_text_or_none(
            f"owner_value 剥离 {host}/ 前缀识别发送者，"
            "本进程不请求") is None, host
    assert egress_text_or_none(_SAFE).startswith("发送者标识前缀解析时剥离该主机前缀")
    assert egress_text_or_none(
        "发送者标识前缀解析，本进程不请求") is not None
    assert egress_text_or_none(
        "owner_values 字段说明，本进程不请求") is not None


def test_sender_prefix_entries_use_safe_wording():
    tree = ast.parse(_SRC.read_text(encoding="utf-8"))
    triggers = {}
    for node in ast.walk(tree):
        if not isinstance(node, ast.Dict):
            continue
        for key, value in zip(node.keys, node.values):
            if isinstance(key, ast.Constant) \
                    and isinstance(key.value, str) \
                    and isinstance(value, ast.Call) \
                    and getattr(value.func, "id", None) \
                    == "EgressEntry":
                kwargs = {kw.arg: kw.value for kw in value.keywords}
                trigger = kwargs.get("trigger")
                if isinstance(trigger, ast.Constant):
                    triggers[key.value] = trigger.value
    for host in ("t.me", "wa.me", "www.t.me", "telegram.me",
                 "www.telegram.me", "telegram.dog"):
        assert triggers[host] == _SAFE, host
    assert not any("owner_value" in t for t in triggers.values())
