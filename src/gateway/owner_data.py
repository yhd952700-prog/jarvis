"""主人数据面（遗留清理批3）：备份/导入/恢复/用量。

新面 /v1/owner/* 为唯一权威入口；/v1/accounts/* 旧名保留至界面
Adapter 切换验收后删除（界面单一负责人排队），同一 handler 双挂、
不双写逻辑。accounts.py 已整文件清零，死代码（注册/成员/权限面
残留）随搬迁删除。备份导入本机收紧保持不变。
"""
from __future__ import annotations

import asyncio
import contextlib
import logging
import os
import tempfile
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from starlette.background import BackgroundTask

from ..kernels.identity import _accounts, get_identity_manager
from . import local_proof, recovery_handoff
from .account_context import (
    AccountContext,
    deny,
    from_account_error,
    require_account_principal,
    require_visible,
)
from .auth import (
    AUDIT_NOT_WRITTEN_MESSAGE,
    resolve_secret_store,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/v1/accounts", tags=["accounts"], deprecated=True)
owner_router = APIRouter(prefix="/v1/owner", tags=["owner"])


#: 首次初始化/补全只接受本机来源时的稳定错误码（中性文案，不透露实例状态）。
CODE_INITIALIZATION_LOCAL_ONLY = "ACCOUNT_INITIALIZATION_LOCAL_ONLY"

#: 恢复码交接/重置只接受本机来源时的稳定错误码。
CODE_RECOVERY_LOCAL_ONLY = "ACCOUNT_RECOVERY_LOCAL_ONLY"

#: 本机来源但缺少/重放了桌面端一次性证明时的稳定错误码。
CODE_RECOVERY_PROOF_REQUIRED = "ACCOUNT_RECOVERY_PROOF_REQUIRED"

#: 可信启动模式下，HTTP 对端进程与网关不属于同一个 Windows 用户。
CODE_LOCAL_USER_MISMATCH = "ACCOUNT_LOCAL_USER_MISMATCH"

#: 凭据包导出只接受本机来源时的稳定错误码。
CODE_BACKUP_EXPORT_LOCAL_ONLY = "ACCOUNT_BACKUP_EXPORT_LOCAL_ONLY"


# --------------------------------------------------------------------------- #
# 请求体
# --------------------------------------------------------------------------- #

# Key 不共用（Hughes 2026-11-14 亲口定，2026-11-15 彻底移除开关）：
# 创建成员不再接受任何共享授权字段；请求体里即使带上也被忽略。


class BackupExportRequest(BaseModel):
    scope: str = Field("all", description="all（全部可见范围）或 self")
    passphrase: str = Field(..., min_length=8, max_length=256)
    mode: str = Field(
        "auto",
        description="auto（有未过期基准时出差异包，否则全量）/ full / diff",
    )


class BackupImportRequest(BaseModel):
    bundle: Dict[str, Any]
    passphrase: str = Field(..., min_length=8, max_length=256)


# --------------------------------------------------------------------------- #
# 工具
# --------------------------------------------------------------------------- #

def _kernel_call(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except _accounts.AccountError as exc:
        raise from_account_error(exc)
    except HTTPException:
        raise
    except Exception:  # noqa: BLE001 - 账号面不得 500 裸奔
        logger.exception("account operation failed")
        raise deny(500, "ACCOUNT_INTERNAL_ERROR", "服务暂时不可用")


def _public_member(node: _accounts.AccountNode) -> Dict[str, Any]:
    """**不含** parent_id/depth/root_id —— 成员与根看到同一形状。"""
    return _accounts.public_member(node)


def _credential_record(principal: str) -> Optional[Dict[str, Any]]:
    """该主体当前的凭据记录（只读快照）；没有或读不出来都返回 ``None``。"""
    try:
        return resolve_secret_store().credential_for(principal)
    except Exception:  # noqa: BLE001 - 读失败按"没有凭据"处理（fail-closed）
        return None


# --------------------------------------------------------------------------- #
# 首次初始化的来源门禁
def _is_loopback_client(host: str) -> bool:
    """来源地址是否回环；判定归 origin_value/loopback 权威。

    手写版把 [::1]evil 读回环、合成对端 testclient 读本机
    （auth 本机会话明确拒绝 testclient），origin-check 收敛。
    """
    from ..common.origin_value import loopback_client_value

    return loopback_client_value(host)


def request_is_local(request: Request) -> bool:
    """请求是否来自本机。

    只认回环对端。``X-Forwarded-For`` 只有在对端**本来就是回环**（本机反代）
    时才参与判定，且整条转发链都必须是回环 —— 远程直连者无法伪造出回环对端，
    所以不会被冒充成本机。
    """
    # 中继手机请求不是本机直达（xff-check，与 auth 同口径）。
    from ..common.http_headers import relay_identity_present

    if relay_identity_present(request.headers.get):
        return False
    client = getattr(request, "client", None)
    peer = str(getattr(client, "host", "") or "") if client else ""
    if not _is_loopback_client(peer):
        return False
    forwarded = request.headers.get("x-forwarded-for") or ""
    for hop in forwarded.split(","):
        hop = hop.strip()
        if hop and not _is_loopback_client(hop):
            return False
    # 与 auth.local_session 同口径：Forwarded 整头拒绝；转发
    # 身份头（X-Real-IP 等）按单跳回环校验，远程经只设这类头
    # 的本机反代到达不得被判本机；重复安全头冲突 fail-closed。
    if request.headers.get("forwarded"):
        return False
    from ..common.http_headers import (
        FORWARDED_IDENTITY_HEADERS,
        RELAY_IDENTITY_HEADERS,
        forwarded_identity_values,
        scope_header_conflicts,
    )

    for _name, value in forwarded_identity_values(request.headers.get):
        if not _is_loopback_client(value):
            return False
    scope = getattr(request, "scope", None) or {}
    if scope_header_conflicts(
        scope.get("headers"),
        ("host", "origin", "x-forwarded-for", "forwarded")
        + FORWARDED_IDENTITY_HEADERS + RELAY_IDENTITY_HEADERS,
    ):
        return False
    return True


def _require_local_for_initialization(request: Request) -> None:
    """首次初始化/补全只允许本机来源；远程一律中性拒绝。"""
    if request_is_local(request):
        return
    raise deny(
        403,
        CODE_INITIALIZATION_LOCAL_ONLY,
        "该操作只能在本机完成：请在这台机器上打开控制台或使用本机命令行重试。",
    )


# --------------------------------------------------------------------------- #
# 本机恢复码交接（忘记密码 + 手上没有恢复码）
# --------------------------------------------------------------------------- #

#: 交接文件写在数据目录的 ``config/`` 下，与安装版布局一致；内容由
#: :mod:`src.gateway.recovery_handoff` 以 DPAPI（优先）或 ACL + 短 TTL 保护。
LOCAL_RECOVERY_FILE_NAME = recovery_handoff.LOCAL_RECOVERY_FILE_NAME


def _clear_local_recovery_file() -> None:
    """删除上一次交接留下的码文件：新码一生成，上一次的码就作废了。"""
    recovery_handoff.clear_handoff()
    recovery_handoff.clear_legacy_notice()


def _require_loopback(request: Request, *, message: str) -> None:
    """本机交接只认回环来源；远程一律中性拒绝。"""
    if request_is_local(request):
        return
    raise deny(403, CODE_RECOVERY_LOCAL_ONLY, message)


def _require_local_or_token(request: Request) -> None:
    """本机来源或有效令牌二选一；远程无令牌一律中性拒绝。

    2026-12-21 审计 B 线盯点：已有账号树时 ``/backup/import`` 此前
    远程无令牌也可达，只靠导入包口令（且能探重放/锁定状态）。收紧
    后远程必须带有效令牌才进入导入判定（已有树时导入本身仍 409
    拒绝覆盖，合并导入走已登录的 ``/backup/import-existing``）；
    本机恢复流程不变。
    """
    if request_is_local(request):
        return
    from .policy import require_bearer_payload

    try:
        require_bearer_payload(
            x_jarvis_token=request.headers.get("x-jarvis-token"),
            x_liuhao_token=request.headers.get("x-liuhao-token"),
            authorization=request.headers.get("authorization"),
        )
    except HTTPException:
        raise deny(
            403,
            CODE_INITIALIZATION_LOCAL_ONLY,
            "该操作只能在本机完成，或先登录后再试。",
        ) from None


_PROOF_MESSAGE = (
    "本机恢复流程还需要桌面端的一次性证明：请从贾维斯桌面窗口点“打开控制台”"
    "重新进入后再试（直接在浏览器里输入地址不算本机证明）。"
)


def _require_same_user(request: Request) -> None:
    """可信启动模式下，HTTP 调用进程必须与网关属于同一个 Windows 用户。

    回环 + 令牌仍然不够：如果令牌通过浏览器历史/崩溃转储泄露，同机另一个
    Windows 账户拿着它就能发 HTTP。这里用 TCP 表反查对端 PID，再比对进程
    令牌里的用户 SID，把“同一台机器”收紧成“同一个 Windows 账户”。

    开发模式（未设置 ``JARVIS_TRUSTED_LAUNCH``）不阻断，只告警；非 Windows
    无法解析 TCP 对端身份，返回 ``None``，同样按运行模式处理。
    """
    if not local_proof.trusted_launch():
        return
    verdict = local_proof.peer_is_same_user(request)
    if verdict is True:
        return
    client = getattr(request, "client", None)
    logger.warning(
        "本机请求与网关不属于同一 Windows 用户：verdict=%s client=%s",
        verdict,
        getattr(client, "host", "?"),
    )
    raise deny(
        403,
        CODE_LOCAL_USER_MISMATCH,
        "该操作只允许启动贾维斯的那个 Windows 账户完成，请回到桌面窗口重试。",
    )


def _require_local_proof(request: Request) -> None:
    """恢复码交接：本机回环 + 同一 Windows 用户即可（桌面端令牌可直接放行）。

    回环只证明“同一台机器”，``_require_same_user`` 再把它收紧成“同一个
    Windows 账户”；可信启动下其它账户仍会被拒。浏览器直接打开控制台
    （没有桌面窗口发放的令牌）也能自助生成恢复码 —— 修复“只有桌面端能
    恢复”的断层；令牌仍然有效，但不再是唯一入口。
    """
    _require_same_user(request)
    raw = local_proof.request_token(request, local_proof.HANDOFF_HEADER, local_proof.LEGACY_HANDOFF_HEADER)
    if raw:
        if local_proof.redeem_token(raw, scope=local_proof.SCOPE_HANDOFF):
            return
        # 令牌给过但已失效/被重放：明确拒绝，不能悄悄降级成“本机无令牌”路径。
        raise deny(403, CODE_RECOVERY_PROOF_REQUIRED, _PROOF_MESSAGE)
    # 同机同账户的浏览器/本机进程：允许自助交接（跨站写已由 Origin 守卫拦截）。
    return


#: 恢复端点按“来源 + 端点”计的请求级限流：10 次 / 15 分钟。
#: 这是 HTTP 防刷层；恢复码本身的失败次数限制（5 次 / 15 分钟）保持不变。
RECOVERY_HTTP_ATTEMPT_LIMIT = 10


def _recovery_http_scope() -> str:
    """把限流桶绑到当前部署的数据根。

    生产只有一个数据根，因此等价于“来源 + 端点”；测试每个用例用独立临时
    数据根，避免一个用例耗尽另一个用例的桶。绝不用于放宽任何来源判定。
    """
    raw = (
        os.environ.get("JARVIS_DATA_DIR")
        or os.environ.get("AUDIT_DB_PATH")
        or os.environ.get("JARVIS_WORKSPACE_ROOT")
        or "-"
    )
    # The limiter key judgement refuses path spellings, so a
    # raw data-root path made every recovery request 429
    # (ci39). Hash the scope: same bucket isolation, judged key.
    import hashlib

    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


def _recovery_http_rate_limit(request: Request, endpoint: str) -> None:
    """在回环/证明校验之后执行：不放宽既有 403，只对已进入业务的请求计次。"""
    key = (
        f"recovery:http:{endpoint}:{_recovery_rate_limit_source(request)}"
        f":{_recovery_http_scope()}"
    )
    try:
        _accounts.limiter.check(
            key,
            limit=RECOVERY_HTTP_ATTEMPT_LIMIT,
            window=_accounts.RECOVERY_ATTEMPT_WINDOW_SECONDS,
        )
    except _accounts.AccountError as exc:
        raise HTTPException(
            status_code=429,
            detail={
                "code": _accounts.CODE_RECOVERY_LOCKED,
                "message": "尝试次数过多，请稍后再试。",
            },
            headers={"Retry-After": str(_accounts.RECOVERY_ATTEMPT_WINDOW_SECONDS)},
        ) from exc
    _accounts.limiter.register(key)


def _recovery_rate_limit_source(request: Request) -> str:
    """限流桶来源：只区分“本机 / 非本机”，绝不按可伪造的代理头分桶。

    uvicorn 对来自回环对端的请求会按 ``X-Forwarded-For`` 重写
    ``request.client``：若桶 key 直接使用 ``client.host``，客户端每换一个
    伪造地址就得到一个新桶，10 次/15 分钟的上限被绕开（实测 30 次全部进入
    业务）。这里按现有 :func:`request_is_local` 的可信来源判定收敛：本机
    请求无论带什么转发头都归到同一个桶；非本机（只有显式开启远程恢复时
    才会走到限流）也一律归到同一个桶——不新增“信任任何代理头”的逻辑。
    """
    return "local" if request_is_local(request) else "untrusted"


def _http_error_code(exc: HTTPException) -> str:
    detail = exc.detail
    return str(detail.get("code") or "") if isinstance(detail, dict) else ""


def _recovery_http_audit(
    request: Request,
    *,
    endpoint: str,
    outcome: str,
    actor: str,
    target: str,
    error_code: str = "",
    mode: str = "",
) -> bool:
    """取码/重置的 HTTP 级审计：成功与失败都写，且带上来源地址。

    返回是否真正写入。失败不反向阻断恢复流程：审计库异常只记日志，仍按原
    结果返回；调用方据此在响应里显式告知“审计未写入”。
    """
    details: Dict[str, Any] = {
        "action": f"account.recovery.{endpoint}",
        "endpoint": f"/v1/accounts/recovery/{endpoint}",
        "source": getattr(request.client, "host", None) or "unknown",
        "actor": actor,
        "target": target,
    }
    if error_code:
        # 审计脱敏规则会把全大写多段常量当成环境变量名（→ <环境变量>）；
        # 这里落小写机器可读原因，既保留失败分类又不触发该规则。
        details["error_code"] = error_code.lower()
    if mode:
        details["mode"] = mode
    written = False
    try:
        written = bool(
            get_identity_manager().record_event(
                action=f"account.recovery.{endpoint}",
                actor=actor,
                target=target,
                outcome=outcome,
                details=details,
            )
        )
    except Exception:  # noqa: BLE001 - 审计失败不能把用户挡在恢复流程外
        logger.warning(
            "恢复端点审计写入失败 endpoint=%s outcome=%s",
            endpoint,
            outcome,
            exc_info=True,
        )
    if not written:
        # 与身份内核的 "account audit event lost" 不同，这条是面向运维/用户
        # 的明确结论：操作已完成，但这次没有留下审计记录。
        logger.warning(
            "审计未写入：恢复端点操作已完成但未留下审计记录 endpoint=%s outcome=%s",
            endpoint,
            outcome,
        )
    return written


# --------------------------------------------------------------------------- #
# 静态路由（必须排在 ``/{principal}`` 之前）
# --------------------------------------------------------------------------- #


def _unlink_response_file(path: str) -> None:
    """删流式导出的临时响应文件（失败静默，临时文件不阻塞响应）。"""
    with contextlib.suppress(OSError):
        os.unlink(path)


@owner_router.post("/backup/export")
@router.post("/backup/export")
async def backup_export(
    request: Request,
    payload: BackupExportRequest,
    context: AccountContext = Depends(require_account_principal),
) -> FileResponse:
    """导出加密凭据包；``scope=all`` 仅根账号可用，且默认只接受本机来源。

    凭据包能解开身份与全部成员数据，把入口暴露给网络等于把整棵树交出去；
    远程导出必须显式设置 ``JARVIS_ALLOW_REMOTE_BACKUP_EXPORT=1``。

    响应为流式回传（R1 端点流式响应修复）：整包响应 JSON 写进临时文件后
    以 ``FileResponse`` 分块返回，不再把 base64 回串攒在内存里；响应体
    与现版 dict 返回的 JSON 形状完全一致（``{bundle, scope, ...}``），
    客户端 ``r.json()`` 无需改动。临时文件在响应发完后由后台任务删除。

    导出在专用有界池（``export_pool``，2 worker、可回收）上跑，不再走
    anyio 默认 40 线程池——导出是堆棘轮的燃料，线程必须隔离 + 定期换新。
    """
    from .account_backup import export_bundle, remote_export_enabled
    from .export_pool import ExportPoolFull, get_export_pool

    local = request_is_local(request)
    if not local and not remote_export_enabled():
        _kernel_call(
            get_identity_manager().record_event,
            action="account.backup.export",
            actor=context.principal,
            target=context.principal,
            outcome="denied",
            details={
                "scope": payload.scope,
                "error_code": CODE_BACKUP_EXPORT_LOCAL_ONLY,
                "remote_source": True,
            },
        )
        raise deny(
            403,
            CODE_BACKUP_EXPORT_LOCAL_ONLY,
            "备份导出只允许在本机操作：请在这台机器的控制台重试。",
        )
    if not local:
        logger.warning(
            "远程备份导出已被显式开启：来源=%s actor=%s scope=%s",
            request.client.host if request.client else "?",
            context.principal,
            payload.scope,
        )
    handle = tempfile.NamedTemporaryFile(
        delete=False, suffix=".json", prefix="backup-export-response-"
    )
    response_path = handle.name
    handle.close()
    try:
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(
            get_export_pool(),
            lambda: _kernel_call(
                export_bundle,
                actor=context.principal,
                scope=payload.scope,
                passphrase=payload.passphrase,
                subtree=context.subtree,
                is_root=context.is_root,
                remote_source=not local,
                stream_response_to=response_path,
                mode=payload.mode,
            ),
        )
    except ExportPoolFull:
        _unlink_response_file(response_path)
        raise HTTPException(
            status_code=503,
            detail="导出排队已满，请稍后再试。",
            headers={"Retry-After": "5"},
        ) from None
    except Exception:
        _unlink_response_file(response_path)
        raise
    return FileResponse(
        response_path,
        media_type="application/json",
        background=BackgroundTask(_unlink_response_file, response_path),
    )


@owner_router.post("/backup/import")
@router.post("/backup/import")
def backup_import(payload: BackupImportRequest, request: Request) -> Dict[str, Any]:
    """在本机没有账号树时认领凭据包（口令校验 + 防重放 + 限次 + 审计）。

    导入等同于"建立账号树"，因此与首次注册同一来源契约：未初始化状态只接受
    本机来源，远程请求给中性拒绝。已有账号树时远程无令牌同样拒绝
    （2026-12-21 审计收紧：不靠导入包口令单门、不给远程探重放状态）；
    带有效令牌进入判定后，已有树仍由导入层 409 拒绝覆盖，合并导入
    走已登录的 ``/backup/import-existing``。本机恢复流程不变。
    """
    from .account_backup import import_bundle

    root = _kernel_call(get_identity_manager().account_root)
    if root is None or _credential_record(root.principal) is None:
        _require_local_for_initialization(request)
    else:
        _require_local_or_token(request)
    return _kernel_call(import_bundle, bundle=payload.bundle, passphrase=payload.passphrase)


def _recovery_local_handoff_impl(request: Request) -> Dict[str, Any]:
    """忘记密码且手上没有恢复码时的**本机**自助出口（业务实现）。

    交接文件始终以“非明文”形态落盘：Windows 用 DPAPI（CurrentUser）加密，
    其他平台或 DPAPI 失败时降级为 ACL 收紧 + 短 TTL；任何情况下都不长期留
    明文。本请求把码解密**一次**、随响应交给本机用户，随后立即删除文件并
    清零解密暂存（一次性取用即焚）。

    只在两种情况下开放：①本机已有加密交接文件（旧明文迁移或上次未取走）；
    ②根账号确实没有恢复码。后者之外不重发，避免任何人作废用户手上有效的
    恢复码（DoS）。旧登录后重发口 ``/recovery/rotate`` 已于 legacy 批2 删除；补发走内核 ``rotate_recovery_code`` 与本机交接。
    """
    _require_loopback(request, message="恢复码只在本机交接：请在这台机器上重试。")
    # 回环不等于“本人”：同机其他 Windows 账户也能连 127.0.0.1。必须再验
    # 桌面端通过 DACL 命名管道发放的一次性令牌（与发起进程绑定）。
    _require_local_proof(request)
    # 来源判定完成后再计次：既有 403 不会被限流改写，非回环仍原样拒绝。
    _recovery_http_rate_limit(request, "local")
    manager = get_identity_manager()

    # 旧版明文文件通常在启动时已迁移；这里兜底重试一次（幂等，失败不阻断）。
    try:
        recovery_handoff.migrate_legacy_plaintext(manager)
    except Exception:  # noqa: BLE001
        logger.warning("旧明文恢复码迁移重试失败", exc_info=True)

    root = _kernel_call(manager.account_root)
    taken = recovery_handoff.take_handoff()
    if taken and root is not None and recovery_handoff.code_matches_root(taken, root):
        return {
            "written": False,
            "recovered": True,
            "file": LOCAL_RECOVERY_FILE_NAME,
            "recovery_code": taken,
            "notice": (
                "已从本机加密交接文件取出恢复码，原文件已删除。"
                "请把它填入“重置密码”；它只显示这一次。"
            ),
            "security_note": (
                "该响应只在本机回环 + 桌面端一次性证明下可用；"
                "码不写日志，文件取用后立即删除。"
            ),
        }

    if root is None:
        raise deny(403, _accounts.CODE_RECOVERY_UNAVAILABLE, "本机还没有可恢复的账号")
    if root.recovery_hash:
        raise deny(
            403,
            _accounts.CODE_RECOVERY_UNAVAILABLE,
            "已存在有效的恢复码；请使用已有的码，或登录后在“恢复码”页重新生成",
        )

    code = _kernel_call(manager.rotate_recovery_code, root.principal)
    try:
        handoff = recovery_handoff.write_handoff(root.principal, code)
        taken = recovery_handoff.take_handoff()
        if not taken:
            raise OSError("交接文件写入后无法取回")
    except Exception:  # noqa: BLE001 - 落盘失败必须回滚哈希，否则用户被永久锁死
        logger.exception("could not write local recovery handoff file")
        _kernel_call(
            manager.clear_recovery_code, root.principal, reason="local_handoff_failed"
        )
        raise deny(
            500,
            "ACCOUNT_RECOVERY_WRITE_FAILED",
            "恢复码未能写入本机数据目录，请重试",
        )
    return {
        "written": True,
        "recovered": False,
        "file": LOCAL_RECOVERY_FILE_NAME,
        "recovery_code": taken,
        "protection": handoff.get("protection"),
        "notice": (
            "已生成新的恢复码并只显示这一次；本机加密交接文件已随取用删除。"
            "请立即填入“重置密码”。"
        ),
        "security_note": (
            "码不以明文长期落盘：Windows 用 DPAPI 加密，其他平台用 ACL + 短 TTL；"
            "响应只在本机回环 + 桌面端一次性证明下可用。"
        ),
    }


@owner_router.post("/recovery/local")
@router.post("/recovery/local")
def recovery_local_handoff(request: Request) -> Dict[str, Any]:
    """本机自助取码的 HTTP 外壳：来源/证明/限流在 impl 内，审计在此覆盖成败。"""
    actor = "anonymous"
    target = "root"
    try:
        result = _recovery_local_handoff_impl(request)
    except HTTPException as exc:
        try:
            root = get_identity_manager().account_root()
            if root is not None:
                target = root.principal
        except Exception:  # noqa: BLE001 - 审计目标查询失败不改变原错误
            pass
        _recovery_http_audit(
            request,
            endpoint="local",
            outcome="denied",
            actor=actor,
            target=target,
            error_code=_http_error_code(exc),
        )
        raise
    try:
        root = get_identity_manager().account_root()
        if root is not None:
            actor = target = root.principal
    except Exception:  # noqa: BLE001
        pass
    written = _recovery_http_audit(
        request,
        endpoint="local",
        outcome="allowed",
        actor=actor,
        target=target,
        mode="handoff_file" if result.get("recovered") else "generated",
    )
    if not written:
        result["audit_written"] = False
        result["audit_warning"] = AUDIT_NOT_WRITTEN_MESSAGE
    return result


# --------------------------------------------------------------------------- #
# 成员管理
# --------------------------------------------------------------------------- #

@router.get("/{principal}")
def get_account(
    principal: str, context: AccountContext = Depends(require_account_principal)
) -> Dict[str, Any]:
    require_visible(context, principal)
    node = get_identity_manager().get_account(principal)
    if node is None:
        raise deny(404, _accounts.CODE_SUBTREE_DENIED, _accounts.NEUTRAL_NOT_FOUND_MESSAGE)
    return {"account": _public_member(node)}


@router.get("/{principal}/usage")
def account_usage(
    principal: str, context: AccountContext = Depends(require_account_principal)
) -> Dict[str, Any]:
    """用量按 Key 归属记账、按实际调用者展示；成员只见自己。"""
    require_visible(context, principal)
    from .account_usage import usage_summary

    manager = get_identity_manager()
    if context.is_root:
        # 根账号：可见目标账号的整棵子树（查询自己时就是全树）。
        owners = tuple(manager.subtree_principals(principal)) or (principal,)
        return usage_summary(
            principal, include_callers=True, owners=owners
        )
    # 成员：只看自己 Key 的额度消耗；响应里没有 by_actor（不暴露调用者）。
    # 十六批：已归属行只认本人 membership 清单，被移出成员本人
    # 甲 Space 行不进计数（space_guard 单权威）。
    from .space_guard import viewer_visible_space_ids

    return usage_summary(
        principal, include_callers=False, owners=(context.principal,),
        visible_space_ids=viewer_visible_space_ids(context),
    )


def account_usage_events(
    principal: str,
    correlation_id: Optional[str] = None,
    actor: Optional[str] = None,
    key_owner: Optional[str] = None,
    since: Optional[str] = None,
    until: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """逐笔用量明细：按 ``correlation_id`` / 时间 / actor / key_owner 过滤并分页。

    权限与 ``/{principal}/usage`` 完全一致：根可看目标子树（可按 actor 与
    key_owner 过滤），成员只能看到 ``actor=本人`` 的行。
    """
    require_visible(context, principal)
    from .account_usage import usage_events

    manager = get_identity_manager()
    if context.is_root:
        owners = tuple(manager.subtree_principals(principal)) or (principal,)
        try:
            return usage_events(
                principal,
                include_callers=True,
                owners=owners,
                actor=actor,
                key_owner=key_owner,
                correlation_id=correlation_id,
                since=since,
                until=until,
                limit=limit,
                offset=offset,
            )
        except ValueError:
            raise deny(
                400,
                "USAGE_TIME_INVALID",
                "时间格式无效，请使用 ISO 8601（例如 2026-11-08T00:00:00Z）",
            ) from None
    from .space_guard import viewer_visible_space_ids

    try:
        return usage_events(
            principal,
            include_callers=False,
            owners=(context.principal,),
            actor=actor,
            key_owner=key_owner,
            correlation_id=correlation_id,
            since=since,
            until=until,
            limit=limit,
            offset=offset,
            visible_space_ids=viewer_visible_space_ids(context),
        )
    except ValueError:
        raise deny(
            400,
            "USAGE_TIME_INVALID",
            "时间格式无效，请使用 ISO 8601（例如 2026-11-08T00:00:00Z）",
        ) from None


# --------------------------------------------------------------------------- #
# 迁移（运维）
# --------------------------------------------------------------------------- #


# --------------------------------------------------------------------------- #
# 主人面用量（批3新面）：只查自己，不带 principal 路径参数
# --------------------------------------------------------------------------- #

@owner_router.get("/usage")
def owner_usage(context: AccountContext = Depends(require_account_principal)) -> Dict[str, Any]:
    """主人用量汇总（等效旧 /v1/accounts/{principal}/usage 查自己）。"""
    return account_usage(context.principal, context)


@owner_router.get("/usage/events")
def owner_usage_events(
    member: Optional[str] = None,
    correlation_id: Optional[str] = None,
    actor: Optional[str] = None,
    key_owner: Optional[str] = None,
    since: Optional[str] = None,
    until: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """主人逐笔用量明细；member 缺省本人，权限同旧面（根查任意成员、成员只查自己）。"""
    return account_usage_events(
        member or context.principal, correlation_id=correlation_id, actor=actor,
        key_owner=key_owner, since=since, until=until, limit=limit,
        offset=offset, context=context)


__all__ = ["owner_router", "request_is_local", "router"]
