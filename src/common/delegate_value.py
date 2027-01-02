"""委派形状判定唯一权威（delegate-check 20261226）。

委派登记准入判定在 TS 核（chain-check 已硬化 id/链/暂停）；
本模块管残留面：DelegationRecord 直构、finish/recent 键、
Bot 分派子任务（a2b delegate_subtask）、队长派活工具
（delegate_to_team / team dispatch）的声明字段。容器绝不
str() repr 落盘/进审批，裸串链绝不逐字拆，``"false"`` 绝不
真值读成需审批，无可见字标题绝不建审批，步数/超时垃圾绝不
照收。通用 id/文本/旗标判定委托 chain_value/upgrade_value。
续批 d（影子/隐形/一致性残留）：全角 principal/space 是规范
身份旁的第二身份、保留/纯标点照作主体、影子状态/角色/危险
种类读垃圾藏真值、巨 int/evil 数值崩判定、未来时间钉鲜、
trust 越界照收、params secret 键与嵌套别名骑行、capabilities
无界 O(n^2) 扫描。现 principal 委托 chain judged_id、词表
影子折叠委托 principal_names、trust 委托 gateway trust_unit、
params 委托 failure params，不另立副本。
续批 f（影子重复键/弱面/PUA/set 链残留）：params 影子重复键
后写覆盖真值、spaceId 旁 space_id 第二归属，delegate_params_
or_none 是放行 authorization 的弱第二面，-0.0 事实照骑，PUA
不可见字照骑标题，set 链读空藏环。现影子重复整份拒绝、弱面
委托 judged_params、-0.0 归一、PUA 拒绝、set 链有界收集、
链大小写影子一身份。
续批 g（QP/变体/注入身份/编码词表/同义词 secret 残留）：
QP/变体标点/注入分隔身份是规范身份旁的第二身份（环判定
看不见），编码 status/role 读未知、存量终态被误读，
同义词/leet secret 标签照骑标题/拒绝理由，编码影子重复
params 键被清洗吞掉。现身份委托 catalog 编码变体权威、
词表解码委托 protocol、secret 文本委托 compliance、
影子键委托 catalog decoded_squashed_key。
续批 e（边缘/编码/垃圾前缀/拆分 secret 残留）：边缘标点/穿越/
实体/百分编码/ADS/$设备/Windows 别名身份是规范身份旁的第二
身份（.alice 子可绕 alice 环判定），垃圾前缀藏链/能力名单，
标点拆分 secret 照骑标题/目标/错误，影子 secret params 键照骑
执行载荷。现身份形状委托 principal 权威、拆分 secret 委托
discovery 权威、影子 secret 键委托 payload/session 权威。
"""
from __future__ import annotations

import math
import time
import unicodedata
from itertools import islice
from typing import Any, Optional, Tuple

from src.common.chain_value import judged_id, judged_text
from src.common.failure_value import (
    failure_method_or_none as _failure_method_or_none,
    failure_params_or_none as _failure_params_or_none,
    failure_space_or_none as _failure_space_or_none,
    failure_text_or_empty as _failure_text_or_empty,
)
from src.common.gateway_value import trust_unit
from src.common.principal_names import shadow_fold_text
from src.common.sanitize_value import judged_text as _raw_text
from src.common.upgrade_value import judged_flag
from src.common.policy_value import has_substance

__all__ = [
    "DELEGATE_ROLES", "DELEGATE_STATUSES", "judged_approval_required",
    "judged_chain", "judged_danger_kind", "judged_delegate_id",
    "judged_delegate_text", "judged_role", "judged_status",
    "judged_step_total", "judged_timeout", "judged_timestamp",
    "judged_title", "judged_principal", "judged_action",
    "judged_capabilities", "judged_trust", "judged_params",
    "judged_space_id",
]

DELEGATE_STATUSES = ("active", "completed", "failed", "cancelled")
DELEGATE_ROLES = ("researcher", "analyst", "reminder", "coder")
_TITLE_CAP = 500
_STEP_CAP = 10000


def _identity_bad(text: str) -> bool:
    """Edge/traversal/encoded/device second identity beside the
    bare delegate identity; judgement delegates to the principal
    authority (identity_shape_refused/identity_edge_refused) plus
    the Windows alias stem, no local copy."""
    from src.common.catalog_value import _encoded_variant_refused
    from src.common.path_value import _windows_alias_stem
    from src.common.principal_names import (
        identity_edge_refused, identity_shape_refused)
    return identity_shape_refused(text) \
        or identity_edge_refused(text) \
        or _encoded_variant_refused(text) \
        or any(ch in text for ch in ";|,?#") \
        or _windows_alias_stem(text.split(":", 1)[0].split("/")[0])


