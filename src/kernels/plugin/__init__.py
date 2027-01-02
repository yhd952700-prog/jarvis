"""Plugin Registry — Central plugin management for Jarvis AI OS · 贾维斯智能中枢 v3.0

The Plugin Kernel provides a centralized registry for discovering, loading,
and managing kernel plugins. Supports hot-loading, version compatibility,
and scope-aware plugin activation.

依据 Definition Lock §115: Plugin Registry 必须能够
- register_plugin(name, version, kernel_type, capabilities, compatibility)
- unregister_plugin(plugin_id)
- discover_plugins(kernel_type, scope, min_version, max_version)
- list_active_plugins() → List[PluginInfo]
- load_plugin(plugin_id) → PluginInterface  # 已实现：真实 importlib 加载 + PluginInterface 子类实例化
- Plugin version compatibility checking (semver-aware)
"""
from __future__ import annotations
from src.common.policy_value import TRUTHY_WORDS
from src.kernels._base import Kernel, KernelLifecycle

from dataclasses import dataclass, field
from datetime import UTC, datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Tuple
from enum import Enum
import sys
import threading
import time
from pathlib import Path
import importlib
import importlib.util
import json
import logging
import os

from src.kernels._crosscutting import kernel_action, mark_action_denied

# The real plugin contract lives in src.plugins.base. We alias it here as
# PluginInterface so the loader/activator can depend on a single, honest type.
# This import is safe: src.plugins.base only depends on abc/typing/dataclasses
# and never imports the kernel layer, so there is no circular dependency.
from src.plugins.base import Plugin as PluginInterface, PluginMetadata
from src.common.data_paths import legacy_plugins_dir, resolve_store_path
from src.common.atomic_write import atomic_write_json as _atomic_write_json, load_json_file
from src.common.atomic_write import atomic_write_text
from src.common.redaction import redact_log_text
from src.common.plugin_value import (
    capabilities_or_empty, capabilities_or_none, dict_or_empty,
    dict_or_none, label_or_none, module_path_or_none,
    plugin_id_or_none, scope_or_none, text_or_empty,
)
from src.common.version_value import (
    judged_version_text, version_eq, version_ge,
)


def _default_registry_dir() -> str:
    """插件索引（``registry_index.json``）的默认目录。

    这是**运行时状态**，不是源码：旧实现用 cwd 相对的 ``"./plugins"``，于是
    一次运行就会在共享开发目录 / 源码目录里写下未跟踪的
    ``registry_index.json``（以及归档的 ``registry_index.retired.json``），
    只设 ``JARVIS_DATA_DIR`` 也拦不住。现统一按数据根解析：
    ``JARVIS_WORKSPACE_ROOT`` > ``JARVIS_DATA_DIR`` > ``<repo>/plugins``。
    """
    return resolve_store_path(
        "plugins",
        legacy_plugins_dir(),
        workspace=True,
    )


def _version_ge(a: str, b: str) -> bool:
    """Return ``True`` when version ``a`` is >= version ``b`` (PEP 440).

    判定委托 src.common.version_value（version-check 续批 b）：
    任一侧垃圾读 False，绝不字符串回落——旧回落让 "zzz" >=
    "2.0.2" 为真，垃圾上限/垃圾当前版本直接放行激活。
    """
    return version_ge(a, b)


def _check_plugin_kernel_compat(info: "PluginInfo") -> Optional[str]:
    """按 ``compatibility`` 声明校验插件与当前内核版本，返回中文不兼容原因。

    历史实现只在 ``discover_plugins`` 的 ``min_version``/``max_version`` 过滤时
    看插件自身版本，``PluginInfo.compatibility`` 从未在激活前被消费。这里识别
    常见字段（``kernel_version`` 精确要求、``min_kernel_version`` /
    ``max_kernel_version`` 边界，兼容 ``api_version`` 别名）；未声明则视为兼容。
    """
    compat = info.compatibility or {}
    if not isinstance(compat, dict) or not compat:
        return None
    import os

    current = (os.environ.get("JARVIS_KERNEL_VERSION") or "").strip()
    if not current:
        try:
            from src.version import APP_VERSION

            current = str(APP_VERSION)
        except Exception:  # pragma: no cover - 版本模块缺失时放弃校验
            return None

    if judged_version_text(current) is None:
        return f"插件 {info.name} 的当前内核版本无效，拒绝激活。"

    def _bound(*keys):
        for key in keys:
            value = compat.get(key)
            if value is not None and value != "":
                return value
        return None

    exact = _bound("kernel_version", "api_version")
    minimum = _bound("min_kernel_version", "kernel_min")
    maximum = _bound("max_kernel_version", "kernel_max")
    for bound in (exact, minimum, maximum):
        if bound is not None and judged_version_text(bound) is None:
            return f"插件 {info.name} 的内核版本声明无效，拒绝激活。"

    if exact is not None and not version_eq(current, exact):
        return (
            f"插件 {info.name} 需要内核版本 {exact}，当前为 {current}；"
            "请安装匹配版本的内核或改用兼容插件。"
        )
    if minimum is not None and not _version_ge(current, minimum):
        return (
            f"插件 {info.name} 需要内核版本 >= {minimum}，当前为 {current}；"
            "请升级内核后重试。"
        )
    if maximum is not None and not _version_ge(maximum, current):
        return (
            f"插件 {info.name} 需要内核版本 <= {maximum}，当前为 {current}；"
            "请降级内核或改用兼容插件。"
        )
    return None


def _json_default(obj: Any) -> Any:
    """JSON serializer for types not natively supported.

    PluginInfo (and its nested state) may carry ``datetime`` fields such as
    ``loaded_at`` / ``unloaded_at`` that ``json.dump`` cannot serialize by
    default. Convert them to ISO-8601 strings on the way out so any code
    path that persists the registry index (unregister / activate / deactivate)
    does not crash with ``TypeError: Object of type datetime is not JSON
    serializable``.
    """
    if isinstance(obj, datetime):
        return obj.isoformat()
    raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")


def _prune_placeholders_enabled() -> bool:
    """是否在启动时剔除无入口的历史占位行（默认开启）。

    置 ``JARVIS_PLUGIN_PRUNE_PLACEHOLDERS=0`` 即为回滚开关：保留原注册表，
    占位行重新可被读取（但仍不可激活，列表也不会显示）。
    """
    from src.common.env_parse import env_flag

    return env_flag("JARVIS_PLUGIN_PRUNE_PLACEHOLDERS")


# Valid L0-L7 scopes (same hierarchy as resource/capability/security kernels).
_VALID_SCOPES = {f"L{i}" for i in range(8)}


class PluginStatus(str, Enum):
    """Plugin lifecycle status."""
    DISCOVERED = "discovered"
    REGISTERED = "registered"
    LOADING = "loading"
    ACTIVE = "active"
    FAILED = "failed"
    UNLOADED = "unloaded"


@dataclass
class PluginInfo:
    """Metadata for a registered plugin."""
    plugin_id: str
    name: str
    version: str
    kernel_type: str
    capabilities: List[str]
    scope: str
    compatibility: Dict[str, Any]
    status: PluginStatus = PluginStatus.DISCOVERED
    loaded_at: Optional[datetime] = None
    unloaded_at: Optional[datetime] = None
    error: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    # Python import path of the module that contains the concrete
    # PluginInterface subclass (e.g. "src.plugins.builtin.example_capability_plugin").
    # Honest loader requires this to actually import + instantiate the plugin.
    module_path: Optional[str] = None

    @property
    def activatable(self) -> bool:
        """是否声明了模块入口（必要条件，不代表一定能加载成功）。

        内置能力（builtin）由代码在进程内注册，不需要外部模块入口，视为可用。
        兼容历史登记：部分条目把 ``module_path`` 只写在 metadata 里。
        没有入口的条目（历史占位）永远无法激活，启用列表不应把它们
        渲染成可点击的按钮。
        """
        return bool(
            self.is_builtin
            or module_path_or_none(self.module_path)
            or module_path_or_none(
                dict_or_empty(self.metadata).get("module_path"))
        )

    @property
    def usable_without_module(self) -> bool:
        """内置能力由代码在进程内注册，不需要外部模块入口。"""
        return self.kernel_type == "builtin"

    @property
    def is_builtin(self) -> bool:
        """Return True for built-in plugins shipped with the OS."""
        return self.kernel_type == "builtin"


