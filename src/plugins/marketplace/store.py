"""
Plugin Marketplace Store for LiuHao AI OS

Provides:
- Plugin metadata persistence
- Version management
- Search and filtering
- Integrity verification
"""

from pathlib import Path
import builtins
import json
import time
from datetime import datetime
from src.common.hash_chain import compute_hash, verify_declared_hash, DEFAULT_HASH_ALG
from typing import Dict, List, Optional, Any

from .models import Plugin, PluginVersion


def _marketplace_enabled() -> bool:
    """``plugins.marketplace_enabled``（R5-10 消费方）。

    经内核的最小 YAML 直读（与 ``load_runtime_config`` 同文件规则，不
    反向导入网关主模块）；读不到配置时默认关闭。字符串按 true/false
    词表解析，与 ``load_runtime_config`` 的归一化口径一致。
    """
    try:
        from src.kernels.plugin import _read_plugins_config

        raw = _read_plugins_config().get("marketplace_enabled", False)
    except Exception:
        return False
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, str):
        return raw.strip().lower() in {"1", "true", "yes", "on"}
    return False


def _require_marketplace_enabled() -> None:
    """市场关闭时拒绝写入（R5-10）：不静默吞掉注册请求。"""
    if not _marketplace_enabled():
        raise ValueError(
            "插件市场已关闭（plugins.marketplace_enabled=false），"
            "无法注册/更新插件。请在配置中开启市场后再试。"
        )


