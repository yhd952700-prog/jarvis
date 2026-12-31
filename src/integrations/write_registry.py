"""适配器写类方法登记表（S3-4 GATE · D2 中央收口）。

背景（S3-3 SHELF 台账 D2）：27 个适配器约 339 个写类公开方法零审批
标注。本模块是中央强制的登记来源：

* 分类口径与 SHELF 的 AST 前缀启发式同族——公开方法名以写动词前缀
  开头即写类；适配器可用类属性 ``WRITE_OPERATIONS`` 显式补充、
  ``READ_OPERATIONS`` 显式豁免（豁免优先，须写明理由在类注释里）。
* :class:`src.integrations.base_adapter.BaseIntegrationAdapter` 在
  子类定义时（``__init_subclass__``）按本表把写方法统一包上审批门
  （见 ``approval_gate``），不逐个给 339 个方法打补丁。
* :func:`coverage_report` 产出机器可读覆盖清单：收口前未标注数、
  登记数、以及「绕过网关的未标注写操作」——后者按构造应为 0：
  凡登记在册的写方法其类函数都带 ``_approval_gated`` 标记；
  任何没带标记的写方法都会出现在 ``bypassing`` 里被测试抓出。

函数式模块（google_workspace / whatsapp_business）不是 Base 适配器，
不在本表范围：它们的写动作走 channels 既有审批链，口径已在各自
模块 docstring 注明，覆盖清单里单独列为 out_of_scope 说明，不冒充 0。
"""

from __future__ import annotations

import ast
import inspect
from pathlib import Path
from typing import Any, Dict, List, Set

from src.common.atomic_write import read_bounded_text

#: 写动词前缀（与 SHELF step4 扫描同族并扩充同义词）。
WRITE_PREFIXES = (
    "create_", "update_", "delete_", "remove_", "add_", "send_",
    "post_", "upload_", "set_", "edit_", "modify_", "archive_",
    "unarchive_", "publish_", "invite_", "assign_", "unassign_",
    "move_", "merge_", "close_", "reopen_", "enable_", "disable_",
    "subscribe_", "unsubscribe_", "follow_", "unfollow_", "pin_",
    "unpin_", "cancel_", "submit_", "trigger_", "execute_", "run_",
    "import_", "grant_", "revoke_", "share_", "unshare_", "restore_",
    "rename_", "lock_", "unlock_", "block_", "unblock_", "mute_",
    "unmute_", "ban_", "kick_", "approve_", "reject_", "reply_",
    "react_", "like_", "unlike_", "bookmark_", "unbookmark_",
    "attach_", "detach_", "insert_", "upsert_", "patch_", "put_",
    "write_", "push_", "sync_", "transfer_", "refund_", "charge_",
    "pay_", "checkout_", "fulfill_", "mark_", "clear_", "purge_",
    "reset_", "start_", "stop_", "pause_", "resume_", "retry_",
    "schedule_", "unschedule_", "register_", "unregister_",
    "activate_", "deactivate_", "connect_", "disconnect_",
)

#: 生命周期/连接方法不是业务写操作（connect/disconnect 只建/断通道，
#: 真正的写在通道上的业务方法里发生），不入写表。
_LIFECYCLE = {"connect", "disconnect", "connect_server", "disconnect_all"}


def is_write_method_name(name: str) -> bool:
    if name.startswith("_") or name in _LIFECYCLE:
        return False
    return any(name.startswith(p) for p in WRITE_PREFIXES)


def _operation_names(value: Any) -> Set[str]:
    # 裸串此前逐字拆成单字母名单（adapter-check）。
    if isinstance(value, (list, tuple, set, frozenset)):
        return {v for v in value if isinstance(v, str)}
    return set()


