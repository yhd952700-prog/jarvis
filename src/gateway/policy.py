"""贾维斯 Policy Controlled 审批端点（内核层真拦截的**真实入口**）。

内核层 44 个 ``@kernel_action`` 中，HIGH/CRITICAL 共 17 个动作在开启拦截后，必须由
**经核验的人类**授权才能执行（OD-010）。C-3 提供了 ``human_sovereign`` 上下文，
C-4 把授权本身变成可审计凭据。本模块提供那个凭据的**真实签发/查询/撤销入口**。

端点：

- ``POST   /v1/policy/approvals``         签发审批凭据（人工授权 HIGH/CRITICAL 动作）
- ``GET    /v1/policy/approvals``         列出当前有效的审批凭据
- ``DELETE /v1/policy/approvals/{id}``    撤销审批凭据
- ``GET    /v1/policy/enforcement``       查看内核层拦截的当前配置（只读）

安全设计（**关键**）
--------------------
1. **主体只来自身份令牌**：``principal`` 一律取自 ``Authorization: Bearer <JWT>``
   的 ``sub``，**绝不从请求体读取**。请求体里就算带 ``principal`` 也不会被采信
   —— 否则任何人都能替别人"授权"，那正是 C-3 通道此前唯一的真实缺口。
2. **签发前先验人**：``principal`` 必须是身份内核中**存在且 ACTIVE 的非 service
   身份**，否则 400 拒绝（``issue_grant`` 内校验）。service 身份永远不能持有
   人类主权。
3. **凭据有限**：动作集必须全部是**被拦截门管辖的 HIGH/CRITICAL 动作**
   （白名单由 ``_risk_classification`` 唯一裁决），TTL 有上限，可撤销。
4. **有据可查**：签发/撤销各写一条 ``HUMAN_SOVEREIGNTY_OVERRIDE`` 审计事件；
   内核动作执行时的审计事件带 ``sovereignty_grant`` 字段，构成
   「动作 ← 凭据 ← 授权人」的完整因果链。
"""

from __future__ import annotations

import logging
import time
from typing import Any, Dict, List, Optional, Tuple

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field, StrictBool, field_validator

from ..common.policy_value import (
    finite_number,
    judged_epoch,
    judged_metadata,
    mapping_or_empty,
    pending_seq_or_none,
    scope_set,
    single_line_text,
    str_entries,
    text_or_empty,
    true_bool,
)
from ..common.principal_names import principal_or_none
from ..common.request_context import current_origin
from ..common.token_value import bearer_token_or_none
from ..kernels._enforcement import describe as describe_enforcement
from ..kernels._risk_classification import get_kernel_action_risk
from .rate_limiter import identity_unavailable_exception
from ..kernels._sovereignty import (
    DEFAULT_GRANT_TTL_SECONDS,
    MAX_GRANT_TTL_SECONDS,
    WILDCARD_TARGET,
    get_grant,
    issue_grant,
    list_grants,
    revoke_grant,
)

router = APIRouter(prefix="/v1", tags=["policy"])

#: Header the console carries its bearer token in.
#:
#: Deliberately *not* ``Authorization``. On the managed host that serves the
#: published bundle a front gateway (``CloudStudio Gateway``) overwrites
#: ``Authorization`` with its own JWT before the request reaches this app.
#: Measured, not assumed: a request with no such header, one with a 17-char
#: canary and one with a real 824-char token all arrived as the *same*
#: 379-char ``HS256`` token -- so on that host every ``Authorization``-based
#: check rejects everybody, and login "works" only because it reads no header.
#: A header the gateway does not know passes through untouched, and a value
#: the infrastructure rewrites is not something to authenticate against
#: anyway. ``Authorization`` is still honoured so local and Docker
#: deployments are unchanged.
TOKEN_HEADER = "X-Jarvis-Token"

#: 旧名回退：已安装的旧控制台 / 旧客户端仍发 X-Liuhao-Token，照收。
LEGACY_TOKEN_HEADER = "X-Liuhao-Token"

#: ``Authorization`` remains accepted as the fallback for non-proxied hosts.
STANDARD_TOKEN_HEADER = "Authorization"


def extract_bearer_token(*values: Optional[str]) -> Optional[str]:
    """Return the first well-formed ``Bearer <token>`` from ``values``.

    Order matters: the caller passes the private header first, so a rewritten
    ``Authorization`` can never shadow a token the client actually sent.
    """
    for value in values:
        # 直调兼容：非字符串（Header 默认对象）跳过；形状判定
        # 归 token_value 唯一权威（内嵌空白/超长读 None，
        # 继续试下一个头，不把垃圾令牌送进 JWT 解码）。
        token = bearer_token_or_none(value)
        if token:
            return token
    return None


def require_bearer_payload(
    x_jarvis_token: Optional[str] = Header(None),
    x_liuhao_token: Optional[str] = Header(None),
    authorization: Optional[str] = Header(None),
):
    """Validate a bearer token and return the verified payload.

    The token is read from :data:`TOKEN_HEADER` first, :data:`LEGACY_TOKEN_HEADER`
    second, and ``Authorization`` third -- see that constant for why the private header has to win.

    This is the **single** implementation of "bearer token -> verified claims"
    in the gateway. ``/v1/auth/*`` depends on it too, so there is exactly one
    place where a token is parsed and checked -- two implementations would be
    two chances to disagree.

    The JWT signature is verified by ``src.security``; a caller-supplied
    identity is never trusted (see the module docstring, point 1).

    On top of signature verification this performs the **account revocation
    precheck** (fail-closed): a suspended/deleted account, or a token whose
    ``account_epoch`` no longer matches the account, is refused immediately --
    downgrades and suspensions therefore bite on the very next request instead
    of waiting for the token to expire.

    It also performs the **idle-lock precheck** (see
    :func:`_idle_lock_precheck`): a locked session is refused with 423
    ``SESSION_LOCKED`` on the very next request. The lock endpoints
    themselves use :func:`require_bearer_payload_allow_locked`, which shares
    the single validation body below with ``enforce_lock=False``.
    """
    return _validate_bearer_payload(
        x_jarvis_token, x_liuhao_token, authorization, enforce_lock=True
    )


def require_bearer_payload_allow_locked(
    x_jarvis_token: Optional[str] = Header(None),
    x_liuhao_token: Optional[str] = Header(None),
    authorization: Optional[str] = Header(None),
):
    """与 :func:`require_bearer_payload` 相同，但不查离席锁。

    仅供离席锁自身的三端点（status / lock / unlock）：锁定时也必须能
    查状态、能再认证解锁；其他端点一律走默认依赖。
    """
    return _validate_bearer_payload(
        x_jarvis_token, x_liuhao_token, authorization, enforce_lock=False
    )


