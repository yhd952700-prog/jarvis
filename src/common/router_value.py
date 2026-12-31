"""路由形状判定唯一权威（router-check，2026-12-26）。

降级链/规则/结果归 fallback_value、hints/端点归 failover_value、
目录归属归 catalog_value；本模块只判路由请求/任务类型/层级/
能力集/模型档案与聊天链存量记录的形状，防垃圾 task_type 崩
主路、prefer_tier 垃圾静默丢偏好、enabled="false" 进聊天链、
allow_unowned 假值开无主 Key、repr 身份骑行。通用文本/旗标/
数值委托 resilience_value / fallback_value / catalog_value。
"""
from __future__ import annotations

from src.common.policy_value import UNSAFE_TEXT_CATEGORIES

import unicodedata
from typing import Any, List, Optional

from src.common import fallback_value as _fv
from src.common import resilience_value as _rv
from src.common.catalog_value import label_or_none
from src.common.policy_value import true_bool as _true_bool
from src.common.policy_value import FORMAT_SURROGATE_CATEGORIES
flag_true = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)

MAX_CAPABILITIES = 64
MAX_TOKENS_ESTIMATE = 10 ** 12
MAX_CONTEXT = 10 ** 12
MAX_LATENCY_MS = 10 ** 9
MAX_COST = 1e9


def _fold(value: Any) -> str:
    """影子折叠：exact str 才过，NFKC+Zs 一身份，隐形剥除。"""
    if type(value) is not str or len(value) > 4096:
        return ""
    text = unicodedata.normalize("NFKC", value)
    text = "".join(ch for ch in text
                   if unicodedata.category(ch) not in FORMAT_SURROGATE_CATEGORIES)
    text = "".join(" " if unicodedata.category(ch) == "Zs" else ch
                   for ch in text)
    return " ".join(text.split())


def _identity_canon(value: Any) -> str:
    """Shadow identity canon (router-check-h): wrapped/leet/
    separator spellings are one identity, never two (Vision/
    v1sion/\u3010vision\u3011, Qwen/qw3n, X-Route/X-R0ute).  Leet
    ambiguity (1=l/i) folds both ways like _word_or_none."""
    text = _squash_shadow(value) if "_squash_shadow" in globals() \
        else ""
    if not text and type(value) is str:
        text = "".join(ch for ch in _fold(value).lower()
                       if ch.isalnum() or ord(ch) > 127)
    text = "".join(ch for ch in text
                   if not unicodedata.category(ch).startswith(
                       ("P", "S")))
    return "".join(
        "i" if ch in "1li" else
        "e" if ch in "3e" else
        "a" if ch in "4a" else
        "o" if ch in "0o" else
        "s" if ch in "5s" else
        "t" if ch in "7t" else ch
        for ch in text)


def task_key_or_empty(value: Any) -> str:
    """任务类型读面归一：strip/lower/连字符转下划线，垃圾读空。

    Wrapped stock spellings (\u3010chat\u3011/chat\u3002) read the true
    task, never a second routing identity; trailing digits
    (data3) are part of the name and stay."""
    return _fold(value).lower().replace("-", "_").strip(
        "[]()\u00ab\u00bb\u2022\u3002 \u3010\u3011\u300a\u300b")


def task_key(value: Any) -> str:
    """任务类型写面：None/空读 default，垃圾拒绝不崩主路。"""
    if value is None:
        return "default"
    key = task_key_or_empty(value)
    if not key:
        if type(value) is str and not _fold(value):
            return "default"
        raise ValueError("task_type must be a string")
    return key


def enum_member(value: Any, enum_cls: Any, field: str) -> Any:
    """枚举判定：成员直收，值字符串 strip/lower 归一，垃圾拒绝。"""
    if isinstance(value, enum_cls):
        return value
    if type(value) is str:
        key = _fold(value).lower().replace("-", "_")
        for member in enum_cls:
            if str(member.value).lower() == key:
                return member
    raise ValueError(f"{field} is not a valid {enum_cls.__name__}")


def enum_member_or_none(value: Any, enum_cls: Any, field: str) -> Any:
    if value is None:
        return None
    return enum_member(value, enum_cls, field)


def capability_names(value: Any,
                     field: str = "required_capabilities") -> List[str]:
    """能力名单：裸串是一个（不逐字拆），去重保序，封顶拒绝。"""
    if value is None:
        return []
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple) or len(value) > MAX_CAPABILITIES:
        raise ValueError(f"{field} must be a bounded list of names")
    out: List[str] = []
    seen = set()
    for item in value:
        cleaned = _rv.name(item, field)
        # Case/wrapped/leet-shadow duplicates (route-check,
        # router-check-h): Vision/VISION/v1sion/\u3010vision\u3011 is
        # one capability, never two routing identities.
        key = _identity_canon(cleaned)
        if key not in seen:
            seen.add(key)
            out.append(cleaned)
    return out


def capability_set(value: Any, enum_cls: Any,
                   field: str = "required_capabilities") -> set:
    """能力集：裸串/裸成员是一个，成员或值字符串归一，垃圾拒绝。"""
    if value is None:
        return set()
    if type(value) is str or isinstance(value, enum_cls):
        value = [value]
    if type(value) not in (list, tuple, set, frozenset) \
            or len(value) > MAX_CAPABILITIES:
        raise ValueError(f"{field} must be a bounded set of capabilities")
    return {enum_member(item, enum_cls, field) for item in value}


def count(value: Any, field: str, hi: int = MAX_TOKENS_ESTIMATE) -> int:
    if type(value) is not int or type(hi) is not int \
            or value < 0 or value > hi:
        raise ValueError(f"{field} must be a bounded non-negative integer")
    return value


def count_or_none(value: Any, field: str,
                  hi: int = MAX_CONTEXT) -> Optional[int]:
    if value is None:
        return None
    return count(value, field, hi)


def cost(value: Any, field: str) -> float:
    return _rv.number(value, field, lo=0.0, hi=MAX_COST) + 0.0


def cost_or_none(value: Any, field: str) -> Optional[float]:
    if value is None:
        return None
    return cost(value, field)


def latency_ms(value: Any, field: str = "typical_latency_ms") -> int:
    return count(value, field, MAX_LATENCY_MS)


def label(value: Any, field: str) -> str:
    cleaned = label_or_none(value)
    if cleaned is None:
        raise ValueError(f"{field} must be a bounded single-line label")
    return cleaned


def optional_label(value: Any, field: str) -> Optional[str]:
    if value is None:
        return None
    return label(value, field)


def config_text(value: Any, field: str) -> str:
    return _fv.config_text(value, field)


def metadata(value: Any, field: str = "metadata") -> dict:
    return _fv.metadata(value, field)


# --- router-check 续批 b: channel route / dedupe / delivery shapes ---
MAX_ROUTE_ID = 512
MAX_ATTACHMENTS = 64
MAX_TTL_SECONDS = 10 * 365 * 86400.0
MAX_EPOCH = 4102444800.0  # 2100-01-01


def route_id(value: Any, field: str) -> str:
    """渠道路由身份：单行有界标签，容器绝不 repr 成身份。"""
    cleaned = label_or_none(value, MAX_ROUTE_ID)
    if cleaned is None:
        raise ValueError(f"{field} is required")
    return cleaned


def route_id_or_empty(value: Any, field: str) -> str:
    """可选路由身份：None/空读空，垃圾拒绝不 repr。"""
    if value is None or (type(value) is str and not _fold(value)):
        return ""
    return route_id(value, field)


def route_id_or_none(value: Any) -> Optional[str]:
    """读面路由身份：垃圾读 None 不崩不 repr。"""
    return label_or_none(value, MAX_ROUTE_ID)


def attachment_refs(value: Any) -> tuple:
    """附件引用：裸串是一个（不逐字拆），逐个判定封顶。"""
    if value is None:
        return ()
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple) or len(value) > MAX_ATTACHMENTS:
        raise ValueError("attachment_refs must be a bounded list of refs")
    out = []
    seen = set()
    for item in value:
        cleaned = route_id(item, "attachment_ref")
        # Wrapped spellings (\u3010a.txt\u3011/a.txt\u2022) are the same
        # attachment, never a second ref (router-check-h).
        key = cleaned.strip(
            "[]()\u00ab\u00bb\u2022\u3002 \u3010\u3011\u300a\u300b")
        if key not in seen:
            seen.add(key)
            out.append(cleaned)
    return tuple(out)


def message_text(value: Any, field: str = "text") -> str:
    if type(value) is not str:
        raise ValueError(f"{field} must be text")
    text = "".join(ch for ch in value.strip()
                   if unicodedata.category(ch)
                   not in UNSAFE_TEXT_CATEGORIES
                   or ch in "\n\t")
    if any(0xD800 <= ord(ch) <= 0xDFFF for ch in text):
        raise ValueError(f"{field} must not contain surrogate characters")
    return text


def ttl_or_none(value: Any, field: str = "ttl_seconds") -> Optional[float]:
    if value is None:
        return None
    return _rv.number(value, field, lo=0.0, hi=MAX_TTL_SECONDS) + 0.0


def epoch(value: Any, field: str) -> float:
    return _rv.number(value, field, lo=0.0, hi=MAX_EPOCH) + 0.0