def _split_secret_text(text: str) -> bool:
    from src.common.compliance_value import _contains_secret_joined
    from src.common.discovery_value import _secret_shaped
    return bool(text) and (_secret_shaped(text)
                           or _contains_secret_joined(text))


def judged_delegate_id(value: Any) -> str:
    # Minted slug-hex id shape judged by shape, not secret
    # scan: random hex suffix trips vendor patterns and
    # refuses fresh agents (CI 53314051193).
    if type(value) is str and __import__("re").fullmatch(
            r"[a-z][a-z0-9-]*-[0-9a-f]{10}", value):
        return value
    text = judged_id(value)
    if not text or " " in text or _identity_bad(text) \
            or _split_secret_text(text):
        return ""
    return text


def judged_delegate_text(value: Any, cap: int = 500) -> str:
    text = judged_text(value, cap)
    if _split_secret_text(text):
        return ""
    # PUA (Co) invisible decoration rides titles/text past the
    # bidi/ZWSP judgement; emoji/ZWNJ/ZWJ keep.
    if any(unicodedata.category(ch) == "Co" for ch in text):
        return ""
    return text


_visible = has_substance  # sole authority (ci-other-cluster-a18)


def judged_title(value: Any) -> Optional[str]:
    """标题须为有可见字的文本，封顶；容器/隐形/空白读 None。"""
    text = judged_delegate_text(value, _TITLE_CAP)
    text = text.strip()
    if not text or not _visible(text):
        return None
    return text


def judged_chain(value: Any) -> Tuple[str, ...]:
    """Bounded scan collecting judged identities: a garbage
    prefix must not hide the child already in the chain (cycle
    bypass), edge/encoded spellings are not second identities."""
    if value is None:
        return ()
    if type(value) is str:
        one = judged_principal(value)
        return (one,) if one else ()
    if type(value) in (list, tuple, set, frozenset):
        # A set chain read empty hid its members from the cycle
        # judgement; collect bounded like a list. Case-shadow
        # spellings are one principal, first spelling keeps.
        out = []
        seen = set()
        for item in islice(iter(value), 100000):
            one = judged_principal(item)
            key = shadow_fold_text(one).casefold() if one else ""
            if one and key not in seen:
                seen.add(key)
                out.append(one)
                if len(out) >= 1000:
                    break
        return tuple(out)
    return ()


def _vocab(value: Any, known: Any, cap: int) -> Optional[str]:
    if type(value) is not str or len(value) > cap + 4096 or type(known) not in (
            tuple, list, set, frozenset, dict):
        return None
    # Encoded spelling reads the true word (activ&#101; /
    # compl%65ted / fail=65d), never unknown beside it;
    # decoding delegates to the protocol authority + QP.
    from src.common.protocol_value import decoded_identity_text
    decoded = decoded_identity_text(value.strip())
    if "=" in decoded:
        import re
        decoded = re.sub(r"=([0-9a-fA-F]{2})",
                         lambda m: chr(int(m.group(1), 16)),
                         decoded)
    folded = shadow_fold_text(decoded).strip()
    for item in known:
        if type(item) is str and shadow_fold_text(item).strip() == folded:
            return item
    return None


def judged_status(value: Any) -> Optional[str]:
    return _vocab(value, DELEGATE_STATUSES, 32)


def judged_role(value: Any) -> Optional[str]:
    return _vocab(value, DELEGATE_ROLES, 64)


def judged_danger_kind(value: Any, known: Any) -> Optional[str]:
    raw = _raw_text(value)
    if raw is None:
        return None
    if not raw.strip():
        return ""
    return _vocab(raw, known, 64)


def judged_approval_required(value: Any) -> bool:
    return judged_flag(value)


def judged_step_total(value: Any) -> Optional[int]:
    if type(value) is not int:
        return None
    if value < 1 or value > _STEP_CAP:
        return None
    return value


def judged_timeout(value: Any) -> Optional[float]:
    if type(value) not in (int, float):
        return None
    if type(value) is int and not 1 <= value <= 600:
        return None
    out = float(value)
    if not math.isfinite(out) or out <= 0 or out > 600:
        return None
    return out


def judged_timestamp(value: Any) -> Optional[float]:
    if type(value) not in (int, float):
        return None
    if type(value) is int and not 0 <= value <= 4102444800:
        return None
    out = float(value)
    if not math.isfinite(out) or out < 0 \
            or out > time.time() + 300:
        return None
    return 0.0 if out == 0 else out