def _validate_bearer_payload(
    x_jarvis_token: Optional[str],
    x_liuhao_token: Optional[str],
    authorization: Optional[str],
    *,
    enforce_lock: bool,
):
    """令牌 -> 已核验 claims 的唯一实现（两个公开依赖共用此体）。"""
    token = extract_bearer_token(
        x_jarvis_token, x_liuhao_token, authorization)
    if token is None:
        raise HTTPException(
            status_code=401,
            detail={"code": "AUTH_UNAUTHORIZED", "message": "未提供访问令牌，请先登录"},
        )
    try:
        from ..security import get_jwt_handler
        from ..security.jwt_handler import IdentityStoreUnavailable

        payload = get_jwt_handler().validate_access_token(token)
    except IdentityStoreUnavailable:
        # 撤销库读不出来是**本机基础设施故障**，不是令牌无效：回 503，
        # 文案明确"这次不是你密码的问题"。与下面的 401 是两套话、两个码。
        #
        # **仅测试路径**：真实 HTTP 请求在到达本依赖前，已经由
        # ``GlobalRateLimitMiddleware``（全部 /v1）与 ``RateLimitMiddleware``
        # （受保护前缀）完成身份解析，503 由它们先行返回；本分支唯一被直接
        # 调用覆盖的地方是 tests/test_overload_isolation.py 的
        # ``test_identity_store_unavailable_maps_to_503_not_401``（另有"中间件
        # 解析成功后数据库立刻再次卡住"的窄竞态）。因此保留而不是删除，形状
        # 必须与 rate_limiter.identity_unavailable_payload 的四字段一致。
        raise identity_unavailable_exception("unavailable")
    except Exception:  # noqa: BLE001 - 具体原因不外泄（可能含解析细节）
        raise HTTPException(
            status_code=401,
            detail={"code": "AUTH_TOKEN_INVALID", "message": "访问令牌无效或已过期，请重新登录"},
        )
    _account_revocation_precheck(payload)
    if enforce_lock:
        _idle_lock_precheck(payload)
    return payload


def _idle_lock_precheck(payload) -> None:
    """离席锁强制：先按上次活动时间查锁，再把本次请求记为活动。

    顺序是关键（见 idle_lock.check_locked）：先 touch 再查会把计时清零，
    自动锁永远触发不了。锁是按主体不是按令牌，所以这里只认 ``sub``。
    423 本身（见 idle_lock.maybe_audit_auto_lock：warning + 下次
    请求重试），但 423 detail 里显性带出 audit_written=false。
    """
    # 本机会话令牌（回环直达、无账号墙）免离席锁：锁屏等于把登录墙
    # 请回来。密码登录令牌的离席锁原样保留；审批/围栏不受影响。
    metadata = judged_metadata(getattr(payload, "metadata", None))
    if metadata.get("auth_method") == "local":
        return
    subject = text_or_empty(getattr(payload, "sub", None)).strip()
    if not subject:
        return
    try:
        from .idle_lock import (
            SESSION_LOCKED_CODE,
            SESSION_LOCKED_MESSAGE,
            check_locked,
            maybe_audit_auto_lock,
        )
    except Exception:  # noqa: BLE001 - 离席锁模块不可用时不阻断既有认证面
        return
    try:
        # 新鲜认证基线：非 refresh 令牌的 iat 是一次认证活动（见
        # idle_lock.check_locked）；refresh 令牌 grant=refresh 不破锁。
        grant = text_or_empty(metadata.get("grant"))
        state = check_locked(
            subject,
            token_iat=getattr(payload, "iat", None),
            token_grant=grant,
        )
    except Exception:  # noqa: BLE001 - 锁状态读取失败按未锁定处理，不炸请求
        return
    if state is None:
        return
    audit_ok = True
    try:
        audit_ok = maybe_audit_auto_lock(subject, state)
    except Exception:  # noqa: BLE001 - 跃迁审计失败不阻断 423
        audit_ok = False
    detail: Dict[str, Any] = {
        "code": SESSION_LOCKED_CODE,
        "message": SESSION_LOCKED_MESSAGE,
        "locked_at": state.get("locked_at"),
        "locked_reason": state.get("locked_reason"),
    }
    if not audit_ok:
        detail["audit_written"] = False
        detail["audit_warning"] = (
            "离席锁定审计未写入：锁定已生效，但未留下审计记录，请检查审计存储。"
        )
    raise HTTPException(status_code=423, detail=detail)


def optional_bearer_payload(
    x_jarvis_token: Optional[str] = Header(None),
    x_liuhao_token: Optional[str] = Header(None),
    authorization: Optional[str] = Header(None),
):
    """Like :func:`require_bearer_payload`, but ``None`` when no token is sent.

    A *present but invalid* token is still rejected: silently treating it as
    anonymous would widen visibility exactly when someone is probing.

    A *locked* session degrades to anonymous here instead of 423: optional
    endpoints must stay usable while the console shows the lock screen
    (the lock itself is enforced by ``require_bearer_payload`` on every
    endpoint that actually needs authentication).
    """
    token = extract_bearer_token(
        x_jarvis_token, x_liuhao_token, authorization)
    if token is None:
        return None
    try:
        return require_bearer_payload(
            x_jarvis_token, x_liuhao_token, authorization)
    except HTTPException as exc:
        detail = exc.detail if isinstance(exc.detail, dict) else {}
        if exc.status_code == 423 and detail.get("code") == "SESSION_LOCKED":
            return None
        raise


def _account_revocation_precheck(payload) -> None:
    """Refuse tokens whose account is no longer valid (fail-closed).

    Principals without an account node are **not** refused: that is the legacy
    single-account / standalone-peer path, whose behaviour must stay identical.
    """
    subject = text_or_empty(getattr(payload, "sub", None)).strip()
    if not subject:
        return
    try:
        from ..kernels.identity import get_identity_manager, normalize_principal
    except Exception:  # noqa: BLE001 - kernel unavailable -> old behaviour
        return
    # 令牌 sub 可能是 human:<name> (脚本签发), 账号树是裸主体名精确键;
    # 不归一则查不到节点直接放行, 停用/epoch 变更对这类令牌不生效。
    node = get_identity_manager().get_account(normalize_principal(subject))
    if node is None:
        return
    if node.status != "active":
        raise HTTPException(
            status_code=403,
            detail={"code": "ACCOUNT_UNAVAILABLE", "message": "该账号当前不可用"},
        )
    metadata = judged_metadata(getattr(payload, "metadata", None))
    if "account_epoch" not in metadata:
        return  # legacy token minted before the tree existed
    # policy-check-f: epoch judged both sides; True/1.9/"1" never
    # coerce into a match, garbage node epoch fails closed 401
    # (never a bare TypeError 500).
    token_epoch = judged_epoch(metadata.get("account_epoch"))
    node_epoch = judged_epoch(getattr(node, "security_epoch", None))
    if token_epoch is None or node_epoch is None \
            or token_epoch != node_epoch:
        raise HTTPException(
            status_code=401,
            detail={"code": "CREDENTIAL_STALE", "message": "凭据已失效，请重新登录"},
        )


