"""安全20数据面薄切片（2026-12-23）：隐私计算/密钥轮换/防篡改审计/签名验证。

口径（140cov-C S5/S7/S14/S16）：差分隐私只在对外聚合时触发、预算记账、
小格抑制；轮换只看元数据绝不读值；防篡改靠哈希链+异地副本（存量
audit_trail HashChainAuditor为运行时权威，本层为可移植校验面）；
签名验证fail-closed、发布期Cosign为外部工具。零新依赖。
形状判定唯一权威 src/common/privacy_value（privacy-check 20261226）。
"""
from __future__ import annotations

import hashlib
import hmac as hmac_mod
import json
import math
import random
from typing import Any, Optional

from src.common import privacy_value as _pv


# ---------------------------------------------------------------- 隐私计算
class PrivacyBudget:
    """S5：每Space独立epsilon预算账本，超支fail-closed。"""

    def __init__(self, total_epsilon: float = 1.0) -> None:
        total = _pv.judged_epsilon(total_epsilon)
        if total is None:
            raise ValueError("total_epsilon must be positive")
        self._total = total
        self._spent: dict[str, float] = {}
        self._exhausted = False

    def _state(self) -> Optional[tuple]:
        """读面重判定：篡改 _total/_spent 一律 fail-closed。"""
        # Only exact False is live: a tampered 1/"true"/deleted
        # exhausted flag must not refund the budget (privacy-k).
        if getattr(self, "_exhausted", None) is not False:
            return None
        total = _pv.judged_epsilon(getattr(self, "_total", None))
        if total is None:
            return None
        spent = _pv.judged_spent_map(getattr(self, "_spent", None), total)
        if spent is None:
            return None
        return total, spent

    def remaining(self, space_id: str) -> float:
        space = _pv.judged_space_id(space_id)
        state = self._state()
        if space is None or state is None:
            return 0.0
        total, spent = state
        return total - spent.get(space, 0.0)

    def spend(self, space_id: str, epsilon: float) -> bool:
        space = _pv.judged_space_id(space_id)
        amount = _pv.judged_epsilon(epsilon)
        state = self._state()
        if space is None or amount is None or state is None:
            return False
        total, spent = state
        if amount > total - spent.get(space, 0.0):
            return False
        spent[space] = spent.get(space, 0.0) + amount
        self._total, self._spent = total, spent
        self._exhausted = False
        return True

    def status(self, space_id: str) -> dict[str, Any]:
        space = _pv.judged_space_id(space_id)
        state = self._state()
        if space is None or state is None:
            total = state[0] if state else 0.0
            return {"space_id": space or "", "total_epsilon": total,
                    "spent_epsilon": total,
                    "remaining_epsilon": 0.0}
        total, spent_map = state
        spent = spent_map.get(space, 0.0)
        return {"space_id": space, "total_epsilon": total,
                "spent_epsilon": spent,
                "remaining_epsilon": total - spent}

    def snapshot(self) -> dict[str, Any]:
        state = self._state()
        if state is None:
            # 篡改/耗尽状态快照带 exhausted，恢复绝不退回新预算。
            return {"total_epsilon": 0.0, "spent": {}, "exhausted": True}
        total, spent = state
        return {"total_epsilon": total, "spent": dict(spent)}

    @classmethod
    def restore(cls, snap: Any) -> "PrivacyBudget":
        """恢复快照：形状垃圾读耗尽，绝不把预算退回去（fail-closed）。

        只有真 dict + exact spent 账本才恢复记账；total 垃圾但账本
        真形状时按默认 total 恢复账本行（存量口径）。spent 缺失/
        异形/evil、exhausted 非真 bool、快照本体异形一律耗尽。
        """
        if type(snap) is not dict:
            budget = cls()
            budget._exhausted = True
            return budget
        # Unknown/shadow snapshot keys (fullwidth exhausted beside
        # the exact face) are a second payload: fail closed
        # (privacy-j).  A garbage total must not restore at the
        # default 1.0 and refund spent budget either.
        if not set(snap) <= {"total_epsilon", "spent", "exhausted"}:
            budget = cls()
            budget._exhausted = True
            return budget
        total = _pv.judged_epsilon(snap.get("total_epsilon"))
        budget = cls(total_epsilon=total if total is not None else 1.0)
        exhausted = snap.get("exhausted", False)
        spent = _pv.judged_spent_map(snap.get("spent"), budget._total)
        if exhausted is True or type(exhausted) is not bool \
                or spent is None or total is None:
            budget._exhausted = True
            return budget
        budget._spent = spent
        return budget