class PluginRegistry(Kernel):
    """Central plugin registry with discovery, loading, and lifecycle management."""
    lifecycle: KernelLifecycle = KernelLifecycle.UNINITIALIZED

    def __init__(self, registry_path: Optional[str] = None):
        self._registry_path = (
            Path(registry_path) if registry_path else Path(_default_registry_dir())
        )
        self._plugins: Dict[str, PluginInfo] = {}
        self._loaded: Dict[str, Any] = {}
        self._lock = threading.RLock()
        self._registry_path.mkdir(parents=True, exist_ok=True)

        # Load existing registry index on init
        self._reload_index()

    def _reload_index(self) -> None:
        """Reload the plugin registry index from disk.

        Stored rows are judged one by one (plugin-check): a corrupt
        file or one bad row must never crash startup or poison the
        good rows; bad rows are skipped, first id wins.
        """
        index_path = self._registry_path / "registry_index.json"
        if not index_path.exists():
            return
        try:
            data = load_json_file(index_path)
        except (OSError, ValueError) as exc:
            logging.getLogger(__name__).warning(
                "plugin registry index unreadable, starting empty: %s", exc)
            return
        if not isinstance(data, dict) or not isinstance(
                data.get("plugins", []), list):
            logging.getLogger(__name__).warning(
                "plugin registry index shape invalid, starting empty")
            return
        kept_rows: List[Dict[str, Any]] = []
        retired_rows: List[Dict[str, Any]] = []
        prune_placeholders = _prune_placeholders_enabled()
        for pdata in data.get("plugins", []):
            info = self._info_from_row(pdata)
            if info is None or info.plugin_id in self._plugins:
                continue
            if not info.module_path and not info.is_builtin:
                if prune_placeholders:
                    retired_rows.append(pdata)
                    continue
                self._plugins[info.plugin_id] = info
                continue
            self._plugins[info.plugin_id] = info
            kept_rows.append(pdata)
        if retired_rows:
            self._retire_placeholder_rows(data, kept_rows, retired_rows)

    @staticmethod
    def _info_from_row(pdata: Any) -> Optional[PluginInfo]:
        if not isinstance(pdata, dict):
            return None
        plugin_id = plugin_id_or_none(pdata.get("plugin_id"))
        name = label_or_none(pdata.get("name"))
        version = label_or_none(pdata.get("version"))
        kernel_type = label_or_none(pdata.get("kernel_type"))
        scope = scope_or_none(pdata.get("scope"))
        if None in (plugin_id, name, version, kernel_type, scope):
            return None
        try:
            status = PluginStatus(pdata.get("status", "discovered"))
        except ValueError:
            return None
        metadata = dict_or_empty(pdata.get("metadata"))
        module_path = module_path_or_none(pdata.get("module_path")) \
            or module_path_or_none(metadata.get("module_path"))

        def _stamp(key):
            raw = pdata.get(key)
            if not isinstance(raw, str) or not raw:
                return None
            try:
                return datetime.fromisoformat(raw)
            except ValueError:
                return None

        info = PluginInfo(
            plugin_id=plugin_id, name=name, version=version,
            kernel_type=kernel_type,
            capabilities=capabilities_or_empty(pdata.get("capabilities")),
            scope=scope,
            compatibility=dict_or_empty(pdata.get("compatibility")),
            status=status, loaded_at=_stamp("loaded_at"),
            unloaded_at=_stamp("unloaded_at"),
            error=text_or_empty(pdata.get("error")) or None,
            metadata=metadata, module_path=module_path,
        )
        # Restart: persisted ACTIVE is history, no live instance.
        if info.status == PluginStatus.ACTIVE:
            info.status = PluginStatus.REGISTERED
            info.loaded_at = None
            info.error = None
        return info

    def _retire_placeholder_rows(
        self,
        data: Dict[str, Any],
        kept_rows: List[Dict[str, Any]],
        retired_rows: List[Dict[str, Any]],
    ) -> None:
        """把无入口的历史占位行移出启用注册表，并归档一份可回滚副本。

        幂等：只有真的发现无入口行时才改写文件；下次启动已无候选，文件不再变化。
        零影响：保留行按原始字段原样写回，``module_path`` 有值的条目一条都不动。
        回滚：把 ``registry_index.retired.json`` 的 ``entries`` 重新追加回
        ``registry_index.json`` 的 ``plugins`` 数组并重启即可。
        """
        archive_path = self._registry_path / "registry_index.retired.json"
        archive: Dict[str, Any] = {}
        if archive_path.exists():
            try:
                archive = load_json_file(archive_path)
            except (OSError, json.JSONDecodeError):
                archive = {}
        raw_entries = archive.get("entries", []) \
            if isinstance(archive, dict) else []
        entries: List[Dict[str, Any]] = [
            e for e in raw_entries if isinstance(e, dict)] \
            if isinstance(raw_entries, list) else []
        seen = {(e.get("plugin_id"), e.get("version")) for e in entries}
        for row in retired_rows:
            key = (row.get("plugin_id"), row.get("version"))
            if key in seen:
                continue
            entries.append(row)
            seen.add(key)
        payload = {
            "archived_at": datetime.now(timezone.utc).isoformat(),
            "reason": "历史占位条目没有可加载的模块入口，已从启用注册表移除。",
            "restore": (
                "把 entries 追加回 registry_index.json 的 plugins 数组，"
                "并设置环境变量 JARVIS_PLUGIN_PRUNE_PLACEHOLDERS=0 后重启即可恢复"
                "（这些条目仍然不可激活）。"
            ),
            "entries": entries,
        }
        _atomic_write_json(archive_path, payload)
        data["plugins"] = kept_rows
        _atomic_write_json(self._registry_path / "registry_index.json", data)

    @kernel_action("plugin.register_plugin")
    def register_plugin(
        self,
        name: str,
        version: str,
        kernel_type: str,
        capabilities: List[str],
        scope: str,
        compatibility: Optional[Dict[str, Any]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        plugin_id: Optional[str] = None,
        module_path: Optional[str] = None,
    ) -> PluginInfo:
        """Register a new plugin in the registry (scope-validated L0-L7).

        ``plugin_id`` and ``module_path`` are optional: OS kernels keep the
        auto-generated ``kernel_type:name:version`` id, whereas built-in
        loadable plugins pass a clean id (no colons) and the import path of
        their ``PluginInterface`` subclass so the loader can actually import it.
        """
        clean_scope = scope_or_none(scope)
        if clean_scope is None:
            raise ValueError(f"Invalid plugin scope: {scope!r} (must be L0-L7)")
        name = label_or_none(name)
        version = label_or_none(version)
        kernel_type = label_or_none(kernel_type)
        caps = capabilities_or_none(capabilities)
        compatibility = dict_or_none(compatibility)
        metadata = dict_or_none(metadata)
        if None in (name, version, kernel_type, caps,
                    compatibility, metadata):
            raise ValueError("Invalid plugin registration shape")
        if plugin_id is not None:
            plugin_id = plugin_id_or_none(plugin_id)
            if plugin_id is None:
                raise ValueError("Invalid plugin id")
        if module_path is not None:
            module_path = module_path_or_none(module_path)
            if module_path is None:
                raise ValueError("Invalid plugin module_path")
        scope = clean_scope
        capabilities = caps
        with self._lock:
            if plugin_id is None:
                plugin_id = f"{kernel_type}:{name}:{version}"

            info = PluginInfo(
                plugin_id=plugin_id,
                name=name,
                version=version,
                kernel_type=kernel_type,
                capabilities=capabilities,
                scope=scope,
                compatibility=compatibility,
                status=PluginStatus.REGISTERED,
                metadata=metadata,
                module_path=module_path,
            )

            self._plugins[plugin_id] = info
            self._save_index()

            audit_log(
                event_type="plugin_register",
                principal_id="system",
                permission="plugin:manage",
                scope="L1",
                result="allowed",
                reason=f"Plugin {name} v{version} registered for {kernel_type}",
            )

            return info

    @kernel_action("plugin.unregister_plugin")
    def unregister_plugin(self, plugin_id: str, reason: str = "") -> bool:
        """Unregister a plugin from the registry."""
        plugin_id = plugin_id_or_none(plugin_id)
        with self._lock:
            if plugin_id is None or plugin_id not in self._plugins:
                mark_action_denied(f"unregister rejected: unknown plugin {plugin_id!r}")
                return False

            info = self._plugins[plugin_id]
            info.status = PluginStatus.UNLOADED
            info.unloaded_at = datetime.now(timezone.utc)

            # Remove from loaded if currently loaded
            if plugin_id in self._loaded:
                del self._loaded[plugin_id]

            self._save_index()

            audit_log(
                event_type="plugin_unregister",
                principal_id="system",
                permission="plugin:manage",
                scope="L1",
                result="allowed",
                reason=f"Plugin {info.name} v{info.version} unregistered: {reason}",
            )

            return True

    def discover_plugins(
        self,
        kernel_type: Optional[str] = None,
        scope: Optional[str] = None,
        min_version: Optional[str] = None,
        max_version: Optional[str] = None,
    ) -> List[PluginInfo]:
        """Discover plugins matching filter criteria."""
        if kernel_type is not None:
            kernel_type = label_or_none(kernel_type)
            if kernel_type is None:
                return []
        if scope is not None:
            scope = scope_or_none(scope)
            if scope is None:
                return []
        for bound in (min_version, max_version):
            if bound is not None and judged_version_text(bound) is None:
                return []
        with self._lock:
            results = []

            for info in self._plugins.values():
                # Kernel type filter
                if kernel_type and info.kernel_type != kernel_type:
                    continue

                # Scope filter
                if scope and info.scope != scope:
                    continue

                # Version filters -- semantic (PEP 440) comparison, not strings.
                if min_version and not _version_ge(info.version, min_version):
                    continue
                if max_version and not _version_ge(max_version, info.version):
                    continue

                results.append(info)

            return results

    def get_plugin(self, plugin_id: str) -> Optional[PluginInfo]:
        """Get plugin info by ID."""
        plugin_id = plugin_id_or_none(plugin_id)
        if plugin_id is None:
            return None
        with self._lock:
            return self._plugins.get(plugin_id)

    def list_plugins(self) -> List[PluginInfo]:
        """Return a snapshot of every registered plugin (copy, thread-safe)."""
        with self._lock:
            return list(self._plugins.values())

    def get_loaded_plugin(self, plugin_id: str) -> Optional["PluginInterface"]:
        """Return the live plugin instance for an activated plugin, if any.

        The gateway uses this to execute real capabilities instead of
        constructing a second stub instance for every request.
        """
        plugin_id = plugin_id_or_none(plugin_id)
        if plugin_id is None:
            return None
        with self._lock:
            return self._loaded.get(plugin_id)

    def load_plugin(self, plugin_id: str) -> Optional["PluginInterface"]:
        """Load a registered plugin into memory and return a real instance.

        Honest loader: looks up the plugin's ``module_path`` (stored on the
        ``PluginInfo`` or in its ``metadata``), imports the module via
        ``importlib.import_module``, finds the concrete ``PluginInterface``
        subclass, instantiates it, and caches it in ``self._loaded``. Returns
        ``None`` (and marks the plugin FAILED with a real reason) if anything is
        missing — never a fake / stub instance.

        盘上插件（R5-7）：同时接受 ``plugins.plugin_base.BasePlugin`` 子类
        （仓库根 60 个插件的基类，与 PluginInterface 互不相干）与按文件位置
        登记的 V7 布局（``metadata["module_file"]``）。BasePlugin 实例化
        优先无参，``TypeError`` 时退回 ``cls(metadata)``；实例化后依次调
        ``initialize()`` 与 ``activate()``，任一返回 False 或抛错即 FAILED。
        """
        plugin_id = plugin_id_or_none(plugin_id)
        if plugin_id is None:
            return None
        with self._lock:
            info = self._plugins.get(plugin_id)
            if not info:
                return None

            metadata = dict_or_empty(info.metadata)
            module_path = module_path_or_none(info.module_path) \
                or module_path_or_none(metadata.get("module_path"))
            module_file = metadata.get("module_file")
            if not isinstance(module_file, str) or not module_file:
                module_file = None
            if not module_path and not module_file:
                info.status = PluginStatus.FAILED
                info.error = "未登记可加载模块入口（module_path 为空），该条目属于历史占位，无法激活。"
                self._save_index()
                return None

            try:
                if module_path:
                    _ensure_repo_plugins_package()
                    module = importlib.import_module(module_path)
                else:
                    module = _load_plugin_file(Path(str(module_file)))
            except Exception as exc:
                info.status = PluginStatus.FAILED
                info.error = (
                    f"无法导入插件模块 {module_path or module_file}：{exc}"
                )
                self._save_index()
                return None

            # Find the concrete plugin class: PluginInterface subclass first
            # (existing behavior), else a disk BasePlugin subclass (R5-7).
            plugin_cls = _find_disk_plugin_class(module)
            if plugin_cls is None:
                info.status = PluginStatus.FAILED
                info.error = (
                    f"模块 {module_path or module_file} 中未找到插件入口类"
                    "（PluginInterface 或 BasePlugin 子类）。"
                )
                self._save_index()
                return None

            try:
                metadata = PluginMetadata(
                    name=info.name,
                    version=info.version,
                    description=text_or_empty(metadata.get("description")),
                )
                try:
                    instance = plugin_cls()
                except TypeError:
                    instance = plugin_cls(metadata)
            except Exception as exc:
                info.status = PluginStatus.FAILED
                info.error = f"插件实例化失败（{plugin_cls.__name__}）：{exc}"
                self._save_index()
                return None

            # BasePlugin 生命周期：initialize() -> activate()；PluginInterface
            # 子类沿用旧行为（实例化即完成，不另调生命周期方法）。
            if not isinstance(instance, PluginInterface):
                try:
                    if instance.initialize() is False:
                        info.status = PluginStatus.FAILED
                        info.error = (
                            f"插件初始化失败（{plugin_cls.__name__}."
                            "initialize() 返回 False）。"
                        )
                        self._save_index()
                        return None
                    if instance.activate() is False:
                        info.status = PluginStatus.FAILED
                        info.error = (
                            f"插件激活失败（{plugin_cls.__name__}."
                            "activate() 返回 False）。"
                        )
                        self._save_index()
                        return None
                except Exception as exc:
                    info.status = PluginStatus.FAILED
                    info.error = (
                        f"插件初始化/激活失败（{plugin_cls.__name__}）：{exc}"
                    )
                    self._save_index()
                    return None

            self._loaded[plugin_id] = instance
            return instance

    @kernel_action("plugin.activate_plugin")
    def activate_plugin(self, plugin_id: str) -> Optional[PluginInfo]:
        """Mark a plugin ACTIVE by actually loading it into memory.

        Reuses :meth:`load_plugin` so the status transition always reflects a
        real, importable instance — never a placeholder.
        """
        plugin_id = plugin_id_or_none(plugin_id)
        with self._lock:
            info = self._plugins.get(plugin_id) if plugin_id else None
            if not info:
                mark_action_denied(f"activate rejected: unknown plugin {plugin_id!r}")
                return None

            if getattr(info, 'status', None) is PluginStatus.ACTIVE and plugin_id in self._loaded:
                # Already active with a live instance, return existing info.
                return info

            incompatibility = _check_plugin_kernel_compat(info)
            if incompatibility:
                # PluginStatus 没有 ERROR 成员：旧代码在此抛 AttributeError，
                # 把真实的不兼容原因掩盖成崩溃。失败就是 FAILED + error 原因。
                info.status = PluginStatus.FAILED
                info.error = incompatibility
                mark_action_denied(f"activate rejected: {incompatibility}")
                self._save_index()
                return info

            instance = self.load_plugin(plugin_id)
            if instance is None:
                # load_plugin already recorded the reason in info.error + status.
                mark_action_denied(
                    f"activate rejected: {info.error or 'plugin failed to load'}"
                )
                self._save_index()
                return info

            info.status = PluginStatus.ACTIVE
            info.loaded_at = datetime.now(timezone.utc)
            info.error = None
            self._loaded[plugin_id] = instance

            audit_log(
                event_type="plugin_activate",
                principal_id="system",
                permission="plugin:manage",
                scope="L1",
                result="allowed",
                reason=f"Plugin {info.name} v{info.version} activated (real instance loaded)",
            )

            self._save_index()
            return info

    @kernel_action("plugin.deactivate_plugin")
    def deactivate_plugin(self, plugin_id: str, reason: str = "") -> bool:
        """Deactivate a loaded plugin."""
        plugin_id = plugin_id_or_none(plugin_id)
        with self._lock:
            info = self._plugins.get(plugin_id) if plugin_id else None
            if info is None or getattr(info, 'status', None) is not PluginStatus.ACTIVE:
                mark_action_denied(
                    f"deactivate rejected: plugin {plugin_id!r} "
                    f"{'unknown' if info is None else 'not active'}")
                return False

            info.status = PluginStatus.DISCOVERED
            info.loaded_at = None

            if plugin_id in self._loaded:
                del self._loaded[plugin_id]

            audit_log(
                event_type="plugin_deactivate",
                principal_id="system",
                permission="plugin:manage",
                scope="L1",
                result="allowed",
                reason=f"Plugin {info.name} v{info.version} deactivated: {reason}",
            )

            self._save_index()
            return True

    def list_active_plugins(self) -> List[PluginInfo]:
        """List all currently active plugins."""
        with self._lock:
            return [
                info for info in self._plugins.values()
                if getattr(info, 'status', None) is PluginStatus.ACTIVE
            ]

    def list_plugins_by_kernel(self, kernel_type: str) -> List[PluginInfo]:
        """List plugins for a specific kernel type."""
        with self._lock:
            return [
                info for info in self._plugins.values()
                if info.kernel_type == kernel_type and info.status in
                (PluginStatus.ACTIVE, PluginStatus.REGISTERED, PluginStatus.DISCOVERED)
            ]

    def compatibility_check(
        self, plugin_id: str, required_capabilities: List[str]
    ) -> Tuple[bool, List[str]]:
        """Check if a plugin has required capabilities."""
        plugin_id = plugin_id_or_none(plugin_id)
        required = capabilities_or_none(required_capabilities)
        if required is None:
            # Bare string must not split into single-char caps.
            raw = required_capabilities
            return False, [raw] if isinstance(raw, str) and raw else []
        with self._lock:
            info = self._plugins.get(plugin_id) if plugin_id else None
            if not info:
                return False, ["Plugin not found"]

            have = capabilities_or_empty(info.capabilities)
            missing = [cap for cap in required if cap not in have]

            all_present = len(missing) == 0
            return all_present, missing

    def _save_index(self) -> None:
        """Persist plugin registry index to disk.

        Merge-on-save (ported from the deleted src.plugins.registry
        twin, dedup-check 20261226): a stale instance must not
        clobber rows another instance registered meanwhile. Disk
        rows unknown in memory are judged and adopted; in-memory
        rows win for ids present in both (unregister state).
        """
        index_path = self._registry_path / "registry_index.json"
        try:
            disk = load_json_file(index_path)
        except (OSError, ValueError):
            disk = None
        if isinstance(disk, dict) and isinstance(disk.get("plugins"), list):
            for row in disk["plugins"]:
                info = self._info_from_row(row)
                if info is not None and info.plugin_id not in self._plugins:
                    self._plugins[info.plugin_id] = info
        data = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "total_plugins": len(self._plugins),
            "active_plugins": len(self.list_active_plugins()),
            "plugins": [info.__dict__ for info in self._plugins.values()],
        }
        atomic_write_text(index_path, json.dumps(
            data, indent=2, ensure_ascii=False, default=_json_default))