#: Roles/permissions that authorise a write. The single vocabulary for
#: "who is an administrator" (``admin_claim_ok`` below); the model
#: management gate delegates here rather than keeping its own table
#: (backend-five25, dead ``models.require_model_admin`` deleted).
_WRITE_ROLES = frozenset({"admin", "administrator", "owner"})

#: Highest human sovereignty scope. The seeded local human carries no
#: permissions but ``scope=L0``; treating L0 as administrative keeps the
#: single-human deployment usable without inventing a role nobody holds.
#: Any unknown/absent scope is *not* promoted to L0: authorisation is an
#: explicit claim, never a default.
_WRITE_SCOPES = frozenset({"L0"})

logger = logging.getLogger(__name__)

#: ``issue_grant`` / ``revoke_grant`` 抛出的 ValueError 原文是给开发者看的
#: （"unknown principal"、"enforcement-gated" 之类）。同一类错误在界面上必须
#: 说成"发生了什么 + 下一步"；原始英文交给日志。
_APPROVAL_REFUSALS: Tuple[Tuple[Tuple[str, ...], str], ...] = (
    (
        ("unknown principal", "not registered"),
        "这个账号还没有登记，无法签发授权。请先在账号设置里创建并启用这个人，"
        "然后重新登录后再试。",
    ),
    (
        ("not active", "inactive", "disabled"),
        "这个账号当前不可用（已停用或未激活），无法签发授权。请先启用该账号后再试。",
    ),
    (
        ("service", "machine", "not a human"),
        "机器账号不能签发人工授权。请改用个人账号登录后再试。",
    ),
    (
        ("unknown kernel action", "unknown action"),
        "选中的动作不存在，无法签发授权。请刷新页面后从列表里重新选择。",
    ),
    (
        ("enforcement-gated", "not eligible", "not gated"),
        "选中的动作不需要审批（只有高风险动作才可授权）。请改选列表中的高风险动作。",
    ),
    (
        ("at least one action", "actions must"),
        "请至少选择一个需要授权的动作。",
    ),
    (
        ("explicit target", "wildcard", "confirmation", "non-empty", "higher-sovereignty"),
        "请填写这条授权对应的具体对象；如果要授权全部对象，必须勾选二次确认。",
    ),
    (
        ("expired", "revoked"),
        "这条授权已失效（已撤销或已过期），请重新签发一条。",
    ),
)


def _approval_refusal(exc: BaseException, *, fallback: str) -> str:
    """把审批相关的内部异常翻成中性中文；原文只进日志。"""
    text = str(exc) or type(exc).__name__
    lowered = text.lower()
    for needles, message in _APPROVAL_REFUSALS:
        if any(needle in lowered for needle in needles):
            logger.info("approval refused (%s)", type(exc).__name__)
            return message
    logger.warning("approval request failed (%s)", type(exc).__name__)
    return fallback


#: Every scope the identity kernel can issue. Anything else in a token's
#: metadata is unknown and therefore non-authorising (fail-closed).
_KNOWN_SCOPES = frozenset({"L0", "L1", "L2", "L3", "L4", "L5", "L6", "L7"})


def _claim_set(value) -> set:
    # Dict keys are not claims and a bare string is not a claim list;
    # shape judgement lives in policy_value (policy-check 20261226).
    from src.common.policy_value import claim_set

    return claim_set(value)


def _human_claims(payload) -> tuple[str, dict]:
    """Return ``(subject, metadata)`` for a human token or raise 401/403."""
    # principal-check-d: token sub judged by the single authority;
    # a container/role:/garbage sub never becomes a repr principal,
    # human: spellings canonicalise.
    raw_subject = getattr(payload, "sub", None)
    subject = principal_or_none(raw_subject)
    if subject and isinstance(raw_subject, str) \
            and raw_subject.strip().startswith("human:"):
        # Identity ids are human:<principal> (identity kernel);
        # judgement canonicalises garbage/spelling, never strips
        # the identity form grants/admin surfaces compare against.
        subject = f"human:{subject}"
    if not subject:
        raise HTTPException(
            status_code=401,
            detail="登录凭据不完整，无法确认你的账号。请退出后重新登录再试。",
        )
    metadata = judged_metadata(getattr(payload, "metadata", None))
    if metadata.get("kind") != "human":
        raise HTTPException(
            status_code=403,
            detail=(
                "当前登录的不是个人账号，不能执行这个操作。"
                "请改用管理员为你创建的个人账号登录后重试。"
            ),
        )
    return subject, metadata


def _is_admin_claim(payload, metadata: dict) -> bool:
    scope = text_or_empty(metadata.get("scope"))
    # Absent scope is not promoted to L0, but an explicit admin
    # role/permission is itself the claim (the old models/upgrade
    # gates accepted it; backend-five25 single authority keeps
    # that, live-root gate in admin_claim_ok still applies).
    # Unknown non-empty scope stays fail-closed.
    if scope and scope not in _KNOWN_SCOPES:
        return False
    claims = _claim_set(getattr(payload, "roles", None)) | _claim_set(
        getattr(payload, "permissions", None)
    )
    return bool(claims & _WRITE_ROLES) or scope in _WRITE_SCOPES


def admin_claim_ok(payload) -> bool:
    """admin 声称唯一判定（backend-five25 单权威）。

    声称（admin/administrator/owner 角色或权限、或 L0 主权范围）
    还须活树 root：树外 legacy 身份与非 root stale 声称不放行
    （backend-five24 口径，``space_guard.principal_is_root``）；
    无树 standalone 与 root 不变。require_admin_principal /
    require_write_principal / models.require_model_manager 共用，
    不再各写一份声称表。"""
    metadata = judged_metadata(getattr(payload, "metadata", None))
    if not _is_admin_claim(payload, metadata):
        return False
    from .space_guard import principal_is_root

    subject = principal_or_none(getattr(payload, "sub", None))
    return bool(subject) and principal_is_root(subject)


def require_human_principal(payload=Depends(require_bearer_payload)) -> str:
    """Resolve the authenticated human principal from the bearer token, or 401.

    Deliberately *only* the token can name the principal -- see the module
    docstring, point 1. This dependency never trusts a caller-supplied
    identity.

    **Authentication only.** Authorisation is decided per business action by
    ``require_admin_principal`` (or the surface's own gate), not by the HTTP
    verb: ``POST /v1/chat``, ``POST /v1/profile`` and session creation are read
    semantics and must not be blocked just because they use POST.
    """
    subject, _metadata = _human_claims(payload)
    return subject


