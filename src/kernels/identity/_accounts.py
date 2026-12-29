"""账号树：主账号 / 成员账号的层级、作用域与判定。

Why this module exists
----------------------
身份内核此前只有"人类主体"一个维度：登记了就是 L0，没登记就不是人。产品需要
一个**单机单根**的账号树（主账号 + 成员），并且把"能不能操作某个账号"从令牌
里的静态 claim 变成**基于树位置的判定**：

* 主账号（根）管整棵树；成员只能管自己的直接下级；
* 越级/横向操作一律拒绝，且拒绝文案中性（不暴露层级结构）；
* Key 不共用（Hughes 2026-11-14 新规矩，取代旧的“向下借用”口径）：
  每个账号只用自己的 Key；``allow_superior_key_use`` 开关已彻底移除
  （2026-11-15：后端接口、前端开关、文档口径一并清掉），见
  :func:`can_borrow_key`；历史库里的旧值是惰性字段，不再被任何判定读取。
* 权限变更、停用、改 Key 归属都要让**已签发凭据在下一个请求即失效**（
  账号上的 ``security_epoch`` 与令牌里的 epoch 比对）。

本模块只做**纯逻辑**：节点模型、树算法、作用域白名单、一次性码。落盘与凭据
读写分别在 ``_persistence.py`` / ``gateway/auth.py``，审计走哈希链
``kernels.audit.log_event``。

设计取舍
--------
* 层级上限出厂 ``max_depth = 2``（即 3 层：根 -> 成员 -> 成员的下级），可用
  ``JARVIS_ACCOUNT_MAX_DEPTH`` 调整（允许 0-7，调整需写审计）。
* 根账号**隐式持有**全部可授予作用域（否则一个"没有任何 permission"的老账号
  无法管理成员）。成员默认只拿一组非敏感作用域（看子树、建下级、读审计/用量、
  用自己的 Key）。
* ``account:key_borrow`` 是**结构性特权**，任何账号都不能把它授予别人；它也不
  属于任何祖先——:func:`can_borrow_key` 只认自己（Hughes 2026-11-14 定：Key
  不共用，主账号也不能用子账号的 Key）。
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import timedelta
import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from typing import Dict, Iterable, List, Optional, Set, Tuple

from src._time import utc_now
from src.common.coded_error import CodedError
from src.common import halt_value as _hv
from src.common import semaphore_value as _sv
from src.common.identity_value import (
    account_row_text_or_default, permission_or_none,
    permissions_or_empty, permissions_or_none)
from src.common.ttl_value import env_ttl_seconds, judged_ttl
from src.common.invite_value import (
    account_count_or_zero,
    activation_attempts_stored,
    activation_expires_or_none,
    activation_hash_or_empty,
    code_hash_key_or_none,
    code_prefix_or_default,
    one_time_code_or_none,
    stored_code_hash_or_empty,
)
from src.common.principal_names import principal_or_none
from src.common.profile_value import judge_single_line

# --------------------------------------------------------------------------- #
# 作用域白名单（账号层面的 permission，与既有 RBAC/ABAC 词表共存）
# --------------------------------------------------------------------------- #

SCOPE_READ = "account:read"  # 查看自己子树内的账号
SCOPE_MANAGE_CHILDREN = "account:manage_children"  # 创建/管理直接下级
SCOPE_GRANT = "account:grant"  # 调整直接下级的权限
SCOPE_AUDIT_READ = "account:audit_read"  # 读自己子树内的审计
SCOPE_USAGE_READ = "account:usage_read"  # 读自己子树内的用量
SCOPE_MODEL_MANAGE = "model:manage"  # 配置模型 / 绑定 Key
SCOPE_MODEL_USE = "model:use"  # 使用模型
SCOPE_ORG_EXPORT = "account:org_export"  # 组织级管理员导出（独立端点，E11 §5 第 7 条；默认不授予成员）
#: 结构性特权，不可授予；没有任何账号靠祖先关系天然具备它
#: （:func:`can_borrow_key` 只认自己）。名字留着不动：它是权限系统
#: 里的既有作用域名，改名会动授权判定、审计历史与测试。
SCOPE_KEY_BORROW = "account:key_borrow"

#: 成员账号创建时的默认作用域：够用，但不含"授权"与"Key 借用"。
#: ``model:manage`` 只允许其绑定/维护**自己**的 Key（归属由网关二次校验），
#: 否则成员无法配置自己的模型，也就无法满足"只能使用自己的 Key"。
DEFAULT_MEMBER_SCOPES: Tuple[str, ...] = (
    SCOPE_READ,
    SCOPE_MANAGE_CHILDREN,
    SCOPE_AUDIT_READ,
    SCOPE_USAGE_READ,
    SCOPE_MODEL_USE,
    SCOPE_MODEL_MANAGE,
)

#: 自助注册者的默认作用域：能用自己的 Key、看自己的审计/用量，但**不能建下级、
#: 不能授权、不能借 Key**。这是"最小权限"落点，主账号可事后按需授予。
SELF_SERVICE_SCOPES: Tuple[str, ...] = (
    SCOPE_READ,
    SCOPE_AUDIT_READ,
    SCOPE_USAGE_READ,
    SCOPE_MODEL_USE,
    SCOPE_MODEL_MANAGE,
)

#: 可被授予的作用域（``account:key_borrow`` 故意不在其中）。
#:
#: ``SCOPE_MODEL_MANAGE`` 已在 ``DEFAULT_MEMBER_SCOPES`` 里；再次追加会让
#: ``/v1/accounts/roles`` 返回重复项，前端权限矩阵因此出现两列同名"配置模型"。
#: 统一用 ``dict.fromkeys`` 保序去重，避免任何一个预设产生重复作用域。
GRANTABLE_SCOPES: Tuple[str, ...] = tuple(
    dict.fromkeys(
        DEFAULT_MEMBER_SCOPES + (SCOPE_GRANT, SCOPE_MODEL_MANAGE, SCOPE_ORG_EXPORT)
    )
)

#: 角色预设（2-3 个即可覆盖常见装机场景）。
ROLE_PRESETS: Dict[str, Tuple[str, ...]] = {
    "viewer": (SCOPE_READ, SCOPE_AUDIT_READ, SCOPE_USAGE_READ, SCOPE_MODEL_USE),
    "operator": DEFAULT_MEMBER_SCOPES,
    "manager": tuple(
        dict.fromkeys(DEFAULT_MEMBER_SCOPES + (SCOPE_GRANT, SCOPE_MODEL_MANAGE))
    ),
}

#: 根账号隐式持有的全部可授予作用域。
ROOT_IMPLICIT_SCOPES: Tuple[str, ...] = GRANTABLE_SCOPES

ACCOUNT_STATUS_ACTIVE = "active"
ACCOUNT_STATUS_SUSPENDED = "suspended"
ACCOUNT_STATUS_DELETED = "deleted"
#: 注册后等主账号批准的状态（Hughes 2026-11-14 新规矩：自助注册不再直接
#: 开通）。该状态的账号登录即被拒（``gateway/auth.py`` 只放行 active），
#: 任何业务接口也过不了 ``require_account_principal`` 的 active 检查。
ACCOUNT_STATUS_PENDING = "pending_approval"

ACCOUNT_MAX_DEPTH_ENV = "JARVIS_ACCOUNT_MAX_DEPTH"
#: 出厂值 2 = 3 层（根 0 层、成员 1 层、成员的下级 2 层）。可配置 0-7。
DEFAULT_MAX_DEPTH = 2
MAX_CONFIGURABLE_DEPTH = 7

#: 激活码 / 恢复码的有效期与尝试次数。
ACTIVATION_TTL_ENV = "JARVIS_ACCOUNT_ACTIVATION_TTL_SECONDS"
DEFAULT_ACTIVATION_TTL_SECONDS = 24 * 3600
MAX_ACTIVATION_ATTEMPTS = 5
MAX_RECOVERY_ATTEMPTS = 5
RECOVERY_ATTEMPT_WINDOW_SECONDS = 15 * 60
MAX_IMPORT_ATTEMPTS = 5
IMPORT_ATTEMPT_WINDOW_SECONDS = 15 * 60


# --------------------------------------------------------------------------- #
# 错误：状态码 + 稳定错误码 + 中性文案
# --------------------------------------------------------------------------- #

#: 中性文案不得包含"上级/子账号/层级/depth/root"等结构词。集中在此，避免
#: 各处散落的字符串把结构泄露出去。
NEUTRAL_FORBIDDEN_MESSAGE = "无权执行该操作"
NEUTRAL_NOT_FOUND_MESSAGE = "资源不存在或无权访问"

#: 定稿错误码（与 docs/account-hierarchy.md §4.3 一一对应）。
CODE_SUBTREE_DENIED = "ACCOUNT_SUBTREE_DENIED"
CODE_UPWARD_DENIED = "ACCOUNT_UPWARD_DENIED"
CODE_LEAPFROG_DENIED = "ACCOUNT_LEAPFROG_DENIED"
CODE_PRIVILEGE_ESCALATION = "ACCOUNT_PRIVILEGE_ESCALATION"
CODE_CROSS_SUBTREE_DENIED = "ACCOUNT_CROSS_SUBTREE_DENIED"
CODE_KEY_UPWARD_DENIED = "ACCOUNT_KEY_UPWARD_DENIED"
CODE_KEY_NOT_OWNED = "ACCOUNT_KEY_NOT_OWNED"
CODE_KEY_PLAINTEXT_FORBIDDEN = "ACCOUNT_KEY_PLAINTEXT_FORBIDDEN"
CODE_MEMORY_FOREIGN_DENIED = "ACCOUNT_MEMORY_FOREIGN_DENIED"
CODE_MEMORY_WRITE_FOREIGN = "ACCOUNT_MEMORY_WRITE_FOREIGN"
CODE_DEPTH_EXCEEDED = "ACCOUNT_DEPTH_EXCEEDED"
CODE_DELETE_HAS_CHILDREN = "ACCOUNT_DELETE_HAS_CHILDREN"
CODE_DELETE_ROOT_FORBIDDEN = "ACCOUNT_DELETE_ROOT_FORBIDDEN"
CODE_ROOT_REGISTRATION_CLOSED = "ACCOUNT_ROOT_REGISTRATION_CLOSED"
CODE_SELF_REGISTER_DISABLED = "ACCOUNT_SELF_REGISTER_DISABLED"
CODE_SELF_REGISTER_UNAVAILABLE = "ACCOUNT_SELF_REGISTER_UNAVAILABLE"
CODE_ACTIVATION_REQUIRED = "ACCOUNT_ACTIVATION_REQUIRED"
CODE_ACTIVATION_INVALID = "ACCOUNT_ACTIVATION_CODE_INVALID"
CODE_ACTIVATION_LOCKED = "ACCOUNT_ACTIVATION_LOCKED"
CODE_PASSWORD_CHANGE_REQUIRED = "ACCOUNT_PASSWORD_CHANGE_REQUIRED"
CODE_ACCOUNT_INACTIVE = "ACCOUNT_INACTIVE"
CODE_VIEW_AS_WRITE_FORBIDDEN = "ACCOUNT_VIEW_AS_WRITE_FORBIDDEN"
CODE_ACTOR_FROM_BODY = "ACTOR_FROM_BODY_FORBIDDEN"
CODE_RECOVERY_CODE_INVALID = "ACCOUNT_RECOVERY_CODE_INVALID"
CODE_RECOVERY_LOCKED = "ACCOUNT_RECOVERY_LOCKED"
CODE_RECOVERY_UNAVAILABLE = "ACCOUNT_RECOVERY_UNAVAILABLE"
CODE_MIGRATION_PACKAGE_INVALID = "ACCOUNT_MIGRATION_PACKAGE_INVALID"
CODE_MIGRATION_PASSPHRASE_REQUIRED = "ACCOUNT_MIGRATION_PASSPHRASE_REQUIRED"
CODE_MIGRATION_CONFLICT = "ACCOUNT_MIGRATION_CONFLICT"
CODE_MIGRATION_REPLAY_DENIED = "ACCOUNT_MIGRATION_REPLAY_DENIED"
CODE_MULTI_ROOT_DETECTED = "ACCOUNT_MULTI_ROOT_DETECTED"
CODE_AMBIGUOUS = "ACCOUNT_AMBIGUOUS"
CODE_CORE_CAPABILITY_DENIED = "CORE_CAPABILITY_DENIED"


class AccountError(CodedError):
    """带稳定错误码的账号树拒绝。

    ``status_code`` 是 HTTP 语义（403/401/409/429/400/404），``code`` 供客户端分支，
    ``message`` 必须中性。调用方（gateway）原样输出，不得再拼接层级信息。
    """


def subtree_denied(code: str = CODE_SUBTREE_DENIED) -> AccountError:
    """不可见即 404（防枚举）：不泄露目标是否存在。"""
    return AccountError(404, code, NEUTRAL_NOT_FOUND_MESSAGE)


def neutral_denied(**extra) -> AccountError:
    """可见但无权：403 + 中性文案（真实原因只进审计）。"""
    return AccountError(403, CODE_LEAPFROG_DENIED, NEUTRAL_FORBIDDEN_MESSAGE, **extra)


def depth_exceeded() -> AccountError:
    return AccountError(409, CODE_DEPTH_EXCEEDED, "当前工作区暂不能再添加成员")


# --------------------------------------------------------------------------- #
# 节点模型
# --------------------------------------------------------------------------- #

#: Stored-row bounds (invite-check-b): depth past the configurable
#: ceiling is tampering, epoch past JS-safe int is tampering.
_MAX_STORED_DEPTH = 64
_MAX_STORED_EPOCH = 2 ** 53 - 1
_ACCOUNT_STATUSES = (
    ACCOUNT_STATUS_ACTIVE, ACCOUNT_STATUS_SUSPENDED,
    ACCOUNT_STATUS_DELETED, ACCOUNT_STATUS_PENDING)


def _judged_status(value: object) -> str:
    """Stored status: valid enum only; blank reads active (legacy
    rows), any other garbage reads suspended, never activatable."""
    if value in _ACCOUNT_STATUSES:
        return str(value)
    if value is None or value == "":
        return ACCOUNT_STATUS_ACTIVE
    return ACCOUNT_STATUS_SUSPENDED


def _judged_row_text(value: object, default: str = "") -> str:
    # Sole authority: identity_value.account_row_text_or_default.
    return account_row_text_or_default(value, default)


@dataclass(frozen=True)
class AccountNode:
    """一个账号在树中的位置与授权属性（不可变；改写用 :func:`replace`）。"""

    principal: str
    parent_id: Optional[str]
    depth: int
    root_id: str
    permissions: frozenset = frozenset()
    allow_superior_key_use: bool = False
    key_auth_source: str = "not_granted"
    status: str = ACCOUNT_STATUS_ACTIVE
    security_epoch: int = 0
    activation_hash: str = ""
    activation_expires_at: Optional[str] = None
    activation_attempts: int = 0
    recovery_hash: str = ""
    created_at: str = ""
    updated_at: str = ""
    source: str = "runtime"

    # ---- 便捷判定 -----------------------------------------------------
    @property
    def is_root(self) -> bool:
        return self.parent_id is None

    @property
    def is_active(self) -> bool:
        return self.status == ACCOUNT_STATUS_ACTIVE

    def held_scopes(self) -> frozenset:
        """实际持有的作用域：根账号隐式持有全部可授予作用域。

        Tampered permissions (bare string / container entries)
        keep valid entries only, never character-split grants.
        """
        judged = permissions_or_empty(self.permissions)
        if self.is_root:
            return frozenset(ROOT_IMPLICIT_SCOPES) | judged
        return frozenset(judged)

    def has(self, scope: str) -> bool:
        judged = permission_or_none(scope)
        return judged is not None and judged in self.held_scopes()

    def with_changes(self, **changes) -> "AccountNode":
        changes.setdefault("updated_at", utc_now().isoformat())
        return replace(self, **changes)

    def bump(self, reason: str = "") -> "AccountNode":
        return self.with_changes(
            security_epoch=account_count_or_zero(
                self.security_epoch, _MAX_STORED_EPOCH) + 1,
            updated_at=utc_now().isoformat(),
        )

    # ---- 序列化 -------------------------------------------------------

    def to_record(self) -> Dict[str, object]:
        # Write face judges every field (invite-check-b): a
        # tampered in-memory node must neither crash persistence
        # (int(container)) nor ride reprs / character-split
        # permissions / a banana recovery hash into the row.
        principal = principal_or_none(self.principal) or ""
        return {
            "principal": principal,
            "parent_id": principal_or_none(self.parent_id),
            "depth": account_count_or_zero(self.depth, _MAX_STORED_DEPTH),
            "root_id": principal_or_none(self.root_id) or principal,
            "permissions": sorted(permissions_or_empty(self.permissions)),
            "allow_superior_key_use": self.allow_superior_key_use is True,
            "key_auth_source": _judged_row_text(
                self.key_auth_source, "not_granted"),
            "status": _judged_status(self.status),
            "security_epoch": account_count_or_zero(
                self.security_epoch, _MAX_STORED_EPOCH),
            "activation_hash": activation_hash_or_empty(
                self.activation_hash),
            "activation_expires_at": activation_expires_or_none(
                self.activation_expires_at),
            "activation_attempts": activation_attempts_stored(
                self.activation_attempts, MAX_ACTIVATION_ATTEMPTS),
            "recovery_hash": stored_code_hash_or_empty(self.recovery_hash),
            "created_at": _judged_row_text(self.created_at),
            "updated_at": _judged_row_text(self.updated_at),
            "source": _judged_row_text(self.source, "runtime"),
        }

    @classmethod
    def from_record(cls, record: Dict[str, object]) -> "AccountNode":
        if not isinstance(record, dict):
            raise ValueError("account record is not a mapping")
        principal = principal_or_none(record.get("principal")) or ""
        if not principal:
            raise ValueError("account record has no principal")
        # invite-check-b: int(inf) crashed loading with
        # OverflowError, bool depth read 1, negative epoch rode,
        # and container text/recovery fields rode reprs.
        depth = account_count_or_zero(
            record.get("depth"), _MAX_STORED_DEPTH)
        parent_id = principal_or_none(record.get("parent_id"))
        root_id = principal_or_none(record.get("root_id")) or principal
        permissions = frozenset(
            permissions_or_empty(record.get("permissions")))
        epoch = account_count_or_zero(
            record.get("security_epoch"), _MAX_STORED_EPOCH)
        # Garbage attempt counts read exhausted (invite-check
        # 2026-12-26): int(-100) used to grant 100 extra tries and
        # int(True) silently became one attempt.
        attempts = activation_attempts_stored(
            record.get("activation_attempts", 0), MAX_ACTIVATION_ATTEMPTS)
        return cls(
            principal=principal,
            parent_id=parent_id,
            depth=depth,
            root_id=root_id,
            permissions=permissions,
            allow_superior_key_use=(
                record.get("allow_superior_key_use") is True),
            key_auth_source=_judged_row_text(
                record.get("key_auth_source"), "not_granted"),
            status=_judged_status(record.get("status")),
            security_epoch=epoch,
            activation_hash=activation_hash_or_empty(
                record.get("activation_hash")),
            activation_expires_at=activation_expires_or_none(
                record.get("activation_expires_at")),
            activation_attempts=attempts,
            recovery_hash=stored_code_hash_or_empty(
                record.get("recovery_hash")),
            created_at=_judged_row_text(record.get("created_at")),
            updated_at=_judged_row_text(record.get("updated_at")),
            source=_judged_row_text(record.get("source"), "runtime"),
        )

# --------------------------------------------------------------------------- #
# 枚举与树算法
# --------------------------------------------------------------------------- #


def _node_map(nodes: object) -> Dict[str, AccountNode]:
    """Judged node map (account-check-b): only real AccountNode
    rows with a valid canonical principal survive, keyed by that
    principal.  Tampered rows (dicts, container principals,
    key/principal mismatches) drop out fail-closed instead of
    crashing tree walks or riding reprs into projections.
    Duplicate principals keep the first row, never merge."""
    out: Dict[str, AccountNode] = {}
    if not isinstance(nodes, dict):
        return out
    for node in nodes.values():
        if not isinstance(node, AccountNode):
            continue
        principal = principal_or_none(node.principal)
        if principal is None or principal in out:
            continue
        out[principal] = node
    return out


def _parent_of(node: AccountNode) -> Optional[str]:
    return principal_or_none(node.parent_id)


def _root_of(node: AccountNode) -> Optional[str]:
    return principal_or_none(node.root_id)


def subtree_of(nodes: Dict[str, AccountNode], principal: str) -> List[str]:
    """返回 ``principal`` 的整棵子树（含自己）；未知主体返回空。

    account-check-b: judged node map + canonical principal;
    unhashable/garbage principals and tampered rows read empty
    instead of crashing the walk."""
    judged = principal_or_none(principal)
    node_map = _node_map(nodes)
    if judged is None or judged not in node_map:
        return []
    root = _root_of(node_map[judged])
    out: List[str] = []
    for candidate_principal, candidate in node_map.items():
        candidate_root = _root_of(candidate)
        if root is not None and candidate_root is not None \
                and candidate_root != root:
            continue
        # 用 parent 链证明后代关系：不信任 depth（depth 只是索引，不决定真伪）。
        cursor: Optional[str] = candidate_principal
        seen = set()
        while cursor is not None and cursor not in seen:
            if cursor == judged:
                out.append(candidate_principal)
                break
            seen.add(cursor)
            cursor_node = node_map.get(cursor)
            cursor = _parent_of(cursor_node) if cursor_node else None
    return out


def account_path(nodes: Dict[str, AccountNode], principal: str) -> str:
    """返回 ``principal`` 的物化路径（``/root/sub/grand``）；未知主体返回空串。

    路径只由 parent 链推导，**不信任存库的 depth**（depth 只是索引）。调用方
    只能把"本人的 path"返回给本人；整树结构只允许根账号视图返回。
    """
    judged = principal_or_none(principal)
    node_map = _node_map(nodes)
    if judged is None or judged not in node_map:
        return ""
    parts: List[str] = []
    cursor: Optional[str] = judged
    seen = set()
    while cursor is not None and cursor in node_map and cursor not in seen:
        parts.append(cursor)
        seen.add(cursor)
        cursor = _parent_of(node_map[cursor])
    return "/" + "/".join(reversed(parts))


def is_within_subtree(nodes: Dict[str, AccountNode], viewer: str, target: str) -> bool:
    judged_target = principal_or_none(target)
    return judged_target is not None and judged_target in subtree_of(nodes, viewer)


def is_direct_child(nodes: Dict[str, AccountNode], actor: str, target: str) -> bool:
    judged_actor = principal_or_none(actor)
    judged_target = principal_or_none(target)
    if judged_actor is None or judged_target is None:
        return False
    node = _node_map(nodes).get(judged_target)
    return bool(node and _parent_of(node) == judged_actor)


def can_manage(nodes: Dict[str, AccountNode], actor: str, target: str) -> bool:
    """谁能对 ``target`` 做写操作。

    * 根账号：整棵树（产品的"主账号能控制所有子账号的权限"）；
    * 普通账号：**只**能对自己的直接下级（"只能控制自己的子账号"）。
    """
    judged_actor = principal_or_none(actor)
    judged_target = principal_or_none(target)
    if judged_actor is None or judged_target is None:
        return False
    node_map = _node_map(nodes)
    actor_node = node_map.get(judged_actor)
    target_node = node_map.get(judged_target)
    if actor_node is None or target_node is None:
        return False
    if judged_actor == judged_target:
        return False  # 改自己的权限属于另一个流程，不允许自助提权
    actor_root = _root_of(actor_node)
    if actor_root is None or actor_root != _root_of(target_node):
        return False
    # Root privilege needs a coherent root row (no parent and
    # root_id is itself); a tampered parent_id=None row pointing
    # at another root is not that tree's root.
    if actor_node.parent_id is None and actor_root == judged_actor:
        return True
    return _parent_of(target_node) == judged_actor


def can_read(nodes: Dict[str, AccountNode], viewer: str, target: str) -> bool:
    """读类操作（列表/用量/审计）：自己的整棵子树。"""
    return is_within_subtree(nodes, viewer, target)


def can_borrow_key(nodes: Dict[str, AccountNode], actor: str, owner: str) -> bool:
    """谁能使用 ``owner`` 的 Key。

    新规矩（Hughes 2026-11-14 亲口定，取代旧的“主账号可借用子账号 Key”
    口径，见 ``docs/account-master-sub.md``）：**Key 不共用，任何账号
    只能用自己的 Key**。主账号也不能用子账号的 Key，子账号也不能用主
    账号的 Key。旧的 ``allow_superior_key_use`` 开关已彻底移除
    （2026-11-15），历史库里的旧值是惰性字段，不再被读取。

    account-check-b: only a real canonical principal is itself;
    two garbage identities (``""``/``None``/equal containers)
    are not the same account.
    """
    judged_actor = principal_or_none(actor)
    return judged_actor is not None and judged_actor == principal_or_none(owner)


def grant_decision(
    nodes: Dict[str, AccountNode], actor: str, target: str, grant: Iterable[str]
) -> Tuple[str, Optional[str]]:
    """权限授予判定。返回 ``(决策, 拒绝原因码)``。

    防提权：授予者不能授出自己没有的 scope；``account:key_borrow`` 永不可授。
    """
    judged_actor = principal_or_none(actor)
    actor_node = _node_map(nodes).get(judged_actor) if judged_actor else None
    if actor_node is None:
        return "deny", "ACCOUNT_SCOPE_DENIED"
    # invite-check-b: None/int grant crashed iteration, a dict
    # grant allowed by its keys, a bare string denied only by
    # character accident.  Judged collection or deny.
    judged = permissions_or_none(grant)
    if grant is None or judged is None:
        return "deny", CODE_PRIVILEGE_ESCALATION
    for scope in judged:
        if scope == SCOPE_KEY_BORROW:
            return "deny", CODE_PRIVILEGE_ESCALATION
        if scope not in GRANTABLE_SCOPES:
            return "deny", CODE_PRIVILEGE_ESCALATION
        if not actor_node.has(scope):
            return "deny", CODE_PRIVILEGE_ESCALATION
    return "allow", None


def revoke_decision(
    nodes: Dict[str, AccountNode], actor: str, target: str, scopes: Iterable[str]
) -> Tuple[str, Optional[str]]:
    judged_actor = principal_or_none(actor)
    actor_node = _node_map(nodes).get(judged_actor) if judged_actor else None
    if actor_node is None:
        return "deny", "ACCOUNT_SCOPE_DENIED"
    judged = permissions_or_none(scopes)
    if scopes is None or judged is None:
        return "deny", CODE_PRIVILEGE_ESCALATION
    for scope in judged:
        # 只能收回自己有权授予的作用域，避免下级"删除"上级的治理能力。
        if scope not in GRANTABLE_SCOPES or not actor_node.has(scope):
            return "deny", CODE_PRIVILEGE_ESCALATION
    return "allow", None


def max_depth() -> int:
    """出厂 2（3 层）；配置允许 0-7，越界按边界截断而不是报错。"""
    raw = (os.environ.get(ACCOUNT_MAX_DEPTH_ENV) or "").strip()
    if not raw:
        return DEFAULT_MAX_DEPTH
    try:
        value = int(raw)
    except (TypeError, ValueError):
        return DEFAULT_MAX_DEPTH
    return max(0, min(MAX_CONFIGURABLE_DEPTH, value))


def activation_ttl_seconds() -> int:
    # ttl-check: env inf previously crashed int(float()); judged
    # env TTL clamps into [60s, 30d], garbage -> default.
    return int(env_ttl_seconds(
        ACTIVATION_TTL_ENV, DEFAULT_ACTIVATION_TTL_SECONDS,
        low=60.0, high=30 * 24 * 3600.0))


def resolve_role(role: Optional[str], permissions: Optional[Iterable[str]]) -> frozenset:
    """把角色预设 + 显式权限合并成一个作用域集合。"""
    merged: Set[str] = set()
    if role is not None and not (type(role) is str and not role.strip()):
        # activation-check: an evil str subclass ran strip/lower
        # hooks and echoed secrets; only exact bounded text is a
        # role key, garbage reads unknown.
        key = role.strip().lower() \
            if type(role) is str and len(role) <= 64 else ""
        preset = ROLE_PRESETS.get(key)
        if preset is None:
            raise AccountError(400, "ACCOUNT_ROLE_UNKNOWN", "未知的角色预设")
        merged.update(preset)
    if permissions is not None:
        judged = permissions_or_none(permissions)
        if judged is None:
            raise AccountError(
                400, "ACCOUNT_PERMISSION_INVALID", "权限无效")
        merged.update(judged)
    return frozenset(merged)


# --------------------------------------------------------------------------- #
# 一次性码：激活码 / 恢复码
# --------------------------------------------------------------------------- #

_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # 去掉了易混的 0/1/I/O


def generate_code(prefix: str = "LH") -> str:
    """生成高熵一次性码（约 100 bit）。"""
    groups = ["".join(secrets.choice(_CODE_ALPHABET) for _ in range(4)) for _ in range(6)]
    # invite-check-b: a container/huge prefix rode its repr
    # into the code handed to the invitee.
    return f"{code_prefix_or_default(prefix)}-" + "-".join(groups)


def hash_code(code: str, key: str = "") -> str:
    """对一次性码做带密钥哈希。

    ``key`` 为空时退化为 sha256（仍然只存哈希，明文永不落盘）。高熵码不需要
    KDF；加一层 HMAC 只是让"有文件写权限的人"无法离线枚举。
    """
    # invite-check-b: a container code hashed its repr, blank
    # hashed the empty string, and a container key crashed.
    # Garbage refuses the hash (empty reads as no live code).
    judged_code = one_time_code_or_none(code)
    judged_key = code_hash_key_or_none(key)
    if judged_code is None or judged_key is None:
        return ""
    normalized = judged_code.encode("utf-8")
    if judged_key:
        digest = hmac.new(
            judged_key.encode("utf-8"), normalized, hashlib.sha256).hexdigest()
    else:
        digest = hashlib.sha256(normalized).hexdigest()
    return f"sha256:{digest}"


def code_matches(code: str, stored: str, key: str = "") -> bool:
    judged_stored = stored_code_hash_or_empty(stored)
    if not judged_stored:
        return False
    candidate = hash_code(code, key)
    if not candidate:
        return False
    return hmac.compare_digest(
        candidate.encode("utf-8"), judged_stored.encode("utf-8"))


def expires_at(seconds: Optional[int] = None) -> str:
    if seconds is None:
        ttl = activation_ttl_seconds()
    else:
        judged = judged_ttl(seconds, high=30 * 24 * 3600.0)
        ttl = int(judged) if judged is not None and judged >= 60 \
            else activation_ttl_seconds()
    return (utc_now() + timedelta(seconds=ttl)).isoformat()


def is_expired(stamp: Optional[str]) -> bool:
    if not stamp:
        return True
    # 这里的 return True 是**fail-closed**，不是「谎报成功」：时间戳解析不出来
    # 就无法证明它还新鲜，只能按已过期处理（要求重新激活），调用方不会因此拿到
    # 一个本不该有效的码。Semgrep 的 jarvis-swallow-exception-return-success 只能
    # 看到「except 分支 return True」这个形状，故显式结辩。
    # Expiry-check-e: issue caps the TTL at 30 days; a stored
    # stamp further ahead (or an evil str subclass forging one)
    # is malformed and reads expired, never a live code.
    from src.common.expiry_value import iso_expiry_or_none
    parsed = iso_expiry_or_none(stamp, 30 * 86400.0, require_tz=False)
    if parsed is None:
        return True
    return parsed.replace(tzinfo=None) <= utc_now()


# --------------------------------------------------------------------------- #
# 尝试次数限制（激活 / 恢复 / 导入）
# --------------------------------------------------------------------------- #


class AttemptLimiter:
    """进程内滑动窗口限次器。

    只防"在进程生命周期内的暴力尝试"，不承诺跨重启。跨重启的防重放由
    凭据包 id 的持久化回执负责（见 ``_persistence`` 的 import receipts）。
    垃圾 key/limit/window fail-closed（429），事件与 key 数有界。
    """

    _MAX_EVENTS_PER_KEY = 10000
    _MAX_KEYS = 10000

    def __init__(self):
        self._lock = threading.Lock()
        self._events: Dict[str, List[float]] = {}

    def _judged_table_locked(self) -> Dict[str, List[float]]:
        # Tampered table/lock judged (semaphore-check-d):
        # shadow-spelled rows merge into the real key, a
        # garbage table reads empty, never a crash.
        self._lock = _hv.lock_or_new(getattr(self, "_lock", None))
        self._events = _sv.attempt_table_judged(
            getattr(self, "_events", None))
        return self._events

    def check(self, key: str, *, limit: int, window: int) -> None:
        judged_key = _sv.scope_id_or_none(key)
        params = _sv.attempt_params_or_none(limit, window)
        if judged_key is None or params is None:
            raise AccountError(
                429, "ACCOUNT_RATE_LIMITED", "尝试次数过多，请稍后重试")
        limit, window = params
        now = time.monotonic()
        self._lock = _hv.lock_or_new(getattr(self, "_lock", None))
        with self._lock:
            table = self._judged_table_locked()
            events = _sv.attempt_events_judged(
                table.get(judged_key, []), now=now, window=window)
            table[judged_key] = events
            if len(events) >= limit:
                raise AccountError(
                    429, "ACCOUNT_RATE_LIMITED", "尝试次数过多，请稍后重试")

    def register(self, key: str) -> None:
        judged_key = _sv.scope_id_or_none(key)
        if judged_key is None:
            return
        now = time.monotonic()
        self._lock = _hv.lock_or_new(getattr(self, "_lock", None))
        with self._lock:
            table = self._judged_table_locked()
            if judged_key not in table:
                while len(table) >= _sv.MAX_ATTEMPT_KEYS:
                    table.pop(next(iter(table)), None)
                table[judged_key] = []
            events = _sv.attempt_events_judged(
                table[judged_key], now=now)
            events.append(now)
            table[judged_key] = events[-_sv.MAX_ATTEMPT_EVENTS:]

    def reset(self, key: str) -> None:
        judged_key = _sv.scope_id_or_none(key)
        if judged_key is None:
            return
        self._lock = _hv.lock_or_new(getattr(self, "_lock", None))
        with self._lock:
            self._judged_table_locked().pop(judged_key, None)


#: 进程内共享的限次器（激活、恢复、导入各自使用不同的 key 前缀）。
limiter = AttemptLimiter()


# --------------------------------------------------------------------------- #
# 展示与中性化
# --------------------------------------------------------------------------- #


def public_member(node: AccountNode) -> Dict[str, object]:
    """成员列表条目：**不含** parent/depth/root 等结构字段。

    Key 不共用（Hughes 2026-11-14 亲口定，2026-11-15 彻底移除开关）：
    不再返回任何 Key 共享授权字段；每个账号的 Key 归属只体现在模型配置层。
    """
    # owner-check-c: tampered node fields never ride this public
    # projection -- container principal/status/created_at repr
    # (secret included), bare-string permissions character-split,
    # container permission entries sorted/riding.  Judged read face:
    # invalid principal/status/created_at read empty, permissions
    # keep valid entries only (identity_value authority).
    payload: Dict[str, object] = {
        "principal": principal_or_none(getattr(node, "principal", None)) or "",
        "permissions": sorted(
            permissions_or_empty(getattr(node, "permissions", None))),
        "status": judge_single_line(getattr(node, "status", None), 64) or "",
        "created_at": judge_single_line(
            getattr(node, "created_at", None), 64) or "",
    }
    return payload


def tree_view(
    nodes: Dict[str, AccountNode], root_principal: str
) -> Dict[str, object]:
    """根账号视图的嵌套成员树（唯一会返回结构信息的地方）。

    account-check-b: same judged projection as public_member
    (bare-string permissions never character-split, container
    fields never ride), and a parent cycle terminates instead
    of recursing forever."""
    node_map = _node_map(nodes)
    judged_root = principal_or_none(root_principal)
    if judged_root is None or judged_root not in node_map:
        return {"principal": judged_root or "", "permissions": [],
                "children": []}

    def build(principal: str, seen: frozenset) -> Dict[str, object]:
        node = node_map[principal]
        children = sorted(
            (
                build(child_principal, seen | {principal})
                for child_principal, child in node_map.items()
                if _parent_of(child) == principal
                and child_principal not in seen
                and child_principal != principal
            ),
            key=lambda item: str(item["principal"]),
        )
        return {
            "principal": principal,
            "permissions": sorted(permissions_or_empty(node.permissions)),
            "status": judge_single_line(node.status, 64) or "",
            "created_at": judge_single_line(node.created_at, 64) or "",
            "children": children,
        }

    return build(judged_root, frozenset())


def roots(nodes: Dict[str, AccountNode]) -> List[AccountNode]:
    return [n for n in _node_map(nodes).values() if n.parent_id is None]


def detect_cycles(nodes: Dict[str, AccountNode]) -> List[str]:
    """返回形成环的 principal 列表；正常树为空。

    载入不可信存储时必须先查环，否则 :func:`subtree_of` 的父链遍历会退化成
    "整张图"，把别人的子树算进自己的可见范围。
    """
    node_map = _node_map(nodes)
    bad: List[str] = []
    for principal in node_map:
        seen: Set[str] = set()
        cursor: Optional[str] = principal
        while cursor is not None and cursor in node_map:
            if cursor in seen:
                bad.append(principal)
                break
            seen.add(cursor)
            cursor = _parent_of(node_map[cursor])
    return bad


def json_dumps(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)
