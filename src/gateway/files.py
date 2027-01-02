"""工作区文件面 —— 按账号空间分区（浏览/读取/下载 + 上传）。

为什么要有这个模块
------------------
内核审计把 "Files" 列为产品缺口：员工通过 ``file_write`` 把产物写进工作区，
但人类没有浏览入口。这里补齐浏览/读取；0.4.6（C 组，5-5）补了上传接口
（``POST /v1/files/upload``），因为工作区此前只有列表/读，人没法直接把
文件放进自己的工作区。上传只写进**自己的账号空间**（根默认写公共区），
不开放改/删他人文件。

Space 分区（company_space，一 Space 一文件区）
----------------------------------------------
隔离单位已从账号树升级为 ``space_id``（见 ``file_space.py``）：

* ``spaces/<space_id>/shared/...`` Space 共享区：成员读写、viewer
  只读、非成员猜 ID 一律中性 404。公共区按 Space 隔离。
* ``spaces/<space_id>/accounts/<owner>/...`` 员工私有区：本人读写，
  同 Space 其他成员也拒（私有 vs 共享分明），根子树只读。
* 调用者属哪些 Space 由服务端 membership/员工归属推导，客户端
  ``space_id`` 只作选择提示并先验 membership，不靠自报。
* 旧 ``accounts/<owner>`` 非破坏迁移（复制 + ``file_space_map``
  映射，旧路径保留兼容读）；无 Space 数据时保持下方旧口径不变。

账号分区（``docs/account-hierarchy.md`` §3.5，旧路径兼容）
----------------------------------------------------------
物理约定：``<workspace>/accounts/<owner>/<relative>`` 是账号私有空间。

* **成员**：逻辑根恒为 ``accounts/<自己>``；不管传什么 ``account`` 参数，
  都只能落在自己的空间。跨账号路径一律 404（与"不存在"不可区分）。
* **根账号**：默认浏览工作区根（公共区 + ``accounts`` 目录），也可用
  ``account=<子树内成员>`` 只读浏览该成员空间；子树外 → 404。
* 旧公共区（工作区根下、不含 owner 前缀的文件）只对根可见；成员看不到，
  这是"跨账号读一律 404"的必要代价，宁可少看，不可越权。

硬约束
------
* 写入口：上传（``POST /upload``，只写自己的账号空间）、新建文件夹
  （``POST /mkdir``）、重命名（``PATCH /rename``）、原地保存
  （``PUT /content``，只改既有文本文件，乐观并发防覆盖，Space 门与
  上传/改名同一口径）；删除不走直接删，
  只走审批（``DELETE`` 建待办 → 批复 → ``POST /deletions/.../execute``
  移进回收站，可恢复）。改/删他人的文件一律不允许。
* 跨账号/未授权空间一律 404 中性错误（不区分"越权"与"不存在"，避免成为
  探测面）。判定口径：
  - 从**账号空间**（``self``/``subtree``）里用 ``..`` 逃逸 = 跨账号尝试 → 404；
  - 从工作区根（``all``）逃逸到工作区外 = 非法路径 → 400。
* 所有路径经 ``resolve_in_workspace(path, root=物理根)`` 收敛。
* 读失败（不存在 / 二进制 / 过大）返回诚实状态码，不伪装成空目录。
"""

from __future__ import annotations

import asyncio
import concurrent.futures
import json
import logging
import os
import re
import shutil
import threading
import time
import uuid
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, StrictBool

from ..common.atomic_write import (
    StorageWriteError,
    atomic_write_bytes,
    atomic_write_text,
    read_bounded_bytes,
)
from ..common.excerpt_value import excerpt_text as _excerpt_text
from ..common.restore_value import clean_trash_record as _clean_trash_record
from ..common.trash_value import (
    judged_confirm as _judged_confirm,
    judged_stored_name as _judged_stored_name,
    judged_trash_area as _judged_trash_area,
)
from ..common.query_text import contains_folded, find_folded, fold_query
from ..common.search_value import search_limit, search_tags_clean
from ..company_space.roles import SPACE_ADMIN_ROLES
from ..kernels.identity import _accounts
from . import file_space
from .account_context import AccountContext, deny, require_account_principal
from .decision_approval import create_decision_approval, decision_status
from .idempotency import idempotent_response
from ..common.policy_value import DOT_SEGMENTS, EMPTY_DOT_SEGMENTS, EMPTY_OR_DOT_SEGMENTS

router = APIRouter(prefix="/v1/files", tags=["files"])

logger = logging.getLogger(__name__)

# Async upload endpoints (files upload + tus PATCH) must not run
# route/membership DB reads, upload scan, atomic write/fsync or
# the tus per-upload threading lock on the gateway loop: one slow
# disk stalled every other request (probe heartbeat gap >1s).
# Bounded admission on a dedicated pool shared by both upload
# faces; full fails fast 503 retryable before touching disk, and
# the slot is released only when the worker thread truly ends
# (cancel of the awaiting request cannot free it early, so a
# cancelled upload cannot double-write past the cap).
_FILE_BLOCKING_LOCK = threading.Lock()
_FILE_BLOCKING_INFLIGHT = 0
_FILE_BLOCKING_POOL: concurrent.futures.ThreadPoolExecutor | None = None


def _max_file_blocking_in_flight() -> int:
    raw = (os.environ.get("JARVIS_FILE_MAX_BLOCKING_IN_FLIGHT")
           or "").strip()
    try:
        value = int(raw) if raw else 8
    except ValueError:
        value = 8
    return max(1, min(64, value))


async def _run_file_blocking(fn):
    global _FILE_BLOCKING_INFLIGHT, _FILE_BLOCKING_POOL
    with _FILE_BLOCKING_LOCK:
        if _max_file_blocking_in_flight() <= _FILE_BLOCKING_INFLIGHT:
            raise HTTPException(status_code=503, detail={
                "code": "file_write_busy", "retryable": True,
                "message": "文件写入繁忙，稍后再试。"})
        if _FILE_BLOCKING_POOL is None:
            _FILE_BLOCKING_POOL = \
                concurrent.futures.ThreadPoolExecutor(
                    max_workers=64,
                    thread_name_prefix="jarvis-file-blocking")
        _FILE_BLOCKING_INFLIGHT += 1
        pool = _FILE_BLOCKING_POOL

    def _release(_future):
        global _FILE_BLOCKING_INFLIGHT
        with _FILE_BLOCKING_LOCK:
            _FILE_BLOCKING_INFLIGHT = max(
                0, _FILE_BLOCKING_INFLIGHT - 1)

    future = pool.submit(fn)
    future.add_done_callback(_release)
    return await asyncio.wrap_future(future)

# 单次读取上限：控制台/审计员读取文件内容，绝不能把超大文件拖进内存。
_MAX_READ_BYTES = 5_000_000

# 单次下载上限：下载是流式回传（不进内存），上限只防把超大文件当附件拖走。
_MAX_DOWNLOAD_BYTES = 200_000_000

# 单次搜索读内容的文件上限：内容搜索只读 1MB 以下的文本文件，
# 再大的不读（不编"无命中"，也不把大文件拖进内存）。
_MAX_CONTENT_SEARCH_BYTES = 1_000_000

#: 列表页不展示的运行期存储文件（数据库与其临时文件）：搜索同样不返回，
#: 与列表口径一致，不让用户在搜索里翻到数据库文件。上传/预览/下载/
#: 改名/删除对这类文件本就全区拒绝（产品已判定它不是用户文件），
#: 列表全区过滤只是补齐同一口径，不在 Space 区留点开即 404 的死条目。
_STORAGE_ARTIFACT_RE = re.compile(
    r"(?:\.db|\.sqlite|\.sqlite3)(?:-shm|-wal|-journal)?$", re.IGNORECASE)

#: 工作区根一级的内部状态/密钥文件名：运行期 store（``workspace=True``）
#: 把员工名册/预算/自动挑选/纠正规则/规划状态等写在工作区根，密钥与
#: 受保护配置名与 ``src/security/protected_paths.py`` 清单同口径。
#: 只在根一级过滤：同名文件出现在 Space 共享/私有区、旧账号区或公共区
#: 子目录时是用户/Bot 自放内容（上传/预览本就允许），过滤即误杀；
#: 旧账号区与 Space 私有区迁移回退合并列举，只滤一处还会同文件两路径
#: 一隐一显。``jarvis_*`` 含改名前 ``liuhao_*`` 旧名，匹配时剥前导点
#: （隐藏旧默认 ``.jarvis_employees.json`` 等同名处理）。
_INTERNAL_ROOT_NAMES = frozenset({
    # 运行期状态（workspace=True 落工作区根）
    "jarvis_employees.json", "liuhao_employees.json",
    "jarvis_employee_budgets.json", "liuhao_employee_budgets.json",
    "jarvis_auto_pick_settings.json", "liuhao_auto_pick_settings.json",
    "jarvis_correction_rules.json", "liuhao_correction_rules.json",
    "planner_state.json",
    # 密钥/受保护配置（protected_paths / host_command / backup 同口径）
    "audit_chain.key", "auth_secrets.json", "master.key", "master.kek",
    "integrity.key", "model_config.key", "authority_mode.json",
    "host_command_confirm.json", "host_command_allowlist.json",
    "models.json",
})


def _is_internal_root_name(name: str) -> bool:
    return name.lstrip(".").lower() in _INTERNAL_ROOT_NAMES


def _trash_root() -> str:
    """删文件备份（回收站）根目录：数据根下 ``file_trash``。

    没配数据根时落工作区 ``.data/file_trash``（与工作区文件分开，
    不进列表/搜索）。备份只是一次"移动"，不是删除，恢复就是移回去。
    """
    from src.common.data_paths import data_root

    root = data_root()
    if root is not None:
        return str(root / "file_trash")
    return os.path.join(_workspace_root(), ".data", "file_trash")


_BACKUP_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


def _valid_backup_id(backup_id: str) -> bool:
    return isinstance(backup_id, str) and bool(
        _BACKUP_ID_RE.match(backup_id))


def _trash_record_path(backup_id: str) -> str:
    return os.path.join(_trash_root(), backup_id, "backup.json")


def _read_trash_record(backup_id: str) -> Optional[Dict[str, Any]]:
    if not _valid_backup_id(backup_id):
        return None
    path = _trash_record_path(backup_id)
    if not os.path.isfile(path):
        return None
    try:
        if os.path.getsize(path) > 65536:
            return None
        with open(path, "r", encoding="utf-8") as handle:
            record = json.load(handle)
    except (OSError, ValueError, RecursionError):
        return None
    # 读面清洗（restore-check-b）：容器字段绝不 repr 骑行进
    # 可见性判定/列表回显/恢复路径。backup_id 以目录名为准，
    # 记录内伪造 id 绝不回显成另一条目（trash-check）。
    cleaned = _clean_trash_record(record)
    if cleaned is not None:
        cleaned["backup_id"] = backup_id
    return cleaned


def _find_trash_by_approval(approval_id: str) -> Optional[Dict[str, Any]]:
    """按审批找已执行的删除备份（执行接口幂等：批了两次也不删两次）。"""
    if not isinstance(approval_id, str) or not approval_id.strip():
        return None
    root = _trash_root()
    if not os.path.isdir(root):
        return None
    for name in sorted(os.listdir(root)):
        if os.path.islink(os.path.join(root, name)):
            continue
        record = _read_trash_record(name)
        if record and record.get("approval_id") == approval_id:
            return record
    return None