def require_admin_principal(payload=Depends(require_bearer_payload)) -> str:
    """Authenticate a human *and* require an explicit administrative claim.

    Used by actions that genuinely change governance state (issuing/revoking
    approval grants, kernel lifecycle, plugin activation) rather than by
    ordinary business operations.

    声称不是活树判定（backend-five24）：账号树内成员正常签发拿不到
    admin 声称，但树外 legacy 身份（admin/owner 权限、无账号节点）
    登录仍签得出——有树时还须活节点为 root（space_guard 单权威，
    与 account_context「树外主体非 root」同口径）；无树 standalone
    legacy 与 root 不变。
    """
    subject, _metadata = _human_claims(payload)
    if not admin_claim_ok(payload):
        raise HTTPException(
            status_code=403,
            detail=(
                "该操作需要管理员权限，本次操作没有完成。"
                "请用管理员账号执行，或让管理员授予权限后再试。"
            ),
        )
    return subject


def require_revoke_principal(payload=Depends(require_bearer_payload)) -> str:
    """撤销 grant 专用门：admin 声称 + 活账号节点，子树约束在 handler。

    require_admin_principal 要求活树 root，会把 handler 的子树中性
    404 逻辑变死代码（成员管理员永远进不来、root 又全局可撤）。
    撤销的真守卫是 handler 的子树判定：本门只挡无声称与树外主体，
    跨子树一律 handler 中性 404，不泄漏存在性。
    """
    subject, metadata = _human_claims(payload)
    if not _is_admin_claim(payload, metadata):
        raise HTTPException(
            status_code=403,
            detail=(
                "该操作需要管理员权限，本次操作没有完成。"
                "请用管理员账号执行，或让管理员授予权限后再试。"
            ),
        )
    from .space_guard import principal_is_root

    if principal_is_root(subject):
        return subject
    try:
        from ..kernels.identity import get_identity_manager

        node = get_identity_manager().get_account(subject)
    except Exception:  # noqa: BLE001 - 查不到节点按树外拒绝
        node = None
    if node is None or not node.is_active:
        raise HTTPException(
            status_code=403,
            detail=(
                "该操作需要管理员权限，本次操作没有完成。"
                "请用管理员账号执行，或让管理员授予权限后再试。"
            ),
        )
    return subject


#: Account scopes that authorise a *write* on shared/global state.
#:
#: The viewer role preset (``ROLE_PRESETS["viewer"]`` in
#: ``kernels.identity._accounts``) holds only read scopes
#: (``account:read``, ``account:audit_read``, ``account:usage_read``,
#: ``model:use``). Manager/operator presets add exactly these three
#: write-ish scopes; the root holds them implicitly. A write gate built
#: on this set therefore admits root + manager + operator and refuses
#: viewer -- the same line the corner sweep (R5 C2/C3) draws between
#: "manager 200" and "viewer 403".
_WRITE_PERMISSION_SCOPES = frozenset(
    {"account:manage_children", "account:grant", "model:manage"}
)


def principal_may_write(principal: str) -> bool:
    """Whether ``principal`` may perform shared/global writes.

    Single source of truth for the write gate, keyed on the **live
    account node** (not on token claims, so a permission change bites
    on the next request without waiting for re-login):

    * no account node and no account tree (legacy / standalone
      deployment) -- the caller is its own independent root (same
      convention as ``AccountContext``); a tree exists but the caller
      is outside it -- not root, no write (backend-five24);
    * root node -- implicitly holds every grantable scope;
    * member node -- holds one of :data:`_WRITE_PERMISSION_SCOPES`.

    The identity kernel being momentarily unavailable fails closed
    (``False``).
    """
    # policy-check-c: shape judgement via policy_value -- a stored
    # is_root="false" must never truthy-read as root, a bare-string
    # held scope is one scope, and any identity failure (including
    # held_scopes raising) fails closed, never crashes open-ended.
    try:
        from ..kernels.identity import get_identity_manager, normalize_principal

        manager = get_identity_manager()
        node = manager.get_account(
            normalize_principal(text_or_empty(principal)).strip())
        if node is None:
            return not manager.account_nodes()
        if true_bool(node.is_root):
            return True
        return bool(scope_set(node.held_scopes())
                    & _WRITE_PERMISSION_SCOPES)
    except Exception:  # noqa: BLE001 - identity unavailable -> fail closed
        return False


def require_write_principal(payload=Depends(require_bearer_payload)) -> str:
    """Authenticate a human *and* require a write-capable claim.

    The gate for ordinary shared/global writes (global estop, sync
    pairing, global correction rules, connection revocation, batch
    hiring, shared knowledge/memory writes, org templates, projects,
    team/voice/workbench writes, workflow firing). It is deliberately
    narrower than :func:`require_human_principal` (which is
    authentication only) and wider than :func:`require_admin_principal`
    (which only admits admin/owner roles or scope L0): a manager --
    whose role preset carries ``account:manage_children`` /
    ``account:grant`` / ``model:manage`` -- passes, while a viewer --
    read-only scopes only -- gets 403. Root passes either way
    (scope L0 via :func:`_is_admin_claim`, or the root node via
    :func:`principal_may_write`).
    """
    subject, _metadata = _human_claims(payload)
    # admin 声称须活树 root（admin_claim_ok 单权威）；非 root 声称
    # 落到活节点写作用域判定，不直接放行。
    if admin_claim_ok(payload):
        return subject
    if principal_may_write(subject):
        return subject
    raise HTTPException(
        status_code=403,
        detail={
            "code": "WRITE_ROLE_REQUIRED",
            "message": (
                "该操作需要管理员或管理者权限，只读账号不能执行。"
                "请用管理员或管理者账号执行，或让管理员授予权限后再试。"
            ),
        },
    )