# Global plugin registry instance
_global_plugin_registry: Optional[PluginRegistry] = None


def get_plugin_registry() -> PluginRegistry:
    """Get or create the global plugin registry instance."""
    global _global_plugin_registry
    if _global_plugin_registry is None:
        _global_plugin_registry = PluginRegistry()
        _global_plugin_registry.initialize()  # 存在即 READY：构造完成即视为就绪
    return _global_plugin_registry


def plugin_register(
    name, version, kernel_type, capabilities, scope,
    compatibility=None, metadata=None,
):
    """Convenience function to register a plugin."""
    return get_plugin_registry().register_plugin(
        name=name,
        version=version,
        kernel_type=kernel_type,
        capabilities=capabilities,
        scope=scope,
        compatibility=compatibility,
        metadata=metadata,
    )


def plugin_discover(
    kernel_type=None, scope=None, min_version=None, max_version=None,
):
    """Convenience function to discover plugins."""
    return get_plugin_registry().discover_plugins(
        kernel_type=kernel_type,
        scope=scope,
        min_version=min_version,
        max_version=max_version,
    )


def plugin_activate(plugin_id: str):
    """Convenience function to activate a plugin."""
    return get_plugin_registry().activate_plugin(plugin_id)


def plugin_deactivate(plugin_id: str, reason: str = ""):
    """Convenience function to deactivate a plugin."""
    return get_plugin_registry().deactivate_plugin(plugin_id, reason)