class PluginMarketplaceStore:
    """
    Plugin marketplace storage with integrity verification.

    Features:
    - JSON-based persistent storage
    - Hash chain for tamper evidence
    - Search and filtering
    - Version management
    """

    def __init__(self, storage_path: str = "data/plugins/marketplace/plugins.json"):
        self.storage_path = Path(storage_path)
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        self._plugins: Dict[str, Plugin] = {}
        self._hash_chain: Optional[List[str]] = None
        self._hash_alg: str = DEFAULT_HASH_ALG
        self._load()

    def _load(self) -> None:
        """Load existing plugins from storage."""
        if self.storage_path.exists():
            try:
                with open(self.storage_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                self._plugins = {
                    k: Plugin.from_dict(v) for k, v in data.get("plugins", {}).items()
                }
                self._hash_chain = data.get("hash_chain")
                # P0-8c: NO default fallback. An envelope that declares
                # no algorithm is UNVERIFIED, never silently read as sha256.
                self._hash_alg = data.get("hash_alg")
                # Rebuild hash chain if missing or inconsistent
                if self._hash_alg and (
                    not self._hash_chain or len(self._hash_chain) != len(self._plugins)
                ):
                    self._hash_chain = None
                    self._build_hash_chain()

            except Exception as e:
                print(f"Warning: Failed to load marketplace: {e}")
                self._plugins = {}
                self._hash_chain = None
        else:
            self._plugins = {}
            self._hash_chain = None

    def _build_hash_chain(self) -> None:
        """Build or rebuild the hash chain from current plugins."""
        # P0-8c: refuse to (re)build a chain without a declared algorithm.
        # Defaulting to sha256 is exactly what the containment forbids;
        # the operator must stamp legacy data via the migration script.
        if not self._hash_alg:
            raise ValueError(
                "cannot build a hash chain without a declared hash_alg; "
                "run scripts/migrate_p08_hash_alg.py to stamp legacy data"
            )
        chain: List[str] = []
        sorted_ids = sorted(self._plugins.keys())
        prev_hash = "genesis"
        for eid in sorted_ids:
            plugin = self._plugins[eid]
            plugin_dict = plugin.to_dict()
            plugin_dict["prev_hash"] = prev_hash
            plugin_data = json.dumps(plugin_dict, sort_keys=True, separators=(",", ":"))
            plugin_hash = compute_hash(self._hash_alg, plugin_data.encode())
            chain.append(plugin_hash)
            prev_hash = plugin_hash

        self._hash_chain = chain
        self._save()

    def _save(self) -> None:
        """Persist plugins to storage with hash chain."""
        if self._hash_alg and self._hash_chain is None:
            self._build_hash_chain()

        data = {
            "version": 1,
            "saved_at": time.time(),
            "hash_alg": self._hash_alg,
            "hash_chain": self._hash_chain,
            "plugins": {k: v.to_dict() for k, v in self._plugins.items()},
        }
        with open(self.storage_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)

    # ==================== Plugin Operations ====================

    def register(self, plugin: Plugin) -> str:
        """
        Register a new plugin.

        Args:
            plugin: The plugin to register

        Returns:
            The plugin ID

        Raises:
            ValueError: If the marketplace is disabled (R5-10).
        """
        _require_marketplace_enabled()
        eid = plugin.plugin_id
        self._plugins[eid] = plugin
        self._save()
        return eid

    def update(self, plugin: Plugin) -> str:
        """
        Update an existing plugin.

        Args:
            plugin: The plugin to update

        Returns:
            The plugin ID

        Raises:
            ValueError: If the marketplace is disabled (R5-10).
        """
        _require_marketplace_enabled()
        eid = plugin.plugin_id
        self._plugins[eid] = plugin
        self._save()
        return eid

    def get(self, plugin_id: str) -> Optional[Plugin]:
        """Get a plugin by ID."""
        return self._plugins.get(plugin_id)

    def list(self, filters: Optional[Dict[str, Any]] = None) -> List[Plugin]:
        """
        List plugins with optional filters.

        Supported filter keys:
        - status
        - plugin_type
        - tag (matches any tag in tags list)
        - author
        - name

        市场关闭时（R5-10）返回空列表：不渲染已下架的市场内容。
        """
        if not _marketplace_enabled():
            return []
        # 注意：本模块 336 行定义了同名模块级 list()（便利函数），会遮蔽
        # builtin list；此处用 [*...] 解包，绝不用 list(...)（R5-10 验证发现）。
        plugins = [*self._plugins.values()]

        if not filters:
            return plugins

        result = []
        for plugin in plugins:
            match = True
            for key, value in filters.items():
                if key == "tag":
                    # Match if any filter tag is in plugin tags
                    if not any(v in plugin.tags for v in value if isinstance(value, builtins.list)):
                        match = False
                        break
                elif hasattr(plugin, key):
                    plugin_val = getattr(plugin, key, None)
                    # Handle list comparison for some fields
                    if isinstance(plugin_val, builtins.list) and isinstance(value, builtins.list):
                        if not set(value).issubset(set(plugin_val)):
                            match = False
                            break
                    elif plugin_val != value:
                        match = False
                        break
                else:
                    match = False
                    break
            if match:
                result.append(plugin)
        return result

    def filter_by_status(self, status: str) -> List[Plugin]:
        """Filter plugins by status."""
        return [p for p in self._plugins.values() if p.status == status]

    def filter_by_type(self, plugin_type: str) -> List[Plugin]:
        """Filter plugins by type."""
        return [p for p in self._plugins.values() if p.metadata.plugin_type == plugin_type]

    def filter_by_tag(self, tag: str) -> List[Plugin]:
        """Filter plugins by tag."""
        return [p for p in self._plugins.values() if tag in p.tags]

    def filter_by_name(self, name: str) -> List[Plugin]:
        """Filter plugins by name."""
        return [p for p in self._plugins.values() if p.name == name]

    # ==================== Version Operations ====================

    def add_version(self, plugin_id: str, version: PluginVersion) -> Optional[str]:
        """
        Add a new version to an existing plugin.

        Args:
            plugin_id: The plugin ID
            version: The version to add

        Returns:
            The plugin ID if successful, None if plugin not found
        """
        plugin = self._plugins.get(plugin_id)
        if plugin:
            plugin.current_version = version
            plugin.updated_at = datetime.now()
            self._save()
            return plugin_id
        return None

    # ==================== Integrity ====================

    def verify_integrity(self) -> bool:
        """Verify the hash chain integrity."""
        if not self._plugins:
            return True
        # P0-8c: data that declares no algorithm (or carries no chain) is
        # UNVERIFIED -- fail closed, never a silent pass and never a
        # silent fallback to sha256.
        if not self._hash_alg or not self._hash_chain:
            return False

        chain = self._hash_chain
        if len(chain) != len(self._plugins):
            return False

        sorted_ids = sorted(self._plugins.keys())
        prev_hash = "genesis"
        for i, eid in enumerate(sorted_ids):
            plugin = self._plugins[eid]
            plugin_dict = plugin.to_dict()
            plugin_dict["prev_hash"] = prev_hash
            plugin_data = json.dumps(plugin_dict, sort_keys=True, separators=(",", ":"))
            ok, _reason = verify_declared_hash(self._hash_alg, plugin_data.encode(), chain[i])
            if not ok:
                return False

            prev_hash = chain[i]

        return True

    # ==================== Statistics ====================

    def get_stats(self) -> Dict[str, Any]:
        """Get marketplace statistics."""
        # 同上：避开模块级 list() 对 builtin 的遮蔽。
        plugins = [*self._plugins.values()]

        status_counts: Dict[str, int] = {}
        type_counts: Dict[str, int] = {}
        for plugin in plugins:
            status_counts[plugin.status] = status_counts.get(plugin.status, 0) + 1
            type_counts[plugin.metadata.plugin_type] = type_counts.get(plugin.metadata.plugin_type, 0) + 1

        return {
            "total_plugins": len(plugins),
            "by_status": status_counts,
            "by_type": type_counts,
        }


# Module-level convenience functions
_default_store: Optional[PluginMarketplaceStore] = None


def get_marketplace_store() -> PluginMarketplaceStore:
    """Get the default marketplace store instance."""
    global _default_store
    if _default_store is None:
        _default_store = PluginMarketplaceStore()
    return _default_store


def register(plugin: Plugin) -> str:
    """Register a plugin using the default store."""
    return get_marketplace_store().register(plugin)


def get(plugin_id: str) -> Optional[Plugin]:
    """Get a plugin by ID using the default store."""
    return get_marketplace_store().get(plugin_id)


def list(filters: Optional[Dict[str, Any]] = None) -> List[Plugin]:
    """List plugins using the default store."""
    return get_marketplace_store().list(filters)
