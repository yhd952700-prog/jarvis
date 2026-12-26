"""
Plugin Registry for Jarvis AI OS

Provides:
- Plugin metadata storage and retrieval
- Compatibility checking
- Version management
- Plugin registration API
"""

import json
import os
import threading
from typing import Dict, Any, Optional, List, Tuple
from pathlib import Path

from packaging.version import InvalidVersion, Version

from ..plugins.base import PluginMetadata
from ..common.data_paths import resolve_store_path
from ..common.plugin_value import (
    capabilities_or_empty, capabilities_or_none, label_or_none,
    plugin_id_or_none, text_or_empty, true_flag,
)


class PluginRegistry:
    """
    Registry for plugin metadata and compatibility information.

    Manages:
    - Plugin metadata persistence
    - Version compatibility checks
    - Plugin discovery and listing
    - Registration API for third-party plugins
    """

    def __init__(self, registry_path: Optional[str] = None):
        """
        Initialize Plugin Registry.

        Args:
            registry_path: Path to registry JSON file
        """
        self.registry_path = Path(registry_path) if registry_path else self._default_registry_path()
        try:
            self.registry_path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise RuntimeError(
                f"无法创建插件注册表目录 {self.registry_path.parent}：{exc}。"
                "请设置 JARVIS_WORKSPACE_ROOT 指向可写目录后重试。"
            ) from exc
        self._registry: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.RLock()
        self._load_registry()

    @staticmethod
    def _default_registry_path() -> Path:
        """默认注册表位置：与执行 journal / 产物索引同一套解析策略。

        ``JARVIS_WORKSPACE_ROOT`` > ``JARVIS_DATA_DIR`` > 仓库的
        ``data/plugins/registry.json``；不写死盘符，也不静默使用开发机路径。
        """
        repo_root = Path(__file__).resolve().parents[2]
        return Path(
            resolve_store_path(
                os.path.join("plugins", "registry.json"),
                repo_root / "data" / "plugins" / "registry.json",
                workspace=True,
            )
        )

    def _load_registry(self) -> None:
        """Load registry from persistent storage."""
        if self.registry_path.exists():
            try:
                data = json.loads(self.registry_path.read_text(encoding="utf-8"))
                plugins = data.get("plugins", {}) if isinstance(data, dict) else {}
                self._registry = {
                    pid: self._clean_row(info)
                    for pid, info in plugins.items()
                    if plugin_id_or_none(pid) is not None
                    and isinstance(info, dict)
                } if isinstance(plugins, dict) else {}
            except Exception as e:
                print(f"Warning: Failed to load plugin registry: {e}")
                self._registry = {}

    def _save_registry(self) -> None:
        """Save registry to persistent storage (atomic replace)."""
        from ..common.atomic_write import atomic_write_text

        data = {
            "version": 1,
            "saved_at": __import__('time').time(),
            "plugins": self._registry,
        }
        atomic_write_text(self.registry_path, json.dumps(data, indent=2))

    def _write_txn(self):
        """读改写跨进程写事务：锁内重读盘上注册表再改。

        此前实例只在构造时读一次，之后拿陈旧内存整份覆盖——
        另一实例/进程登记的插件会被静默抹掉。
        """
        from ..common.atomic_write import json_ledger_write_txn

        return json_ledger_write_txn(
            self.registry_path, lock=self._lock, description="插件注册表")

    @staticmethod
    def _clean_row(info: Dict[str, Any]) -> Dict[str, Any]:
        """Stored row cleaned to consumer shape; never crashes list."""
        row = dict(info)
        row["name"] = label_or_none(info.get("name")) or ""
        row["version"] = label_or_none(info.get("version")) or ""
        row["description"] = text_or_empty(info.get("description"))
        row["author"] = text_or_empty(info.get("author"), 128)
        row["license"] = text_or_empty(info.get("license"), 128)
        row["scopes"] = capabilities_or_empty(info.get("scopes"))
        row["resource_types"] = capabilities_or_empty(
            info.get("resource_types"))
        for key in ("minimum_jarvis_version", "maximum_jarvis_version"):
            row[key] = label_or_none(info.get(key)) or (
                "1.0.0" if key.startswith("minimum") else "99.99.99")
        for key in ("auto_start", "requires_internet", "is_singleton"):
            row[key] = true_flag(info.get(key))
        return row

    # ==================== Plugin Registration ====================

    def register_plugin(self, metadata: PluginMetadata,
                        compatibility: Optional[Dict[str, Any]] = None) -> str:
        """
        Register a plugin in the registry.

        Args:
            metadata: PluginMetadata object
            compatibility: Compatibility information

        Returns:
            Plugin ID (name)
        """
        name = label_or_none(getattr(metadata, "name", None))
        version = label_or_none(getattr(metadata, "version", None))
        scopes = capabilities_or_none(getattr(metadata, "scopes", None))
        resource_types = capabilities_or_none(
            getattr(metadata, "resource_types", None))
        flags = [getattr(metadata, k, None) for k in
                 ("auto_start", "requires_internet", "is_singleton")]
        if None in (name, version, scopes, resource_types) or \
                any(not isinstance(f, bool) for f in flags):
            raise ValueError("Invalid plugin metadata shape")
        metadata.name, metadata.version = name, version
        metadata.scopes, metadata.resource_types = scopes, resource_types
        plugin_id = plugin_id_or_none(name.lower().replace(" ", "_"))
        if plugin_id is None:
            raise ValueError("Invalid plugin name")

        with self._write_txn():
            self._load_registry()
            return self._register_locked(metadata, plugin_id, compatibility)

    def _register_locked(self, metadata, plugin_id, compatibility=None) -> str:
        self._registry[plugin_id] = {
            "name": metadata.name,
            "version": metadata.version,
            "description": text_or_empty(metadata.description),
            "author": text_or_empty(metadata.author, 128),
            "license": text_or_empty(metadata.license, 128),
            "scopes": metadata.scopes,
            "minimum_jarvis_version": label_or_none(
                metadata.minimum_jarvis_version) or "1.0.0",
            "maximum_jarvis_version": label_or_none(
                metadata.maximum_jarvis_version) or "99.99.99",
            "auto_start": metadata.auto_start,
            "requires_internet": metadata.requires_internet,
            "is_singleton": metadata.is_singleton,
            "resource_types": metadata.resource_types,
            "registered_at": __import__('time').time(),
        }

        self._save_registry()
        print(f"Plugin registered: {metadata.name} v{metadata.version}")
        return plugin_id

    def unregister_plugin(self, plugin_id: str) -> bool:
        """Unregister a plugin from the registry."""
        plugin_id = plugin_id_or_none(plugin_id)
        if plugin_id is None:
            return False
        with self._write_txn():
            self._load_registry()
            if plugin_id in self._registry:
                del self._registry[plugin_id]
                self._save_registry()
                print(f"Plugin unregistered: {plugin_id}")
                return True
            return False

    # ==================== Compatibility Checking ====================

    def check_compatibility(self, plugin_id: str,
                            jarvis_version: str = "1.0.0") -> Tuple[bool, str]:
        """
        Check if a plugin is compatible with the current Jarvis OS version.

        Returns:
            (is_compatible, reason_message)
        """
        plugin_id = plugin_id_or_none(plugin_id)
        if plugin_id is None or plugin_id not in self._registry:
            return False, f"Plugin {plugin_id} not found in registry"
        if label_or_none(jarvis_version) is None:
            return False, "Invalid Jarvis version"

        plugin_info = self._clean_row(self._registry[plugin_id])

        # 版本解析/比较委托 packaging.Version（src 唯一版本权威）；
        # 补零等价（1.2 == 1.2.0），旧 list 比较 [1,2] >= [1,2,0] 为
        # False 的缺陷随委托消失。
        try:
            current = Version(str(jarvis_version))
            minimum = Version(str(plugin_info.get("minimum_jarvis_version", "1.0.0")))
            maximum = Version(str(plugin_info.get("maximum_jarvis_version", "99.99.99")))

            if minimum <= current <= maximum:
                return True, "Compatible"
            elif current < minimum:
                return False, f"Plugin requires Jarvis OS v{plugin_info.get('minimum_jarvis_version', '1.0.0')} or newer, "
            else:
                return False, f"Plugin requires Jarvis OS v{plugin_info.get('maximum_jarvis_version', '99.99.99')} or older, "

        except InvalidVersion:
            # If version parsing fails, assume compatible (旧语义保持)
            return True, "Version check could not be performed, assuming compatible"

    def check_all_compatible(self, jarvis_version: str = "1.0.0") -> Dict[str, Tuple[bool, str]]:
        """Check compatibility for all registered plugins."""
        results = {}
        for plugin_id in self._registry:
            results[plugin_id] = self.check_compatibility(plugin_id, jarvis_version)
        return results

    # ==================== Plugin Lookup ====================

    def get_plugin_info(self, plugin_id: str) -> Optional[Dict[str, Any]]:
        """Get plugin registration information.

        本地无登记时回退到内核注册表（R5-7）：盘上插件由内核发现统一
        登记，a2a 的 ensure-loaded 等调用方经此处能看到它们。惰性导入
        避免循环依赖；内核不可用时返回 None。
        """
        plugin_id = plugin_id_or_none(plugin_id)
        if plugin_id is None:
            return None
        info = self._registry.get(plugin_id)
        if info is not None:
            return self._clean_row(info)
        try:
            from src.kernels.plugin import get_plugin_registry as get_kernel_registry

            kernel_info = get_kernel_registry().get_plugin(plugin_id)
        except Exception:
            return None
        if kernel_info is None:
            return None
        return {
            "name": kernel_info.name,
            "version": kernel_info.version,
            "description": (kernel_info.metadata or {}).get("description", ""),
            "author": (kernel_info.metadata or {}).get("author", ""),
            "capabilities": list(kernel_info.capabilities),
            "status": (
                kernel_info.status.value
                if hasattr(kernel_info.status, "value")
                else str(kernel_info.status)
            ),
            "module_path": kernel_info.module_path,
            "kernel_registry": True,
        }

    def list_plugins(self, include_hidden: bool = False) -> List[Dict[str, Any]]:
        """List all registered plugins."""
        plugins = []
        for plugin_id, raw in self._registry.items():
            info = self._clean_row(raw)
            compat, reason = self.check_compatibility(plugin_id)
            info["compatible"] = compat
            info["compatibility_reason"] = reason
            plugins.append(info)
        return plugins

    def plugin_exists(self, plugin_id: str) -> bool:
        """Check if a plugin is registered.

        本地无登记时回退到内核注册表（R5-7）：盘上插件由内核发现统一
        登记，a2a 的 ensure-loaded（P-05）经此处判定存在。
        """
        plugin_id = plugin_id_or_none(plugin_id)
        if plugin_id is None:
            return False
        if plugin_id in self._registry:
            return True
        try:
            from src.kernels.plugin import get_plugin_registry as get_kernel_registry

            return get_kernel_registry().get_plugin(plugin_id) is not None
        except Exception:
            return False

    # ==================== Persistence ====================

    def reload(self) -> None:
        """Reload registry from disk."""
        with self._lock:
            self._load_registry()

    def export_registry(self, path: Optional[str] = None) -> str:
        """Export registry to a JSON file path."""
        from ..common.atomic_write import atomic_write_text

        export_path = Path(path) if path else self.registry_path
        atomic_write_text(export_path, json.dumps(self._registry, indent=2))
        return str(export_path)

    def import_registry(self, path: str) -> int:
        """Import registry from a JSON file. Returns number of plugins imported."""
        try:
            with open(path, 'r', encoding='utf-8') as f:
                imported = json.load(f)

            with self._write_txn():
                self._load_registry()
                count = 0
                rows = imported.get("plugins", {}) \
                    if isinstance(imported, dict) else {}
                if not isinstance(rows, dict):
                    return 0
                for raw_id, info in rows.items():
                    plugin_id = plugin_id_or_none(raw_id)
                    if plugin_id is None or not isinstance(info, dict) \
                            or label_or_none(info.get("name")) is None:
                        continue
                    self._registry[plugin_id] = self._clean_row(info)
                    count += 1
                self._save_registry()
            return count
        except Exception as e:
            print(f"Error importing registry: {e}")
            return 0


# Module-level convenience
_default_registry: Optional[PluginRegistry] = None


_default_registry_lock = threading.Lock()


def get_plugin_registry() -> PluginRegistry:
    """Get the default Plugin Registry instance."""
    global _default_registry
    if _default_registry is None:
        with _default_registry_lock:
            if _default_registry is None:
                _default_registry = PluginRegistry()
    return _default_registry


def register_plugin(metadata: PluginMetadata,
                    compatibility: Optional[Dict[str, Any]] = None) -> str:
    """Convenience function to register a plugin."""
    return get_plugin_registry().register_plugin(metadata, compatibility)


def check_plugin_compatibility(plugin_id: str,
                               jarvis_version: str = "1.0.0") -> Tuple[bool, str]:
    """Convenience function to check plugin compatibility."""
    return get_plugin_registry().check_compatibility(plugin_id, jarvis_version)