def epoch_or_none(value: Any, field: str = "now") -> Optional[float]:
    if value is None:
        return None
    return epoch(value, field)


def max_seen(value: Any) -> int:
    """去重表上限：真整数，<=0 无界（既有契约），垃圾拒绝。"""
    if type(value) is not int or value < -1 or value > 1_000_000:
        raise ValueError("max_seen must be a bounded integer")
    return value


# --- envelope-check-b: channel envelope metadata / delivery ---
MAX_CHANNEL_METADATA = 64
DELIVERY_STATES = ("submitted", "confirmed", "failed")


def judged_channel_metadata(value: Any) -> None:
    """Channel envelopes never carry secret material.

    Exact bounded dict only (evil mapping hooks never run);
    secret keys in any spelling (payload_value authority) and
    secret/unsafe text values refuse, nested too.  The old local
    marker list missed shadow token / auth / bearer / csrf / jwt
    keys and every secret value.
    """
    if value is None:
        return
    if type(value) is not dict or len(value) > MAX_CHANNEL_METADATA:
        raise ValueError("metadata must be a bounded mapping")
    from src.common.payload_value import (
        is_unsafe_text, secret_key, secret_text)

    budget = [4096]

    def walk(node: Any, depth: int) -> None:
        budget[0] -= 1
        if budget[0] < 0 or depth > 16:
            raise ValueError("metadata is too large")
        kind = type(node)
        if node is None or kind is bool:
            return
        if kind is int:
            if abs(node) > 10 ** 18:
                raise ValueError("metadata number is too large")
            return
        if kind is float:
            if node != node or abs(node) == float("inf"):
                raise ValueError("metadata number must be finite")
            return
        if kind is str:
            if is_unsafe_text(node) or secret_text(node):
                raise ValueError(
                    "metadata looks like a secret; channel "
                    "envelopes never carry secret material")
            return
        if kind is dict:
            if len(node) > MAX_CHANNEL_METADATA:
                raise ValueError("metadata must be a bounded mapping")
            for key, item in node.items():
                if type(key) is not str or len(key) > MAX_ROUTE_ID \
                        or is_unsafe_text(key) or secret_key(key) \
                        or secret_text(key):
                    raise ValueError(
                        "metadata key looks like a secret; channel "
                        "envelopes never carry secret material")
                walk(item, depth + 1)
            return
        if kind in (list, tuple):
            if len(node) > MAX_CHANNEL_METADATA:
                raise ValueError("metadata must be a bounded list")
            for item in node:
                walk(item, depth + 1)
            return
        raise ValueError("metadata values must be plain shapes")

    walk(value, 0)


def _word_or_none(value: Any, targets: tuple) -> Optional[str]:
    """Wrapped/leet stock spelling reads the true word
    (router-check-g: [pinned]/p1nned/pinned。 is pinned,
    [failed]/f41led is failed); garbage reads None.  Shadow
    spelling delegates to the retention authority; the leet
    1=l/i ambiguity is judged by equivalence against the
    target set, never a second word list."""
    if type(value) is not str:
        return None
    key = _fold(value).lower()
    if key in targets:
        return key
    shadow = _shadow_word(value)
    if shadow in targets:
        return shadow

    def canon(word: str) -> str:
        return "".join(
            "i" if ch in "1li" else
            "e" if ch in "3e" else
            "a" if ch in "4a" else
            "o" if ch in "0o" else
            "s" if ch in "5s" else
            "t" if ch in "7t" else ch
            for ch in word if ch.isalnum())

    folded = canon(key)
    for target in targets:
        if folded and folded == canon(target):
            return target
    return None


def delivery_status_or_none(value: Any) -> Optional[str]:
    """Delivery state word: exact text, shadow spelling canonical.

    Evil str eq-hooks never forge a state; garbage reads None.
    """
    return _word_or_none(value, DELIVERY_STATES)


# --- router-check 续批 c: quality outcome / savings / state path ---
GRADES = ("light", "hard", "pinned")
MAX_SAVINGS_USD = 1e9


def grade(value: Any) -> str:
    """成本路由分级：light/hard/pinned 归一，垃圾拒绝不落 hard 桶。"""
    word = _word_or_none(value, GRADES)
    if word is not None:
        return word
    raise ValueError("grade must be light, hard or pinned")


def outcome_flag(value: Any, field: str) -> bool:
    """质量账旗标：只有真 bool，\"false\" 永不计成功/升档。"""
    if not isinstance(value, bool):
        raise ValueError(f"{field} must be a boolean")
    return value


def savings_or_none(value: Any) -> Optional[float]:
    """节省估算：None=未知价，有限真数才入账，NaN/字符串拒绝。"""
    if value is None:
        return None
    return _rv.number(value, "estimated_savings_usd",
                      lo=-MAX_SAVINGS_USD, hi=MAX_SAVINGS_USD) + 0.0


def state_path(value: Any) -> str:
    """质量账本路径：真文本/PathLike，容器绝不 repr 成路径。"""
    import os

    if isinstance(value, os.PathLike):
        try:
            value = os.fspath(value)
        except Exception:
            raise ValueError("path must be a filesystem path") from None
    if not isinstance(value, str) or not value.strip() \
            or "\x00" in value \
            or any(0xD800 <= ord(ch) <= 0xDFFF for ch in value):
        raise ValueError("path must be a filesystem path")
    return value


# --- router-check 续批 d: difficulty saved-model / network bus / device ring ---
MAX_PRIORITY = 1_000_000
MAX_RETRIES = 1000
MAX_HEADERS = 128


def saved_model_record(value: Any) -> Optional[dict]:
    """难度路由已保存模型记录读面：垃圾行读 None 不进路由。

    enabled 缺省视为开（既有口径），只有真 True/缺省才算开，
    "false" 永不读开；id 必须是有界单行标签（model_id 不 repr
    不无界），name/model 垃圾读空不参与匹配。
    """
    if not type(value) is dict:
        return None
    if "enabled" in value and value.get("enabled") is not True:
        return None
    # router-check-g: a shadow-spelled enabled=false
    # ([enabled]/en4bled/enabled•) disables the same record,
    # never revives it under the missing-exact-key default.
    for key, item in dict.items(value):
        if type(key) is str and _shadow_word(key) == "enabled" \
                and item is not True:
            return None
    record_id = label_or_none(value.get("id"), MAX_ROUTE_ID)
    if record_id is None:
        return None
    # Provider/base_url judged (route-check): a container or
    # secret-shaped provider and a javascript:/credentialed
    # base_url rode raw into vendor routing; judgement delegates
    # to the provider authority, garbage reads empty.
    from src.common.provider_value import base_url_or_none
    return {
        "id": record_id,
        "name": label_or_none(value.get("name"), MAX_ROUTE_ID) or "",
        "model": label_or_none(value.get("model"), MAX_ROUTE_ID) or "",
        "provider": label_or_none(
            value.get("provider"), MAX_ROUTE_ID) or "",
        "base_url": base_url_or_none(value.get("base_url")) or "",
    }


def priority(value: Any, field: str = "priority") -> int:
    """路由优先级：真整数有界，字符串优先级不再迟崩排序。"""
    if type(value) is not int or value < -MAX_PRIORITY or value > MAX_PRIORITY:
        raise ValueError(f"{field} must be a bounded integer")
    return value


def retry_count(value: Any, field: str) -> int:
    return count(value, field, MAX_RETRIES)


def headers(value: Any, field: str = "headers") -> dict:
    """消息头：mapping 拷贝，键值单行有界，裸串不逐字拆。"""
    if value is None:
        return {}
    if type(value) is not dict or len(value) > MAX_HEADERS:
        raise ValueError(f"{field} must be a bounded mapping")
    out = {}
    for key, item in value.items():
        cleaned_key = label_or_none(key, MAX_ROUTE_ID)
        cleaned = label_or_none(item, 4096)
        if cleaned_key is None or cleaned is None:
            raise ValueError(f"{field} entries must be bounded labels")
        # HTTP header names are case-insensitive: X-Route/x-route
        # with different values is a second routing identity.
        # Separator/wrapped spellings (X_Route/X.Route/X/Route/
        # [X-Route], route/router-check-g) are the same header
        # under proxy normalisation, not a second: one shadow-
        # squashed identity, first wins on equal values.
        folded = _identity_canon(cleaned_key)
        for existing in out:
            if _identity_canon(existing) == folded:
                if out[existing] != cleaned:
                    raise ValueError(
                        f"{field} shadow duplicate key")
                break
        else:
            out[cleaned_key] = cleaned
    return out


def scope_or_none(value: Any) -> Optional[str]:
    """L0-L7 scope 读面：垃圾（含 unhashable）读 None 不崩。

    Wrapped/lower stock spellings ([L3]/l3/L3。) read the
    true scope (router-check-g); L9/garbage still read None.
    """
    raw = _fold(value).strip("[]()«»•。 【】《》")
    # Lowercase l0 is not L0 (routing-check-b); l1-l7 read
    # the true scope (router-check-g), wrapped [L3] too.
    if raw == "l0":
        return None
    folded = raw.upper()
    if folded in {f"L{i}" for i in range(8)}:
        return folded
    return None