class PolicyApprovalRequest(BaseModel):
    """审批凭据签发请求。

    注意：**没有** ``principal`` 字段 —— 主体只能来自身份令牌。

    ``target`` 是**必填**的：授权的最小单位是 (principal, action, target)，
    缺省 target 不能解释成"任意 target"，否则一份只为一台资源签发的批准会
    静默覆盖全部资源。要授权全部 target，必须显式传 ``target="*"`` **并且**
    ``confirm_wildcard=True``（二次确认）。
    """

    actions: List[str] = Field(..., min_length=1, description="被授权的内核动作名（HIGH/CRITICAL）")
    target: str = Field(
        ...,
        min_length=1,
        description=(
            "被授权的具体 target（资源标识）。必填；授权仅对该 target 生效。"
            f"授权全部 target 需显式写 '{WILDCARD_TARGET}' 并同时置 confirm_wildcard=true。"
        ),
    )
    confirm_wildcard: StrictBool = Field(
        False,
        description=(
            f"把 target 设为 '{WILDCARD_TARGET}' 时的二次确认。仅为全目标授权时需要；"
            "默认 false，此时通配会被拒绝。"
        ),
    )
    reason: str = Field("", max_length=500, description="授权理由（记入审计）")
    pending_id: str = Field(
        "",
        max_length=64,
        description=(
            "可选的待处理条目 id（pending:<seq>）。审批中心带上它，同一张卡片"
            "重复点击只会得到同一条凭据，不会因为多点一次而叠加第二份授权。"
        ),
    )
    ttl_seconds: float = Field(
        DEFAULT_GRANT_TTL_SECONDS,
        gt=0,
        le=MAX_GRANT_TTL_SECONDS,
        description=f"有效期秒数，上限 {MAX_GRANT_TTL_SECONDS:.0f}",
    )

    @field_validator("actions")
    @classmethod
    def _bounded_actions(cls, value):
        # policy-check-f: a grant request is a bounded list of
        # bounded single-line action names, never a 10k-entry /
        # 100k-char / blank payload into the grant store.
        if len(value) > 64:
            raise ValueError("too many actions")
        cleaned = []
        for item in value:
            text = single_line_text(item, 128)
            if not text or text != item.strip() or " " in text:
                raise ValueError("invalid action name")
            cleaned.append(text)
        return cleaned

    @field_validator("target")
    @classmethod
    def _bounded_target(cls, value):
        text = single_line_text(value, 512)
        if not text or len(value.strip()) > 512 \
                or any(not ch.isprintable() for ch in value):
            raise ValueError("invalid target")
        return text


#: 手机上不允许"一键批准"的风险档。这两个档正是现有策略会 defer 的档，
#: 也是"必须当面点头"这条底线的全部内容。
_REMOTE_BLOCKED_RISKS = frozenset({"HIGH", "CRITICAL"})
_RISK_ORDER = {"LOW": 0, "MEDIUM": 1, "HIGH": 2, "CRITICAL": 3}


def _canonical_risk(value) -> str:
    """风险词表判定走 approval_value 唯一权威；未知读 UNKNOWN。

    存量 ``" HIGH "``/垃圾档此前 upper 后不在阻断集、也不等
    UNKNOWN，手机远程批准直接放行（vocabulary-check）。
    """
    from src.common.approval_value import risk_level_or_none

    return risk_level_or_none(value) or "UNKNOWN"


def _approval_risk_tier(req: PolicyApprovalRequest) -> str:
    """这条批准请求对应的风险档：优先按待确认卡片，否则按动作白名单取最高档。"""
    if text_or_empty(getattr(req, "pending_id", None)):
        now = time.time()
        for item in _pending_items(now):
            if text_or_empty(item.get("pending_id")) == req.pending_id:
                return _canonical_risk(item.get("risk_level"))
        # 找不到卡片：不猜、不放行。
        return "UNKNOWN"
    actions = getattr(req, "actions", None)
    if not isinstance(actions, (list, tuple)) or not actions \
            or any(not isinstance(a, str) or not a.strip()
                   for a in actions):
        return "UNKNOWN"
    tiers = [_canonical_risk(get_kernel_action_risk(action))
             for action in actions]
    if not tiers:
        return "UNKNOWN"
    return max(tiers, key=lambda tier: _RISK_ORDER.get(tier, 3))


def _refuse_remote_approval(req: PolicyApprovalRequest) -> None:
    """手机（局域网来源）只能拒绝，不能批准高风险动作。

    拒绝没有副作用、可以远程做；批准意味着"人类当面对这件事点了头"，
    远程批准等于把这条底线拆掉。UNKNOWN 按最坏情况处理。
    """
    if true_bool(getattr(req, "confirm_wildcard", None)):
        raise HTTPException(
            status_code=403,
            detail=(
                "手机端不能确认「通配目标」授权（target=*）。"
                "请回到电脑本机完成这次确认。"
            ),
        )
    tier = _approval_risk_tier(req)
    if tier in _REMOTE_BLOCKED_RISKS or tier == "UNKNOWN":
        raise HTTPException(
            status_code=403,
            detail=(
                "这个动作被判为高风险，只能在电脑本机确认。"
                "手机端可以查看它、也可以拒绝它，但不能批准。"
            ),
        )


@router.post("/policy/approvals", response_model=Dict[str, Any])
def create_approval(
    req: PolicyApprovalRequest,
    principal: str = Depends(require_admin_principal),
) -> Dict[str, Any]:
    """签发一条审批凭据（审计留痕）。主体取自令牌，请求体无法指定。"""
    # 来自局域网手机的批准：高危动作必须回到电脑本机。
    if current_origin().is_lan:
        _refuse_remote_approval(req)
    if req.pending_id:
        # 一次批准只生效一次：同一张待确认卡片重复提交时复用已有凭据，
        # 不叠加第二份授权（界面双击、网络重试都不会放大权限）。
        wanted = set(req.actions)
        for existing in list_grants():
            if text_or_empty(getattr(existing, "principal", None)) != principal:
                continue
            if set(str_entries(getattr(existing, "actions", None))) != wanted \
                    or text_or_empty(getattr(existing, "target", None)) != req.target:
                continue
            return {
                "approved": True,
                "already_approved": True,
                "grant": existing.to_dict(),
            }
    try:
        grant = issue_grant(
            principal,
            req.actions,
            target=req.target,
            reason=req.reason,
            ttl_seconds=req.ttl_seconds,
            issued_by=principal,
            # Wildcard authority carries through from the request's explicit
            # second confirmation; without it, target="*" is refused (400).
            allow_wildcard=req.confirm_wildcard,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=_approval_refusal(
                exc,
                fallback="这条授权请求没有通过校验，本次操作没有完成。请检查填写内容后重试。",
            ),
        ) from exc
    return {"approved": True, "grant": grant.to_dict()}


def _approval_scope(payload) -> tuple[Any, Optional[List[str]], str]:
    """审批凭据的可读主体集合（与 audit.py 的账号树口径一致）。

    * 成员：``[自己]``；根：整棵子树（凭据里自带 ``issued_by`` 标出签发主体）；
    * 无账号节点的老部署：L0 不设限、其余只看自己；
    * 非经核验令牌（进程内直接调用）不设限；HTTP 上不可达。
    """
    if payload is None or not hasattr(payload, "sub"):
        return None, None, "all"
    from .audit import _account_scope, _scope_filter

    context, sovereign = _account_scope(payload)
    principals, mode = _scope_filter(context, sovereign, None)
    return context, principals, mode