def plugin_list_active():
    """Convenience function to list active plugins."""
    return get_plugin_registry().list_active_plugins()


def plugin_list_by_kernel(kernel_type: str):
    """Convenience function to list plugins by kernel type."""
    return get_plugin_registry().list_plugins_by_kernel(kernel_type)


def plugin_compatibility_check(plugin_id: str, required_capabilities: List[str]) -> Tuple[bool, List[str]]:
    """Convenience function to check plugin capabilities."""
    return get_plugin_registry().compatibility_check(plugin_id, required_capabilities)


def _ensure_repo_plugins_package() -> bool:
    """保证顶层 ``plugins`` 包解析到仓库根 ``plugins/``（R5-7）。

    仓库根 ``plugins/`` 与 ``src/plugins/`` 同名。生产（uvicorn 自仓库根
    启动）天然解析到仓库根；pytest 下 conftest 把 ``src/`` 放前面，顶层
    ``plugins`` 可能绑到 ``src/plugins``。发现逻辑必须看到仓库根的盘上插件，
    因此把仓库根插到 ``sys.path[0]``，并清掉指向错误位置的已绑 ``plugins``
    模块（tests/test_all_plugins.py 同款做法）。生产代码没有任何
    ``import plugins`` 是指 ``src/plugins`` 的（src 内一律用 ``src.plugins``
    全路径），清绑定是安全的。失败返回 False（调用方把该根记为失败）。
    """
    plugins_dir = legacy_plugins_dir()
    repo_root = plugins_dir.parent
    if not plugins_dir.is_dir():
        return False
    root_str = str(repo_root)
    if root_str in sys.path:
        sys.path.remove(root_str)
    sys.path.insert(0, root_str)
    pkg = sys.modules.get("plugins")
    if pkg is not None:
        try:
            first = str(list(getattr(pkg, "__path__", []) or [])[0])
        except Exception:
            first = ""
        if first and Path(first).resolve() != plugins_dir.resolve():
            for name in [
                n for n in sys.modules if n == "plugins" or n.startswith("plugins.")
            ]:
                del sys.modules[name]
    return True


def _read_plugins_config() -> Dict[str, Any]:
    """读 ``plugins`` 配置切片（R5-7/R5-10，不经过网关主模块）。

    内核层不能反向导入 ``src.gateway.main``（会把整个网关导入链拖进内核，
    且启动时 main 尚未加载完）。这里按与 ``load_runtime_config`` 相同的
    文件规则（``config/default.yaml`` + ``config/{APP_ENV}.yaml`` 深合并）
    只读 ``plugins`` 键；读不到/解析失败时返回空 dict（调用方用默认值），
    绝不影响启动。
    """
    from src.common.yaml_value import environment_name, read_yaml_mapping

    repo_root = Path(__file__).resolve().parents[3]
    config_dir = repo_root / "config"
    environment = environment_name(os.environ.get("APP_ENV"))
    merged: Dict[str, Any] = {}
    for name in ("default.yaml", f"{environment}.yaml"):
        doc = read_yaml_mapping(config_dir / name)
        plugins = doc.get("plugins")
        if isinstance(plugins, dict):
            for key, value in plugins.items():
                if isinstance(value, dict) and isinstance(merged.get(key), dict):
                    merged[key] = {**merged[key], **value}
                else:
                    merged[key] = value
    return merged


def _plugins_auto_start(cfg: Dict[str, Any]) -> bool:
    """``plugins.auto_start`` 归一化：缺省 True；字符串按 true/false 词表解析。

    口径与 ``load_runtime_config`` 的 plugins 切片一致（R5-10）。
    """
    if not isinstance(cfg, dict) or "auto_start" not in cfg:
        return True
    raw = cfg.get("auto_start")
    if type(raw) is bool:
        return raw
    if type(raw) is str:
        # flag-check-b: canonical switch word, shadow
        # spellings read as themselves.
        from src.common.env_parse import truthy_in

        if truthy_in(raw, TRUTHY_WORDS):
            return True
        if truthy_in(raw, {"0", "false", "no", "off"}):
            return False
    return False


def _disk_plugin_roots() -> List[Path]:
    """盘上插件根目录（R5-7 + R5-10 ``plugins.dir`` 消费方）。

    顺序：仓库根 ``plugins/`` 优先；配置 ``plugins.dir`` 指向不同且存在的
    目录时追加为后备源（同名插件以前者为准）。配置读不到时只扫仓库根。
    """
    repo_root = legacy_plugins_dir().parent
    roots: List[Path] = []
    disk_root = legacy_plugins_dir()
    if disk_root.is_dir():
        roots.append(disk_root)
    cfg_dir = _read_plugins_config().get("dir")
    if cfg_dir:
        cfg_path = Path(str(cfg_dir))
        if not cfg_path.is_absolute():
            cfg_path = repo_root / cfg_path
        if cfg_path.is_dir() and all(
            cfg_path.resolve() != r.resolve() for r in roots
        ):
            roots.append(cfg_path)
    return roots