def write_methods_of(cls: type) -> List[str]:
    """一个适配器类的写方法名（本类及继承链上的公开方法，含显式登记）。"""
    explicit: Set[str] = set()
    exempt: Set[str] = set()
    for klass in cls.__mro__:
        explicit |= _operation_names(
            getattr(klass, "WRITE_OPERATIONS", ()))
        exempt |= _operation_names(
            getattr(klass, "READ_OPERATIONS", ()))
    names: Set[str] = set()
    for klass in cls.__mro__:
        if klass is object:
            continue
        for name, member in vars(klass).items():
            if name.startswith("_"):
                continue
            # @staticmethod/@classmethod 写方法此前不入表绕门。
            if not (inspect.isfunction(member)
                    or inspect.ismethod(member)
                    or isinstance(member, (staticmethod, classmethod))):
                continue
            if is_write_method_name(name) or name in explicit:
                names.add(name)
    return sorted(names - exempt - _LIFECYCLE)


def scan_adapter_sources(package_dir: Path | None = None) -> Dict[str, Any]:
    """AST 扫描全部 ``*_adapter.py``：每类写方法数与审批标注命中数。

    ``approval_annotation_hits`` 口径同 SHELF：源码里出现审批衔接字样
    （approval_gate / WriteApprovalGate / requires_approval）的计数，
    收口前用于证明「未标注」基线。
    """
    root = package_dir or Path(__file__).resolve().parent
    per_adapter: Dict[str, Any] = {}
    total_write = 0
    total_unannotated = 0
    for path in sorted(root.glob("*_adapter.py")):
        if path.stem == "base_adapter":
            continue  # 基类本身不是适配器，其本地配置方法不入写表
        source = read_bounded_text(path)
        tree = ast.parse(source)
        methods: List[str] = []
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                for item in node.body:
                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        if is_write_method_name(item.name):
                            methods.append(item.name)
        hits = sum(
            source.count(token)
            for token in ("WriteApprovalGate", "requires_approval", "_approval_gate.require")
        )
        unannotated = len(methods) if hits == 0 else 0
        per_adapter[path.stem] = {
            "write_methods": sorted(set(methods)),
            "n_write": len(set(methods)),
            "approval_annotation_hits": hits,
            "unannotated_write_methods": unannotated,
        }
        total_write += len(set(methods))
        total_unannotated += unannotated
    return {
        "per_adapter": per_adapter,
        "total_write_methods": total_write,
        "unannotated_before": total_unannotated,
    }


def coverage_report() -> Dict[str, Any]:
    """机器可读覆盖清单：登记在册写方法 vs 绕过网关的未标注写操作。

    绕过判定：扫描到的每个 Base 适配器写方法，其类函数必须带
    ``_approval_gated`` 标记（由 base_adapter 的子类钩子统一打上）；
    没带标记的即绕过。函数式模块单列 out_of_scope，不计入绕过。
    """
    from .base_adapter import BaseIntegrationAdapter

    scan = scan_adapter_sources()
    registered: Dict[str, List[str]] = {}
    bypassing: List[str] = []
    import src.integrations as pkg

    for public_name in pkg.__all__:
        if not public_name.endswith("Adapter"):
            continue
        cls = getattr(pkg, public_name)
        if not (inspect.isclass(cls) and issubclass(cls, BaseIntegrationAdapter)):
            continue
        methods = write_methods_of(cls)
        if methods:
            registered[public_name] = methods
        for name in methods:
            fn = inspect.getattr_static(cls, name, None)
            gated = getattr(fn, "_approval_gated", False) or getattr(
                getattr(fn, "__func__", None), "_approval_gated", False)
            if not gated:
                bypassing.append(f"{public_name}.{name}")
    return {
        "scan": scan,
        "registered_adapters": len(registered),
        "registered_write_methods": sum(len(v) for v in registered.values()),
        "registered": registered,
        "bypassing_unannotated_write_ops": sorted(bypassing),
        "bypass_count": len(bypassing),
        "out_of_scope": [
            "google_workspace (functional module; writes go through channels approval chain)",
            "whatsapp_business (functional module; writes go through channels approval chain)",
        ],
    }


__all__ = [
    "WRITE_PREFIXES",
    "coverage_report",
    "is_write_method_name",
    "scan_adapter_sources",
    "write_methods_of",
]