def _content_snippet(abs_path: str, needle: str) -> Optional[str]:
    """在文本文件里找关键词，返回带上下文的片段；不是文本/过大返回 None。"""
    try:
        size = os.path.getsize(abs_path)
    except OSError:
        return None
    if size > _MAX_CONTENT_SEARCH_BYTES:
        return None
    try:
        raw = read_bounded_bytes(abs_path, _MAX_CONTENT_SEARCH_BYTES)
    except OSError:
        return None
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None
    span = find_folded(text, needle)
    if span is None:
        return None
    index, match_end = span
    start = max(0, index - 40)
    end = min(len(text), match_end + 80)
    snippet = text[start:end].replace("\n", " ").replace("\r", " ")
    return ("…" if start > 0 else "") + snippet + ("…" if end < len(text) else "")


def _write_not_in_subtree(context: AccountContext, mode: str) -> None:
    """写入口禁区：根账号浏览成员空间（subtree）时只读，不能改别人的文件。

    与上传接口同一口径（见 ``upload_file``）；已批准的删除执行/恢复
    不走这里 —— 审批本身就是授权，执行时只校验审批结论与归属。
    """
    if mode == "subtree":
        raise HTTPException(
            status_code=403,
            detail="不能改别人的账号空间里的文件（subtree 视角只读）",
        )


# 单次上传上限 10MB：工作区文件以文档为主；再大请走企业知识库上传。
_MAX_UPLOAD_BYTES = 10_000_000

#: 拒绝直接落盘的可执行后缀（工作区不是程序安装位置）。
_BLOCKED_UPLOAD_SUFFIXES = frozenset(
    {".exe", ".bat", ".cmd", ".ps1", ".sh", ".dll", ".scr", ".msi", ".com"}
)

#: Windows 保留名/非法字符判定唯一权威 src/common/filename_value.py。


def _assert_safe_new_name(name: str, *, file: bool = True) -> None:
    """新建名单一权威：upload/tus/rename/mkdir 共用同一判定。

    此前只有 upload/save/tus 拒可执行后缀，rename 能把 a.txt 改成
    a.exe 绕过；尾点名 evil.exe. 在 Windows 落盘被剥成 evil.exe，
    后缀判定（splitext 得 "."）看不见；CON/NUL 保留名与冒号 ADS
    各面都能建，Windows 真机必炸。判定：先剥尾点/尾空格看真后缀
    ——可执行/存储工件 415；保留名/非法字符/控制字符/尾点尾空格
    本身/单分量超 255 字节 422。目录名不查可执行后缀（文件夹叫
    run.sh 不是可执行文件），其余同口径。
    """
    from src.common.filename_value import single_component_name
    from src.common.sanitize_value import judged_text

    text = judged_text(name)
    if text is None:
        raise HTTPException(
            status_code=422,
            detail="这个名字在 Windows 上不能用（保留名/非法字符/"
                   "尾点尾空格/过长），请换一个名字",
        )
    stripped = text.rstrip(" .")
    if file is not False:
        suffix = os.path.splitext(stripped)[1].lower()
        if suffix in _BLOCKED_UPLOAD_SUFFIXES or \
                _STORAGE_ARTIFACT_RE.search(stripped):
            raise HTTPException(
                status_code=415,
                detail=f"不接受 {suffix or '这类'} 可执行/系统文件"
                       "在工作区新建或改名",
            )
    if single_component_name(text) is None:
        raise HTTPException(
            status_code=422,
            detail="这个名字在 Windows 上不能用（保留名/非法字符/"
                   "尾点尾空格/过长），请换一个名字",
        )


def _assert_safe_new_dir_path(rel: str) -> None:
    """新建目录路径逐分量过新建名判定（目录口径）。"""
    from src.common.sanitize_value import judged_text

    for part in (judged_text(rel) or "").replace("\\", "/").split("/"):
        if part not in EMPTY_DOT_SEGMENTS:
            _assert_safe_new_name(part, file=False)


def _neutral_not_found() -> HTTPException:
    """跨账号/越界统一成 404：不给"存在但你不能看"这种可枚举信号。"""
    return deny(
        404, _accounts.CODE_SUBTREE_DENIED, _accounts.NEUTRAL_NOT_FOUND_MESSAGE
    )


def _normalise_rel_path(path: str) -> str:
    from src.common.sanitize_value import judged_text

    text = judged_text(path)
    if text is None:
        raise _neutral_not_found()
    return text.replace("\\", "/").strip().strip("/")


def _safe_owner(name: Optional[str]) -> Optional[str]:
    """账号目录名：拒绝分隔符与 ``..``，避免用账号名做路径逃逸。"""
    from src.common.file_value import judged_principal
    from src.common.sanitize_value import judged_text

    if judged_text(name) is None:
        raise _neutral_not_found()
    if not (name or "").strip():
        return None
    text = judged_principal(name)
    if text is None:
        raise _neutral_not_found()
    return text


def _workspace_root() -> str:
    from src.ai.workspace import workspace_root

    return workspace_root()


def _account_space(context: AccountContext, account: Optional[str]) -> tuple[str, str, str]:
    """把请求视角收敛成 ``(物理根, 账号, 读取模式)``。

    模式仅供响应标记：``self``（自己的空间）、``subtree``（根只读浏览某成员）、
    ``all``（根默认的公共区 + 账号目录）。
    """
    root = _workspace_root()
    target = _safe_owner(account)
    if target and target != context.principal:
        # 只有根可以浏览别人；成员（含 standalone）一律 404。
        if not context.is_root or not context.can_read(target):
            raise _neutral_not_found()
    if target:
        return (
            os.path.join(root, "accounts", target),
            target,
            "self" if target == context.principal else "subtree",
        )
    if context.is_member:
        return os.path.join(root, "accounts", context.principal), context.principal, "self"
    return root, "", "all"


def _invalid_path() -> HTTPException:
    """路径逃逸（``..``/绝对路径）：非法请求，与账号越权分开。"""
    return HTTPException(status_code=400, detail="路径越界，拒绝访问")


def _resolve(
    path: str,
    physical_root: str,
    *,
    within_account: bool,
    context: Optional[AccountContext] = None,
    mode: str = "self",
) -> str:
    """把相对路径解析到指定账号空间。

    从账号空间里逃逸（``../other-account/...``）就是跨账号尝试：给 404，且
    文案与"不存在"一致；从工作区根逃逸到工作区外是非法请求：给 400。
    根视角（``mode="all"``）再查解析后真实路径：公共区符号链接指向
    子树外账号空间或运行期 ``.data`` 一律 404（词法路径检查看不见链接）。
    """
    from src.ai.workspace import WorkspaceViolation
    from src.common.path_guard import resolve_guarded

    try:
        resolved = resolve_guarded(path, physical_root)
    except WorkspaceViolation:
        raise _neutral_not_found() if within_account else _invalid_path()
    if mode == "all" and context is not None:
        rel_real = os.path.relpath(
            resolved, os.path.realpath(_workspace_root())
        ).replace(os.sep, "/")
        parts = rel_real.split("/")
        if parts[0] == ".data":
            raise _neutral_not_found()
        if len(parts) >= 2 and parts[0] == "accounts" and not context.can_read(parts[1]):
            raise _neutral_not_found()
        if len(parts) >= 2 and parts[0] == "spaces":
            # 公共区符号链接指向他人 Space 文件区同样 404：先验
            # membership，私有区再验 owner（同 Space 成员也不行）。
            if file_space.context_space_role(context, parts[1]) is None:
                raise _neutral_not_found()
            if (len(parts) >= 4 and parts[2] == "accounts"
                    and parts[3] != context.principal
                    and not context.can_read(parts[3])):
                raise _neutral_not_found()
    return resolved


def _scope_block(account: str, mode: str,
                 context: Optional[AccountContext] = None,
                 route: Optional["_Route"] = None) -> Dict[str, Any]:
    block: Dict[str, Any] = {
        "mode": mode,
        "account": account or None,
        "root_view": mode != "self",
    }
    if route is not None and route.space_id:
        block["space_id"] = route.space_id
        block["area"] = route.area
        block["space_role"] = route.role
    if context is not None:
        # 服务端推导的 Space 清单供前端发现共享/私有区入口；
        # 客户端据此传回的 space_id 仍须服务端验 membership。
        spaces = file_space.caller_spaces(context)
        if spaces:
            block["spaces"] = [
                {
                    **s,
                    "shared_path": f"spaces/{s['space_id']}/shared",
                    "private_path": (
                        f"spaces/{s['space_id']}/accounts/"
                        f"{context.principal}"),
                }
                for s in spaces
            ]
    return block


def _logical_prefix(owner: str, mode: str) -> str:
    """账号空间的**工作区相对前缀**：``accounts/<owner>``；根默认视角为空。"""
    if mode == "all" or not owner:
        return ""
    return f"accounts/{owner}"


def _assert_subtree_workspace_path(
    context: AccountContext, rel: str, mode: str
) -> None:
    """根默认视角按子树收敛 ``accounts/<owner>/...``。

    ``mode="all"`` 是根在工作区根上的默认浏览（公共区 + ``accounts`` 目录）。
    归属校验此前只发生在 ``account=`` 参数上，于是
    ``path=accounts/<别人的账号>/secret.txt`` 能绕过 :meth:`can_read`：
    单根部署里账号目录都是自己树内成员，看不出问题；多根并存时就是跨根
    下载别人的产物。这里与 ``GoalViewer.sees`` 同一口径——只认自己子树，
    其余一律与"文件不存在"同形的 404。
    """
    if mode != "all":
        return
    parts = rel.strip("/").split("/")
    if len(parts) >= 2 and parts[0] == "accounts" and not context.can_read(parts[1]):
        raise _neutral_not_found()


def _assert_not_runtime_data(rel: str, mode: str) -> None:
    """工作区根 ``.data`` 是运行期存储（回收站等），不是共享文件区。

    此前根视角可 ``path=.data/file_trash/<id>/backup.json`` 直读回收站，
    绕过 trash 列表的账号过滤；搜索 walk 也会把已删文件内容搜回来。
    与不存在同形 404。成员自己空间内的 ``.data`` 不受影响。
    """
    if mode == "all" and rel.split("/")[0] == ".data":
        raise _neutral_not_found()


def _assert_write_not_into_other_account(
    context: AccountContext, rel: str, mode: str
) -> None:
    """写入口：``mode="all"`` 时 ``path=accounts/<成员>/...`` 不得绕过
    subtree 只读口径往成员私有空间写/改/删（含空间本体 rename/delete）。
    根写自己 ``accounts/<根>/`` 与公共区不受影响。"""
    if mode != "all":
        return
    parts = rel.strip("/").split("/")
    if len(parts) >= 2 and parts[0] == "accounts" and parts[1] != context.principal:
        raise HTTPException(
            status_code=403,
            detail="不能改别人的账号空间里的文件（subtree 视角只读）",
        )


def _strip_owner_prefix(path: str, owner: str, mode: str) -> str:
    """接受 ``accounts/<owner>/...`` 形式的工作区相对路径。

    列表返回的 ``rel_path`` 统一是工作区相对路径（带账号前缀），前端回填后
    再拿来 list/read 时必须能原样用；这里剥掉自己的前缀，两种写法都稳定。
    """
    rel = _normalise_rel_path(path)
    prefix = _logical_prefix(owner, mode)
    if prefix:
        if rel == prefix:
            return ""
        if rel.startswith(prefix + "/"):
            return rel[len(prefix) + 1:]
    return rel


# ─── Space 路由：spaces/<sid>/(shared|accounts/<owner>)/... ───
#
# 所有端点先经 _route 把逻辑路径收敛成物理根：Space 路径先验
# membership（服务端推导角色），私有区再验 owner；旧路径走账号树
# 规则并叠加跨 Space 守卫。端点只处理 route.inner，不再各自猜归属。


