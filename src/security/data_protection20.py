"""安全20数据面薄切片（2026-12-23）：隐私计算/密钥轮换/防篡改审计/签名验证。

口径（140cov-C S5/S7/S14/S16）：差分隐私只在对外聚合时触发、预算记账、
小格抑制；轮换只看元数据绝不读值；防篡改靠哈希链+异地副本（存量
audit_trail HashChainAuditor为运行时权威，本层为可移植校验面）；
签名验证fail-closed、发布期Cosign为外部工具。零新依赖。
"""
from __future__ import annotations

import hashlib
import hmac as hmac_mod
import json
import math
import random
from typing import Any, Optional


# ---------------------------------------------------------------- 隐私计算
class PrivacyBudget:
    """S5：每Space独立epsilon预算账本，超支fail-closed。"""

    def __init__(self, total_epsilon: float = 1.0) -> None:
        if not isinstance(total_epsilon, (int, float)) or total_epsilon <= 0:
            raise ValueError("total_epsilon must be positive")
        self._total = float(total_epsilon)
        self._spent: dict[str, float] = {}

    def remaining(self, space_id: str) -> float:
        return self._total - self._spent.get(space_id, 0.0)

    def spend(self, space_id: str, epsilon: float) -> bool:
        if not space_id or not isinstance(epsilon, (int, float)) \
                or isinstance(epsilon, bool) \
                or epsilon <= 0 or epsilon > self.remaining(space_id):
            return False
        self._spent[space_id] = self._spent.get(space_id, 0.0) + float(epsilon)
        return True

    def status(self, space_id: str) -> dict[str, Any]:
        spent = self._spent.get(space_id, 0.0)
        return {"space_id": space_id, "total_epsilon": self._total,
                "spent_epsilon": spent,
                "remaining_epsilon": self._total - spent}

    def snapshot(self) -> dict[str, Any]:
        return {"total_epsilon": self._total,
                "spent": dict(self._spent)}

    @classmethod
    def restore(cls, snap: Any) -> "PrivacyBudget":
        if not isinstance(snap, dict):
            return cls()
        total = snap.get("total_epsilon")
        budget = cls(total_epsilon=float(total)
                     if isinstance(total, (int, float))
                     and not isinstance(total, bool) and total > 0
                     else 1.0)
        spent = snap.get("spent")
        if isinstance(spent, dict):
            for sp, val in spent.items():
                if isinstance(val, (int, float)) \
                        and not isinstance(val, bool) and val >= 0:
                    budget._spent[str(sp)] = min(float(val), budget._total)
        return budget


def dp_count(count: Any, *, epsilon: float, budget: PrivacyBudget,
             space_id: str, seed: Optional[int] = None,
             min_cell: int = 5) -> dict[str, Any]:
    """差分隐私计数（Laplace机制）；小格整格抑制不释放。"""
    if not isinstance(count, int) or isinstance(count, bool) or count < 0 \
            or not space_id:
        return {"released": False, "reason": "bad_input", "noisy_count": None}
    if count < min_cell:
        return {"released": False, "reason": "small_cell", "noisy_count": None}
    if not budget.spend(space_id, epsilon):
        return {"released": False, "reason": "budget_exceeded",
                "noisy_count": None}
    rng = random.Random(seed)
    u = rng.random() - 0.5
    scale = 1.0 / float(epsilon)
    noise = -scale * math.copysign(1.0, u) * math.log(1 - 2 * abs(u)) \
        if abs(u) < 0.5 else 0.0
    return {"released": True, "reason": "ok",
            "noisy_count": max(0, round(count + noise)),
            "epsilon_spent": float(epsilon)}


# ---------------------------------------------------------------- 密钥轮换
_ROTATION_STEPS = ["create_new_key", "dual_key_window", "switch_consumers",
                   "revoke_old_key", "verify_old_key_revoked", "audit_event"]