def device_record(value: Any) -> Optional[dict]:
    """通知响铃设备行读面：垃圾行读 None，active 只有真 True。"""
    if not type(value) is dict:
        return None
    device_id = label_or_none(value.get("device_id"), MAX_ROUTE_ID)
    last_seen = label_or_none(value.get("last_seen"), MAX_ROUTE_ID)
    if device_id is None or last_seen is None:
        return None
    # router-check-h: a shadow-spelled active=false
    # ([active]/act1ve) silences the same device, never
    # revives ringing under the exact-key True.
    shadow_off = any(
        type(k) is str and _identity_canon(k) == _identity_canon(
            "active") and v is not True
        for k, v in dict.items(value))
    return {
        "device_id": device_id,
        "active": value.get("active") is True and not shadow_off,
        "last_seen": last_seen,
        "last_active_at": label_or_none(
            value.get("last_active_at"), MAX_ROUTE_ID) or "",
    }


# --- router-check e: sensitive routing marks / local model / audit ---
SENSITIVE_MARKS = frozenset({
    "sensitive", "high", "confidential", "private", "restricted",
    "secret", "true", "1", "yes", "on",
    # sensitivity-check-b: classification vocabulary fail-closed —
    # an unrecognised high-classification word must never read as
    # non-sensitive and reroute private data to the cloud.
    "critical", "top_secret", "classified", "pii", "personal",
    "personal_data", "restricted_data", "confidential_data",
    "internal_only", "sensitive_data", "private_data",
    "敏感", "机密", "绝密", "秘密", "隐私",
    # redteam-check: classification vocabulary that must stay local
    "highly_confidential", "strictly_confidential", "internal",
    "do_not_share", "non_public", "proprietary", "trade_secret",
    "phi", "biometric", "legal_privileged",
    # redteam-check-c: local-only routing vocabulary (old-data
    # declarations that mean the same: never leave this machine)
    "local_only", "no_cloud", "on_device", "offline_only",
    "highly_sensitive", "高敏感", "敏感数据", "机密数据",
    "仅本地", "本地处理", "不可外发",
    # redteam-check-f: residual classification vocabulary
    # (eyes-only/legal/embargo + traditional/CJK spellings)
    "eyes_only", "need_to_know", "attorney_client", "privileged",
    "embargoed", "sealed", "for_internal_use",
    "company_confidential", "customer_data", "health_data",
    "financial_data", "ultra_secret", "strictly_private",
    "機密", "保密", "内部资料", "內部資料", "禁止外发",
    "不得外发", "仅限内部", "僅限內部", "機密資料",
    # redteam-check-i: distribution/export restriction vocabulary
    "do_not_distribute", "not_for_public_release",
    "export_controlled", "distribution_restricted",
    # redteam-check-l: government markings + bare local routing
    "cui", "fouo", "official_use_only", "for_official_use_only",
    "controlled_unclassified_information", "nda", "local",
    # redteam-check-n: air-gapped/on-prem routing + foreign marks
    "air_gapped", "airgap", "on_premises", "on_prem",
    "self_hosted", "offline", "ssn", "bank_account",
    "medical_record", "salary", "vertraulich", "confidentiel",
    "confidencial", "geheim", "社外秘", "대외비", "个人信息",
    "禁止外传", "仅供内部", "内部使用",
    # redteam-check-p: TLP/protected/work-product markings
    "protected", "protected_b", "work_product",
    # router-check-f: bare internal (公司内部/内部) stays local
    "内部",
    "attorney_work_product", "tlp_red", "tlp_amber",
    # sensitivity-check-c: JP/KR classification + no-forward CJK
    "極秘", "기밀", "不得转发", "请勿外传", "禁止转发",
    "严禁外传", "不得外传",
    # route-check: IT/ES/PT + JP/KR non-public markings
    "riservato", "reservado", "取扱注意", "関係者外秘",
    "비공개", "非公開",
    # sensitivity-check-d: medium classification level, GDPR
    # special-category / genetic / inside-information, Canadian
    # Protected A/C, SBU/FYEO, and further foreign confidential
    # markings are the same stay-local declaration.  Bare
    # "amber"/"genetic" are not marks (amber_alert /
    # genetic_algorithms stay non-sensitive).
    "medium", "moderate", "elevated", "amber_strict",
    "special_category", "special_category_data", "genetic_data",
    "inside_information", "insider_information",
    "official_sensitive", "protected_a", "protected_c",
    "sbu", "fyeo", "genetic", "segreto", "segredo", "gizli", "rahsia",
    "poufne", "fortrolig", "konfidentiellt",
    "luottamuksellinen", "конфиденциально", "εμπιστευτικό",
    "गोपनीय", "ลับ", "bí mật",
    # classification-check: CJK regulated-data nouns are the
    # same declaration as customer/financial/salary/medical/
    # national-id data (substring-judged like other CJK marks).
    "客户资料", "财务资料", "薪酬", "病历", "身份证",
    "个人资料", "银行账户", "信用卡",
    # sensitivity-check-e: CJK prohibition / recipient-only and
    # JP department-secret markings, controlled/regulated data,
    # legal-hold / off-record markings are the same declaration.
    "私密", "涉密", "禁止分享", "禁止复制", "禁止下载",
    "仅限本人", "仅供本人", "部外秘",
    "controlled_data", "regulated_data", "precise_location",
    "legal_privilege", "litigation_hold", "expunged",
    "juvenile_record", "off_the_record", "chatham_house",
    # Bare data-subject nouns as a sensitivity value
    # (data_type=customer) judge like salary/genetic/medium;
    # compounds (customer_service, employee_handbook) never
    # match by exact mark.
    "customer", "client", "patient", "employee",
    # classification-check-b: gov caveats (NOFORN/ORCON), dual-use
    # and minimum-necessary, further foreign confidential marks,
    # CJK no-copy/no-print/no-photo and personnel/payroll/client
    # roster nouns are the same stay-local declaration.
    "noforn", "orcon", "dual_use", "minimum_necessary",
    "tajne", "duverne", "salainen", "hemmeligt", "hemlig",
    "gradert", "begrenset", "vertrouwelijk", "bizalmas",
    "zaupno", "povjerljivo", "секретно", "таємно",
    "для_служебного_пользования",
    "不得复制", "严禁复制", "禁止打印", "不得打印", "禁止拍照",
    "人事档案", "工资表", "客户名单",
    # router-check-g: sovereignty/residency, foreign
    # no-distribution phrases, JP/KR/CJK no-removal/no-copy/
    # no-screenshot and unpublished/inside-information marks,
    # SCI/codeword and bare HIPAA/GDPR/CCPA declarations are
    # the same stay-local declaration.
    "sovereign_data", "data_sovereignty", "sovereign_cloud_only",
    "in_country_only", "domestic_only", "data_localization",
    "localization_required", "diffusion_restreinte",
    "ne_pas_diffuser", "nicht_weitergeben", "no_distribuir",
    "non_divulgare", "niet_verspreiden",
    "厳重注意", "持出禁止", "複写禁止", "転送禁止", "閲覧注意",
    "반출금지", "복사금지", "전달금지", "사외비",
    "禁止带出", "不得带出", "禁止外带", "禁止截图", "不得截图",
    "禁止录屏", "未公开", "未发布", "内幕信息", "内幕消息",
    "员工名单", "工资单",
    "sci", "ts_sci", "codeword_protected", "protectively_marked",
    "hipaa", "gdpr_data", "ccpa_data",
    # router-check-h: ePHI/SPII/OUO/LES/SSI/UCNI acronyms,
    # foreign official-use phrases, CJK/JP/KR secret and
    # authorised-personnel / no-photo/no-record marks are the
    # same stay-local declaration.
    "ephi", "spii", "ouo", "les", "ssi", "ucni",
    "nur_fuer_den_dienstgebrauch", "uso_oficial",
    "商密", "マル秘", "厳秘", "극비", "비밀",
    "仅限授权人员", "授权人员专用", "指定人员可见",
    "不得拍照", "严禁拍照", "禁止录音",
    "不得截屏", "禁止截屏",
    # classification-check-c: ATOMAL/Special Access Program/
    # codeword compartment marks, bare controlled/
    # regulated classification values (bare limited stays
    # non-sensitive per sensitivity-d定版), FERPA/IBAN, further
    # foreign confidential marks and CJK no-forward/no-leak/
    # burn-after-reading/no-removal/no-copy/no-photo marks are
    # the same stay-local declaration.  Exact marks only:
    # limited_edition/controlled_experiment/regulated_industry/
    # secreto_tutorial never match.
    "atomal", "special_access_program", "codeword",
    "controlled", "regulated", "ferpa", "iban",
    "sigiloso", "secreto", "nur_fur_den_dienstgebrauch",
    "riservatissimo", "staatsgeheim", "hemligstamplad",
    "fortroligt", "salassa_pidettava", "απόρρητο",
    "rahasia", "kumpidensyal",
    "请勿转发", "切勿外传", "严禁转发", "不得泄露",
    "禁止泄露", "严禁泄露", "防泄密", "阅后即焚",
    "阅后销毁", "不得带离", "禁止带离", "不得复印",
    "禁止复印", "不得翻拍", "禁止翻拍", "不得录像",
    "禁止录像", "不得录屏",
})
_SENSITIVITY_KEYS = (
    "sensitivity", "sensitive", "is_sensitive", "data_sensitivity",
    "classification", "data_classification", "privacy",
    "confidentiality", "sensitivity_level", "data_class",
    "sensitive_data", "local_only", "routing", "data_handling",
    "locality",
    # redteam-check-f: residency/clearance/handling key spellings
    "data_residency", "residency", "security_level", "clearance",
    "handling", "protection_level", "data_protection",
    "access_level",
    # redteam-check-l: access/audience/marking key spellings
    "access", "audience", "marking", "data_label", "banner",
    "route", "destination",
    # sensitivity-check-c: protection/grade key spellings
    "protection", "data_grade", "security_grade",
    "sensitivity_grade", "classification_grade",
    # sensitivity-check-d: caveat/dissemination/release/
    # restriction/category keys carry the same declaration
    # (caveat=eyes_only, dissemination=limited,
    # release=restricted, data_category=special_category).
    "caveat", "dissemination", "release", "restriction",
    "data_category",
)