class _Route:
    __slots__ = ("physical_root", "owner", "mode", "inner", "prefix",
                 "space_id", "area", "role", "fallback_root")

    def __init__(self, physical_root, owner, mode, inner, prefix,
                 space_id=None, area="legacy", role=None,
                 fallback_root=None):
        self.physical_root = physical_root
        self.owner = owner
        self.mode = mode
        self.inner = inner
        self.prefix = prefix
        self.space_id = space_id
        self.area = area
        self.role = role
        self.fallback_root = fallback_root

    @property
    def logical(self) -> str:
        return f"{self.prefix}/{self.inner}".strip("/")

    @property
    def within_account(self) -> bool:
        return self.mode != "all"


def _route(context: AccountContext, account: Optional[str], raw_path: str,
           *, for_write: bool = False) -> _Route:
    root = _workspace_root()
    rel = _normalise_rel_path(raw_path)
    parsed = file_space.parse_space_rel(rel)
    if parsed is not None:
        sid, area, owner, inner = parsed
        if area == "invalid":
            raise _neutral_not_found()
        if area == "spaces_root":
            return _Route(root, "", "spaces_root", "", "spaces",
                          area="spaces_root")
        # 服务端验 membership：非成员/不存在/猜 ID 一律同形 404。
        role = file_space.context_space_role(context, sid)
        if role is None:
            raise _neutral_not_found()
        target = _safe_owner(account)
        if target and target != context.principal and target != owner:
            raise _neutral_not_found()
        if area == "shared":
            return _Route(file_space.shared_dir(root, sid), "",
                          "space_shared", inner,
                          f"spaces/{sid}/shared",
                          space_id=sid, area="shared", role=role)
        if area == "space_root":
            return _Route(file_space.space_dir(root, sid), "",
                          "space_root", "",
                          f"spaces/{sid}",
                          space_id=sid, area="space_root", role=role)
        if area == "accounts_root":
            return _Route(
                os.path.join(file_space.space_dir(root, sid), "accounts"),
                "", "space_root", "",
                f"spaces/{sid}/accounts",
                space_id=sid, area="accounts_root", role=role)
        # private：本人，或根只读浏览子树成员；同 Space 其他成员拒。
        if owner != context.principal and not (
                context.is_root and context.can_read(owner)):
            raise _neutral_not_found()
        physical, fallback = file_space.private_root(root, sid, owner)
        if for_write and owner == context.principal:
            # 新写入落 Space 私有区（迁移前旧区只作读回退），
            # 不再往旧账号区添新数据。
            new_root = file_space.space_private_dir(root, sid, owner)
            if physical != new_root:
                fallback = physical if os.path.isdir(physical) else fallback
                physical = new_root
        return _Route(
            physical, owner,
            "self" if owner == context.principal else "subtree",
            inner, f"spaces/{sid}/accounts/{owner}",
            space_id=sid, area="private", role=role,
            fallback_root=fallback)
    physical_root, owner, mode = _account_space(context, account)
    inner = _strip_owner_prefix(rel, owner, mode)
    _assert_subtree_workspace_path(context, inner, mode)
    _assert_not_runtime_data(inner, mode)
    # 旧路径跨 Space 守卫：owner 已属 Space 时，调用者须本人/
    # 共享 Space/根子树，否则猜中旧路径也 404。
    if owner and not file_space.legacy_private_allowed(
            context.principal, context.subtree, context.is_root, owner):
        raise _neutral_not_found()
    if mode == "all":
        parts = inner.split("/")
        if len(parts) >= 2 and parts[0] == "accounts" and not (
                file_space.legacy_private_allowed(
                    context.principal, context.subtree,
                    context.is_root, parts[1])):
            raise _neutral_not_found()
    return _Route(physical_root, owner, mode, inner,
                  _logical_prefix(owner, mode),
                  area="public" if mode == "all" else "legacy")


def _route_abs(context: AccountContext, route: _Route,
               inner: Optional[str] = None) -> str:
    """route.inner 的物理路径；私有区主根不存在时回退旧区同名文件
    （迁移前文件经 Space 路径仍可读/删/改名，落点如实）。"""
    rel = route.inner if inner is None else inner
    if not rel:
        return route.physical_root
    abs_path = _resolve(rel, route.physical_root,
                        within_account=route.within_account,
                        context=context, mode=route.mode)
    if not os.path.exists(abs_path) and route.fallback_root:
        fallback = _resolve(rel, route.fallback_root,
                            within_account=True,
                            context=context, mode="self")
        if os.path.exists(fallback):
            return fallback
    return abs_path


def _assert_route_writable(context: AccountContext, route: _Route) -> None:
    _write_not_in_subtree(context, route.mode)
    if route.area in ("space_root", "accounts_root", "spaces_root"):
        raise HTTPException(status_code=400, detail="这个位置不能直接写入")
    if route.area == "shared" and route.role == "viewer":
        raise HTTPException(
            status_code=403, detail="只读成员不能改 Space 共享区的文件")
    if route.mode == "all":
        _assert_write_not_into_other_account(context, route.inner, "all")


def _assert_not_internal_root_write(route: _Route, rel: str) -> None:
    """写面统一守卫：工作区根一级内部状态/密钥名不许经文件面改动。

    list/search 对根一级内部名隐藏、save 早已拒绝，但 upload/tus
    同名覆盖、mkdir 占位、rename 改入/改走、delete 移入回收站此前
    都能绕过——上传 ``models.json`` 会静默覆盖运行期配置且列表里
    看不见同名冲突。判定只认首分量：``mode="all"``（根公共区）且
    首分量为内部名（含其下路径）即 403；自己账号区、Space 区、
    公共子目录里的同名用户文件（``projects/models.json``）不误杀。
    """
    parts = [part for part in str(rel or "").replace("\\", "/").split("/")
             if part not in EMPTY_OR_DOT_SEGMENTS]
    if route.mode == "all" and parts and _is_internal_root_name(parts[0]):
        raise HTTPException(
            status_code=403, detail="系统内部文件不能在这里保存修改")