def _approval_read_scope(context, principals, mode) -> Dict[str, Any]:
    # Judged shapes only (policy-check-d): is_root="false" is not
    # a root view, a bare-string principals is ONE principal
    # (never its characters), garbage mode reads "all".
    judged_mode = single_line_text(mode, 64) or "all"
    return {
        "mode": judged_mode,
        "principals": (str_entries(principals)
                       if principals is not None else "all"),
        "root_view": bool(
            context is not None
            and true_bool(getattr(context, "is_root", None))
            and judged_mode == "subtree"
        ),
    }


@router.get("/policy/approvals", response_model=Dict[str, Any])
def list_approvals(
    include_expired: bool = False,
    include_revoked: bool = False,
    _: str = Depends(require_human_principal),
    payload=Depends(require_bearer_payload),
) -> Dict[str, Any]:
    """列出审批凭据（默认只看有效的；账号作用域=自己或子树）。"""
    context, principals, mode = _approval_scope(payload)
    grants = list_grants(
        include_expired=include_expired, include_revoked=include_revoked
    )
    if principals is not None:
        visible = set(str_entries(principals))
        grants = [g for g in grants
                  if text_or_empty(getattr(g, "principal", None)) in visible]
    return {
        "count": len(grants),
        "grants": [g.to_dict() for g in grants],
        "read_scope": _approval_read_scope(context, principals, mode),
        "enforcement": describe_enforcement(),
    }


#: How far back the pending queue looks. A blocked action older than this is
#: still in the audit chain (queryable at ``/v1/audit/events``); it just stops
#: being counted as "waiting on me right now" after a week.
_PENDING_LOOKBACK_SECONDS = 7 * 24 * 3600
_PENDING_SCAN_LIMIT = 500
#: 用户在审批中心明确拒绝的标记；与内核拦截记录同源（审计链），不另造台账。
_REJECT_DECISION = "reject"


def _pending_items(now: float) -> List[Dict[str, Any]]:
    """从审计链派生「还在等我确认」的动作（未经拒绝过滤）。"""
    from .audit import _read_events

    events = _read_events(
        outcome="blocked",
        since=now - _PENDING_LOOKBACK_SECONDS,
        limit=_PENDING_SCAN_LIMIT,
        reverse=True,
    )

    # Actions already covered by a live grant are not waiting on anybody.
    # policy-check-c: stored shapes judged via policy_value -- a
    # bare-string grant action is ONE action (never its characters
    # covering single-letter actions), garbage event/details rows
    # read empty instead of crashing the approval centre.
    covered: Dict[str, str] = {}
    for grant in list_grants():
        for action in str_entries(getattr(grant, "actions", None)):
            covered.setdefault(action, text_or_empty(
                getattr(grant, "grant_id", None)))

    items: List[Dict[str, Any]] = []
    seen: set = set()
    for raw_event in events if isinstance(events, (list, tuple)) else []:
        event = mapping_or_empty(raw_event)
        details = mapping_or_empty(event.get("details"))
        if details.get("policy_decision") != "defer":
            continue
        action = (text_or_empty(details.get("action")).strip()
                  or text_or_empty(event.get("action")).strip())
        seq = pending_seq_or_none(event.get("seq"))
        if not action or seq is None:
            continue
        correlation_id = text_or_empty(
            event.get("correlation_id")).strip() or None
        dedupe_key = (action, correlation_id or "")
        if dedupe_key in seen:
            # Same action blocked again in the same execution -- one card, not N.
            continue
        seen.add(dedupe_key)
        if action in covered:
            continue
        risk = _canonical_risk(details.get("risk_level"))
        pending_id = f"pending:{seq}"
        items.append({
            "pending_id": pending_id,
            "action": action,
            "risk_level": risk,
            # 这条动作是谁、从哪触发的：local（本机）/ lan（同一 Wi-Fi 的手机）。
            "source_channel": single_line_text(
                details.get("source_channel"), 64) or "local",
            "source_device": single_line_text(
                details.get("source_device"), 128) or None,
            # 手机端据此禁用"批准"：HIGH/CRITICAL 只能回电脑确认。
            "remote_approvable": risk in ("LOW", "MEDIUM"),
            "policy_rule": single_line_text(
                details.get("policy_rule"), 256) or None,
            "correlation_id": correlation_id,
            "blocked_at": finite_number(event.get("timestamp")),
            "blocked_by": single_line_text(
                event.get("principal_id"), 256) or None,
            "reason": "动作被策略暂缓，需要你确认后才能继续执行",
            "summary": f"{action}（风险 {risk}）正在等待你确认",
            "approve": {
                "method": "POST",
                "path": "/v1/policy/approvals",
                "body": {
                    "actions": [action],
                    "target": "*",
                    "reason": "通过审批中心确认挂起的动作",
                    "ttl_seconds": 900,
                    # 同一张卡片重复提交只会复用同一条凭据（见 create_approval）。
                    "pending_id": pending_id,
                },
            },
        })
    return items


def _rejected_pending_ids(now: float) -> set:
    """读回审计链里"用户已拒绝"的 pending id。"""
    from .audit import _read_events

    rejected: set = set()
    events = _read_events(
        outcome="denied",
        since=now - _PENDING_LOOKBACK_SECONDS,
        limit=_PENDING_SCAN_LIMIT,
        reverse=True,
    )
    for raw_event in events if isinstance(events, (list, tuple)) else []:
        details = mapping_or_empty(mapping_or_empty(raw_event).get("details"))
        if details.get("policy_decision") != _REJECT_DECISION:
            continue
        pending_id = text_or_empty(details.get("pending_id")).strip()
        if pending_id:
            rejected.add(pending_id)
    return rejected


class ApprovalRejection(BaseModel):
    """审批拒绝请求。理由可为空，但字段固定存在并写进审计。"""

    pending_id: str = Field(..., min_length=1, max_length=64,
                            description="待处理条目 id（pending:<seq>）")
    reason: str = Field("", max_length=500, description="拒绝理由（可留空，记入审计）")