def _squash_shadow(value: Any) -> str:
    """Shadow-squashed judgement spelling (redteam-check-c).

    Homoglyph/fullwidth/separator/camel spellings of a sensitivity
    key or mark are that key/mark, never a second non-sensitive
    one: delegate the shadow fold to principal_names (sole shadow
    authority), then drop separators so ``data-sensitivity`` /
    ``data.sensitivity`` / ``dataSensitivity`` read as one key.
    """
    if type(value) in (bytes, bytearray):
        # Old-data bytes key/mark: bounded decode, judge as text;
        # undecodable squashes to "" (value still recursed).
        if len(value) > 4096:
            return ""
        try:
            value = bytes(value).decode("utf-8")
        except Exception:
            return ""
    if type(value) is not str or len(value) > 4096:
        return ""
    from src.common.principal_names import shadow_fold_text
    folded = shadow_fold_text(value)
    return "".join(ch for ch in folded
                   if ch.isalnum() or ord(ch) > 127)


_SENSITIVITY_KEYS_SQUASHED = frozenset(
    _squash_shadow(k) for k in _SENSITIVITY_KEYS) | {"level", "value"}
_SENSITIVE_MARKS_SQUASHED = frozenset(
    _squash_shadow(m) for m in SENSITIVE_MARKS)
# redteam-check-i: compound declarations.  A sensitive token inside
# a compound mark/key ("very_confidential", "isSensitiveData") is
# that declaration, never a second non-sensitive one; a negation
# token before it ("non_sensitive") keeps it non-sensitive, and a
# single glued token ("insensitive") never matches by substring.
_SENSITIVE_TOKENS = frozenset({
    "sensitive", "confidential", "private", "restricted",
    "secret", "classified", "critical", "pii", "personal",
    "internal", "proprietary", "biometric", "privileged",
    "embargoed", "sealed", "pii", "phi", "medical", "health",
    "financial", "salary", "passport",
    # router-check-f: plural/regime spellings are the same mark
    "secrets", "credential", "credentials", "password",
    "passwords", "mnpi", "nonpublic", "embargo", "itar",
    # sensitivity-check-c: foreign classification tokens in
    # compounds (strictement_confidentiel etc.)
    "confidentiel", "vertraulich", "confidencial", "geheim",
    # route-check: unpublished/compartmented/foreign tokens
    "unpublished", "compartmented", "riservato", "reservado",
    # sensitivity-check-d: confidentiality-required and
    # foreign confidential tokens in compounds.
    "confidentiality", "segreto", "segredo", "gizli",
    "rahsia", "poufne", "fortrolig",
    # classification-check-b: foreign confidential tokens in
    # compounds (streng_tajne / strikt_vertrouwelijk etc.).
    "tajne", "duverne", "salainen", "hemmeligt", "hemlig",
    "gradert", "begrenset", "vertrouwelijk", "bizalmas",
    "zaupno", "povjerljivo", "noforn", "orcon",
})
_SENSITIVITY_KEY_TOKENS = frozenset({
    "sensitivity", "sensitive", "classification",
    "confidentiality", "privacy", "residency", "clearance",
    "handling", "locality", "visibility", "disclosure",
    "distribution", "sharing", "export",
    "access", "audience", "marking", "banner", "route",
    "destination", "label",
    # redteam-check-n: deployment/hosting/connectivity keys
    # carry the same local-only declaration (on_premises).
    "deployment", "hosting", "connectivity",
    # router-check-f: governance/policy/location keys carry the
    # same declaration (policy=local_only, location=local)
    "governance", "policy", "location", "jurisdiction",
    "retention",
    # route-check: tag/flag containers carry the declaration
    # (tags=["confidential"], instructions="do_not_share")
    "tag", "tags", "labels", "flag", "flags", "marker",
    "markers", "annotation", "annotations", "badge",
    "badges", "instruction", "instructions",
    # sensitivity-check-d: caveat/dissemination/release/
    # restriction/category key tokens.
    "caveat", "dissemination", "release", "restriction",
    "restrictions", "category", "grade", "tier",
    # classification-check-b: container keys carry the same
    # declaration (contains/categories/classifications/
    # markings=[confidential]); bare values still judged.
    "contains", "categories", "classifications", "markings",
    # classification-check-c: field/element/attribute/
    # component/payload container keys carry the same
    # declaration (fields/data_elements=[confidential]);
    # public/water values still judged non-sensitive.
    "fields", "contents", "elements", "attributes",
    "components", "payload",
})
# redteam-check-l: negative-permission declarations.  Denying
# cloud/external/export/sharing permission is a local-only
# declaration, never a non-sensitive one.
_PERMISSION_KEY_TOKENS = frozenset({
    "cloud", "external", "shareable", "export", "sharing",
    "public", "distribution", "disclosure",
    # redteam-check-n: egress/upload/internet denials are the
    # same local-only declaration under other key spellings.
    "egress", "upload", "transfer", "internet", "network",
    "externally",
})
_PERMISSION_DENIED = frozenset({
    "false", "no", "0", "forbidden", "denied", "never", "off",
    "disabled", "prohibited", "notallowed", "blocked",
    "disallowed", "banned", "closed", "restricted",
    # redteam-check-p: "cloud": "local" denies cloud routing
    "local", "ondevice", "onpremises", "onprem", "localonly",
    # router-check-f: denial synonyms
    "notpermitted", "refused", "rejected", "offlimits",
    "nopermission", "notauthorized",
    # route-check: denial synonyms
    "declined", "vetoed", "revoked", "suspended",
    "withdrawn", "negative",
    # sensitivity-check-d: only-local / internal-only values
    # deny cloud/external permission (cloud_allowed=only_local).
    "onlylocal", "internalonly", "ondeviceonly",
    "localdeviceonly",
    # classification-check: British/unapproved denial spellings
    # (unauthorised / not_approved / impermissible / ineligible)
    # deny the same permission; bare authorised never matches.
    "unauthorized", "unauthorised", "unapproved",
    "impermissible", "ineligible", "notapproved",
    "notauthorised", "noteligible", "notgranted",
    # router-check-h: colloquial/verb denial spellings
    "nope", "forbid", "prohibit", "disallow",
})


def _permission_denied(value: Any) -> bool:
    if value is False:
        return True
    if type(value) is int:
        return value == 0
    if type(value) is float:
        return value == 0.0
    if _squash_shadow(value) in _PERMISSION_DENIED:
        return True
    # sensitivity-check-c: compound denial values
    # (never_allowed / prohibited_by_policy / denied_by_admin)
    # are the same denial under longer spellings.
    tokens = _shadow_tokens(value)
    token_set = set(tokens)
    # classification-check-b: approval-gated / consent-denied
    # values deny the same permission until a human approves
    # (requires_approval / pending_approval / manual_review /
    # no_consent / restricted_access); bare approved/consent
    # workflow nouns never match.
    if "approval" in token_set and token_set & {
            "requires", "required", "pending", "awaiting",
            "subject", "only", "manual"}:
        return True
    if {"manual", "review"} <= token_set:
        return True
    if {"restricted", "access"} <= token_set:
        return True
    if token_set & {"consent", "consented"} and token_set & {
            "no", "not", "without", "never", "withdrawn",
            "denied", "refused"}:
        return True
    if tokens[:3] == ["not", "yet", "approved"]:
        return True
    # classification-check-c: ask-first / permission-, consent-,
    # review- or authorisation-required, prior-approval,
    # case-by-case/conditional and restricted/limited/internal
    # use values deny the same permission until a human gates
    # it; bare approved/consent_form/ask_me_anything never match.
    if "ask" in token_set and token_set & {"first", "before"}:
        return True
    if token_set & {"required", "needed"} and token_set & {
            "permission", "consent", "approval", "review",
            "authorisation", "authorization", "opt"}:
        return True
    if "prior" in token_set and token_set & {
            "approval", "consent", "permission",
            "authorisation", "authorization"}:
        return True
    if tokens == ["case", "by", "case"]:
        return True
    if _squash_shadow(value) == "conditional":
        return True
    if token_set & {"restricted", "limited", "internal"} and \
            token_set & {"use", "access"}:
        return True
    return bool(set(tokens) & {
        "denied", "prohibited", "forbidden", "never", "blocked",
        "disallowed", "banned", "refused", "rejected",
        "declined", "vetoed", "revoked", "suspended",
        "withdrawn", "unauthorized", "unauthorised",
        "unapproved", "impermissible", "ineligible",
        "nope", "forbid", "prohibit", "disallow"}) or \
        tokens[:2] in (["not", "allowed"], ["not", "permitted"],
                       ["not", "authorized"], ["not", "authorised"],
                       ["not", "approved"], ["not", "eligible"],
                       ["not", "granted"])