def discover_disk_plugins(
    registry: Optional[PluginRegistry] = None,
) -> Dict[str, Any]:
    """扫描盘上插件目录并登记进内核注册表（R5-7）。

    只登记、不激活（激活由 ``auto_start`` 或手动 ``activate_plugin`` 触发）。
    每个插件子目录取 ``*_plugin.py``（仓库根布局）或 ``plugin_impl.py``
    （V7 迁移布局）；导入后实例化一次读取 metadata / capabilities，随即
    丢弃实例（激活时 ``load_plugin`` 重新实例化）。登记只写内存注册表，
    不落盘 ``registry_index.json``（与内置插件同款做法：盘上插件由代码
    与目录定义，每次启动重新发现）。

    幂等：同一注册表实例只发现一次（``_disk_plugins_discovered`` 标志）；
    已登记的 id / 模块路径跳过。单个插件失败只记入 ``failed``，绝不中断
    发现、绝不影响启动。

    失败明细（batch t）：每次真实扫描把 ``failures`` 明细（插件目录名 /
    阶段 ``scan|import|manifest|register`` / 脱敏原因）记入模块状态，
    经 ``plugin_auto_start_status()["discover"]`` 暴露到 ``GET
    /v1/startup`` 的 ``plugins.discover``；幂等早退不覆盖已记录明细。
    ``failed`` dict 的既有形态（内部日志用）不变。
    """
    reg = registry or get_plugin_registry()
    if getattr(reg, "_disk_plugins_discovered", False):
        return {"discovered": 0, "skipped": 0, "failed": {},
                "failures": _discover_failures_snapshot(),
                "plugin_ids": [], "roots": []}
    reg._disk_plugins_discovered = True
    repo_plugins_dir = legacy_plugins_dir().resolve()
    # 配置根分支算 dotted 路径要用仓库根；旧代码漏定义 repo_root，
    # 每个配置根插件都以 NameError 记进 failed（冒烟实测）。
    repo_root = repo_plugins_dir.parent
    roots = _disk_plugin_roots()
    seen_paths = set()
    for info in reg.list_plugins():
        for cand in (info.module_path, (info.metadata or {}).get("module_path")):
            if cand:
                seen_paths.add(cand)
    seen_ids = {info.plugin_id for info in reg.list_plugins()}
    discovered = 0
    skipped = 0
    failed: Dict[str, str] = {}
    failures_detail: list[dict[str, Any]] = []
    plugin_ids: List[str] = []
    for root in roots:
        is_repo_root = root.resolve() == repo_plugins_dir
        if is_repo_root and not _ensure_repo_plugins_package():
            failed[str(root)] = "仓库根 plugins/ 不可读"
            failures_detail.append({
                "plugin": root.name, "stage": "scan",
                "error": "仓库根 plugins/ 不可读",
            })
            continue
        try:
            subdirs = sorted(
                [p for p in root.iterdir() if p.is_dir() and not p.name.startswith(("_", "."))]
            )
        except OSError as exc:
            failed[str(root)] = f"无法列出目录：{exc}"
            failures_detail.append({
                "plugin": root.name, "stage": "scan",
                "error": _sanitized_discover_error(exc),
            })
            continue
        for sub in subdirs:
            candidates = sorted(sub.glob("*_plugin.py")) + sorted(
                sub.glob("plugin_impl.py")
            )
            for plugin_file in candidates:
                # 阶段标记随流程推进，失败时如实报卡在哪一步：
                # import=模块导入，manifest=实例化/读 metadata 与能力，
                # register=构造 PluginInfo 并登记进注册表。
                stage = "import"
                try:
                    if is_repo_root:
                        module_path = f"plugins.{sub.name}.{plugin_file.stem}"
                        module_file = None
                        if module_path in seen_paths:
                            skipped += 1
                            continue
                        module = importlib.import_module(module_path)
                    else:
                        # 配置根下的文件若在仓库根内（如默认的 src/plugins），
                        # 先算 dotted 路径：已被登记的直接跳过（不重复登记），
                        # 否则仍用 dotted 路径登记（加载更干净）；仓库根外
                        # 的文件才按文件位置导入（V7 布局）。
                        dotted = None
                        try:
                            rel = plugin_file.resolve().relative_to(
                                repo_root.resolve()
                            )
                            dotted = ".".join(rel.with_suffix("").parts)
                        except ValueError:
                            dotted = None
                        if dotted and dotted in seen_paths:
                            skipped += 1
                            continue
                        if dotted:
                            module_path = dotted
                            module_file = None
                            _ensure_repo_plugins_package()
                            module = importlib.import_module(module_path)
                        else:
                            module_path = None
                            module_file = str(plugin_file)
                            module = _load_plugin_file(plugin_file)
                    stage = "manifest"
                    cls = _find_disk_plugin_class(module)
                    if cls is None:
                        skipped += 1
                        continue
                    try:
                        instance = cls()
                    except TypeError:
                        instance = cls(
                            PluginMetadata(
                                name=sub.name,
                                version="1.0.0",
                                description="",
                            )
                        )
                    meta = instance.metadata
                    plugin_id = str(getattr(meta, "name", sub.name) or sub.name)
                    if plugin_id in seen_ids:
                        skipped += 1
                        continue
                    if module_path and module_path in seen_paths:
                        skipped += 1
                        continue
                    metadata: Dict[str, Any] = {
                        # 两套 PluginMetadata 字段不同（src 侧无 categories，
                        # 盘上无 scopes），一律 getattr 防御读取。
                        "description": getattr(meta, "description", ""),
                        "author": getattr(meta, "author", ""),
                        "categories": list(
                            getattr(meta, "categories", []) or []
                        ),
                        "discovery_root": str(root),
                    }
                    if module_path:
                        metadata["module_path"] = module_path
                    if module_file:
                        metadata["module_file"] = module_file
                    # 两套基类能力读取不同：盘上 BasePlugin 有
                    # get_capabilities()，PluginInterface 没有（能力在
                    # metadata.scopes）。缺失时如实空清单，不让发现失败。
                    get_caps = getattr(instance, "get_capabilities", None)
                    if callable(get_caps):
                        capabilities = list(get_caps())
                    else:
                        capabilities = list(
                            getattr(meta, "scopes", []) or [])
                    stage = "register"
                    info = PluginInfo(
                        plugin_id=plugin_id,
                        name=meta.name,
                        version=str(meta.version or "1.0.0"),
                        kernel_type="plugin",
                        capabilities=capabilities,
                        scope="L1",
                        compatibility={},
                        status=PluginStatus.REGISTERED,
                        module_path=module_path,
                        metadata=metadata,
                    )
                    reg._plugins[plugin_id] = info
                    seen_ids.add(plugin_id)
                    if module_path:
                        seen_paths.add(module_path)
                    discovered += 1
                    plugin_ids.append(plugin_id)
                except Exception as exc:  # noqa: BLE001 - 单个插件失败不中断发现
                    failed[f"{sub.name}/{plugin_file.name}"] = str(exc)
                    failures_detail.append({
                        "plugin": sub.name, "stage": stage,
                        "error": _sanitized_discover_error(exc),
                    })
                    continue
    _record_discover_result(discovered, skipped, failures_detail)
    return {
        "discovered": discovered,
        "skipped": skipped,
        "failed": failed,
        "failures": [dict(item) for item in failures_detail],
        "plugin_ids": plugin_ids,
        "roots": [str(r) for r in roots],
    }


def _load_plugin_file(plugin_file: Path) -> Any:
    """按文件位置导入插件模块（V7 布局 plugin_impl.py）。

    插件子目录临时放 sys.path[0]，供其顶层 ``from plugin_base import ...``
    解析；导入完成后撤下（模块对象已绑定，不受影响）。
    """
    sub = plugin_file.parent
    sub_str = str(sub)
    if sub_str not in sys.path:
        sys.path.insert(0, sub_str)
    try:
        spec = importlib.util.spec_from_file_location(
            f"_disk_plugin_{sub.name}", plugin_file
        )
        if spec is None or spec.loader is None:
            raise ImportError(f"无法为 {plugin_file} 创建加载器")
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        return module
    finally:
        if sys.path and sys.path[0] == sub_str:
            sys.path.pop(0)


def _find_disk_plugin_class(module: Any) -> Optional[type]:
    """在已导入的插件模块里找可加载的插件类。

    优先 ``src.plugins.base.Plugin``（PluginInterface）子类，其次
    ``plugins.plugin_base.BasePlugin`` 子类（盘上 60 个插件的基类）。
    两套 ABC 互不相干，盘上插件不是 PluginInterface 子类。
    V7 布局（plugin_impl.py）的基类是顶层 ``plugin_base`` 模块里的
    BasePlugin——与仓库 ``plugins.plugin_base`` 是两个不同的类对象，
    因此两个候选基类都要认。
    """
    bases: List[type] = []
    try:
        from plugins.plugin_base import BasePlugin as DiskBasePlugin

        bases.append(DiskBasePlugin)
    except Exception:
        pass
    top = sys.modules.get("plugin_base")
    if top is not None:
        candidate = getattr(top, "BasePlugin", None)
        if isinstance(candidate, type) and all(
            candidate is not b for b in bases
        ):
            bases.append(candidate)
    found_disk = None
    for attr_name in dir(module):
        try:
            attr = getattr(module, attr_name)
        except Exception:
            continue
        if not isinstance(attr, type):
            continue
        if issubclass(attr, PluginInterface) and attr is not PluginInterface:
            return attr
        if found_disk is None and any(
            issubclass(attr, base) and attr is not base for base in bases
        ):
            found_disk = attr
    return found_disk