def key_rotation_plan(keys: Any, *, space_id: str, now: float) -> dict[str, Any]:
    """S7：只读元数据轮换计划；出现明文字段直接拒绝（绝不读值）。"""
    if not isinstance(keys, list) or not space_id:
        raise ValueError("keys list and space_id required")
    due: list[dict[str, Any]] = []
    for k in keys:
        if not isinstance(k, dict):
            continue
        if any(f in k for f in ("value", "secret", "plaintext", "api_key")):
            raise ValueError("plaintext key material forbidden")
        if k.get("space_id") != space_id:
            continue
        created, ttl = k.get("created_at"), k.get("ttl_days")
        if not isinstance(created, (int, float)) \
                or not isinstance(ttl, (int, float)) or ttl <= 0:
            due.append({"key_id": k.get("key_id"), "reason": "metadata_missing",
                        "steps": list(_ROTATION_STEPS)})
        elif now - created >= ttl * 86400:
            due.append({"key_id": k.get("key_id"), "reason": "ttl_expired",
                        "age_days": round((now - created) / 86400, 1),
                        "steps": list(_ROTATION_STEPS)})
    return {"space_id": space_id, "due": due, "values_read": False}


# ---------------------------------------------------------------- 防篡改审计日志
_GENESIS = "0" * 64


def _record_hash(prev_hash: str, record: dict[str, Any]) -> str:
    body = {k: v for k, v in record.items() if k not in ("hash", "prev_hash")}
    canonical = json.dumps(body, sort_keys=True, ensure_ascii=False,
                           separators=(",", ":"))
    return hashlib.sha256((prev_hash + canonical).encode()).hexdigest()


def audit_chain_append(chain: list[dict[str, Any]],
                       record: dict[str, Any]) -> list[dict[str, Any]]:
    """S16：追加一条哈希链记录（前条哈希入链），返回新链不改原链。"""
    if not isinstance(chain, list) or not isinstance(record, dict) \
            or not record.get("space_id"):
        raise ValueError("chain and record with space_id required")
    prev = chain[-1]["hash"] if chain else _GENESIS
    entry = dict(record)
    entry["prev_hash"] = prev
    entry["hash"] = _record_hash(prev, entry)
    return [*chain, entry]


def audit_chain_verify(chain: Any) -> dict[str, Any]:
    """校验整链：篡改/缺条/断链一律fail。"""
    if not isinstance(chain, list):
        return {"ok": False, "reason": "bad_chain"}
    prev = _GENESIS
    for i, entry in enumerate(chain):
        if not isinstance(entry, dict) or entry.get("prev_hash") != prev:
            return {"ok": False, "reason": "chain_break", "index": i}
        if entry.get("hash") != _record_hash(prev, entry):
            return {"ok": False, "reason": "tampered", "index": i}
        prev = entry["hash"]
    return {"ok": True, "records": len(chain), "head": prev}


# ---------------------------------------------------------------- 签名验证
def verify_digest(data: Any, expected_sha256: Any) -> bool:
    """S14：摘要校验fail-closed，常量时间比较。"""
    if not isinstance(data, (bytes, bytearray)) \
            or not isinstance(expected_sha256, str) \
            or len(expected_sha256) != 64:
        return False
    actual = hashlib.sha256(bytes(data)).hexdigest()
    return hmac_mod.compare_digest(actual, expected_sha256.lower())


def sign_hmac(data: Any, key: Any) -> Optional[str]:
    """HMAC-SHA256 签名（对称，非硬件/非对称真签名）；密钥不存不回。"""
    if not isinstance(data, (bytes, bytearray)) \
            or not isinstance(key, (bytes, bytearray)) or not key:
        return None
    return hmac_mod.new(bytes(key), bytes(data), hashlib.sha256).hexdigest()


def verify_hmac_signature(data: Any, signature_hex: Any, key: Any) -> bool:
    """HMAC-SHA256验签；密钥由调用方从保险库权威取得，本层不存不读。"""
    if not isinstance(data, (bytes, bytearray)) \
            or not isinstance(signature_hex, str) or not signature_hex \
            or not isinstance(key, (bytes, bytearray)) or not key:
        return False
    expected = hmac_mod.new(bytes(key), bytes(data), hashlib.sha256).hexdigest()
    return hmac_mod.compare_digest(expected, signature_hex.lower())