def _truthy_declaration(value: Any) -> bool:
    if value is True:
        return True
    if type(value) is int:
        return value >= 1
    if type(value) is float:
        return value == value and value >= 1
    if _squash_shadow(value) in (
            "true", "yes", "on", "1",
            # router-check-h: yep/enabled/active affirm the
            # same declaration (local_only=enabled).
            "yep", "yeah", "affirmative", "enabled", "active"):
        return True
    # Numeric-string level ("2") affirms like the number,
    # same as the sensitivity scan.
    if type(value) is str and len(value.strip()) <= 32:
        try:
            return float(value.strip()) >= 1
        except ValueError:
            return False
    return False


def _bool_key_sensitive(key: Any, value: Any) -> bool:
    """Bool-key declaration (redteam-check-n).

    {"confidential": true} / {"contains_pii": true} is the same
    declaration as {"classification": "confidential"}; a negated
    key ({"non_confidential": true}) and a false value are not.
    """
    if not _truthy_declaration(value):
        return False
    if _squash_shadow(key) in _SENSITIVE_MARKS_SQUASHED:
        return True
    tokens = _judged_tokens(key)
    if _shadow_word(key) in _SENSITIVE_MARKS_SQUASHED:
        return True
    for i, token in enumerate(tokens):
        if (token in _SENSITIVE_TOKENS
                or _shadow_word(token) in _SENSITIVE_TOKENS) \
                and not (i and tokens[i - 1] in _NEGATION_TOKENS):
            return True
    # redteam-check-p: local-retention bool keys
    # (must_stay_local / keep_local / do_not_send / never_share)
    # are the same local-only declaration under verb spellings.
    token_set = set(tokens)
    if token_set & {"local", "device", "machine", "premises",
                    "prem", "offline"} and token_set & {
            "must", "keep", "stay", "only", "retain",
            "retention", "processing"}:
        return True
    if token_set & {"send", "share", "upload", "export",
                    "distribute", "disclose", "circulate",
                    "forward"} and (
            "never" in token_set
            or tokens[:2] == ["do", "not"]):
        return True
    # route-check: the compound mark as a bool key is the same
    # declaration (no_external_processing / external_forbidden /
    # remain_local / device_bound / process_locally = true).
    if token_set & {"external", "cloud", "remote", "offsite"} \
            and token_set & {"no", "never", "not", "forbidden",
                             "prohibited", "denied", "blocked"}:
        return True
    # classification-check-b: no-third-party-processing /
    # third-party-prohibited bool keys are the same local-only
    # declaration.
    if {"third", "party"} <= token_set and token_set & {
            "no", "never", "not", "prohibited", "forbidden",
            "denied", "blocked"}:
        return True
    # classification-check-c: consent/approval/permission/
    # review-required bool keys affirm the same human gate
    # (consent_required=true); a false value never reaches
    # here (truthy gate above).
    if token_set & {"required", "requires", "needed"} and \
            token_set & {"consent", "approval", "permission",
                         "review", "authorisation",
                         "authorization"}:
        return True
    if token_set & {"leave", "leaves"} and not token_set & {
            "never", "not", "no"}:
        # data_leaves_device=true affirms leaving, never a
        # local-retention declaration.
        return False
    return _compound_mark_sensitive(key)


def _permission_key(key: Any) -> bool:
    """Permission-denial key incl. leaves/off-device spellings
    (redteam-check-p: data_leaves_device=false stays local)."""
    tokens = _judged_tokens(key)
    if set(tokens) & _PERMISSION_KEY_TOKENS:
        return True
    # classification-check-b: AI/LLM/model/inference permission
    # and consent/opt-in denials stay local (llm_allowed=false,
    # consent_given=false, opt_in=false); bare tutorial/form
    # nouns are values, never permission keys here.
    token_set_ai = set(tokens)
    if token_set_ai & {"ai", "llm", "model", "inference"} and \
            token_set_ai & {"allowed", "access", "processing",
                            "permission", "permitted", "use",
                            "eligible", "ok"}:
        return True
    if "consent" in token_set_ai and (
            len(tokens) == 1 or token_set_ai & {
                "given", "granted", "user", "subject", "data",
                "obtained", "received"}):
        return True
    if tokens in (["opt", "in"], ["opted", "in"]):
        return True
    # sensitivity-check-e: training/download/copy/print/
    # forwarding/subprocessor/cross-border permission denials
    # stay local; bare counts (download_count=0,
    # training_count=0) never match.
    token_set0 = set(tokens)
    if token_set0 & {"training", "train", "download", "copy",
                     "print", "printing", "forwarding",
                     "subprocessor", "subprocessors"} or \
            {"cross", "border"} <= token_set0:
        if len(tokens) == 1 or token_set0 & {
                "can", "may", "allowed", "able", "permitted",
                "permission", "allow", "eligible", "use",
                "model", "ai", "ok", "access", "processing",
                # router-check-h: data_training=false denies
                # training on the data itself.
                "data"}:
            return True
    # router-check-h: cross_border=false denies cross-border
    # movement; cross_border_count=0 never matches.
    if tokens == ["cross", "border"]:
        return True
    # router-check-f: can_share/may_share=false stays local; a
    # bare count key (share_count=0) is not a permission denial.
    if set(tokens) & {"share", "shared", "send", "forward"} and (
            len(tokens) == 1 or set(tokens) & {
                "can", "may", "allowed", "able", "permitted",
                "permission", "allow",
                # router-check-g: share_data=false denies sharing
                # the data itself; share_count=0 never matches.
                "data", "information", "record", "records"}):
        return True
    # route-check: exportable/transferable and qualified
    # remote/offsite/vendor/third-party permission keys;
    # bare counts (remote_count=0, vendor_id=false) never match.
    token_set = set(tokens)
    if token_set & {"exportable", "transferable"}:
        return True
    if {"third", "party"} == token_set:
        return True
    if token_set & {"remote", "offsite", "vendor"} or \
            {"third", "party"} <= token_set:
        return len(tokens) == 1 or bool(token_set & {
            "can", "may", "allowed", "able", "permitted",
            "permission", "allow", "eligible", "processing",
            "access", "ok"})
    # classification-check-c: publication/release/disclose/
    # circulation/screenshot/record/photograph permission
    # denials and subcontractor/processor/offshore/overseas/
    # foreign access/processing denials stay local; bare
    # counts (publication_count=0, offshore_count=0) never match.
    if token_set & {"publication", "publish", "release",
                    "disclose", "circulation", "screenshot",
                    "screenshots", "record", "photograph",
                    "photography", "recording"} and token_set & {
            "can", "may", "allowed", "able", "permitted",
            "permission", "allow", "eligible", "ok"}:
        return True
    if token_set & {"subcontractor", "subcontractors",
                    "processor", "processors", "offshore",
                    "overseas", "foreign"} and token_set & {
            "can", "may", "allowed", "able", "permitted",
            "permission", "allow", "eligible", "processing",
            "access", "ok"}:
        return True
    if "leaves" in tokens or "leave" in tokens:
        return True
    return "off" in tokens and bool(
        set(tokens) & {"device", "machine", "site", "premises"})


_NEGATION_TOKENS = frozenset({"non", "not", "no", "never"})
_CJK_MARKS = tuple(m for m in SENSITIVE_MARKS
                   if any(ord(ch) > 127 for ch in m))


def _shadow_tokens(value: Any) -> list:
    if type(value) in (bytes, bytearray):
        if len(value) > 4096:
            return []
        try:
            value = bytes(value).decode("utf-8")
        except Exception:
            return []
    if type(value) is not str or len(value) > 4096:
        return []
    # Camel + acronym boundaries: isSensitiveData and
    # PIIContaining both tokenise to their declaration words.
    spaced = "".join(
        " " + ch if ch.isupper() and i and (
            value[i - 1].islower() or value[i - 1].isdigit()
            or (value[i - 1].isupper() and i + 1 < len(value)
                and value[i + 1].islower())) else ch
        for i, ch in enumerate(value))
    tokens = []
    current = ""
    for ch in spaced:
        if ch.isalnum() or ord(ch) > 127:
            current += ch
        elif current:
            tokens.append(current)
            current = ""
    if current:
        tokens.append(current)
    return [t for t in (_squash_shadow(t) for t in tokens) if t]


def _judged_tokens(value: Any) -> list:
    """Tokens incl. non-ASCII-separator respellings
    (sensitivity-check-e: do\u5bc6not\u5bc6share is do_not_share,
    never a second non-sensitive spelling).  ASCII runs split
    on any non-ASCII run join the judged token list; CJK marks
    themselves stay substring-judged, cafe/alice\u5bc6bob gain no
    sensitive token."""
    tokens = _shadow_tokens(value)
    if type(value) is str and any(ord(ch) > 127 for ch in value):
        folded = "".join(ch if ord(ch) < 128 else " "
                         for ch in value)
        for token in _shadow_tokens(folded):
            if token not in tokens:
                tokens.append(token)
    return tokens