#: auto_start 后台激活的真实状态（realfix2-A）。冷启动实测：60 个盘上插件
#: 同步激活 = 240 次审计 append（每插件 policy_eval/intent/lifecycle/
#: outcome 各一次 fsync commit），占冷启动 47.5s/61.3s，且全部发生在
#: 端口打开之前。discover（import+登记，实测 0.31s）保持同步，/v1/plugins
#: 启动即可见全部条目；激活改后台线程逐个完成，状态在此如实暴露，
#: 经 ``GET /v1/startup`` 的 ``plugins`` 字段对外（仅回环、脱敏），
#: 绝不假装已激活。
#:
#: status 真值集合：
#: - ``idle``：本进程尚未调度 auto_start（注册还没跑到这一步）；
#: - ``disabled``：``plugins.auto_start`` 关闭，明确不激活；
#: - ``pending``：已调度后台线程、尚未开始逐个激活；
#: - ``running``：后台线程逐个激活中（``pending`` 计数 = 尚未处理数）；
#: - ``done``：逐个处理完（个别失败见 ``failed`` / ``failures``）；
#: - ``failed``：激活流程本身异常中断（不是单个插件失败）；
#: - ``stopped``：网关关停时停手（未激活完的留在 pending，不假装 done）。
_auto_start_state: Dict[str, Any] = {
    "status": "idle", "total": 0, "activated": 0, "failed": 0,
    "failures": [], "started_at": None, "finished_at": None,
    # deferred：已调度但还在等空闲窗 gate（CA①，Windows 冻结修复）——
    # pending 期间如实区分「延后中」与「马上跑」，绝不假报已激活。
    "deferred": False,
    # discover 明细（batch t）：与激活计数分开记——发现失败的插件根本
    # 进不了激活候选集，只看 total/activated 会把它们藏起来。
    "discover": {"discovered": 0, "skipped": 0, "failed": 0, "failures": []},
}
_auto_start_lock = threading.Lock()
# auto_start 代次：每次新的调度决策（disabled / pending 后台调度 /
# 同步激活）递增。后台激活线程写状态前核代次——过期线程（已被
# 新决策取代）不再写状态、不再继续激活，避免旧线程的 running/done
# 覆盖新决策（如 disabled 被在途 running 挡住不可见，2026-12-18
# 全量回归 flaky：同批前置用例起的真后台激活泄漏进 disabled 用例）。
_auto_start_generation = 0
# 后台激活线程句柄：网关关停必须能停它。旧实现只起线程不留句柄，
# 关停后线程继续逐个 activate_plugin——激活走 policy 裁定首触
# policy/identity/audit 单例，按「当时的环境」建库，落进关停后
# 别人的数据目录（CI shard3 实测：endpoint 用例关停后线程在
# snapshot 用例内重建 identity，干净状态断言被打红；S3-5 同类）。
_auto_start_thread: Optional[threading.Thread] = None
# 待重调度（shard23，CI 53317482584）：上一代线程 stop join 超时
# 后仍在当前插件内、status=stopped 时的新调度请求。旧实现直接
# 拒绝——同进程重启（新 lifespan）里再没有「下一次调用」，插件
# 自启整轮丢失；测试里则表现为新线程从未起、started 永不置位。
# 与 watchdog v71 pending 同口径：受理为 pending（status=pending
# + deferred 如实暴露），等上一代真退出才起新线程，绝不并发
# 激活同一插件；stop / disabled 新决策取消 pending。
# 形如 (generation, reg, gate, yield_seconds)。
_auto_start_pending: Optional[tuple] = None


def _next_auto_start_generation() -> int:
    global _auto_start_generation
    with _auto_start_lock:
        _auto_start_generation += 1
        return _auto_start_generation


def _auto_start_generation_current(generation: int) -> bool:
    with _auto_start_lock:
        return generation == _auto_start_generation


def stop_plugin_auto_start(timeout: float = 5.0) -> bool:
    """Stop the background disk-plugin activation (gateway shutdown).

    代次取代让在途线程在当前插件激活完后停手（不再激活下一个、
    不写 done 覆盖 stopped），再有界 join 等它真正退出——关停
    返回后不得再有线程首触 policy/identity/audit 单例。单个插件
    激活卡死超过 ``timeout`` 时如实返回 False 并记日志，关停不
    被拖死（与 metrics/checkpointer 关停同口径）。
    """
    global _auto_start_pending
    _next_auto_start_generation()
    with _auto_start_lock:
        # 关停取消待重调度：上一代真退出后不得再起新一轮。
        _auto_start_pending = None
        if _auto_start_state["status"] in ("pending", "running"):
            _auto_start_state.update(
                status="stopped", deferred=False,
                finished_at=datetime.now(timezone.utc).isoformat())
        raw_thread = _auto_start_thread
    # shutdown-check: tampered thread handle cannot prove stopped;
    # garbage timeout reads the bounded default (timeout_value).
    from src.common.shutdown_value import thread_or_none
    from src.common.timeout_value import timeout_seconds_or_default

    if raw_thread is None:
        return True
    thread = thread_or_none(raw_thread)
    if thread is None:
        return False
    if not thread.is_alive():
        return True
    if thread is threading.current_thread():
        return False
    judged = timeout_seconds_or_default(timeout, 5.0, high=60.0)
    thread.join(timeout=judged)
    stopped = not thread.is_alive()
    if not stopped:
        logging.getLogger(__name__).warning(
            "plugin auto-start thread still alive %.1fs after shutdown "
            "stop; it will stop at the next plugin boundary",
            judged,
        )
    return stopped


def plugin_auto_start_status() -> Dict[str, Any]:
    """Snapshot of the background disk-plugin auto-start (honest state).

    ``pending`` 是派生计数（total - activated - failed，下限 0），
    不单独存储，避免与三项计数漂移。``failures`` 返回副本，
    调用方改动不污染内部状态。错误原文可能含本机路径，
    对外暴露前必须经调用方脱敏（/v1/startup 已做）。
    """
    with _auto_start_lock:
        snapshot = dict(_auto_start_state)
        snapshot["failures"] = [
            dict(item) for item in _auto_start_state["failures"]
        ]
        discover = _auto_start_state.get("discover") or {}
        snapshot["discover"] = {
            "discovered": int(discover.get("discovered") or 0),
            "skipped": int(discover.get("skipped") or 0),
            "failed": int(discover.get("failed") or 0),
            "failures": [dict(item) for item in discover.get("failures") or []],
        }
    snapshot["pending"] = max(
        0,
        snapshot["total"] - snapshot["activated"] - snapshot["failed"],
    )
    return snapshot


def _sanitized_discover_error(exc: BaseException) -> str:
    """discover 失败原因的对外形态：异常类型 + 首行消息，脱敏截断。

    绝不带堆栈原文（只取消息首行）、本机路径与密钥
    （``redact_log_text`` 折叠绝对路径并遮蔽密钥形态）；/v1/startup
    还会再过一遍 ``_sanitize``，双层防线。
    """
    message = str(exc).splitlines()[0].strip() if str(exc).strip() else ""
    text = f"{type(exc).__name__}: {message}" if message else type(exc).__name__
    return redact_log_text(text)[:300]


def _record_discover_result(
    discovered: int,
    skipped: int,
    failures: list[dict[str, Any]],
) -> None:
    """记录最近一次真实 discover 扫描的结果明细（覆盖上一轮扫描）。"""
    with _auto_start_lock:
        _auto_start_state["discover"] = {
            "discovered": int(discovered),
            "skipped": int(skipped),
            "failed": len(failures),
            "failures": [dict(item) for item in failures],
        }


def _discover_failures_snapshot() -> list[dict[str, Any]]:
    with _auto_start_lock:
        discover = _auto_start_state.get("discover") or {}
        return [dict(item) for item in discover.get("failures") or []]


def _record_auto_start_failure(plugin_id: Optional[str], error: str) -> None:
    with _auto_start_lock:
        _auto_start_state["failed"] += 1
        _auto_start_state["failures"].append(
            {"plugin_id": plugin_id, "error": error}
        )