def judged_principal(value: Any) -> str:
    """委派主体单一规范身份：影子拼写同判，保留/无实质读空。"""
    return judged_delegate_id(value)


def judged_action(value: Any) -> str:
    if type(value) is str and value.strip() == "*":
        return "*"
    return judged_principal(value)


_CAPS_SCAN = 100000
_CAPS_CAP = 1000


def judged_capabilities(value: Any) -> Tuple[str, ...]:
    """能力名单判定：裸串是一个能力，容器有界扫描规范去重。"""
    if type(value) is str:
        one = judged_action(value)
        return (one,) if one else ()
    if type(value) in (list, tuple, set, frozenset):
        out = []
        seen = set()
        for item in islice(iter(value), _CAPS_SCAN):
            one = judged_action(item)
            if one and one not in seen:
                seen.add(one)
                out.append(one)
                if len(out) >= _CAPS_CAP:
                    break
        return tuple(out)
    return ()


def judged_trust(value: Any) -> Optional[float]:
    out = trust_unit(value)
    if out is None:
        return None
    return 0.0 if out == 0 else out


def judged_params(value: Any) -> Optional[dict]:
    """有界深拷贝 params，secret 命名键丢弃（委托 failure 权威）。

    执行载荷绝不静默截断改写：超深/超量整份拒绝 fail-closed。
    """
    if value is not None:
        stack = [(value, 0)]
        nodes = 0
        while stack:
            item, depth = stack.pop()
            nodes += 1
            if nodes > 1000 or depth > 6:
                return None
            if type(item) is dict:
                stack.extend((v, depth + 1)
                             for v in dict.values(item))
            elif type(item) in (list, tuple):
                stack.extend((v, depth + 1) for v in item)
    # Shadow duplicates collapse inside the cleaning authority
    # (fullwidth-a overwrites a), so judge the raw shape first.
    if _raw_shadow_duplicate(value):
        return None
    cleaned = _failure_params_or_none(value)
    if cleaned is None:
        return None
    return _judged_params_shape(_drop_shadow_secret_keys(cleaned))


def _raw_shadow_duplicate(value: Any) -> bool:
    from src.common.catalog_value import decoded_squashed_key
    stack = [value]
    nodes = 0
    while stack:
        item = stack.pop()
        nodes += 1
        if nodes > 1000:
            return False
        if type(item) is dict:
            seen = {}
            for key, sub in dict.items(item):
                if type(key) is str:
                    squashed = decoded_squashed_key(key)
                    if squashed and squashed in seen \
                            and seen[squashed] != key:
                        return True
                    if squashed:
                        seen[squashed] = key
                stack.append(sub)
        elif type(item) in (list, tuple):
            stack.extend(item)
    return False


def _judged_params_shape(value: Any) -> Any:
    """Shadow-duplicate keys (a/fullwidth-a, user_name/userName,
    spaceId beside space_id) are a second payload silently
    overwriting or riding beside the true key: whole params
    refuse fail-closed. -0.0 facts normalize to 0.0."""
    from src.common.catalog_value import squashed_key
    if type(value) is dict:
        seen = {}
        out = {}
        for key, item in dict.items(value):
            if type(key) is str:
                squashed = squashed_key(key)
                if squashed and squashed in seen \
                        and seen[squashed] != key:
                    return None
                if squashed:
                    seen[squashed] = key
            judged = _judged_params_shape(item)
            if judged is None and item is not None:
                return None
            out[key] = judged
        return out
    if type(value) is list:
        out = []
        for item in value:
            judged = _judged_params_shape(item)
            if judged is None and item is not None:
                return None
            out.append(judged)
        return out
    if type(value) is float and value == 0:
        return 0.0
    return value


def _drop_shadow_secret_keys(value: Any) -> Any:
    """Shadow-spelled secret keys (api,k / pass,word /
    authorization) ride the execution payload past the exact
    secret-key judgement; delegate to payload/session authority.
    Typed numeric/bool facts keep."""
    from src.common.payload_value import secret_key
    from src.common.session_value import _shadow_secret_key
    if type(value) is dict:
        out = {}
        for key, item in dict.items(value):
            if type(key) is str and type(item) not in (bool, int, float) \
                    and (secret_key(key) or _shadow_secret_key(key)):
                continue
            out[key] = _drop_shadow_secret_keys(item)
        return out
    if type(value) is list:
        return [_drop_shadow_secret_keys(item) for item in value]
    return value


def judged_space_id(value: Any) -> str:
    """Space 归属单一规范身份，影子拼写与规范同判。"""
    return judged_principal(value)