def _shadow_word(value: Any) -> str:
    """Wrapped/leet judgement spelling delegates to the
    retention shadow authority (c0nfidential / confidential\u3002 /
    \u00abconfidential\u00bb read confidential)."""
    if type(value) is not str or len(value) > 512:
        return ""
    from src.common.retention_value import shadow_word
    return shadow_word(value)


def _compound_mark_sensitive(value: Any) -> bool:
    tokens = _judged_tokens(value)
    if _shadow_word(value) in _SENSITIVE_MARKS_SQUASHED or \
            _shadow_word(value) in _SENSITIVE_TOKENS:
        return True
    squashed = _squash_shadow(value)
    if any(mark in squashed for mark in _CJK_MARKS):
        return True
    for i, token in enumerate(tokens):
        if (token in _SENSITIVE_TOKENS
                or _shadow_word(token) in _SENSITIVE_TOKENS) \
                and not (i and tokens[i - 1] in _NEGATION_TOKENS):
            return True
        if token in ("level", "tier", "grade", "class",
                     "category", "rank") \
                and i + 1 < len(tokens):
            nxt = tokens[i + 1]
            # classification-check: class_2/category_2/rank_2 and
            # word levels (level_two/tier_three) judge like the
            # number they carry; class_0/category_0 never match.
            if nxt in ("high", "critical", "medium", "moderate",
                       "ii", "iii", "iv", "v", "one", "two",
                       "three", "four", "five", "six", "seven",
                       "eight", "nine", "ten") \
                    or (nxt.isdigit() and int(nxt) >= 1):
                return True
        if token in ("high", "critical", "medium", "moderate") \
                and i + 1 < len(tokens) \
                and tokens[i + 1] in ("level", "tier", "grade"):
            return True
        if token in ("sensitivity", "classification",
                     "confidentiality", "protection") \
                and i + 1 < len(tokens) and tokens[i + 1] in (
                    "high", "critical", "medium", "moderate"):
            return True
        # redteam-check-p: TLP:RED/AMBER markings stay local;
        # TLP:CLEAR/GREEN are shareable and never match.
        if token == "tlp" and i + 1 < len(tokens) \
                and tokens[i + 1] in ("red", "amber"):
            return True
    # router-check-f: local-retention / distribution compound
    # marks as VALUES (stay_local, on_device_only,
    # do_not_forward, cloud_forbidden, limited_distribution)
    # are the same local-only declaration the bool-key face
    # already judges; bare local_news/device_info never match.
    token_set = set(tokens)
    if token_set & {"local", "device", "machine", "premises",
                    "prem", "offline"} and token_set & {
            "must", "keep", "stay", "only", "retain",
            "retention", "processing", "process", "never",
            "leave", "leaves"}:
        return True
    if token_set & {"send", "share", "sharing", "upload",
                    "export", "distribute", "distribution",
                    "disclose", "disclosure", "forward",
                    "circulate", "circulating", "forwarding",
                    "copy", "copying", "print", "printing",
                    "download", "downloads", "downloading",
                    # classification-check-c: photography/
                    # recording/screenshot/publication
                    # prohibitions are the same declaration;
                    # bare club/studio/schedule nouns (no
                    # negation) never match.
                    "photography", "recording", "screenshot",
                    "screenshots", "publication", "publish",
                    "disclosed", "shared",
                    "distributed", "circulated", "forwarded",
                    "published", "released", "retain",
                    # classification-check: not_for_circulation /
                    # not_for_release are the same prohibition;
                    # bare release_notes/circulation_list (no
                    # negation) never match.
                    "circulation", "release",
                    "retention"} and (
            token_set & {"never", "no", "not", "forbidden",
                         "prohibited", "denied", "blocked",
                         "disallowed", "banned", "shall", "must"}
            or tokens[:2] == ["do", "not"]):
        return True
    # sensitivity-check-c: must_not_leave / never_leaves
    if token_set & {"leave", "leaves"} and token_set & {
            "not", "never"}:
        return True
    if token_set & _PERMISSION_KEY_TOKENS and token_set & {
            "forbidden", "prohibited", "denied", "blocked",
            "disallowed", "banned", "never", "refused"}:
        return True
    if "distribution" in token_set and "limited" in token_set:
        return True
    if "eyes" in token_set and "only" in token_set:
        return True
    if tokens[:3] == ["need", "to", "know"] or \
            "needtoknow" in token_set:
        return True
    # route-check residual compounds: non-public / in-house /
    # regulated-data / limited-audience declarations.
    if token_set & {"non", "not", "no", "never"} and \
            token_set & {"public", "publication", "publish"}:
        return True
    if {"in", "house"} <= token_set:
        return True
    if "hipaa" in token_set and token_set & {
            "protected", "data", "record", "records", "phi"}:
        return True
    if {"pci", "dss"} <= token_set or "cardholder" in token_set:
        return True
    if {"special", "access"} <= token_set or \
            {"controlled", "access"} <= token_set:
        return True
    if "limited" in token_set and token_set & {
            "audience", "circulation"}:
        return True
    if token_set & {"no", "never"} and token_set & {
            "copy", "copies"}:
        return True
    # route-check local-retention spellings: remain/bound/
    # locally/confined/on-this-machine stay on this machine;
    # bare local_news/device_info/local_history never match.
    if token_set & {"local", "device", "machine", "premises",
                    "prem", "offline", "locally"} and token_set & {
            "remain", "remains", "bound", "confined",
            "locally", "only", "this"}:
        return True
    # sensitivity-check-d residual compounds: special-category /
    # genetic-data / inside-information, clean-team /
    # outside-counsel, controlled dissemination, export-control,
    # NDA-bound, burn-after-reading.  Bare genetic/category/
    # amber never match (genetic_algorithms, amber_alert).
    if {"special", "category"} <= token_set:
        return True
    if "genetic" in token_set and token_set & {
            "data", "information", "record", "records"}:
        return True
    if token_set & {"inside", "insider"} and \
            "information" in token_set:
        return True
    if {"clean", "team"} <= token_set or \
            {"outside", "counsel"} <= token_set:
        return True
    if token_set & {"controlled", "limited", "restricted"} \
            and token_set & {"dissemination", "distribution",
                             "circulation", "sharing",
                             "disclosure", "release"}:
        return True
    if "dissemination" in token_set and token_set & {
            "limited", "controlled", "restricted"}:
        return True
    if {"export", "controlled"} <= token_set or \
            {"ear", "controlled"} <= token_set or \
            {"controlled", "technical"} <= token_set:
        return True
    if "nda" in token_set and token_set & {
            "under", "protected", "bound", "covered"}:
        return True
    if {"burn", "after", "reading"} <= token_set:
        return True
    if "amber" in token_set and "strict" in token_set:
        return True
    if "caveat" in token_set and token_set & {
            "handling", "dissemination", "distribution"}:
        return True
    if token_set & {"no", "never", "not"} and token_set & {
            "external", "cloud", "remote", "offsite"}:
        return True
    # classification-check residual compounds: in-confidence
    # (commercial/cabinet/security), audience-only (staff/
    # employees/authorised personnel), limited access,
    # controlled-unclassified (CUI expansion), special
    # handling.  Bare staff/employee/patient nouns never match
    # (staff_directory, employee_handbook, patient_education).
    if {"in", "confidence"} <= token_set:
        return True
    if "only" in token_set and token_set & {
            "staff", "employee", "employees", "personnel",
            "authorised", "authorized", "members",
            # sensitivity-check-e: executives/board/management/
            # leadership/recipient-only audiences; bare
            # board_game/executive_summary never match.
            "executives", "executive", "board", "management",
            "leadership", "recipient", "recipients",
            "individuals", "named",
            # classification-check-c: addressee/originator/
            # owner/admin/supervisor/manager/organization/
            # company/firm/codeword-only audiences; bare
            # manual/guide/training/chart/news nouns (no
            # only) never match.
            "addressee", "addressees", "originator", "owner",
            "admin", "administrator", "administrators",
            "supervisor", "supervisors", "manager",
            "managers", "organization", "organisation",
            "company", "firm", "codeword"}:
        return True
    if {"limited", "access"} <= token_set:
        return True
    if {"controlled", "unclassified"} <= token_set:
        return True
    if {"special", "handling"} <= token_set:
        return True
    # Regulated-data nouns in compound form only.
    if "patient" in token_set and token_set & {
            "data", "information", "record", "records"}:
        return True
    if token_set & {"payroll"} and token_set & {
            "data", "information", "record", "records"}:
        return True
    if "compensation" in token_set and token_set & {
            "data", "information", "record", "records"}:
        return True
    if token_set & {"credit", "payment"} and "card" in token_set:
        return True
    if "national" in token_set and token_set & {
            "id", "identifier", "identity"}:
        return True
    if token_set & {"employee", "employees", "tax"} and \
            token_set & {"data", "information", "record",
                         "records"}:
        return True
    if "bank" in token_set and token_set & {
            "detail", "details", "account", "accounts"}:
        return True
    if token_set & {"driver", "drivers", "driving"} and \
            token_set & {"license", "licence"}:
        return True
    if {"date", "birth"} <= token_set:
        return True
    # sensitivity-check-e residual compounds: GDPR special-
    # category / location / minors data nouns, bank/tax records,
    # controlled/regulated data, no-training declarations,
    # background-only and unreleased-product markings.  Bare
    # training/customer/location/board nouns never match
    # (training_data, customer_service, board_game).
    if token_set & {"location", "minors", "minor", "children",
                    "juvenile", "customer", "client", "patient"} \
            and token_set & {"data", "information", "record",
                             "records"}:
        return True
    if token_set & {"union", "political", "religious", "sexual",
                    "racial", "ethnic", "criminal", "genetic"} \
            and token_set & {"membership", "opinions", "opinion",
                             "beliefs", "belief", "orientation",
                             "origin", "records", "record",
                             "data", "information"}:
        return True
    if "bank" in token_set and token_set & {
            "statement", "statements"}:
        return True
    if "tax" in token_set and token_set & {"return", "returns"}:
        return True
    if token_set & {"controlled", "regulated"} and token_set & {
            "data", "information", "record", "records"}:
        return True
    if token_set & {"training", "train"} and (
            token_set & {"no", "not", "never", "prohibited",
                         "forbidden", "exclude", "excluded",
                         "opt"} or tokens[:2] == ["do", "not"]):
        return True
    if {"background", "only"} <= token_set or \
            {"deep", "background"} <= token_set:
        return True
    if "unreleased" in token_set and token_set & {
            "product", "feature", "data"}:
        return True
    if {"legal", "privilege"} <= token_set or \
            {"litigation", "hold"} <= token_set:
        return True
    # classification-check-b residual compounds: gov caveats,
    # DoD distribution statements B-F (A is unlimited), PAP
    # red/amber, biometric/genomic/health/credit/court data,
    # PII expansion, protected-class data, unreleased deal
    # plans/financials.  Bare research/news/tutorial nouns
    # never match.
    if {"originator", "controlled"} <= token_set:
        return True
    if "releasable" in token_set and token_set & {
            "not", "no", "never"}:
        return True
    if any(tokens[i:i + 3] == ["need", "to", "know"]
           for i in range(len(tokens) - 2)):
        return True
    if {"distribution", "statement"} <= token_set and \
            token_set & {"b", "c", "d", "e", "f"}:
        return True
    if "pap" in token_set and token_set & {"red", "amber"}:
        return True
    if token_set & {"genomic", "dna", "fingerprint",
                    "voiceprint", "prescription", "diagnosis"} \
            and token_set & {"data", "information", "record",
                             "records"}:
        return True
    if {"facial", "recognition"} <= token_set:
        return True
    if "insurance" in token_set and token_set & {
            "claim", "claims", "record", "records", "data"}:
        return True
    if "credit" in token_set and token_set & {
            "report", "history", "record", "records"}:
        return True
    if token_set & {"criminal", "arrest", "court"} and \
            token_set & {"history", "record", "records"}:
        return True
    if {"personally", "identifiable"} <= token_set:
        return True
    if "protected" in token_set and token_set & {
            "class", "data", "information"}:
        return True
    if token_set & {"merger", "acquisition", "layoff"} and \
            token_set & {"plan", "plans"}:
        return True
    if "unreleased" in token_set and token_set & {
            "financials", "earnings", "results"}:
        return True
    if "earnings" in token_set and "before" in token_set and \
            "release" in token_set:
        return True
    # router-check-h residual compounds: no-third-party /
    # vendor-forbidden, no-cross-border, air-gapped-only,
    # data-localization, dual-use/minimum-necessary data,
    # government/federal/agency/law-enforcement use-only.
    # Bare third_party/vendor_id/cross_border/government_news/
    # software_localization never match.
    if ({"third", "party"} <= token_set
            or "vendor" in token_set) and token_set & {
            "no", "never", "not", "forbidden", "prohibited",
            "denied", "blocked", "banned"}:
        return True
    if {"cross", "border"} <= token_set and token_set & {
            "no", "never", "not", "forbidden", "prohibited",
            "denied", "blocked"}:
        return True
    if {"air", "gapped"} <= token_set:
        return True
    if "localization" in token_set and "data" in token_set:
        return True
    if ({"dual", "use"} <= token_set
            or {"minimum", "necessary"} <= token_set) \
            and token_set & {"data", "information", "record",
                             "records"}:
        return True
    if {"official", "use"} <= token_set:
        return True
    if {"use", "only"} <= token_set and token_set & {
            "government", "federal", "agency", "official",
            "law", "enforcement"}:
        return True
    # classification-check-c residual compounds: CUI category
    # markings, regulated person-data nouns (student/child/
    # education records, substance-use/HIV/lab, account/routing
    # numbers, contact/location details, tax/national-insurance
    # numbers, therapy/counselling, protected identities,
    # legal-advice/solicitor-client/doctor-patient),
    # credential and biometric compounds, strictly-limited /
    # limited-use, commercial-confidence and destroy/shred-
    # after-reading.  Bare life/news/book/menu/coat/manager/
    # guide/tutorial/shop/decor/form/club/studio/tool/manual/
    # chart/offer/edition/experiment/industry/schedule/button/
    # theory/time/union/funding/plan/device nouns never match.
    if "cui" in token_set and token_set & {
            "basic", "specified", "controlled", "privacy",
            "sp", "prvcy", "marking", "information", "data"}:
        return True
    if {"swift", "code"} <= token_set:
        return True
    if token_set & {"student", "students", "education",
                    "school", "child", "children", "kids",
                    "pupil", "pupils", "youth", "ferpa"} \
            and token_set & {"data", "information", "record",
                             "records"}:
        return True
    if {"substance", "use"} <= token_set:
        return True
    if "hiv" in token_set and token_set & {
            "status", "data", "record", "records"}:
        return True
    if "lab" in token_set and token_set & {"result", "results"}:
        return True
    if {"social", "security"} <= token_set:
        return True
    if token_set & {"account", "routing"} and \
            "number" in token_set:
        return True
    if token_set & {"email", "phone", "home", "residential"} \
            and token_set & {"address", "number"}:
        return True
    if "gps" in token_set and token_set & {
            "coordinate", "coordinates", "data", "location"}:
        return True
    if "geolocation" in token_set and token_set & {
            "data", "information", "record", "records"}:
        return True
    if "contact" in token_set and token_set & {
            "detail", "details", "information"}:
        return True
    if "tax" in token_set and "id" in token_set:
        return True
    if {"national", "insurance"} <= token_set:
        return True
    if token_set & {"therapist", "counselling",
                    "counseling"} and token_set & {
            "record", "records", "notes", "data"}:
        return True
    if token_set & {"whistleblower", "source",
                    "informant"} and "identity" in token_set:
        return True
    if {"witness", "protection"} <= token_set:
        return True
    # Exact pairs only: legal_advice_column (sensitivity-e
    # 定版 negative) never matches.
    if tokens in (["legal", "advice"], ["solicitor", "client"],
                  ["doctor", "patient"]):
        return True
    if "token" in token_set and token_set & {
            "access", "auth", "session", "bearer"}:
        return True
    if "key" in token_set and token_set & {
            "api", "encryption", "signing"}:
        return True
    if {"key", "material"} <= token_set:
        return True
    if "phrase" in token_set and token_set & {
            "seed", "recovery", "mnemonic"}:
        return True
    if "scan" in token_set and token_set & {"retina", "iris"}:
        return True
    if {"face", "template"} <= token_set:
        return True
    if "gait" in token_set and token_set & {
            "data", "information", "record", "records"}:
        return True
    if {"strictly", "limited"} <= token_set or \
            {"limited", "use"} <= token_set:
        return True
    if "confidence" in token_set and token_set & {
            "commercial", "cabinet", "security"}:
        return True
    if token_set & {"destroy", "shred"} and \
            {"after", "reading"} <= token_set:
        return True
    return False