@router.post("/policy/approvals/reject", response_model=Dict[str, Any])
def reject_pending_approval(
    req: ApprovalRejection,
    principal: str = Depends(require_admin_principal),
) -> Dict[str, Any]:
    """明确拒绝一条待确认动作（审计留痕，不产生任何可执行权限）。

    为什么需要：此前审批中心只有「批准」，用户面对高危动作只剩「同意」这一个
    选择，等同于强制放行。拒绝的语义是「明确不批」：动作在被拦下时就没有执行，
    拒绝只做两件事——写审计、让卡片不再显示为等待中；它不会制造授权，
    也不会重放或自动重试原动作。
    """
    from src.kernels.audit import AuditEventType, AuditScope, log_event

    now = time.time()
    item = next(
        (i for i in _pending_items(now) if i["pending_id"] == req.pending_id),
        None,
    )
    if item is None:
        raise HTTPException(
            status_code=404,
            detail="这条待确认动作不存在或已经被处理，请刷新后重新查看。",
        )
    if req.pending_id in _rejected_pending_ids(now):
        # 重复点击幂等：不再写第二条审计。
        return {
            "rejected": True,
            "already_rejected": True,
            "pending_id": req.pending_id,
            "action": item["action"],
            "reason": req.reason,
        }
    try:
        log_event(
            AuditEventType.HUMAN_SOVEREIGNTY_OVERRIDE,
            principal_id=principal,
            scope=AuditScope.L0,
            outcome="denied",
            details={
                "action": item["action"],
                "risk_level": item["risk_level"],
                "policy_decision": _REJECT_DECISION,
                "policy_rule": item.get("policy_rule"),
                "policy_enforced": True,
                "pending_id": req.pending_id,
                "rejection_reason": req.reason,
                "summary": f"用户在审批中心拒绝了 {item['action']}",
            },
            correlation_id=item.get("correlation_id"),
        )
    except Exception as exc:  # 拒绝本身也要留痕；审计写不进去就不能报成功
        raise HTTPException(
            status_code=503,
            detail="这次拒绝没有记录下来，请稍后重试。",
        ) from exc
    return {
        "rejected": True,
        "already_rejected": False,
        "pending_id": req.pending_id,
        "action": item["action"],
        "reason": req.reason,
    }


@router.get("/policy/approvals/pending", response_model=Dict[str, Any])
def list_pending_approvals(
    principal: str = Depends(require_admin_principal),
) -> Dict[str, Any]:
    """列出**等待当前人工确认**的动作（只读）。

    审批中心此前只有"已签发凭据"，没有"还有什么在等我"。数据来源是内核
    真实的拦截记录：HIGH/CRITICAL 动作被 ``PolicyEffect.DEFER`` 拦下时，审计
    链会写一条 ``outcome="blocked"``、``policy_decision="defer"`` 的事件
    （``deny`` / ``error`` 是硬拒绝，不需要人批，因此不计入）。

    已有一条有效凭据覆盖的动作不再算"待处理"——它已经批过了；被用户明确
    拒绝的条目也不再显示（拒绝记录同样在审计链里）。
    ``approve`` 字段给出可照抄的下一步请求，使页面能直接处理而不是只显示。

    可见性：只有**能真正签发凭据**的人类主体才看得到这个队列
    （``require_admin_principal``，与 ``POST /v1/policy/approvals`` 同一道
    门）。非管理员不是"看到空列表"，而是 403 —— 跨主体不泄露。
    """
    now = time.time()
    rejected = _rejected_pending_ids(now)
    items = [i for i in _pending_items(now) if i["pending_id"] not in rejected]

    return {
        "count": len(items),
        "items": items,
        "as_of": now,
        "lookback_seconds": _PENDING_LOOKBACK_SECONDS,
        "enforcement": describe_enforcement(),
    }


@router.get("/policy/approvals/{grant_id}", response_model=Dict[str, Any])
def get_approval(
    grant_id: str,
    _: str = Depends(require_human_principal),
    payload=Depends(require_bearer_payload),
) -> Dict[str, Any]:
    """按 id 读取一条审批凭据（含已过期/已撤销；作用域=自己或子树）。"""
    context, principals, mode = _approval_scope(payload)
    grant = get_grant(grant_id)
    if grant is None:
        raise HTTPException(
            status_code=404,
            detail="没有找到这条授权，可能已经撤销。请刷新审批列表后重试。",
        )
    if principals is not None and text_or_empty(
            getattr(grant, "principal", None)) not in set(str_entries(principals)):
        # 存在但不在你的子树里 —— 与"不存在"同一个 404，不泄露存在性。
        raise HTTPException(
            status_code=404,
            detail="没有找到这条授权，可能已经撤销。请刷新审批列表后重试。",
        )
    body = grant.to_dict()
    body["read_scope"] = _approval_read_scope(context, principals, mode)
    return body


@router.delete("/policy/approvals/{grant_id}", response_model=Dict[str, Any])
def revoke_approval(
    grant_id: str,
    reason: str = "",
    principal: str = Depends(require_revoke_principal),
    payload=Depends(require_bearer_payload),
) -> Dict[str, Any]:
    """撤销一条审批凭据（审计留痕）。重复撤销幂等。

    管理员也只能撤销**自己子树内**主体的 grant；跨根撤销一律与"授权不存在"
    同一个中性 404（否则 L0 管理员可凭 id 枚举并撤销任意根下的授权）。
    无账号节点的独立管理员（``principals is None``）仍保留全局权限。
    """
    _, principals, _mode = _approval_scope(payload)
    grant = get_grant(grant_id)
    if grant is not None and principals is not None:
        if text_or_empty(getattr(grant, "principal", None)) \
                not in set(str_entries(principals)):
            raise HTTPException(
                status_code=404,
                detail="这条授权不存在或已经撤销，本次操作没有完成。"
                       "请刷新后重新查看。",
            )
    try:
        grant = revoke_grant(grant_id, revoked_by=principal, reason=reason)
    except KeyError as exc:
        raise HTTPException(
            status_code=404,
            detail="这条授权不存在或已经撤销，本次操作没有完成。请刷新后重新查看。",
        ) from exc
    return {"revoked": True, "grant": grant.to_dict()}


@router.get("/policy/enforcement", response_model=Dict[str, Any])
def get_enforcement(_: str = Depends(require_human_principal)) -> Dict[str, Any]:
    """内核层拦截配置快照（只读）。默认 ``enabled: false`` = 记录型（L1）。"""
    return describe_enforcement()


class AuthorityModeRequest(BaseModel):
    """切换运行模式的请求。**没有** principal 字段：主体只来自身份令牌。"""

    mode: str = Field(..., description="standard / full")
    reason: str = Field("", max_length=500, description="切换理由（记入审计）")
    # 0.4.6 起：开启全权（→ full）必须由 Owner 本人二次确认。调用方须显式
    # 置 confirm=True，表示「我知道这会放开高风险动作的逐次确认」；只传
    # mode=full 不带 confirm 会被 400 拒绝，什么都不改。收回（→ standard）
    # 不需要 confirm（收紧方向越容易越好）。
    confirm: StrictBool = Field(False, description="开启全权时的二次确认")