def _activate_disk_plugins(
    reg: "PluginRegistry", generation: int | None = None,
    *,
    gate: Optional[Callable[[], bool]] = None,
    yield_seconds: float = 0.0,
    sleep: Callable[[float], None] = time.sleep,
) -> None:
    """逐个激活盘上插件。

    ``gate``（网关后台路径传空闲窗等待，CA①）：返回 True 才开始
    激活，False 表示关停/放弃——零激活、状态 stopped，绝不假报。
    gate 抛错按流程失败可见（status=failed），不绕过延后直接连跑
    （那正是 Windows L04/L06 冻结的点火方式）。``yield_seconds``
    在插件之间让出 GIL/CPU（与预热步间让出同口径），首前末后不白等。
    同步直调（gate/yield 皆默认）语义不变。
    """
    if generation is None:
        # 同步直调是新调度决策，取消待重调度防陈旧 pending 复活。
        global _auto_start_pending
        with _auto_start_lock:
            _auto_start_pending = None
        generation = _next_auto_start_generation()
    _log = logging.getLogger(__name__)
    if gate is not None:
        try:
            proceed = bool(gate())
        except Exception as exc:  # noqa: BLE001 - gate 失败必须可见
            if not _auto_start_generation_current(generation):
                return
            with _auto_start_lock:
                _auto_start_state.update(
                    status="failed", deferred=False,
                    activated=0, failed=0,
                    failures=[{
                        "plugin_id": None,
                        "error": f"插件自启空闲窗等待失败：{exc}",
                    }],
                    finished_at=datetime.now(timezone.utc).isoformat())
            _log.warning("盘上插件自启空闲窗等待失败：%s", exc)
            return
        if not _auto_start_generation_current(generation):
            return  # 关停/新决策已取代：不写状态、不激活
        if not proceed:
            with _auto_start_lock:
                _auto_start_state.update(
                    status="stopped", deferred=False,
                    activated=0, failed=0, failures=[],
                    finished_at=datetime.now(timezone.utc).isoformat())
            _log.info("盘上插件自启在空闲窗等待中被放弃（关停）")
            return
    try:
        candidates = [
            info for info in reg.list_plugins()
            if info.kernel_type == "plugin"
            and info.status == PluginStatus.REGISTERED
        ]
    except Exception as exc:  # noqa: BLE001 - 流程本身失败必须可见，不许卡 running
        if not _auto_start_generation_current(generation):
            return  # 已被新调度决策取代，过期线程不写状态
        with _auto_start_lock:
            _auto_start_state.update(
                status="failed", total=0, activated=0, failed=0,
                deferred=False,
                failures=[{
                    "plugin_id": None,
                    "error": f"插件自启流程异常中断：{exc}",
                }],
                started_at=datetime.now(timezone.utc).isoformat(),
                finished_at=datetime.now(timezone.utc).isoformat())
        _log.warning("盘上插件自启流程异常中断：%s", exc)
        return
    if not _auto_start_generation_current(generation):
        return
    with _auto_start_lock:
        _auto_start_state.update(
            status="running", total=len(candidates), activated=0, failed=0,
            failures=[], deferred=False,
            started_at=datetime.now(timezone.utc).isoformat(),
            finished_at=None)
    for index, info in enumerate(candidates):
        if not _auto_start_generation_current(generation):
            return  # 新决策已取代本轮：停激活，不写 done
        if index > 0 and yield_seconds > 0:
            # 逐个让出：60 插件连跑导入+审计 fsync 争导入锁/GIL 是
            # L04 窗点火者之一（CA 审计）；让出让事件循环排空积压。
            sleep(yield_seconds)
            if not _auto_start_generation_current(generation):
                return
        try:
            result = reg.activate_plugin(info.plugin_id)
        except Exception as exc:  # noqa: BLE001 - 单个激活失败不中断其余
            if not _auto_start_generation_current(generation):
                return
            _record_auto_start_failure(info.plugin_id, str(exc))
            _log.warning("盘上插件自启失败 %s：%s", info.plugin_id, exc)
            continue
        # activate_plugin 加载失败不抛错：返回 FAILED info 并把原因写进
        # info.error。旧代码无条件 activated+=1，失败被误报成已激活。
        if not _auto_start_generation_current(generation):
            return
        if result is not None and result.status == PluginStatus.ACTIVE:
            with _auto_start_lock:
                _auto_start_state["activated"] += 1
        else:
            reason = (
                getattr(result, "error", None)
                or getattr(info, "error", None)
                or "激活未成功（未返回 ACTIVE 状态）"
            )
            _record_auto_start_failure(info.plugin_id, str(reason))
            _log.warning("盘上插件自启失败 %s：%s", info.plugin_id, reason)
    if not _auto_start_generation_current(generation):
        return
    with _auto_start_lock:
        _auto_start_state.update(
            status="done", deferred=False,
            finished_at=datetime.now(timezone.utc).isoformat())
    _log.info(
        "盘上插件自启完成：%d/%d 激活，%d 失败",
        _auto_start_state["activated"], _auto_start_state["total"],
        _auto_start_state["failed"])


def _run_pending_auto_start(previous, generation: int) -> None:
    """等上一代真退出后执行待重调度（见 ``_auto_start_pending``）。

    代次已被 stop / disabled / 更新的 pending 取代时直接放弃；
    执行前先把 status 落回 stopped，让正常调度路径重新判定
    （期间若已有更新的调度抢先，本轮调度见 pending/running
    自动让位，不双跑）。
    """
    global _auto_start_pending
    previous.join()
    with _auto_start_lock:
        pending = _auto_start_pending
        if (pending is None or pending[0] != generation
                or generation != _auto_start_generation):
            return
        _, reg, gate, yield_seconds = pending
        _auto_start_pending = None
        _auto_start_state.update(status="stopped", deferred=False)
    _schedule_plugin_auto_start(
        reg, gate=gate, yield_seconds=yield_seconds)


def _schedule_plugin_auto_start(
    reg: "PluginRegistry",
    *,
    gate: Optional[Callable[[], bool]] = None,
    yield_seconds: float = 0.0,
) -> bool:
    """后台调度盘上插件激活；已有 pending/running 时不重复调度。

    同步先标 pending（带候选总数与 deferred 标记）：线程真正跑起来
    之前 /v1/startup 也如实显示「已调度、延后中、未激活」，而不是
    idle 假装没这回事或 activated 假报。代次与 pending 同锁递增：
    并发的 disabled 决策不会被本线程随后覆盖（或反之）。
    返回是否受理了调度：上一代 stop 后仍未真退出时受理为
    pending（真退出才起新线程），同样返回 True——拒绝会让
    同进程重启整轮丢失自启（CI shard23 实测）。
    """
    try:
        total = sum(
            1 for info in reg.list_plugins()
            if info.kernel_type == "plugin"
            and info.status == PluginStatus.REGISTERED
        )
    except Exception:  # noqa: BLE001 - 计数失败不挡调度，线程内重算
        total = 0
    global _auto_start_generation, _auto_start_thread, _auto_start_pending
    joined_finishing_thread = False
    while True:
        with _auto_start_lock:
            status = _auto_start_state["status"]
            previous = _auto_start_thread
            previous_alive = (
                previous is not None
                and previous is not threading.current_thread()
                and previous.is_alive())
            if status in ("pending", "running"):
                if status == "pending" and _auto_start_pending is not None:
                    # 已有待重调度：最新请求取代参数，代次不变，
                    # waiter 仍只执行一轮。
                    _auto_start_pending = (
                        _auto_start_pending[0], reg, gate, yield_seconds)
                    _auto_start_state.update(total=total, deferred=True)
                    return True
                return False
            if previous_alive and status not in ("done", "failed"):
                # A stopped-but-hung activation thread still owns its
                # current plugin: stop() timing out only abandoned the
                # join. Scheduling a second thread re-activated the
                # same plugins concurrently (probe: entered twice), and
                # repeated stop/schedule cycles accumulated hung
                # threads. But refusing loses the restart entirely:
                # within one lifespan there is no later call
                # (CI 53317482584 shard23). Accept as pending instead
                # (watchdog v71 shape): a waiter joins the previous
                # thread and only then spawns the new generation.
                _auto_start_generation += 1
                generation = _auto_start_generation
                _auto_start_pending = (generation, reg, gate, yield_seconds)
                _auto_start_state.update(
                    status="pending", total=total, activated=0, failed=0,
                    failures=[], started_at=None, finished_at=None,
                    deferred=True)
                waiter = threading.Thread(
                    target=_run_pending_auto_start,
                    args=(previous, generation),
                    name="plugin-auto-start-pending", daemon=True,
                )
                try:
                    waiter.start()
                except Exception as exc:  # noqa: BLE001 - visible failure
                    _auto_start_pending = None
                    _auto_start_state.update(
                        status="failed", deferred=False,
                        failures=[{
                            "plugin_id": None,
                            "error": f"插件自启待重调度线程启动失败：{exc}",
                        }],
                        finished_at=datetime.now(UTC).isoformat())
                    logging.getLogger(__name__).warning(
                        "plugin auto-start pending waiter failed to "
                        "start: %s", exc)
                    return False
                logging.getLogger(__name__).info(
                    "plugin auto-start reschedule pending: previous "
                    "thread still alive after stop (status=%s); new "
                    "generation starts when it truly exits", status)
                return True
            if not previous_alive:
                _auto_start_generation += 1
                generation = _auto_start_generation
                _auto_start_state.update(
                    status="pending", total=total, activated=0, failed=0,
                    failures=[], started_at=None, finished_at=None,
                    deferred=gate is not None)
                # Publish + start the handle under the lock so a stop()
                # racing the schedule window always sees the real
                # thread (the new thread blocks on the lock for its
                # first status write until we release it).
                thread = threading.Thread(
                    target=_activate_disk_plugins,
                    args=(reg, generation),
                    kwargs={"gate": gate,
                            "yield_seconds": yield_seconds},
                    name="plugin-auto-start", daemon=True,
                )
                _auto_start_thread = thread
                try:
                    thread.start()
                except Exception as exc:  # noqa: BLE001 - visible failure
                    _auto_start_thread = None
                    _auto_start_state.update(
                        status="failed", deferred=False,
                        failures=[{
                            "plugin_id": None,
                            "error": f"插件自启线程启动失败：{exc}",
                        }],
                        finished_at=datetime.now(UTC).isoformat())
                    logging.getLogger(__name__).warning(
                        "plugin auto-start thread failed to start: %s", exc)
                    return False
                return True
        # Terminal status but the thread is still finishing its exit:
        # join briefly outside the lock, then re-decide once. Still
        # alive after that is refused, never joined in a loop.
        if joined_finishing_thread:
            logging.getLogger(__name__).warning(
                "plugin auto-start not rescheduled: previous thread "
                "still alive after terminal status=%s", status)
            return False
        joined_finishing_thread = True
        previous.join(timeout=1.0)