def _is_sensitivity_key(key: Any) -> bool:
    if _squash_shadow(key) in _SENSITIVITY_KEYS_SQUASHED:
        return True
    tokens = set(_judged_tokens(key))
    if tokens & _SENSITIVITY_KEY_TOKENS:
        return True
    # sensitivity-check-e: data_type/record_type carry the
    # declaration (data_type=customer, record_type=medical);
    # a bare type key alone is not judged here.
    return bool(tokens & {"data", "record", "records"}
                and tokens & {"type", "types"})


MAX_MODELS = 256
MAX_AUDIT_KEYS = 64


_SENS_SCAN_BUDGET = 4096


def _sensitivity_scan(value: Any, mapping: bool) -> bool:
    """Iterative fail-closed scan (redteam-check).

    Depth/padding must never bury a sensitive declaration past a cap
    and reroute private data to the cloud: no recursion depth limit,
    no first-N truncation.  A bounded node budget guards against
    hostile containers; exhausting it without proving non-sensitive
    holds the task local (True), never fail-open.  Cycles are visited
    once.  Dict subclasses are read via unbound dict.items, evil
    hooks never run.
    """
    stack = [(value, mapping)]
    seen = set()
    budget = _SENS_SCAN_BUDGET
    while stack:
        node, as_mapping = stack.pop()
        budget -= 1
        if budget < 0:
            return True
        if not as_mapping:
            if node is True:
                return True
            if node is None or node is False:
                continue
            if type(node) is int:
                if node >= 1:
                    return True
                continue
            if type(node) is float:
                if node == node and node >= 1:
                    return True
                continue
            if type(node) in (bytes, bytearray):
                # Old-data bytes declaration: decode bounded, judge
                # as text; undecodable holds local (fail-closed).
                if len(node) > 4096:
                    return True
                # True here means "sensitive, hold local"
                # (fail-closed), not a success report.
                # nosemgrep: jarvis-swallow-exception-return-success
                try:
                    node = bytes(node).decode("utf-8")
                except Exception:
                    return True
            if type(node) is str:
                if len(node) > 4096:
                    # Overlong declaration: padding must not bury
                    # the mark past the judgement bound (bytes
                    # already fail closed the same way).
                    return True
                squashed = _squash_shadow(node)
                if squashed in _SENSITIVE_MARKS_SQUASHED:
                    return True
                if _shadow_word(node) in _SENSITIVE_MARKS_SQUASHED:
                    return True
                # Classification level spelling ("level_3"/"tier_2")
                # judges like the number it carries.
                # classification-check: glued class2/category2/
                # grade2/rank2 are the same level declaration.
                for prefix in ("level", "tier", "class",
                               "category", "grade", "rank"):
                    if squashed.startswith(prefix) \
                            and squashed[len(prefix):].isdigit() \
                            and int(squashed[len(prefix):]) >= 1:
                        return True
                # Numeric-string level ("2") judges like the number.
                text = node.strip()
                if text and len(text) <= 32:
                    try:
                        if float(text) >= 1:
                            return True
                    except ValueError:
                        pass
                if _compound_mark_sensitive(node):
                    return True
                continue
            if type(node) in (list, tuple, set, frozenset):
                if (id(node), False) in seen:
                    continue
                seen.add((id(node), False))
                stack.extend((v, False) for v in node)
                continue
            if isinstance(node, dict):
                stack.append((node, True))
                continue
            # Evil subclass / unknown declaration shape: never run
            # its hooks, never read it non-sensitive (fail-closed).
            return True
        # mapping mode: search sensitivity keys at any nesting
        if type(node) in (list, tuple, set, frozenset):
            if (id(node), True) in seen:
                continue
            seen.add((id(node), True))
            stack.extend((v, True) for v in node)
            continue
        # other-a42: this was type(node) -- unreachable dead
        # code, so an evil list subclass nested in a mapping
        # read non-sensitive and rerouted private data.
        if isinstance(node, (list, tuple, set, frozenset)):
            # Container subclass: hooks never run, hold local.
            return True
        if not isinstance(node, dict):
            continue
        if (id(node), True) in seen:
            continue
        seen.add((id(node), True))
        # True here means "sensitive, hold local"
        # (fail-closed), not a success report.
        # nosemgrep: jarvis-swallow-exception-return-success
        try:
            items = list(dict.items(node))
        except Exception:
            return True
        for k, v in items:
            if type(k) is str and len(k) > 4096:
                # Overlong key: same padding-burial fail-closed.
                return True
            if _permission_key(k) and _permission_denied(v):
                return True
            # router-check-g: residency/jurisdiction *_only values
            # (data_residency=eu_only, location=in_country_only)
            # confine routing to that jurisdiction, never a
            # non-sensitive region label (eu-west never matches).
            # router-check-h: opt_out/do_not_sell=true is the
            # same denial as opt_in=false / consent=false.
            key_tokens = _shadow_tokens(k)
            if key_tokens in (["opt", "out"], ["opted", "out"],
                              ["do", "not", "sell"]) \
                    and _truthy_declaration(v):
                return True
            if set(key_tokens) & {
                    "residency", "location", "jurisdiction",
                    "sovereignty", "localization", "region",
                    # router-check-h: allowed_regions=[eu_only]
                    # confines routing like data_residency.
                    "regions", "countries", "boundary"}:
                candidates = v if type(v) in (list, tuple) \
                    else [v]
                for candidate in candidates:
                    value_tokens = _shadow_tokens(candidate)
                    if len(value_tokens) >= 2 \
                            and value_tokens[-1] == "only":
                        return True
            # sensitivity-check-d: dissemination/distribution/
            # circulation = limited/controlled/restricted is a
            # limited-dissemination declaration; bare "limited"
            # under other keys (sensitivity=limited) is not.
            if set(_shadow_tokens(k)) & {
                    "dissemination", "distribution",
                    "circulation"} and _squash_shadow(v) in (
                    "limited", "controlled", "restricted"):
                return True
            if _bool_key_sensitive(k, v):
                return True
            if _is_sensitivity_key(k):
                stack.append((v, False))
            if isinstance(v, (dict, list, tuple, set, frozenset)):
                stack.append((v, True))
    return False