# --- delegate-check-c: dual adapter envelope + verdict refill ---

__all__ += [
    "delegate_envelope_space", "delegate_error_parts",
    "delegate_method_or_none", "delegate_params_or_none",
    "delegate_refusal_reason", "delegate_verdict_or_none",
]

DELEGATE_REJECT_REASONS = (
    "missing_attribution", "parent_child_space_mismatch",
    "parent_space_mismatch", "child_space_mismatch", "cycle",
    "depth_exceeded", "spawn_paused",
)
_FACT_BOOLS = (
    "parent_present", "child_present", "parent_space_present",
    "child_space_present", "declared_space_present",
    "parent_child_space_equal", "parent_declared_space_equal",
    "child_declared_space_equal", "child_equals_parent",
    "child_in_chain", "spawn_paused",
)


def delegate_envelope_space(value: Any) -> str:
    """Bounded single-token envelope Space; garbage reads global bucket."""
    space = _failure_space_or_none(value)
    if not space or _identity_bad(space) or " " in space:
        return "global_legacy"
    return space


def delegate_method_or_none(value: Any, methods: Any) -> Optional[str]:
    return _failure_method_or_none(value, methods)


def delegate_params_or_none(value: Any) -> Optional[dict]:
    """Same judgement as judged_params; the old weaker face let
    authorization/shadow-duplicate/-0.0 ride and silently
    truncated deep params."""
    return judged_params(value)


def delegate_error_parts(error: Any) -> dict:
    from src.common.failure_value import fallback_error_parts
    return fallback_error_parts(error, 'delegation registry core refused')


def delegate_refusal_reason(value: Any) -> str:
    text = _failure_text_or_empty(value, 128)
    if not text or _split_secret_text(text):
        return "refused"
    return text


def _reject_fact_holds(reason: str, f: dict) -> bool:
    if reason == "missing_attribution":
        return not f["parent_present"] or not f["child_present"]
    if reason == "parent_child_space_mismatch":
        return (f["parent_space_present"] and f["child_space_present"]
                and not f["parent_child_space_equal"])
    if reason == "parent_space_mismatch":
        return (f["declared_space_present"] and f["parent_space_present"]
                and not f["parent_declared_space_equal"])
    if reason == "child_space_mismatch":
        return (f["declared_space_present"] and f["child_space_present"]
                and not f["child_declared_space_equal"])
    if reason == "cycle":
        return f["child_equals_parent"] or f["child_in_chain"]
    if reason == "depth_exceeded":
        return f["chain_length"] + 1 > f["max_depth"]
    if reason == "spawn_paused":
        return f["spawn_paused"]
    return False


def delegate_verdict_or_none(verdict: Any, facts: Any) -> Optional[dict]:
    """Only the TS core's true verdict shape, consistent with facts.

    A tampered ``accept`` must never bypass a reject fact (pause,
    cycle, Space mismatch, depth); a reject reason must hold in
    the facts sent. Extra/secret keys, garbage source/depth and
    non-mapping verdicts read None (caller fail-closed).
    """
    if type(verdict) is not dict or type(facts) is not dict:
        return None
    if set(dict.keys(verdict)) != {"decision", "reason",
                                   "space_source", "depth"}:
        return None
    if set(dict.keys(facts)) != set(_FACT_BOOLS) | {
            "chain_length", "max_depth"}:
        return None
    f = {k: dict.get(facts, k) for k in dict.keys(facts)}
    if any(type(f[k]) is not bool for k in _FACT_BOOLS):
        return None
    if type(f["chain_length"]) is not int \
            or not 0 <= f["chain_length"] <= 10000:
        return None
    if type(f["max_depth"]) is not int \
            or not 1 <= f["max_depth"] <= 32:
        return None
    decision = dict.get(verdict, "decision")
    reason = dict.get(verdict, "reason")
    source = dict.get(verdict, "space_source")
    depth = dict.get(verdict, "depth")
    expected_source = (
        "declared" if f["declared_space_present"]
        else "parent" if f["parent_space_present"]
        else "child" if f["child_space_present"] else "none")
    if source != expected_source:
        return None
    if type(depth) is not int or depth != f["chain_length"] + 1:
        return None
    if decision == "accept":
        if reason is not None:
            return None
        if any(_reject_fact_holds(r, f)
               for r in DELEGATE_REJECT_REASONS):
            return None
    elif decision == "reject":
        if reason not in DELEGATE_REJECT_REASONS:
            return None
        if not _reject_fact_holds(reason, f):
            return None
    else:
        return None
    return {"decision": decision, "reason": reason,
            "space_source": source, "depth": depth}