@router.get("/policy/authority-mode", response_model=dict[str, Any])
def get_authority_mode(_: str = Depends(require_human_principal)) -> dict[str, Any]:
    """当前运行模式（只读）。

    ``mode`` 是本进程**启动时**快照到的生效值；``next_mode`` 是重启后会生效的
    值。两者不同只可能出现在"开启全权还没重启"这一种情况 —— 放宽不做热切，
    避免一次任务中途出现"半套权限"；收回则由总闸立即生效。
    """
    from ..security import authority_mode

    return authority_mode.describe()


@router.put("/policy/authority-mode", response_model=dict[str, Any])
def set_authority_mode(
    req: AuthorityModeRequest,
    principal: str = Depends(require_admin_principal),
) -> dict[str, Any]:
    """保存运行模式（管理员）。收**立即**生效；开**重启后**生效。

    收紧（→ standard）走总闸语义：``revoke_now`` 当场把本进程压回标准模式，
    再把盘上的值写回 standard，所以重启也不会"复活"全权。放宽（→ full）只写盘，
    必须重启 —— 避免一次任务中途出现"半套权限"的窗口。

    0.4.6 起开启全权多两道闸：① 必须是账号树根（Owner），管理员（非根）
    只能收回、不能开启；② 必须带 ``confirm=True`` 二次确认。缺任何一道
    都 403/400 拒绝，配置不动。

    切换记录本身进审计（``AUTHORITY_MODE_CHANGED``）：谁、何时、从什么切到
    什么、为什么。收回时顺带撤销该主体名下所有仍有效的审批凭据 —— 全权期间
    签出去的授权不应在收紧之后继续活着。
    """
    from ..kernels._sovereignty import revoke_grants_for_principal
    from ..security import authority_mode
    from ..security.authority_audit import record_mode_changed

    wanted = authority_mode.parse_mode(req.mode)
    if wanted != (req.mode or "").strip().lower():
        raise HTTPException(
            status_code=400,
            detail="模式只能是 standard 或 full，本次没有修改任何配置。",
        )

    if wanted == authority_mode.MODE_FULL:
        # 闸①：Owner 才能开。账号树根即 Owner；树外单机部署按独立根处理
        # （与 auth._account_is_root 同口径）。
        from .auth import _account_is_root

        # Judged flag only (policy-check-d): is_root="false" or a
        # garbage account verdict is never the Owner.
        if not true_bool(mapping_or_empty(
                _account_is_root(principal)).get("is_root")):
            raise HTTPException(
                status_code=403,
                detail={
                    "code": "FULL_AUTHORITY_OWNER_ONLY",
                    "message": "只有最高权限账号（Owner）才能开启完全授权，管理员只能收回。",
                },
            )
        # 闸②：二次确认。
        if not req.confirm:
            raise HTTPException(
                status_code=400,
                detail={
                    "code": "FULL_AUTHORITY_CONFIRM_REQUIRED",
                    "message": "开启完全授权需要二次确认：请再次确认你知道这会放开高风险动作的逐次确认。",
                },
            )

    before = authority_mode.describe()
    authority_mode.set_stored_mode(wanted, updated_by=principal)
    revoked = 0
    if wanted == authority_mode.MODE_STANDARD:
        # 总闸：收回全权**立即生效**，不等重启。同时把盘上的值写回 standard，
        # 否则下次启动又会读回 full。全权期间签出去的凭据一并作废 —— 收紧之后
        # 不该还有一张能用的旧通行证。
        authority_mode.revoke_now(reason=f"revoked by {principal}")
        try:
            revoked = revoke_grants_for_principal(
                principal, reason="authority mode switched back to standard"
            )
        except Exception:  # 撤销失败不能让配置回滚：审计里会留下这条失败
            logger.error("revoke grants on mode switch failed", exc_info=True)

    try:
        record_mode_changed(
            previous=str(before.get("next_mode") or before.get("mode") or ""),
            current=wanted,
            actor=principal,
            source="settings",
            reason=req.reason,
        )
    except Exception as exc:  # 配置已写盘，审计失败必须可见
        logger.error("authority mode change audit failed: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=503,
            detail="模式已保存，但这次切换没有记进审计。请稍后重试。",
        ) from exc

    # 收回：立即生效（总闸）；开启：重启生效（不做热切）。
    immediate = wanted == authority_mode.MODE_STANDARD
    return {
        **authority_mode.describe(),
        "changed": before.get("mode") != wanted or before.get("next_mode") != wanted,
        "revoked_grants": revoked,
        "effective": "now" if immediate else "restart",
        "restart_required": not immediate,
    }


class HostCommandConfirmRequest(BaseModel):
    """危险命令「一次确认」的开关请求。**没有** principal 字段。"""

    enabled: StrictBool = Field(..., description="true=执行前确认；false=不再询问")
    reason: str = Field("", max_length=500, description="关闭/恢复的理由（记入审计）")


@router.get("/policy/host-command-confirmation", response_model=dict[str, Any])
def get_host_command_confirmation(
    _: str = Depends(require_human_principal),
) -> dict[str, Any]:
    """危险命令确认开关（只读）。默认开启。"""
    from ..ai.host_command import confirm

    return confirm.describe()


@router.put("/policy/host-command-confirmation", response_model=dict[str, Any])
def set_host_command_confirmation(
    req: HostCommandConfirmRequest,
    principal: str = Depends(require_admin_principal),
) -> dict[str, Any]:
    """开关危险命令的一次确认（管理员）。

    **关闭前先写审计**（G3）：如果审计写不进去，就不关闭 —— 不允许出现「关掉了
    但查不到是谁关的」。恢复同样留痕（G4）。
    """
    from ..ai.host_command import confirm
    from ..security.authority_audit import (
        record_confirm_disabled,
        record_confirm_restored,
    )

    before = confirm.is_confirmation_enabled()
    changed = before != req.enabled
    if changed and not req.enabled:
        try:
            record_confirm_disabled(
                categories=confirm.describe()["categories"],
                actor=principal,
                source="settings",
                reason=req.reason,
            )
        except Exception as exc:
            logger.error("host-command confirmation disable audit failed: %s", exc)
            raise HTTPException(
                status_code=503,
                detail="审计不可用，这次没有关闭「一次确认」。请稍后重试。",
            ) from exc

    result = confirm.set_confirmation_enabled(req.enabled, updated_by=principal)

    if changed and req.enabled:
        try:
            record_confirm_restored(
                categories=result["categories"],
                actor=principal,
                source="settings",
            )
        except Exception as exc:  # 已恢复；审计失败必须可见
            logger.error("host-command confirmation restore audit failed: %s", exc)
            raise HTTPException(
                status_code=503,
                detail="确认已恢复，但这次操作没有记进审计。请重试并检查审计库。",
            ) from exc

    return {**result, "changed": changed}