def dp_count(count: Any, *, epsilon: float, budget: PrivacyBudget,
             space_id: str, seed: Optional[int] = None,
             min_cell: int = 5) -> dict[str, Any]:
    """差分隐私计数（Laplace机制）；小格整格抑制不释放。"""
    judged_count = _pv.judged_count(count)
    amount = _pv.judged_epsilon(epsilon)
    space = _pv.judged_space_id(space_id)
    threshold = _pv.judged_min_cell(min_cell)
    seed_ok, judged_seed = _pv.judged_seed(seed)
    if judged_count is None or amount is None or space is None \
            or threshold is None or not seed_ok \
            or type(budget) is not PrivacyBudget:
        return {"released": False, "reason": "bad_input", "noisy_count": None}
    if judged_count < threshold:
        return {"released": False, "reason": "small_cell", "noisy_count": None}
    if not budget.spend(space, amount):
        return {"released": False, "reason": "budget_exceeded",
                "noisy_count": None}
    rng = random.Random(judged_seed)
    u = rng.random() - 0.5
    scale = 1.0 / amount
    noise = -scale * math.copysign(1.0, u) * math.log(1 - 2 * abs(u)) \
        if abs(u) < 0.5 else 0.0
    if not math.isfinite(noise):
        return {"released": False, "reason": "bad_input",
                "noisy_count": None}
    return {"released": True, "reason": "ok",
            "noisy_count": max(0, round(judged_count + noise)),
            "epsilon_spent": amount}


# ---------------------------------------------------------------- 密钥轮换
_ROTATION_STEPS = ["create_new_key", "dual_key_window", "switch_consumers",
                   "revoke_old_key", "verify_old_key_revoked", "audit_event"]


def key_rotation_plan(keys: Any, *, space_id: str, now: float) -> dict[str, Any]:
    """S7：只读元数据轮换计划；出现明文字段直接拒绝（绝不读值）。"""
    space = _pv.judged_space_id(space_id)
    moment = _pv.judged_epoch(now)
    if type(keys) is not list or len(keys) > 10000 \
            or space is None or moment is None:
        raise ValueError("keys list and space_id required")
    due: list[dict[str, Any]] = []
    seen_due: set = set()
    for k in keys:
        if type(k) is not dict:
            # 垃圾行静默跳过等于该密钥永不轮换（fail-open），拒绝。
            raise ValueError("key metadata shape required")
        row_space = _pv.judged_space_id(k.get("space_id"))
        if row_space is None:
            raise ValueError("key metadata shape required")
        if row_space != space:
            # 他 Space 行不阻断、不泄漏进本 Space 计划（隔离）。
            continue
        if _pv.has_plaintext_key_field(k) \
                or _pv.has_secret_text_field(k):
            raise ValueError("plaintext key material forbidden")
        created = _pv.judged_epoch(k.get("created_at"))
        ttl = _pv.judged_ttl_days(k.get("ttl_days"))
        key_id = _pv.judged_key_id(k.get("key_id"))
        entry = None
        if created is None or ttl is None or created > moment:
            entry = {"key_id": key_id, "reason": "metadata_missing",
                     "steps": list(_ROTATION_STEPS)}
        elif moment - created >= ttl * 86400:
            entry = {"key_id": key_id, "reason": "ttl_expired",
                     "age_days": round((moment - created) / 86400, 1),
                     "steps": list(_ROTATION_STEPS)}
        if entry is not None:
            # Duplicate metadata rows: one due entry per key;
            # identical unidentified rows also collapse to one.
            marker = (key_id, entry["reason"],
                      entry.get("age_days"))
            if marker in seen_due:
                continue
            seen_due.add(marker)
            due.append(entry)
    return {"space_id": space, "due": due, "values_read": False}


# ---------------------------------------------------------------- 防篡改审计日志
_GENESIS = "0" * 64


def _chain_chars(chain: list, cap: int) -> bool:
    """Total string chars in the chain within cap (bounded walk).

    Append re-verifies the whole chain, so an unbounded total size
    makes building a chain quadratic in bytes; segment rotation is
    the answer past the cap, not an unbounded verify.
    """
    total = 0
    stack = list(chain)
    nodes = 0
    while stack:
        nodes += 1
        if nodes > 2_000_000:
            return False
        item = stack.pop()
        if type(item) is str:
            total += len(item)
            if total > cap:
                return False
        elif type(item) is dict:
            stack.extend(item.keys())
            stack.extend(item.values())
        elif type(item) is list:
            stack.extend(item)
    return True