@router.get("")
def list_files(
    path: str = Query("", description="相对路径；空=空间根；spaces/<space_id>/shared=Space共享区"),
    account: Optional[str] = Query(
        None, description="根账号可指定子树成员；成员只能省略或填自己"
    ),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """列出某目录下的条目（名称 / 类型 / 大小 / 修改时间）。

    ``path=spaces`` 只列服务端推导的本人 Space；``spaces/<sid>``
    列 shared/accounts 两区；跨 Space 猜 ID 一律中性 404。
    物理空间尚不存在时得到空列表（还没产出文件），不是 500。
    运行期存储文件（``*.db`` 等）全区不下发；工作区根一级另不下发
    内部状态/密钥名与 ``.data``（用户区同名文件不受影响）。
    """
    route = _route(context, account, path)
    owner, mode, rel = route.owner, route.mode, route.inner
    physical_root = route.physical_root
    logical_dir = route.logical

    def _empty() -> Dict[str, Any]:
        return {
            "root": physical_root if context.is_root else "<账号空间>",
            "path": logical_dir,
            "account": owner or None,
            "count": 0,
            "entries": [],
            "scope": _scope_block(owner, mode, context, route),
        }

    if route.area == "spaces_root":
        entries = [
            {"name": sp["space_id"],
             "rel_path": f"spaces/{sp['space_id']}",
             "type": "dir", "size": None, "mtime": None}
            for sp in file_space.caller_spaces(context)
        ]
        return {"root": "<Space>", "path": "spaces", "account": None,
                "count": len(entries), "entries": entries,
                "scope": _scope_block("", mode, context, route)}
    if route.area == "space_root":
        entries = [
            {"name": name, "rel_path": f"{logical_dir}/{name}",
             "type": "dir", "size": None, "mtime": None}
            for name in ("shared", "accounts")
        ]
        return {"root": "<Space>", "path": logical_dir, "account": None,
                "count": len(entries), "entries": entries,
                "scope": _scope_block("", mode, context, route)}

    abs_dir = _route_abs(context, route)
    # 私有区主根与旧区回退合并列举（迁移前文件不消失，新区同名优先）。
    dirs = [abs_dir]
    if route.fallback_root and route.inner is not None:
        fb = os.path.join(route.fallback_root, *route.inner.split("/")) \
            if route.inner else route.fallback_root
        if os.path.isdir(fb) and os.path.realpath(fb) != os.path.realpath(abs_dir):
            dirs.append(fb)
    if not any(os.path.isdir(d) for d in dirs):
        if not os.path.exists(physical_root) and not (
                route.fallback_root and os.path.exists(route.fallback_root)):
            return _empty()
        raise _neutral_not_found()

    seen: Dict[str, Dict[str, Any]] = {}
    for current in dirs:
        if not os.path.isdir(current):
            continue
        try:
            names = sorted(os.listdir(current))
        except OSError as exc:
            logger.warning("无法列举目录 path=%s: %s", current, exc,
                           exc_info=True)
            raise HTTPException(
                status_code=500,
                detail={
                    "code": "fs_unavailable",
                    "message": (
                        "无法打开这个文件夹：可能已被移动、删除，或当前账号没有权限。"
                        "请换一个位置后重试。"
                    ),
                },
            )
        for name in names:
            if name in seen:
                continue
            # 运行期存储文件全区不下发（与搜索/预览/下载同口径）；
            # 根视角列工作区根另不下发运行期 .data 与根一级内部状态/
            # 密钥名；列 accounts 只见子树内账号；列 Space accounts
            # 只见本人/子树成员，不枚举他人私有区。
            if _STORAGE_ARTIFACT_RE.search(name):
                continue
            if mode == "all" and not rel and (
                    name == ".data" or _is_internal_root_name(name)):
                continue
            if mode == "all" and rel == "accounts" \
                    and not context.can_read(name):
                continue
            if route.area == "accounts_root" and name != context.principal \
                    and not (context.is_root and context.can_read(name)):
                continue
            child = os.path.join(current, name)
            try:
                st = os.stat(child)
            except OSError:
                continue
            seen[name] = {
                "name": name,
                "rel_path": f"{logical_dir}/{name}".strip("/"),
                "type": "dir" if os.path.isdir(child) else "file",
                "size": None if os.path.isdir(child) else st.st_size,
                "mtime": int(st.st_mtime),
            }
    entries = [seen[name] for name in sorted(seen)]
    return {
        "root": physical_root if context.is_root else "<账号空间>",
        "path": logical_dir,
        "account": owner or None,
        "count": len(entries),
        "entries": entries,
        "scope": _scope_block(owner, mode, context, route),
    }


_SEARCH_LIMIT = 200


def _search_workspace_files(
    needle: str,
    physical_root: str,
    prefix: str,
    limit: int,
    context: Optional[AccountContext] = None,
    mode: str = "self",
) -> tuple[List[Dict[str, Any]], bool]:
    """在工作区文件系统里搜：文件名、路径与文件内容都匹配。

    从 ``search_files`` 抽出来的纯走查逻辑（行为不变）：数据库等运行期
    存储文件不返回；内容搜索只读 1MB 以下的 UTF-8 文本文件。合并搜索
    （``search_all_files``）复用同一路，所以两处搜工作区的结果永远一致，
    不会各说各话。
    """
    limit = search_limit(limit, default=_SEARCH_LIMIT, high=_SEARCH_LIMIT)
    hits: List[Dict[str, Any]] = []
    truncated = False
    root_real = os.path.realpath(physical_root)
    # 根全盘 walk 的 Space 可见集（服务端推导）：spaces/<sid> 不在
    # 集内整棵剪掉；可见 Space 内 accounts/<他人> 私有区同样剪掉。
    visible_spaces = (
        {s["space_id"] for s in file_space.caller_spaces(context)}
        if mode == "all" and context is not None else set())
    for dirpath, dirnames, filenames in os.walk(physical_root):
        # 根视角全盘 walk 必须按子树剪枝：accounts/<子树外> 与运行期
        # .data（回收站）整棵不进，否则文件名/内容片段跨 Space 泄漏。
        rel_dir = os.path.relpath(dirpath, physical_root).replace(os.sep, "/")
        pruned = []
        for d in dirnames:
            child_rel = d if rel_dir == "." else f"{rel_dir}/{d}"
            if mode == "all" and child_rel == ".data":
                continue
            if mode == "all" and rel_dir == "." \
                    and _is_internal_root_name(d):
                continue
            if (
                mode == "all"
                and context is not None
                and child_rel.startswith("accounts/")
                and child_rel.count("/") == 1
                and not context.can_read(d)
            ):
                continue
            if mode == "all" and context is not None:
                cparts = child_rel.split("/")
                if (len(cparts) == 2 and cparts[0] == "spaces"
                        and cparts[1] not in visible_spaces):
                    continue
                if (len(cparts) == 4 and cparts[0] == "spaces"
                        and cparts[2] == "accounts"
                        and cparts[3] != context.principal
                        and not context.can_read(cparts[3])):
                    continue
            if os.path.islink(os.path.join(dirpath, d)):
                continue
            pruned.append(d)
        dirnames[:] = pruned
        dirnames.sort()
        names = sorted(dirnames) + sorted(filenames)
        for name in names:
            if _STORAGE_ARTIFACT_RE.search(name):
                continue
            # 根全盘搜索不暴露工作区根一级内部状态/密钥名（与根列表
            # 同口径，含内容片段）；accounts/spaces 子树与公共区子目录
            # 里的同名用户文件照常可搜。
            if mode == "all" and rel_dir == "." \
                    and _is_internal_root_name(name):
                continue
            abs_child = os.path.join(dirpath, name)
            # 符号链接指向空间外时不读内容、不报条目（realpath 包含校验）。
            if os.path.islink(abs_child):
                real = os.path.realpath(abs_child)
                if real != root_real and not real.startswith(root_real + os.sep):
                    continue
                if mode == "all" and context is not None:
                    rel_real = os.path.relpath(real, root_real).replace(os.sep, "/")
                    rparts = rel_real.split("/")
                    if rparts[0] == ".data" or (
                        len(rparts) >= 2
                        and rparts[0] == "accounts"
                        and not context.can_read(rparts[1])
                    ) or (
                        len(rparts) >= 2
                        and rparts[0] == "spaces"
                        and rparts[1] not in visible_spaces
                    ) or (
                        len(rparts) >= 4
                        and rparts[0] == "spaces"
                        and rparts[2] == "accounts"
                        and rparts[3] != context.principal
                        and not context.can_read(rparts[3])
                    ):
                        continue
            rel = os.path.relpath(abs_child, physical_root).replace(os.sep, "/")
            if mode == "all" and rel.split("/")[0] == ".data":
                continue
            logical = f"{prefix}/{rel}".strip("/") if prefix else rel
            name_hit = contains_folded(name, needle)
            path_hit = contains_folded(logical, needle)
            match = "文件名命中" if name_hit else ("路径命中" if path_hit else None)
            snippet: Optional[str] = None
            if match is None and os.path.isfile(abs_child):
                snippet = _content_snippet(abs_child, needle)
                if snippet is not None:
                    match = "内容命中"
            if match is None:
                continue
            if len(hits) >= limit:
                truncated = True
                break
            try:
                st = os.stat(abs_child)
            except OSError:
                continue
            entry: Dict[str, Any] = {
                "name": name,
                "rel_path": logical,
                "type": "dir" if os.path.isdir(abs_child) else "file",
                "size": None if os.path.isdir(abs_child) else st.st_size,
                "mtime": int(st.st_mtime),
                "match": match,
            }
            if snippet is not None:
                entry["snippet"] = snippet
            hits.append(entry)
        if truncated:
            break
    return hits, truncated


def _search_roots(context: AccountContext, account: Optional[str],
                  space_id: Optional[str]):
    """搜索根推导：返回 ``(roots, owner, mode, route_or_none)``。

    roots 为 ``(物理根, 逻辑前缀, mode)`` 列表。``space_id`` 只是
    选择提示，先验 membership（非成员中性 404），搜该 Space 共享区
    + 本人私有区；无提示时成员恰属一个 Space 则自动含其共享区，
    多 Space 只搜本人旧私有区（逐 Space 搜请带提示，不跨 Space 混搜
    他人共享）；根无提示全盘 walk 并按可见 Space 剪枝。
    """
    root = _workspace_root()
    # 直调（非 HTTP）时 space_id 可能是 Query 默认对象，按未传处理。
    if not isinstance(space_id, str) or not space_id.strip():
        space_id = None
    if space_id:
        route = _route(context, account, f"spaces/{space_id.strip()}/shared")
        sid = route.space_id
        private, fallback = file_space.private_root(
            root, sid, context.principal)
        roots = [(route.physical_root, route.prefix, "space_shared"),
                 (private, f"spaces/{sid}/accounts/{context.principal}",
                  "self")]
        if fallback:
            roots.append((fallback, f"accounts/{context.principal}",
                          "self"))
        return roots, context.principal, "space_shared", route
    physical_root, owner, mode = _account_space(context, account)
    if owner and not file_space.legacy_private_allowed(
            context.principal, context.subtree, context.is_root, owner):
        raise _neutral_not_found()
    roots = [(physical_root, _logical_prefix(owner, mode), mode)]
    if mode == "self" and not account:
        spaces = file_space.caller_spaces(context)
        if len(spaces) == 1:
            sid = spaces[0]["space_id"]
            private, fallback = file_space.private_root(
                root, sid, context.principal)
            if os.path.realpath(private) != os.path.realpath(physical_root):
                # 已迁移：私有根切 Space 内，旧区不再重复搜（副本同名）。
                roots = [(private,
                          f"spaces/{sid}/accounts/{context.principal}",
                          "self")]
            roots.append((file_space.shared_dir(root, sid),
                          f"spaces/{sid}/shared", "space_shared"))
    return roots, owner, mode, None


def _run_search_roots(needle, roots, limit, context):
    # search-check-e: garbage limit crashed the walk comparison.
    limit = search_limit(limit, default=_SEARCH_LIMIT, high=_SEARCH_LIMIT)
    hits: List[Dict[str, Any]] = []
    truncated = False
    seen = set()
    for physical_root, prefix, mode in roots:
        if not os.path.isdir(physical_root):
            continue
        found, cut = _search_workspace_files(
            needle, physical_root, prefix, limit,
            context=context, mode=mode)
        truncated = truncated or cut
        for hit in found:
            if hit["rel_path"] in seen:
                continue
            seen.add(hit["rel_path"])
            hits.append(hit)
            if len(hits) >= limit:
                return hits, True
    return hits, truncated


@router.get("/search")
def search_files(
    q: str = Query("", max_length=2000, description="关键词；匹配文件名、路径与文件内容"),
    limit: int = Query(_SEARCH_LIMIT, ge=1, le=_SEARCH_LIMIT),
    account: Optional[str] = Query(
        None, description="根账号可指定子树成员；成员只能省略或填自己"
    ),
    space_id: Optional[str] = Query(
        None, description="Space 选择提示（服务端验 membership，非成员 404）"
    ),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """搜文件：文件名、路径与文件内容都匹配。

    范围由服务端推导：本人私有区 + 所属 Space 共享区；跨 Space
    内容不进结果（剪枝在 walk 层，非结果过滤）。内容搜索只读 1MB
    以下 UTF-8 文本；数据库等运行期存储不返回，工作区根一级内部
    状态/密钥名同样不返回（用户区同名文件照常可搜）；上限 200 条。
    """
    needle = fold_query(q)
    if not needle:
        raise HTTPException(status_code=400, detail="请输入要搜的关键词")
    roots, owner, mode, route = _search_roots(context, account, space_id)
    hits, truncated = _run_search_roots(needle, roots, limit, context)
    return {
        "q": q.strip(),
        "limit": limit,
        "count": len(hits),
        "truncated": truncated,
        "entries": hits,
        "scope": _scope_block(owner, mode, context, route),
    }


# ─── 三库合并搜索 ─────────────────────────────────────────────
#
# 文件来源的三库（从代码里查清的，不是猜的）：
#
# 1. **工作区文件** —— 本模块（``src/gateway/files.py``）：磁盘工作区里
#    的文件，``GET /v1/files/search``，文件名/路径/内容都匹配。
# 2. **知识库** —— ``src/knowledge/documents.py`` 的向量知识库：
#    ``POST /v1/knowledge/search``，混合检索（向量 + 关键词），按文档
#    归属只返回自己的（``_scope_from_account_context``）。
# 3. **企业知识库** —— ``src/ai/knowledge/service.py`` 的企业文档库：
#    ``POST /v1/knowledge/enterprise/search``，FTS5 全文检索（中文
#    bigram + BM25），与知识库是**两套独立存储**（记忆与知识库分库，
#    见 ``knowledge_enterprise.py`` 模块说明）。
#
# 合并搜索一次调三路，每条结果带 ``library`` / ``library_label`` 标明
# 出处；哪一路查不成（比如知识库没配向量模型），那一路在 ``sources``
# 里如实报 ``unavailable`` + 原因，不编"没结果"，也不拖垮另外两路。


def _search_knowledge_library(
    q: str, context: AccountContext, limit: int,
    space_id: Optional[str] = None,
) -> tuple[List[Dict[str, Any]], str, Optional[str]]:
    """查知识库一路。返回 ``(条目, 状态, 备注)``。

    状态：``ok``（有命中）/ ``empty``（查成了、没命中）/
    ``unavailable``（这次没查成，备注写清原因）。
    """
    try:
        from src.api.routes.knowledge import (
            _apply_space_context, _scope_from_account_context)
        from src.knowledge.documents import get_knowledge_service

        # 带 Space 提示时知识库一路同口径精确过滤（服务端验
        # membership），不让合并搜索成为跨 Space 旁路。
        scope = _apply_space_context(
            _scope_from_account_context(context), context, space_id)
        result = get_knowledge_service().search(q, top_k=limit, scope=scope)
    except Exception as exc:  # noqa: BLE001 - 一路查不到不拖垮别的库
        return [], "unavailable", (
            f"知识库这次没查成（{type(exc).__name__}），不是没结果。")
    if not isinstance(result, dict):
        return [], "unavailable", "知识库这次没查成（结果形状异常），不是没结果。"
    if not result.get("enabled", True):
        reason = (_excerpt_text(result.get("message"))
                  or _excerpt_text(result.get("reason"))
                  or "知识库未启用")
        return [], "unavailable", reason
    entries: List[Dict[str, Any]] = []
    hits = result.get("hits")
    for hit in hits if isinstance(hits, (list, tuple)) else []:
        if not isinstance(hit, dict):
            continue
        meta = hit.get("metadata") or {}
        if not isinstance(meta, dict):
            meta = {}
        doc_id = _excerpt_text(hit.get("doc_id"))
        title = (_excerpt_text(meta.get("title"))
                 or _excerpt_text(meta.get("source")) or doc_id
                 or "知识库文档")
        text = _excerpt_text(hit.get("text"), 200)
        entries.append(
            {
                "library": "knowledge",
                "library_label": "知识库",
                "name": title,
                "ref": doc_id,
                "type": "file",
                "size": None,
                "mtime": None,
                "match": "知识库命中",
                "snippet": text if text else None,
            }
        )
    return entries, ("ok" if entries else "empty"), None


def _search_enterprise_library(
    q: str, context: AccountContext, limit: int,
    space_id: Optional[str] = None,
) -> tuple[List[Dict[str, Any]], str, Optional[str]]:
    """查企业知识库一路。返回 ``(条目, 状态, 备注)``（状态口径同上）。

    Space 口径与知识库一路一致（effective_space_scope 单权威）：
    带提示先验 membership 精确过滤，省略成员只看 global_legacy、
    根不限域——合并搜索不作跨 Space 旁路。"""
    from .space_guard import effective_space_scope

    eff_space = effective_space_scope(context, space_id)
    try:
        from src.ai.knowledge import service as enterprise_service
        from src.ai.knowledge.service import Viewer

        viewer = Viewer(
            principal=context.principal,
            subtree=tuple(context.subtree or (context.principal,)),
            is_root=bool(context.is_root),
            space_id=eff_space,
        )
        result = enterprise_service.search(viewer, q, top_k=limit)
    except Exception as exc:  # noqa: BLE001 - 一路查不到不拖垮别的库
        return [], "unavailable", (
            f"企业知识库这次没查成（{type(exc).__name__}），不是没结果。")
    if not isinstance(result, dict):
        return [], "unavailable", (
            "企业知识库这次没查成（结果形状异常），不是没结果。")
    entries: List[Dict[str, Any]] = []
    hits = result.get("hits")
    for hit in hits if isinstance(hits, (list, tuple)) else []:
        if not isinstance(hit, dict):
            continue
        doc_id = _excerpt_text(hit.get("document_id"))
        title = (_excerpt_text(hit.get("title"))
                 or _excerpt_text(hit.get("origin_filename")) or doc_id
                 or "企业文档")
        snippet = (_excerpt_text(hit.get("excerpt"), 200)
                   or _excerpt_text(hit.get("text"), 200))
        category_path = search_tags_clean(hit.get("category_path"))
        entries.append(
            {
                "library": "enterprise",
                "library_label": "企业知识库",
                "name": title,
                "ref": doc_id,
                "type": "file",
                "size": None,
                "mtime": None,
                "match": "内容命中",
                "snippet": snippet or None,
                "category_path": category_path,
            }
        )
    return entries, ("ok" if entries else "empty"), None


@router.get("/search-all")
def search_all_files(
    q: str = Query("", max_length=2000, description="关键词；三库一次搜全"),
    limit: int = Query(60, ge=1, le=_SEARCH_LIMIT, description="三库合计返回上限"),
    account: Optional[str] = Query(
        None, description="根账号可指定子树成员；成员只能省略或填自己"
    ),
    space_id: Optional[str] = Query(
        None, description="Space 选择提示（服务端验 membership，非成员 404）"
    ),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """三库合并搜索：工作区文件 + 知识库 + 企业知识库，一次出结果。

    每条结果带 ``library``（``workspace`` / ``knowledge`` /
    ``enterprise``）与 ``library_label``（中文库名）；``sources`` 逐库
    汇报状态与条数，查不成的库如实写原因。工作区这一路就是本地搜索
    （``GET /v1/files/search``）同一套走查逻辑，不是另起一套假搜索。
    """
    needle = fold_query(q)
    if not needle:
        raise HTTPException(status_code=400, detail="请输入要搜的关键词")
    space_id = space_id.strip() if isinstance(space_id, str) and space_id.strip() else None
    roots, owner, mode, route = _search_roots(context, account, space_id)
    sources: List[Dict[str, Any]] = []
    entries: List[Dict[str, Any]] = []
    truncated = False

    # 1. 工作区文件（本地搜索同一路）。
    ws_hits: List[Dict[str, Any]] = []
    ws_status = "empty"
    ws_note: Optional[str] = None
    if any(os.path.isdir(r[0]) for r in roots):
        ws_hits, ws_truncated = _run_search_roots(
            needle, roots, limit, context)
        truncated = truncated or ws_truncated
        ws_status = "ok" if ws_hits else "empty"
    else:
        ws_note = "工作区还没有文件。"
    for hit in ws_hits:
        entries.append({**hit, "library": "workspace", "library_label": "工作区文件"})
    sources.append(
        {
            "key": "workspace",
            "label": "工作区文件",
            "status": ws_status,
            "count": len(ws_hits),
            **({"note": ws_note} if ws_note else {}),
        }
    )

    # 2. 知识库。3. 企业知识库（各路查不成只记状态，不抛 500）。
    kb_hits, kb_status, kb_note = _search_knowledge_library(
        q.strip(), context, limit, space_id)
    sources.append(
        {
            "key": "knowledge",
            "label": "知识库",
            "status": kb_status,
            "count": len(kb_hits),
            **({"note": kb_note} if kb_note else {}),
        }
    )
    entries.extend(kb_hits)
    ent_hits, ent_status, ent_note = _search_enterprise_library(
        q.strip(), context, limit, space_id
    )
    sources.append(
        {
            "key": "enterprise",
            "label": "企业知识库",
            "status": ent_status,
            "count": len(ent_hits),
            **({"note": ent_note} if ent_note else {}),
        }
    )
    entries.extend(ent_hits)

    if len(entries) > limit:
        entries = entries[:limit]
        truncated = True
    return {
        "q": q.strip(),
        "limit": limit,
        "count": len(entries),
        "truncated": truncated,
        "entries": entries,
        "sources": sources,
        "scope": _scope_block(owner, mode, context, route),
    }


@router.get("/content")
def read_file(
    path: str = Query(..., description="账号空间内的相对文件路径"),
    account: Optional[str] = Query(None, description="根账号可指定子树成员"),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """读取一个文本文件（带大小上限与二进制探测）。

    * 越界 / 跨账号 → 404，与"文件不存在"完全相同的错误体；
    * 不是文件 → 404；超过上限 → 413 并透传真实大小；
    * 不是合法 UTF-8 → 415。
    """
    route = _route(context, account, path)
    physical_root, owner, mode, rel = (
        route.physical_root, route.owner, route.mode, route.inner)
    if not rel or _STORAGE_ARTIFACT_RE.search(os.path.basename(rel)):
        # 数据库等运行期存储与列表/搜索同口径不下发（直读/下载也不行）。
        raise _neutral_not_found()
    abs_path = _route_abs(context, route)
    logical_path = route.logical
    if not os.path.isfile(abs_path):
        raise _neutral_not_found()
    try:
        size = os.path.getsize(abs_path)
    except OSError:
        raise _neutral_not_found()
    if size > _MAX_READ_BYTES:
        raise HTTPException(
            status_code=413,
            detail="文件过大，拒绝整块读入：%d 字节（上限 %d）"
            % (size, _MAX_READ_BYTES),
        )
    try:
        raw = read_bounded_bytes(abs_path, _MAX_READ_BYTES)
    except StorageWriteError:
        raise HTTPException(
            status_code=413,
            detail="文件过大，拒绝整块读入：上限 %d 字节" % _MAX_READ_BYTES,
        )
    except OSError as exc:
        # 同上：路径与 errno 只进日志，响应体只保留人话。
        logger.warning("读取文件失败 path=%s: %s", abs_path, exc, exc_info=True)
        raise HTTPException(
            status_code=500,
            detail={
                "code": "fs_unavailable",
                "message": (
                    "无法打开这个文件夹：可能已被移动、删除，或当前账号没有权限。"
                    "请换一个位置后重试。"
                ),
            },
        )
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=415,
            detail="不是 UTF-8 文本（二进制文件请在文件系统查看）",
        )
    import hashlib

    try:
        _assert_route_writable(context, route)
        writable = True
    except HTTPException:
        writable = False
    return {
        # 成员响应不下发本机绝对路径；根账号保留完整路径用于排障。
        "root": physical_root if context.is_root else "<账号空间>",
        "path": logical_path,
        "account": owner or None,
        "size": size,
        "mtime": int(os.path.getmtime(abs_path)),
        "content": text,
        "encoding": "utf-8",
        # 原地保存面（PUT /content）的乐观并发凭据与服务端可写裁定：
        # 前端只透传，不自行猜权限（viewer/subtree 在此即 False）。
        "sha256": hashlib.sha256(raw).hexdigest(),
        "writable": writable,
        "scope": _scope_block(owner, mode, context, route),
    }


@router.get("/download")
def download_file(
    path: str = Query(..., description="账号空间内的相对文件路径"),
    account: Optional[str] = Query(None, description="根账号可指定子树成员"),
    context: AccountContext = Depends(require_account_principal),
) -> FileResponse:
    """下载一个文件（只读，流式回传，不进内存）。

    与 ``GET /content`` 同一套账号空间与路径口径：越界 / 跨账号 →
    404，与"文件不存在"完全相同的错误体；不是文件 → 404；超过
    200MB → 413 并透传真实大小。响应带 ``Content-Disposition:
    attachment``，浏览器直接存成本地文件。
    """
    import mimetypes

    route = _route(context, account, path)
    rel = route.inner
    if not rel or _STORAGE_ARTIFACT_RE.search(os.path.basename(rel)):
        # 数据库等运行期存储与列表/搜索同口径不下发（直读/下载也不行）。
        raise _neutral_not_found()
    abs_path = _route_abs(context, route)
    if not os.path.isfile(abs_path):
        raise _neutral_not_found()
    try:
        size = os.path.getsize(abs_path)
    except OSError:
        raise _neutral_not_found()
    if size > _MAX_DOWNLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail="文件过大，拒绝下载：%d 字节（上限 %d）"
            % (size, _MAX_DOWNLOAD_BYTES),
        )
    media_type, _encoding = mimetypes.guess_type(abs_path)
    return FileResponse(
        abs_path,
        media_type=media_type or "application/octet-stream",
        filename=os.path.basename(abs_path),
    )


class SaveFileContentRequest(BaseModel):
    path: str = Field(..., min_length=1, description="要原地保存的文件相对路径")
    content: str = Field(..., description="新文本内容（UTF-8）")
    base_sha256: str = Field(
        ..., min_length=64, max_length=64,
        description="读取时服务端下发的 sha256；与当前文件不符即 409 防覆盖")
    account: Optional[str] = Field(
        default=None, description="根账号可指定自己；成员只能省略或填自己"
    )


@router.put("/content")
def save_file_content(
    body: SaveFileContentRequest,
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """原地保存一个既有文本文件（Monaco 编辑保存面）。

    * 只改既有文件，不新建（不存在 → 404）；Space 门与上传/改名同一
      口径：共享成员可写、viewer 403、非成员/他人私有中性 404、
      subtree 只读 403、写他人账号空间 403。权限服务端裁定，
      与上传覆盖同档不另走审批（删除才走审批，见下节）。
    * 乐观并发：``base_sha256`` 必须等于当前文件 sha256，否则 409
      且文件原样不动 —— 别人（或员工）刚改过的内容不被静默覆盖。
    * 可执行后缀 / 存储文件 / 工作区根内部名拒绝，符号链接
      经 realpath 收敛（逃逸根 404、同区链接落目标本体）；
      内容上限与读面一致（5MB），上传扫描同口径；临时文件原子
      改名落盘，失败不留半截，保留原文件权限位。
    """
    import hashlib

    route = _route(context, body.account, body.path, for_write=True)
    _assert_route_writable(context, route)
    rel = route.inner
    if not rel:
        raise HTTPException(status_code=400, detail="这个位置不能保存：路径为空")
    basename = os.path.basename(rel)
    if _STORAGE_ARTIFACT_RE.search(basename.rstrip(" .")):
        raise _neutral_not_found()
    suffix = os.path.splitext(basename.rstrip(" ."))[1].lower()
    if suffix in _BLOCKED_UPLOAD_SUFFIXES:
        raise HTTPException(
            status_code=415,
            detail=f"不接受 {suffix} 这类可执行文件在工作区原地保存",
        )
    _assert_not_internal_root_write(route, rel)
    content = body.content.encode("utf-8")
    if len(content) > _MAX_READ_BYTES:
        raise HTTPException(
            status_code=413,
            detail="内容过大，拒绝保存：%d 字节（上限 %d）"
            % (len(content), _MAX_READ_BYTES),
        )
    abs_path = _route_abs(context, route)
    if os.path.islink(abs_path):
        raise HTTPException(
            status_code=400, detail="符号链接文件不能原地保存，请改它指向的原文件")
    if not os.path.isfile(abs_path):
        raise _neutral_not_found()
    if os.path.getsize(abs_path) > _MAX_READ_BYTES:
        raise HTTPException(
            status_code=413,
            detail="现有文件过大，拒绝整块读入比对：上限 %d 字节"
            % _MAX_READ_BYTES,
        )
    try:
        current = read_bounded_bytes(abs_path, _MAX_READ_BYTES)
    except StorageWriteError:
        raise HTTPException(
            status_code=413,
            detail="现有文件过大，拒绝整块读入比对：上限 %d 字节"
            % _MAX_READ_BYTES,
        )
    except OSError as exc:
        logger.warning("保存前读取文件失败 path=%s: %s", abs_path, exc, exc_info=True)
        raise HTTPException(
            status_code=500,
            detail={
                "code": "fs_unavailable",
                "message": "无法打开这个文件：可能已被移动、删除，或当前账号没有权限。",
            },
        )
    current_sha256 = hashlib.sha256(current).hexdigest()
    if current_sha256 != body.base_sha256.strip().lower():
        raise HTTPException(
            status_code=409,
            detail={
                "code": "file_changed",
                "message": "文件已被其他人或员工修改，保存会覆盖新内容；"
                           "请重新打开预览后再改。",
                "current_sha256": current_sha256,
            },
        )
    from src.security.upload_scan import scan_bytes

    _scan = scan_bytes(content, basename)
    if not _scan.ok:
        raise HTTPException(
            status_code=422,
            detail="upload scan failed: " + ",".join(_scan.findings))
    try:
        # 唯一权威原子写：fsync+目录fsync+Windows共享冲突重试，
        # 既有文件权限保留（旧手写 tmp+replace 无 fsync 弱副本已删）。
        atomic_write_bytes(abs_path, content)
    except OSError as exc:
        logger.warning("files: save failed %s: %s", abs_path, exc, exc_info=True)
        raise HTTPException(
            status_code=500,
            detail={
                "code": "fs_unavailable",
                "message": "保存失败：文件可能已被移动、删除，或当前账号没有权限。",
            },
        )
    logical_path = route.logical
    logger.info(
        "files: saved %s (%d bytes) by %s",
        logical_path, len(content), context.principal)
    return {
        "path": logical_path,
        "account": route.owner or None,
        "saved": True,
        "size": len(content),
        "mtime": int(os.path.getmtime(abs_path)),
        "sha256": hashlib.sha256(content).hexdigest(),
        "writable": True,
        "scope": _scope_block(route.owner, route.mode, context, route),
    }


@router.post("/upload", status_code=201)
async def upload_file(
    file: UploadFile = File(...),
    path: str = Form("", description="目标目录（账号空间内的相对路径；空=空间根）"),
    account: Optional[str] = Form(
        None, description="根账号可指定自己；成员只能省略或填自己"
    ),
    context: AccountContext = Depends(require_account_principal),
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
) -> Dict[str, Any]:
    """上传一个文件到自己的账号空间（0.4.6，5-5）。

    * 只写自己的空间：成员恒为自己的 ``accounts/<自己>``；根默认写工作区
      公共区。根想往某成员空间写时请用 ``account=<该成员>``——本接口拒绝
      （``subtree`` 只读浏览），避免以“代传”名义改别人的文件。
    * 文件名只取 basename，拒绝空名与 ``..``；路径经 ``_resolve`` 收敛，
      逃逸一律按跨账号处理（404）或非法请求（400）。
    * 10MB 上限，可执行后缀（.exe/.bat/.ps1 等）拒绝落盘；先写临时文件
      再原子改名，失败不留半截文件。
    """
    filename = (file.filename or "").strip().replace("\\", "/").split("/")[-1].strip()
    if not filename or filename in DOT_SEGMENTS:
        raise HTTPException(status_code=422, detail="请选择要上传的文件")

    def _prepare():
        # Route/membership reads + path resolution off the loop;
        # makedirs waits for the write phase so a busy rejection
        # there still touches no disk.
        _assert_safe_new_name(filename)
        route = _route(context, account, path, for_write=True)
        _assert_route_writable(context, route)
        physical_root, owner, mode = (
            route.physical_root, route.owner, route.mode)
        rel_dir = route.inner
        _assert_safe_new_dir_path(rel_dir)
        within_account = route.within_account
        _assert_not_internal_root_write(
            route,
            f"{rel_dir}/{filename}".strip("/") if rel_dir else filename)
        if rel_dir:
            abs_dir = _resolve(
                rel_dir, physical_root,
                within_account=within_account, context=context, mode=mode)
        else:
            abs_dir = physical_root
        abs_path = _resolve(
            f"{rel_dir}/{filename}".strip("/") if rel_dir else filename,
            physical_root,
            within_account=within_account, context=context, mode=mode
        )
        logical_path = f"{route.prefix}/{rel_dir}/{filename}".strip("/")
        logical_path = "/".join(
            part for part in logical_path.split("/") if part)
        return route, owner, abs_dir, abs_path, logical_path

    route, owner, abs_dir, abs_path, logical_path = \
        await _run_file_blocking(_prepare)
    # 先读满（10MB 上限）算内容哈希：Idempotency-Key 指纹含内容
    # sha256，同键同内容回放不重写（mtime 不变），同键异内容 409。
    chunks = []
    written = 0
    while True:
        block = await file.read(1024 * 256)
        if not block:
            break
        written += len(block)
        if written > _MAX_UPLOAD_BYTES:
            await file.close()
            raise HTTPException(
                status_code=413,
                detail=f"文件超过 {_MAX_UPLOAD_BYTES // (1024 * 1024)}MB 上限",
            )
        chunks.append(block)
    await file.close()
    content = b"".join(chunks)

    def _finish():
        # Scan + hash + idempotent atomic write (fsync) off the
        # loop; busy fails fast before any of it touches disk.
        from src.security.upload_scan import scan_bytes
        _scan = scan_bytes(content, filename)
        if not _scan.ok:
            raise HTTPException(
                status_code=422,
                detail="upload scan failed: " + ",".join(_scan.findings))
        import hashlib
        content_sha256 = hashlib.sha256(content).hexdigest()

        def _do():
            # 唯一权威原子写（同保存面）：新文件 0600、既有权限保留、
            # 符号链接目标整体替换不跟随；旧手写弱副本已删。
            os.makedirs(abs_dir, exist_ok=True)
            atomic_write_bytes(abs_path, content)
            logger.info(
                "files: uploaded %s (%d bytes) by %s",
                logical_path, written, context.principal)
            return {
                "path": logical_path,
                "account": owner or None,
                "size": written,
                "mtime": int(os.path.getmtime(abs_path)),
                "scope": _scope_block(owner, route.mode, context, route),
            }
        return idempotent_response(
            context.principal, idempotency_key, "POST", "/v1/files/upload",
            {"filename": filename, "path": path, "account": account,
             "size": written, "content_sha256": content_sha256},
            201, _do)

    return await _run_file_blocking(_finish)


# ─── 写入口：新建文件夹 / 重命名 ──────────────────────────────
#
# 删除单独走审批（见下节）：删文件是不可逆操作里最危险的一档，
# 必须先经审批中心拍板、执行时先备份进回收站、还能恢复 —— 三步缺一不可。


class MkdirRequest(BaseModel):
    path: str = Field(..., min_length=1, description="要新建的文件夹相对路径")
    account: Optional[str] = Field(
        default=None, description="根账号可指定自己；成员只能省略或填自己"
    )


class RenameFileRequest(BaseModel):
    path: str = Field(..., min_length=1, description="要改名的文件/文件夹相对路径")
    new_name: str = Field(..., min_length=1, max_length=255, description="新名字（只要名，不要路径）")
    account: Optional[str] = Field(
        default=None, description="根账号可指定自己；成员只能省略或填自己"
    )


@router.post("/mkdir")
def make_directory(
    body: MkdirRequest,
    context: AccountContext = Depends(require_account_principal),
    idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
) -> Dict[str, Any]:
    """新建文件夹（含多级父目录；已存在时如实返回 created=false，不报错）。
    Idempotency-Key 同键同体回放首次结果（含 created 原值）。"""
    route = _route(context, body.account, body.path, for_write=True)
    _assert_route_writable(context, route)
    physical_root, owner, mode, rel = (
        route.physical_root, route.owner, route.mode, route.inner)
    if not rel:
        raise HTTPException(status_code=400, detail="不能在这里新建文件夹：路径为空")
    _assert_not_internal_root_write(route, rel)
    _assert_safe_new_dir_path(rel)
    abs_dir = _resolve(rel, physical_root, within_account=route.within_account, context=context, mode=mode)
    if os.path.isfile(abs_dir):
        raise HTTPException(
            status_code=409, detail="这个位置已经有一个同名文件，不能再建文件夹"
        )
    logical_path = route.logical

    def _do():
        existed = os.path.isdir(abs_dir)
        os.makedirs(abs_dir, exist_ok=True)
        logger.info("files: mkdir %s by %s", logical_path, context.principal)
        return {
            "path": logical_path,
            "account": owner or None,
            "created": not existed,
            "scope": _scope_block(owner, mode, context, route),
        }
    return idempotent_response(
        context.principal, idempotency_key, "POST", "/v1/files/mkdir",
        body.model_dump(), 200, _do)


@router.patch("/rename")
def rename_file(
    body: RenameFileRequest,
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """重命名文件或文件夹（只改名，不移动位置；目标已存在时 409）。"""
    new_name = str(body.new_name or "").strip()
    if (
        not new_name
        or new_name in DOT_SEGMENTS
        or "/" in new_name
        or "\\" in new_name
    ):
        raise HTTPException(
            status_code=422, detail="新名字只能是一个文件名，不能带路径或特殊符号"
        )
    _assert_safe_new_name(new_name)
    route = _route(context, body.account, body.path, for_write=True)
    _assert_route_writable(context, route)
    _, owner, mode, rel = (
        route.physical_root, route.owner, route.mode, route.inner)
    if not rel or rel == "accounts":
        raise HTTPException(status_code=400, detail="这个位置不能改名")
    if _STORAGE_ARTIFACT_RE.search(os.path.basename(rel)):
        raise HTTPException(status_code=400, detail="系统数据文件不能在这里改名")
    _assert_not_internal_root_write(route, rel)
    abs_src = _route_abs(context, route)
    if not os.path.exists(abs_src):
        raise _neutral_not_found()
    parent_rel = "/".join(rel.split("/")[:-1])
    new_rel = f"{parent_rel}/{new_name}".strip("/") if parent_rel else new_name
    _assert_not_internal_root_write(route, new_rel)
    # 目标与源同根（源在旧区回退时改名仍在旧区，不悄悄搬家）。
    src_root = route.physical_root
    if route.fallback_root and os.path.realpath(abs_src).startswith(
            os.path.realpath(route.fallback_root) + os.sep):
        src_root = route.fallback_root
    abs_dst = _resolve(new_rel, src_root, within_account=route.within_account, context=context, mode=mode)
    if os.path.exists(abs_dst):
        raise HTTPException(
            status_code=409, detail=f"已经有同名文件或文件夹：{new_name}"
        )
    try:
        os.rename(abs_src, abs_dst)
    except OSError as exc:
        logger.warning("files: rename failed %s: %s", abs_src, exc, exc_info=True)
        raise HTTPException(
            status_code=500,
            detail={
                "code": "fs_unavailable",
                "message": "改名失败：文件可能已被移动、删除，或当前账号没有权限。",
            },
        )
    logical_path = f"{route.prefix}/{new_rel}".strip("/")
    logger.info(
        "files: renamed %s -> %s by %s",
        body.path, logical_path, context.principal,
    )
    return {
        "path": logical_path,
        "account": owner or None,
        "renamed": True,
        "scope": _scope_block(owner, mode, context, route),
    }


# ─── 删除：审批 → 执行（先备份）→ 可恢复 ─────────────────────
#
# 三步缺一不可，绝不静默删：
#
# 1. ``DELETE /v1/files`` 只建一条审批待办（``files.delete``），文件原地不动；
# 2. 批复后 ``POST /v1/files/deletions/{approval_id}/execute`` 才动手，
#    动手也是"移动"进回收站（``file_trash/<backup_id>/``），不是 unlink；
# 3. ``POST /v1/files/trash/{backup_id}/restore`` 把备份原样移回去；
# 4. ``POST /v1/files/trash/{backup_id}/purge`` / ``.../purge-all``
#    彻底删除（不可逆，须显式 confirm，与恢复同授权门 + 审计）。
#
# 拒绝/未批复时执行一律 409；重复执行同一条审批只返回第一次的备份
# （不删两次）。回收站条目按账号过滤：普通用户只见自己的，根账号见子树。


@router.delete("")
def request_delete_file(
    path: str = Query(..., description="要删除的文件/文件夹相对路径"),
    account: Optional[str] = Query(
        None, description="根账号可指定自己；成员只能省略或填自己"
    ),
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """申请删除：只建审批待办，文件现在还在，等批复后才能执行。"""
    route = _route(context, account, path, for_write=True)
    _assert_route_writable(context, route)
    owner, _, rel = route.owner, route.mode, route.inner
    if not rel or rel == "accounts":
        raise HTTPException(status_code=400, detail="这个位置不能删除")
    if _STORAGE_ARTIFACT_RE.search(os.path.basename(rel)):
        raise HTTPException(status_code=400, detail="系统数据文件不能在这里删除")
    _assert_not_internal_root_write(route, rel)
    abs_path = _route_abs(context, route)
    if not os.path.exists(abs_path):
        raise _neutral_not_found()
    kind = "文件夹" if os.path.isdir(abs_path) else "文件"
    logical_path = route.logical
    # A2b 第 15 项：删文件审批人按规矩定——提交人不是 Owner 时须 Owner 批，
    # Owner 本人删自己文件可自批。Owner 就是账号树根（``node.root_id``）。
    # 非 Owner 提交时归属也写成 Owner：审批中心允许 owner_account_id 本人
    # 拍板，只改 approvers 的话提交人仍能以归属人身份自己批掉。
    if route.area == "shared":
        # Space 共享区删除：Space owner/admin 自批，普通成员须
        # Space owner 批（审批人不跨 Space 借账号树根）。
        space_owner = file_space.space_owner(route.space_id) \
            or context.principal
        if route.role in SPACE_ADMIN_ROLES:
            approval_owner = context.principal
            approvers = None
            approver_note = "你是 Space 管理员，删共享区文件，自己批就行。"
        else:
            approval_owner = space_owner
            approvers = [space_owner]
            approver_note = "这条删除要 Space 管理员批了才能执行，你自己批不了。"
    elif context.is_owner:
        approval_owner = context.principal
        approvers: Optional[List[str]] = None  # 自批：默认 approvers=[提交人]
        approver_note = "你是 Owner，删自己的文件，自己批就行。"
    else:
        approval_owner = str(context.node.root_id)
        approvers = [approval_owner]
        approver_note = "这条删除要 Owner 批了才能执行，你自己批不了。"
    created = create_decision_approval(
        # Title/reason use rel, not logical_path: the minted
        # sp-<hex16> in logical_path randomly reads secret-shaped
        # to the approval judgement (CI 53251068534 shard14).
        title=f"删除{kind}：{rel}",
        operation="files.delete",
        reason=(
            f"{context.principal} 申请删除{kind}「{rel}」。"
            "通过后文件会先移进回收站（可恢复），不是直接删掉。"
            f"{approver_note}"
        ),
        submitted_by=context.principal,
        owner_account_id=approval_owner,
        approvers=approvers,
        extra_inputs={"path": logical_path, "account": owner or "",
                      "kind": kind, "space_id": route.space_id or "",
                      "area": route.area},
    )
    return {
        "status": "pending_approval",
        "approval_id": created["approval_id"],
        "run_id": created["run_id"],
        "path": logical_path,
        "kind": kind,
        "approver": approval_owner,
        "message": "已送进审批中心等拍板，文件现在还在；通过后才能执行删除。"
                   f"{approver_note}",
    }


@router.post("/deletions/{approval_id}/execute")
def execute_delete_file(
    approval_id: str,
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """执行一条已通过的删除审批：把目标移进回收站（可恢复）。"""
    approval = decision_status(approval_id)
    if approval is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "approval_not_found", "message": "没有这条审批。"},
        )
    if str(approval.get("operation") or "") != "files.delete":
        raise HTTPException(
            status_code=400,
            detail={"code": "approval_wrong_operation", "message": "这条审批不是删除文件。"},
        )
    existing = _find_trash_by_approval(approval_id)
    if existing is not None:
        # 幂等回执也先验归属：猜中 approval_id 不得拿到他人 path/backup_id。
        if not _trash_visible(context, existing):
            raise _neutral_not_found()
        return {
            "deleted": True,
            "already_executed": True,
            "path": existing.get("path"),
            "backup_id": existing.get("backup_id"),
            "message": "这条删除已经执行过了，文件已在回收站里。",
        }
    if str(approval.get("status") or "") != "approved":
        raise HTTPException(
            status_code=409,
            detail={
                "code": "approval_not_approved",
                "message": "这条删除还没通过审批，不能执行；拒绝后也不能执行。",
            },
        )
    from src.workflow.store import get_workflow_store

    run_id = approval.get("run_id")
    run = get_workflow_store().get_run(
        run_id if isinstance(run_id, str) else "")
    raw_inputs = (run or {}).get("inputs") if isinstance(run, dict) else None
    inputs = raw_inputs if isinstance(raw_inputs, dict) else {}
    # 容器 path/account 绝不 str() repr 当路径执行删除（trash-check）。
    logical_path = inputs.get("path")
    logical_path = logical_path if isinstance(logical_path, str) else ""
    account = inputs.get("account")
    account = account if isinstance(account, str) else ""
    if not logical_path:
        raise HTTPException(
            status_code=500,
            detail={"code": "approval_missing_path", "message": "这条审批里没有要删的文件路径，无法执行。"},
        )
    # 归属再校验：逻辑路径重新路由，Space 路径再验 membership
    # （审批后被移出 Space 的人猜 approval_id 也执行不了）；
    # 执行时不再拦 subtree —— 审批本身就是授权。
    route = _route(context, account or None, logical_path, for_write=True)
    owner, _, rel = route.owner, route.mode, route.inner
    if route.area == "shared" and route.role == "viewer":
        raise _neutral_not_found()
    if route.area == "public" and not context.is_root:
        # 旧公共区删除只由根执行，成员猜 approval_id 不得执行。
        raise _neutral_not_found()
    if not rel:
        raise HTTPException(status_code=400, detail="这条审批的路径无效，无法执行")
    _assert_not_internal_root_write(route, rel)
    abs_path = _route_abs(context, route)
    if not os.path.exists(abs_path):
        raise HTTPException(
            status_code=409,
            detail={"code": "file_already_gone", "message": "文件已经不在了（可能已被删掉），没有可备份的内容。"},
        )

    # 一单一次：移文件前原子消费（approved→executed，含过期谓词）。
    # 恢复会删回收站记录，旧口径下恢复后凭同一已批单可再删一次；
    # 消费后状态为 executed，再执行只得 409，须重新申请审批。
    def _approval_text(key):
        value = approval.get(key)
        return value if isinstance(value, str) else ""

    consumed = get_workflow_store().consume_approval(
        approval_id,
        operation="files.delete",
        def_id=_approval_text("def_id"),
        owner_account_id=_approval_text("owner_account_id"),
        submitted_by=_approval_text("submitted_by"),
    )
    if not consumed:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "approval_already_executed",
                "message": "这条删除审批已被消费或已过期，一单只能执行一次；要再删请重新申请。",
            },
        )
    # 条目目录必须新建：撞名/预置符号链接绝不共用（trash-check）。
    backup_id = ""
    backup_dir = ""
    for _attempt in range(3):
        candidate = uuid.uuid4().hex[:12]
        candidate_dir = os.path.join(_trash_root(), candidate)
        try:
            os.makedirs(candidate_dir, exist_ok=False)
        except FileExistsError:
            continue
        except OSError as exc:
            raise HTTPException(
                status_code=500,
                detail={"code": "fs_unavailable",
                        "message": "删除失败：回收站不可用。"}) from exc
        backup_id, backup_dir = candidate, candidate_dir
        break
    if not backup_id:
        raise HTTPException(
            status_code=500,
            detail={"code": "fs_unavailable",
                    "message": "删除失败：回收站条目撞名，请重试。"})
    stored_name = os.path.basename(rel)
    if stored_name == "backup.json":
        # 记录文件同名会覆盖刚移入的备份内容，换存名保内容。
        stored_name = "backup.json.trash"
    dest = os.path.join(backup_dir, stored_name)
    try:
        shutil.move(abs_path, dest)
    except OSError as exc:
        logger.warning("files: delete move failed %s: %s", abs_path, exc, exc_info=True)
        raise HTTPException(
            status_code=500,
            detail={
                "code": "fs_unavailable",
                "message": "删除失败：文件可能已被移动，或当前账号没有权限。",
            },
        )
    record = {
        "backup_id": backup_id,
        "approval_id": approval_id,
        "account": owner or "",
        "space_id": route.space_id or "",
        "area": route.area,
        "path": logical_path,
        "kind": inputs.get("kind") if inputs.get("kind") in ("文件", "文件夹")
        else ("文件夹" if os.path.isdir(dest) else "文件"),
        "deleted_by": context.principal,
        "deleted_at": time.time(),
        "stored_name": stored_name,
    }
    try:
        atomic_write_text(
            _trash_record_path(backup_id),
            json.dumps(record, ensure_ascii=False))
    except OSError as exc:
        # 记录写失败的条目在列表/恢复里不存在，报 deleted 即假成功：
        # 把文件移回原地并诚实报错（trash-check）。
        logger.warning("files: trash record write failed: %s", exc)
        try:
            shutil.move(dest, abs_path)
            os.rmdir(backup_dir)
        except OSError:
            logger.warning(
                "files: trash rollback failed, backup kept at %s", dest)
        raise HTTPException(
            status_code=500,
            detail={
                "code": "fs_unavailable",
                "message": "删除失败：回收站记录写不进去，文件已放回原地。",
            },
        ) from exc
    logger.info(
        "files: deleted %s -> trash %s by %s", logical_path, backup_id, context.principal
    )
    return {
        "deleted": True,
        "already_executed": False,
        "path": logical_path,
        "backup_id": backup_id,
        "restore": f"POST /v1/files/trash/{backup_id}/restore",
        "message": "文件已移进回收站，可恢复，不是直接删掉。",
    }


def _trash_visible(context: AccountContext,
                   record: Dict[str, Any]) -> bool:
    """回收站条目可见性：Space 条目先验 membership（共享区成员可见，
    私有区仅本人/根子树）；旧条目按账号树 + 跨 Space 守卫。"""
    if not isinstance(record, dict):
        return False
    space_id = record.get("space_id")
    space_id = space_id if isinstance(space_id, str) else ""
    account = record.get("account")
    account = account if isinstance(account, str) else ""
    # area 垃圾 fail-closed 不可见，绝不默认共享区（trash-check）。
    area = _judged_trash_area(record.get("area"), space=bool(space_id))
    if area is None:
        return False
    if space_id:
        if file_space.context_space_role(context, space_id) is None:
            return False
        if area == "private":
            return account == context.principal or (
                context.is_root and context.can_read(account))
        return True
    if not context.is_root and account != context.principal:
        return False
    if context.is_root and account and not context.can_read(account):
        return False
    if account and not file_space.legacy_private_allowed(
            context.principal, context.subtree, context.is_root, account):
        return False
    return True


@router.get("/trash")
def list_trash(
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """回收站列表（普通用户只见自己的，根账号见子树内的）。"""
    root = _trash_root()
    entries: List[Dict[str, Any]] = []
    if os.path.isdir(root):
        for name in sorted(os.listdir(root)):
            if os.path.islink(os.path.join(root, name)):
                continue
            record = _read_trash_record(name)
            if record is None:
                continue
            account = str(record.get("account") or "")
            if not _trash_visible(context, record):
                continue
            entries.append(
                {
                    "backup_id": name,
                    "approval_id": str(record.get("approval_id") or ""),
                    "account": account or None,
                    "space_id": str(record.get("space_id") or "") or None,
                    "area": str(record.get("area") or "") or None,
                    "path": str(record.get("path") or ""),
                    "kind": str(record.get("kind") or ""),
                    "deleted_by": str(record.get("deleted_by") or ""),
                    "deleted_at": record.get("deleted_at"),
                }
            )
    return {"count": len(entries), "entries": entries}


@router.post("/trash/{backup_id}/restore")
def restore_deleted_file(
    backup_id: str,
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """把回收站里的备份原样移回去（回滚一次删除）。"""
    record = _read_trash_record(backup_id)
    if record is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "backup_not_found", "message": "回收站里没有这份备份。"},
        )
    if not _trash_visible(context, record):
        raise _neutral_not_found()
    account = str(record.get("account") or "")
    logical_path = str(record.get("path") or "")
    # 恢复目标重新路由：Space 条目再验 membership，viewer 不得
    # 恢复共享区（只读），私有区恢复落 Space 私有根。
    route = _route(context, account or None, logical_path, for_write=True)
    if route.area == "shared" and route.role == "viewer":
        raise HTTPException(
            status_code=403, detail="只读成员不能恢复 Space 共享区的文件")
    if route.area == "public" and not context.is_root:
        raise _neutral_not_found()
    rel = route.inner
    if not rel:
        raise HTTPException(status_code=400, detail="这份备份的路径无效，无法恢复")
    _assert_not_internal_root_write(route, rel)
    abs_path = _resolve(rel, route.physical_root,
                        within_account=route.within_account,
                        context=context, mode=route.mode)
    if os.path.exists(abs_path):
        raise HTTPException(
            status_code=409,
            detail={"code": "restore_target_exists", "message": "原位置已经有同名文件，先改名或移走它再恢复。"},
        )
    # stored_name 只认单层普通名：空名/.. 会把条目目录/回收站根
    # 当备份移走，backup.json 是记录本身（trash-check）。
    stored_name = _judged_stored_name(record.get("stored_name"))
    backup_dir = os.path.join(_trash_root(), backup_id)
    if stored_name is None or os.path.islink(backup_dir):
        raise HTTPException(
            status_code=500,
            detail={"code": "backup_missing", "message": "备份文件找不到了，恢复不了。"},
        )
    stored = os.path.join(backup_dir, stored_name)
    if not os.path.lexists(stored):
        raise HTTPException(
            status_code=500,
            detail={"code": "backup_missing", "message": "备份文件找不到了，恢复不了。"},
        )
    parent = os.path.dirname(abs_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    try:
        shutil.move(stored, abs_path)
    except OSError as exc:
        logger.warning("files: restore failed %s: %s", stored, exc, exc_info=True)
        raise HTTPException(
            status_code=500,
            detail={
                "code": "fs_unavailable",
                "message": "恢复失败：目标位置可能已被占用，或当前账号没有权限。",
            },
        )
    try:
        os.unlink(_trash_record_path(backup_id))
        os.rmdir(os.path.join(_trash_root(), backup_id))
    except OSError:  # pragma: no cover - 残留空目录不影响恢复结果
        pass
    logger.info(
        "files: restored %s from trash %s by %s", logical_path, backup_id, context.principal
    )
    return {"restored": True, "path": logical_path, "backup_id": backup_id}


# ─── 回收站彻底删除（不可逆，二次确认）──────────────────────
#
# ``POST /v1/files/trash/{backup_id}/purge`` 删单条，
# ``POST /v1/files/trash/purge-all`` 清空调用者可删的全部条目。
# 两者都必须显式 ``{"confirm": true}``（前端先二次确认再发），
# 没确认一律 400 且什么都不删。授权与恢复同门：先过
# ``_trash_visible``（他人/跨 Space 猜 id 一律中性 404，与不存在
# 不可区分），Space 共享区 viewer 只读 403，旧公共区只根可删。
# 清空只删调用者自己可删的集合：不可见条目不计数、不泄漏，
# 可见但不可删（viewer 共享区）如实报 skipped。每次真删写审计。


class TrashPurgeRequest(BaseModel):
    confirm: StrictBool = Field(
        False, description="必须显式传 true 才彻底删除（不可逆）")


def _audit_trash_purge(context: AccountContext, action: str,
                       details: Dict[str, Any]) -> None:
    """彻底删除审计；写失败只记日志，不把已完成的删除变成 500
    （与 channels/org 审计同口径）。"""
    try:
        from src.kernels.audit import AuditEventType, AuditScope, log_event

        log_event(
            AuditEventType.STATE_CHANGE,
            context.principal or "system",
            AuditScope.L1,
            "allow",
            {"action": action, **details},
        )
    except Exception:  # noqa: BLE001 - 审计失败不能拖垮删除接口
        logger.warning("files: trash purge audit failed: %s", action)


def _trash_purge_gate(context: AccountContext,
                      record: Dict[str, Any]) -> Optional[str]:
    """可彻底删除返回 None；否则返回拒绝种类。

    ``"neutral"`` = 中性 404（他人/跨 Space/公共区非根，与不存在
    同形）；``"viewer"`` = 403（Space 共享区只读成员，条目本就
    对其可见，明示只读不泄漏新信息）。"""
    if not _trash_visible(context, record):
        return "neutral"
    space_id = record.get("space_id")
    space_id = space_id if isinstance(space_id, str) else ""
    area = _judged_trash_area(record.get("area"), space=bool(space_id))
    if space_id:
        role = file_space.context_space_role(context, space_id)
        if role is None:
            return "neutral"
        if area == "shared" and role == "viewer":
            return "viewer"
        return None
    if area == "public" and not context.is_root:
        return "neutral"
    return None


def _purge_trash_entry(backup_id: str) -> None:
    """物理删除一条回收站备份目录。backup_id 先过正则，目录必须
    是回收站根的直接子项；目录本身是符号链接时只摘链接、绝不
    跟随删目标。失败抛 OSError 由调用方转诚实 500。"""
    if not _valid_backup_id(backup_id):
        raise OSError("invalid backup id")
    root = os.path.realpath(_trash_root())
    backup_dir = os.path.join(_trash_root(), backup_id)
    if os.path.islink(backup_dir):
        os.unlink(backup_dir)
        return
    if os.path.dirname(os.path.realpath(backup_dir)) != root:
        raise OSError("backup dir escapes trash root")
    shutil.rmtree(backup_dir)


def _require_purge_confirm(payload: TrashPurgeRequest) -> None:
    # 只有真 True 是确认："false" 直构绝不真删（trash-check）。
    if not _judged_confirm(payload):
        raise HTTPException(
            status_code=400,
            detail={
                "code": "trash_purge_confirm_required",
                "message": "彻底删除不可恢复，请先确认（confirm: true）。",
            },
        )


@router.post("/trash/{backup_id}/purge")
def purge_deleted_file(
    backup_id: str,
    payload: TrashPurgeRequest,
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """彻底删除回收站里的一份备份（不可逆，须 confirm: true）。"""
    record = _read_trash_record(backup_id)
    if record is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "backup_not_found", "message": "回收站里没有这份备份。"},
        )
    gate = _trash_purge_gate(context, record)
    if gate == "neutral":
        raise _neutral_not_found()
    if gate == "viewer":
        raise HTTPException(
            status_code=403, detail="只读成员不能彻底删除 Space 共享区的文件")
    _require_purge_confirm(payload)
    logical_path = str(record.get("path") or "")
    try:
        _purge_trash_entry(backup_id)
    except OSError as exc:
        logger.warning("files: trash purge failed %s: %s", backup_id, exc,
                       exc_info=True)
        raise HTTPException(
            status_code=500,
            detail={
                "code": "fs_unavailable",
                "message": "彻底删除失败：备份可能已被移动，或当前账号没有权限。",
            },
        )
    _audit_trash_purge(context, "files.trash.purge", {
        "backup_id": backup_id,
        "path": logical_path,
        "space_id": str(record.get("space_id") or ""),
        "area": str(record.get("area") or ""),
        "account": str(record.get("account") or ""),
    })
    logger.info(
        "files: purged %s from trash %s by %s",
        logical_path, backup_id, context.principal)
    return {"purged": True, "path": logical_path, "backup_id": backup_id}


@router.post("/trash/purge-all")
def purge_all_deleted_files(
    payload: TrashPurgeRequest,
    context: AccountContext = Depends(require_account_principal),
) -> Dict[str, Any]:
    """清空回收站中调用者可删的全部条目（不可逆，须 confirm: true）。

    只动自己可见且可删的集合；他人/跨 Space 条目不删、不计数。
    可见但不可删（viewer 共享区）计入 skipped 如实返回。"""
    _require_purge_confirm(payload)
    root = _trash_root()
    purged: List[str] = []
    skipped = 0
    failed: List[str] = []
    if os.path.isdir(root):
        for name in sorted(os.listdir(root)):
            if os.path.islink(os.path.join(root, name)):
                continue
            record = _read_trash_record(name)
            if record is None:
                continue
            gate = _trash_purge_gate(context, record)
            if gate == "neutral":
                continue
            if gate == "viewer":
                skipped += 1
                continue
            try:
                _purge_trash_entry(name)
            except OSError as exc:
                logger.warning("files: trash purge-all failed %s: %s",
                               name, exc, exc_info=True)
                failed.append(name)
                continue
            purged.append(name)
    _audit_trash_purge(context, "files.trash.purge_all", {
        "purged_count": len(purged),
        "purged_backup_ids": purged,
        "skipped_count": skipped,
        "failed_count": len(failed),
    })
    logger.info(
        "files: purged %d trash entries by %s (skipped %d, failed %d)",
        len(purged), context.principal, skipped, len(failed))
    return {
        "purged": len(purged),
        "backup_ids": purged,
        "skipped": skipped,
        "failed": failed,
    }