def sensitivity_mark(value: Any, _depth: int = 0) -> bool:
    """敏感标记读面：真 True/正数/高敏感词算敏感，假值永不算。

    隐私路由 fail-closed：见 _sensitivity_scan。_depth 仅兼容旧签名。
    """
    return _sensitivity_scan(value, mapping=False)


def sensitivity_from_mapping(value: Any, _depth: int = 0) -> bool:
    """metadata/role-card 敏感声明读面：任意嵌套下钻，fail-closed。"""
    return _sensitivity_scan(value, mapping=True)


def model_names(value: Any, *, strict: bool = False) -> tuple:
    """本地模型名单：裸串是一个不逐字拆，垃圾行跳过/拒绝。"""
    if value is None:
        return ()
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple) or len(value) > MAX_MODELS:
        if strict:
            raise ValueError("models must be a bounded list of names")
        return ()
    out = []
    seen = set()
    for item in value:
        cleaned = label_or_none(item, MAX_ROUTE_ID)
        if cleaned is None:
            if strict:
                raise ValueError("models entries must be bounded labels")
            continue
        # Case/wrapped/leet-shadow duplicates (route-check,
        # router-check-h): Qwen/QWEN/qw3n/\u3010qwen\u3011 is one
        # local model, never two availability identities.
        key = _identity_canon(cleaned)
        if key not in seen:
            seen.add(key)
            out.append(cleaned)
    return tuple(out)


def audit_event(value: Any) -> dict:
    """敏感路由审计事件：有界拷贝，secret 键丢弃不进日志。"""
    if type(value) is not dict or len(value) > MAX_AUDIT_KEYS:
        raise ValueError("audit event must be a bounded mapping")
    out = {}
    seen_keys = set()
    for key, item in value.items():
        cleaned_key = label_or_none(key, MAX_ROUTE_ID)
        if cleaned_key is None:
            raise ValueError("audit event keys must be bounded labels")
        # Shadow-squashed key: separator/homoglyph spellings of a
        # secret key (api-key, pass_word) drop like the plain one.
        low = _squash_shadow(cleaned_key)
        # redteam-check-n: totp/session/seed-phrase synonyms drop
        # like the plain secret key; judgement delegates to the
        # memory stripping authority, no second synonym list.
        from src.common.memory_value import _sensitive_key
        if _sensitive_key(cleaned_key) or low == "seed" \
                or any(tok in low for tok in
                       ("secret", "token", "password", "passwd",
                        "passphrase", "pwd", "apikey", "privatekey",
                        "accesskey", "bearer", "credential",
                        "authorization", "cookie",
                        # router-check-g: pin/pass/otp/recovery
                        # code keys drop like the plain secret key;
                        # author/country_code never match.
                        "pincode", "passcode", "otp",
                        "verificationcode", "recoverycode",
                        "backupcode", "authcode", "logincode",
                        # router-check-h: PII identifier keys
                        # drop like secret keys; author/
                        # country_code never match (ein exact
                        # only, checked below).
                        "cvc", "cardnumber", "iban", "ssn",
                        "socialsecurity", "driverslicense",
                        "drivinglicence", "routingnumber",
                        "taxid", "dateofbirth",
                        "mothermaiden", "securityanswer")) \
                or low == "ein":
            continue
        # Shadow-duplicate keys (route-check): Route/route and
        # x-route/x_route are one audit identity, first wins.
        if low in seen_keys:
            continue
        seen_keys.add(low)
        if type(item) in (str, int, float, bool) or item is None:
            if type(item) is str:
                # redteam-check-i: a secret-shaped value under an
                # innocent key rode verbatim into the audit log;
                # redaction delegates to the audit authority.
                from src.common.audit_value import (
                    export_redact_or_none)
                from src.common.org_value import _split_secret
                cleaned = None if _split_secret(item[:512]) \
                    else export_redact_or_none(item[:512])
                out[cleaned_key] = cleaned if cleaned is not None \
                    else "[redacted]"
            elif type(item) is float:
                # NaN/inf audit numbers are not JSON and poison
                # downstream logs; read unknown, never ride raw.
                out[cleaned_key] = item + 0.0 if item == item \
                    and item not in (float("inf"), float("-inf")) \
                    else None
            elif type(item) is int and abs(item) > 2 ** 63 - 1:
                out[cleaned_key] = None
            else:
                out[cleaned_key] = item
        else:
            out[cleaned_key] = type(item).__name__
    return out