def _record_hash(prev_hash: str, record: dict[str, Any]) -> str:
    body = {k: v for k, v in record.items() if k not in ("hash", "prev_hash")}
    canonical = json.dumps(body, sort_keys=True, ensure_ascii=False,
                           separators=(",", ":"), allow_nan=False)
    return hashlib.sha256((prev_hash + canonical).encode()).hexdigest()


def audit_chain_append(chain: list[dict[str, Any]],
                       record: dict[str, Any]) -> list[dict[str, Any]]:
    """S16：追加一条哈希链记录（前条哈希入链），返回新链不改原链。"""
    judged = _pv.judged_record(record)
    if type(chain) is not list or len(chain) > 100000 or judged is None \
            or not _chain_chars(chain, 16_000_000):
        raise ValueError("chain and record with space_id required")
    if chain:
        # 伪造/断链绝不续链，跨 Space 记录绝不混入本链。
        if not audit_chain_verify(chain)["ok"] or any(
                type(e) is not dict
                or _pv.judged_space_id(e.get("space_id"))
                != judged["space_id"] for e in chain):
            raise ValueError("chain verification required")
        prev = _pv.judged_hex64(chain[-1].get("hash"))
        if prev is None:
            raise ValueError("chain tail hash required")
    else:
        prev = _GENESIS
    entry = dict(judged)
    entry["prev_hash"] = prev
    entry["hash"] = _record_hash(prev, entry)
    return [*chain, entry]


def audit_chain_verify(chain: Any) -> dict[str, Any]:
    """校验整链：篡改/缺条/断链一律fail。"""
    if type(chain) is not list or len(chain) > 100000 \
            or not _chain_chars(chain, 64_000_000):
        return {"ok": False, "reason": "bad_chain"}
    prev = _GENESIS
    chain_space = None
    for i, entry in enumerate(chain):
        if type(entry) is not dict \
                or _pv.judged_hex64(entry.get("prev_hash")) != prev:
            return {"ok": False, "reason": "chain_break", "index": i}
        judged = _pv.judged_record(
            {k: v for k, v in entry.items()
             if k not in ("hash", "prev_hash")})
        if judged is None \
                or _pv.judged_hex64(entry.get("hash")) \
                != _record_hash(prev, judged):
            return {"ok": False, "reason": "tampered", "index": i}
        # A chain is one Space's ledger: a correctly-hashed
        # foreign-Space entry still breaks it (privacy-k).
        if chain_space is None:
            chain_space = judged["space_id"]
        elif judged["space_id"] != chain_space:
            return {"ok": False, "reason": "tampered", "index": i}
        # Fullwidth/upper hash spellings judge to the canonical
        # digest; the chain head must carry that form or the
        # next link breaks on spelling alone (privacy-j).
        prev = _pv.judged_hex64(entry.get("hash"))
    return {"ok": True, "records": len(chain), "head": prev}


# ---------------------------------------------------------------- 签名验证
def verify_digest(data: Any, expected_sha256: Any) -> bool:
    """S14：摘要校验fail-closed，常量时间比较。"""
    expected = _pv.judged_hex64(expected_sha256)
    if not type(data) in (bytes, bytearray) or expected is None:
        return False
    actual = hashlib.sha256(bytes(data)).hexdigest()
    return hmac_mod.compare_digest(actual, expected)


def sign_hmac(data: Any, key: Any) -> Optional[str]:
    """HMAC-SHA256 签名（对称，非硬件/非对称真签名）；密钥不存不回。"""
    judged_key = _pv.judged_hmac_key(key)
    if not type(data) in (bytes, bytearray) or judged_key is None:
        return None
    return hmac_mod.new(judged_key, bytes(data), hashlib.sha256).hexdigest()


def verify_hmac_signature(data: Any, signature_hex: Any, key: Any) -> bool:
    """HMAC-SHA256验签；密钥由调用方从保险库权威取得，本层不存不读。"""
    signature = _pv.judged_hex64(signature_hex)
    judged_key = _pv.judged_hmac_key(key)
    if not type(data) in (bytes, bytearray) or signature is None \
            or judged_key is None:
        return False
    expected = hmac_mod.new(judged_key, bytes(data),
                            hashlib.sha256).hexdigest()
    return hmac_mod.compare_digest(expected, signature)