def register_builtin_plugins(
    auto_start_background: bool = False,
    auto_start_gate: Optional[Callable[[], bool]] = None,
    auto_start_yield_seconds: float = 0.0,
) -> None:
    """Register the shipped built-in plugins with clean, loadable ids.

    Called once at gateway boot (right after ``install_production_rules``).
    Idempotent: skips any id that is already registered, so re-running boot or
    tests never duplicates or clobbers an existing entry.

    Each built-in carries a ``module_path`` pointing at a real
    ``PluginInterface`` subclass, so ``load_plugin`` / ``activate_plugin`` can
    actually import and instantiate it — closing the loop that was previously
    left as ``# UNIMPLEMENTED``.

    ``auto_start_background=True``（网关 lifespan 用）：盘上插件发现仍同步，
    auto_start 激活移到后台线程，不阻塞端口打开/就绪；激活语义不变
    （含 HIGH 风险 intent 审计先落盘），只是不再串行堵在冷启动路径上。
    ``auto_start_gate``（CA①）：后台线程先等 gate（预热同款空闲窗）
    才逐个激活，``auto_start_yield_seconds`` 为插件间让出——就绪窗内
    不再连跑约 60 插件导入+审计 fsync 争导入锁/GIL（L04 点火者）。
    默认 False 保持同步语义（测试与直接调用方不变，gate/yield 不生效）。
    """
    reg = get_plugin_registry()

    builtins = [
        PluginInfo(
            plugin_id="builtin.example_capability",
            name="example_capability",
            version="1.0.0",
            kernel_type="builtin",
            capabilities=["capability.inspect", "heartbeat"],
            scope="L1",
            compatibility={},
            status=PluginStatus.REGISTERED,
            module_path="src.plugins.builtin.example_capability_plugin",
            metadata={
                "module_path": "src.plugins.builtin.example_capability_plugin",
                "description": "示例能力插件：返回真实的插件注册表心跳与已注册能力清单。",
            },
        ),
    ]

    for info in builtins:
        existing = reg.get_plugin(info.plugin_id)
        if existing is None:
            # 仅写入内存注册表，不落盘到 registry_index.json：内置插件由代码定义、
            # 每次启动都会经 register_builtin_plugins 重新注册，不应被当成"用户安装的
            # 插件"持久化进 tracked 文件，避免污染 plugins/registry_index.json。
            reg._plugins[info.plugin_id] = info
            continue
        # 兼容旧版落盘：旧条目的入口只写在 metadata（甚至完全缺失），
        # 这里补齐真实入口，避免内置插件因历史数据而永远无法激活。
        if not existing.module_path:
            existing.module_path = info.module_path
        if not (existing.metadata or {}).get("module_path"):
            existing.metadata = {**info.metadata, **(existing.metadata or {})}
        if not existing.capabilities:
            existing.capabilities = list(info.capabilities)
        if existing.status == PluginStatus.ACTIVE and info.plugin_id not in reg._loaded:
            existing.status = PluginStatus.REGISTERED
            existing.loaded_at = None
            existing.error = None

    # 盘上插件发现（R5-7）：把仓库根 plugins/ 与配置 plugins.dir 下的真实
    # 插件登记进内核注册表，否则 GET /v1/plugins 永远只有内置示例。
    # 失败只记日志，绝不影响启动。
    _log = logging.getLogger(__name__)
    try:
        result = discover_disk_plugins(reg)
        _log.info(
            "盘上插件发现完成：新增 %d 个，跳过 %d 个，失败 %d 个（根：%s）",
            result["discovered"],
            result["skipped"],
            len(result["failed"]),
            ", ".join(result["roots"]) or "无",
        )
        for key, err in result["failed"].items():
            _log.warning("盘上插件发现失败 %s：%s", key, err)
    except Exception as exc:  # noqa: BLE001 - 发现失败不影响启动
        _log.warning("盘上插件发现异常（已跳过）：%s", exc)
        # 整轮发现异常也要进 startup 明细，不许只剩日志一行。
        _record_discover_result(0, 0, [{
            "plugin": None, "stage": "scan",
            "error": _sanitized_discover_error(exc),
        }])
        result = {"discovered": 0, "plugin_ids": [], "failed": {}}

    # auto_start（R5-10 消费方）：默认开启时把盘上插件逐个激活；单个失败只
    # 记录，不中断启动。未配置时默认开启（default.yaml）。
    # 注意：候选集必须是“全部已登记未激活的盘上插件”，不能只取本次新发现的
    # ——注册表会持久化到 registry_index.json，重启后发现会把已登记的全部
    # 跳过（plugin_ids 为空），只按新发现集激活会让每次重启后全部停留在
    # REGISTERED（Fix-B 重跑发现：首启 active 61，r5test 重启后 active 0）。
    # 内置插件（kernel_type == "builtin"）不在此列：按既有约定它初始未激活，
    # 由 HTTP 激活端点显式激活（tests/gateway/test_plugins_surface.py）。
    try:
        auto_start = _plugins_auto_start(_read_plugins_config())
    except Exception:
        auto_start = True
    if auto_start:
        if auto_start_background:
            _schedule_plugin_auto_start(
                reg, gate=auto_start_gate,
                yield_seconds=auto_start_yield_seconds)
        else:
            _activate_disk_plugins(reg)
    else:
        # 明确关闭也要可见：disabled 与"还没调度到"（idle）是两回事。
        # disabled 是最新调度决策：递增代次取代在途后台激活（旧线程
        # 写状态前核代次、过期即停），无条件标 disabled——旧守卫
        # （pending/running 时不覆盖）会让在途 running 把 disabled
        # 挡住不可见（2026-12-18 全量回归 flaky）。
        global _auto_start_pending
        _next_auto_start_generation()
        with _auto_start_lock:
            # disabled 同样取消待重调度，上一代退出后不复活。
            _auto_start_pending = None
            _auto_start_state.update(
                status="disabled", total=0, activated=0, failed=0,
                failures=[], started_at=None, finished_at=None,
                deferred=False)


# 此处曾有**导入期急切实例化**（``_global_plugin_registry = PluginRegistry()``
# 紧接一次 ``initialize()``）。它让「import 本模块」带上副作用：
# ``PluginRegistry.__init__`` 会 ``mkdir("./plugins")``（相对当前 cwd），并且与
# ``_registry.py`` 把本内核列为「12 个**惰性**单例」的契约相冲突。
# 现统一走 ``get_plugin_registry()`` 的惰性路径——该 getter 构造后立即
# ``initialize()``，因此「存在即 READY」的不变量仍然成立。


# Plugin audit logging helper — writes to the ONE mainline audit chain
# (``src/kernels/audit``, SQLite + hash chain). The former target,
# ``src/security/audit_policy`` (in-memory, volatile, non-authoritative),
# was retired 2026-11-12; plugin lifecycle events now land in the
# tamper-evident chain as ``PLUGIN_LIFECYCLE`` with the original plugin
# action preserved in details.
def audit_log(event_type, principal_id, permission, scope="L1", result="unknown",
              reason="", correlation_id=None, metadata=None):
    """Log plugin-related audit events to the mainline audit chain."""
    import logging as _logging

    try:
        from src.kernels.audit import AuditEventType, AuditScope, log_event

        try:
            _scope = AuditScope(scope)
        except ValueError:
            _scope = AuditScope.L1
        details = {"plugin_action": str(event_type), "permission": permission}
        if reason:
            details["reason"] = reason
        if metadata:
            details["metadata"] = metadata
        log_event(
            event_type=AuditEventType.PLUGIN_LIFECYCLE,
            principal_id=str(principal_id),
            scope=_scope,
            outcome=str(result),
            details=details,
            correlation_id=correlation_id,
        )
        return True
    except Exception as exc:  # fail-loud-not-fatal: never block plugin ops
        _logging.getLogger(__name__).warning(
            "plugin audit failed for %r (%s): %s", event_type, principal_id, exc
        )
        return False
