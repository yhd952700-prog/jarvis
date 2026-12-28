"""
Plugin Manager for Jarvis AI OS

Manages the full plugin lifecycle:
- Discovery and loading
- Initialization and startup
- Monitoring and health checks
- Unloading and cleanup
- Plugin creation from factory

Features:
- In-memory plugin cache with persistent storage
- Dependency-aware loading
- Error recovery and reporting
- Status tracking
"""

import json
import importlib
import threading
from typing import Dict, Any, Optional, List
from pathlib import Path

from src.common.atomic_write import (
    atomic_write_text,
    exclusive_file_lock,
    read_text_with_retry,
)

from ..plugins.base import Plugin, PluginMetadata, PluginLoadError, PluginBaseStatus
from ..config_manager import ConfigManager
from ..common.plugin_value import (
    capabilities_or_empty, label_or_none, plugin_id_or_none,
    text_or_empty, true_flag,
)

#: 同进程内多个 manager 实例（以及多 worker 进程）的写入串行锁。
_PROCESS_WRITE_LOCK = threading.Lock()


def _friendly_plugin_error(
    plugin_name: str, exc: BaseException, stage: str = "加载"
) -> str:
    """把插件失败原因翻成中文可操作提示（保留异常类型便于排查）。"""
    if isinstance(exc, ModuleNotFoundError):
        missing = getattr(exc, "name", "") or plugin_name
        return (
            f"插件 {plugin_name} {stage}失败：找不到模块 {missing}。"
            "请确认插件目录含 __init__.py，且已安装所需依赖后重试。"
        )
    if isinstance(exc, ImportError):
        return (
            f"插件 {plugin_name} {stage}失败：依赖导入错误（{exc}）。"
            "请安装插件依赖或检查版本后重试。"
        )
    if isinstance(exc, PluginLoadError):
        return (
            f"插件 {plugin_name} {stage}失败：{exc}。"
            "请检查插件入口是否定义了 Plugin 子类。"
        )
    if isinstance(exc, AttributeError):
        return (
            f"插件 {plugin_name} {stage}失败：插件入口缺少必需属性（{exc}）。"
            "请检查插件类是否实现 initialize/start/stop。"
        )
    return f"插件 {plugin_name} {stage}失败：{type(exc).__name__}: {exc}"


_MAX_STATE_BYTES = 1_048_576
_MAX_STATE_ROWS = 10000


def _strict_state_data(path):
    """(ok, data): bounded strict JSON state (reload-check-b).

    Duplicate keys last-wins swapped plugin metadata, a symlinked
    state file was followed outside the plugins dir, and the file
    was read unbounded (64MiB reader cap). Strict/bounded/no-link
    only; garbage reads not-ok, never raises.
    """
    try:
        if path.is_symlink() or not path.is_file():
            return False, None
        if path.stat().st_size > _MAX_STATE_BYTES:
            return False, None
        text = read_text_with_retry(str(path))
    except Exception:
        return False, None
    if type(text) is not str or len(text) > _MAX_STATE_BYTES:
        return False, None
    from ..common.atomic_value import strict_json_loads
    return strict_json_loads(text)


class PluginManager:
    """
    Manages plugin lifecycle for Jarvis AI OS.

    Features:
    - Plugin discovery from directories
    - Loading/unloading with state tracking
    - Dependency resolution
    - Health monitoring
    - Persistent state storage
    """

    def __init__(self, plugins_dir: Optional[str] = None, config: Optional[ConfigManager] = None):
        """
        Initialize Plugin Manager.

        Args:
            plugins_dir: Path to plugins directory
            config: ConfigManager instance
        """
        self.config = config or ConfigManager()
        self.plugins_dir = Path(plugins_dir) if plugins_dir else Path(self.config.get("plugins.path", "src/plugins"))
        self.plugins_dir.mkdir(parents=True, exist_ok=True)

        # In-memory plugin registry: name -> Plugin instance
        self._plugins: Dict[str, Plugin] = {}
        # Plugin metadata: name -> PluginMetadata
        self._metadata: Dict[str, PluginMetadata] = {}
        # Plugin status tracking: name -> status
        self._status: Dict[str, str] = {}
        # Plugin error tracking: name -> error
        self._errors: Dict[str, str] = {}

        # Load existing plugin state
        self._state_file = self.plugins_dir / "plugin_state.json"
        self._load_state()

    def _load_state(self) -> None:
        """Load plugin state from persistent storage.

        Reload replaces (reload-check): deleted metadata leaves;
        a corrupt file keeps last-known state; a missing file clears.
        """
        if not self._state_file.exists() and not self._state_file.is_symlink():
            self._metadata = {}
            return
        if True:
            try:
                _ok, data = _strict_state_data(self._state_file)
                if not _ok or type(data) is not dict or type(
                        data.get("metadata", {})) is not dict:
                    raise ValueError("plugin state is not a metadata mapping")
                rows = data.get("metadata", {})
                if len(rows) > _MAX_STATE_ROWS:
                    raise ValueError("plugin state has too many rows")
                fresh: Dict[str, PluginMetadata] = {}
                for raw_name, meta_data in rows.items():
                    name = plugin_id_or_none(raw_name)
                    if name is None or not isinstance(meta_data, dict):
                        continue
                    meta_name = label_or_none(meta_data.get("name", name))
                    version = label_or_none(
                        meta_data.get("version", "0.1.0"))
                    if meta_name is None or version is None:
                        continue
                    fresh[name] = PluginMetadata(
                        name=meta_name,
                        version=version,
                        description=text_or_empty(
                            meta_data.get("description")),
                        author=text_or_empty(meta_data.get("author"), 128),
                        license=text_or_empty(meta_data.get("license"), 128),
                        scopes=capabilities_or_empty(meta_data.get("scopes")),
                        auto_start=true_flag(meta_data.get("auto_start", True))
                        if "auto_start" in meta_data else True,
                    )
                self._metadata = fresh
            except Exception as e:
                print("Warning: Failed to load plugin state: "
                      f"{type(e).__name__}")

    def _save_state(self) -> None:
        """Persist plugin state to storage.

        读-改-写事务：进程锁 → OS 文件锁 → 锁内重读磁盘 → 按插件名合并
        （同 id 以内存为准，磁盘上其它进程刚写入的插件保留）→ 原子替换。
        """
        state_file = str(self._state_file)
        with _PROCESS_WRITE_LOCK:
            with exclusive_file_lock(f"{state_file}.lock", description="插件状态"):
                metadata: Dict[str, Any] = {}
                if self._state_file.exists():
                    _ok, disk = _strict_state_data(self._state_file)
                    if _ok and type(disk) is dict and type(
                            disk.get("metadata")) is dict:
                        # Judged rows only: secret/extra fields in a
                        # tampered disk row never ride a rewrite.
                        for k, v in list(disk["metadata"].items())[
                                :_MAX_STATE_ROWS]:
                            name = plugin_id_or_none(k)
                            if name is None or type(v) is not dict:
                                continue
                            meta_name = label_or_none(v.get("name", name))
                            version = label_or_none(
                                v.get("version", "0.1.0"))
                            if meta_name is None or version is None:
                                continue
                            metadata[name] = {
                                "name": meta_name,
                                "version": version,
                                "description": text_or_empty(
                                    v.get("description")),
                                "author": text_or_empty(v.get("author"), 128),
                                "license": text_or_empty(
                                    v.get("license"), 128),
                                "scopes": capabilities_or_empty(
                                    v.get("scopes")),
                            }
                for name, m in list(self._metadata.items())[
                        :_MAX_STATE_ROWS]:
                    judged_name = plugin_id_or_none(name)
                    meta_name = label_or_none(getattr(m, "name", None))
                    version = label_or_none(getattr(m, "version", None))
                    if judged_name is None or meta_name is None \
                            or version is None:
                        continue
                    metadata[judged_name] = {
                        "name": meta_name,
                        "version": version,
                        "description": text_or_empty(
                            getattr(m, "description", None)),
                        "author": text_or_empty(
                            getattr(m, "author", None), 128),
                        "license": text_or_empty(
                            getattr(m, "license", None), 128),
                        "scopes": capabilities_or_empty(
                            getattr(m, "scopes", None)),
                    }
                data = {
                    "version": 1,
                    "saved_at": __import__('time').time(),
                    "metadata": metadata,
                }
                atomic_write_text(state_file, json.dumps(
                    data, indent=2, allow_nan=False))

    # ==================== Plugin Discovery ====================

    def discover_plugins(self, directory: Optional[str] = None) -> List[str]:
        """
        Discover plugin modules in the specified directory.

        Looks for Python files with plugin classes.
        """
        search_dir = Path(directory) if directory else self.plugins_dir
        plugin_names = []

        if not search_dir.exists():
            return plugin_names

        for item in search_dir.iterdir():
            # Look for plugin directories or modules
            if item.is_dir():
                # Check for __init__.py with plugin class
                init_file = item / "__init__.py"
                if init_file.exists():
                    plugin_names.append(item.name)
            elif item.suffix == '.py' and item.name != '__init__.py':
                # Single file plugin
                plugin_names.append(item.stem)

        return plugin_names

    # ==================== Plugin Loading ====================

    def load_plugin(self, plugin_name: str, force: bool = False) -> bool:
        """
        Load a plugin by name.

        Returns:
            True if loaded successfully, False otherwise
        """
        plugin_name = plugin_id_or_none(plugin_name)
        if plugin_name is None or "." in plugin_name:
            return False
        force = force is True
        if plugin_name in self._plugins and not force:
            print(f"Plugin {plugin_name} already loaded")
            return True

        # Get plugin metadata if not already loaded
        if plugin_name not in self._metadata:
            # Try to discover and load metadata
            self._discover_metadata(plugin_name)

        try:
            # Import the plugin module
            module_path = f"src.plugins.{plugin_name}"

            # V7 只认 src.plugins.*；顶层遗留 plugins/ 是另一套系统，
            # 不再以裸 plugins.<name> 兜底（宪章决定 ③ 收敛）。
            module = importlib.import_module(module_path)

            # Find Plugin subclass
            plugin_class = None
            for attr_name in dir(module):
                attr = getattr(module, attr_name)
                if (isinstance(attr, type)
                    and issubclass(attr, Plugin)
                        and attr is not Plugin):
                    plugin_class = attr
                    break

            if plugin_class is None:
                raise PluginLoadError(
                    f"No Plugin subclass found in module {plugin_name}"
                )

            # Create plugin instance
            plugin = plugin_class(
                metadata=self._metadata.get(plugin_name, PluginMetadata(
                    name=plugin_name,
                    version="0.1.0",
                ))
            )

            # Store plugin
            self._plugins[plugin_name] = plugin
            self._status[plugin_name] = PluginBaseStatus.LOADED

            # Save state
            self._save_state()

            print(f"Plugin {plugin_name} loaded successfully (v{plugin.get_metadata().version})")
            return True

        except PluginLoadError as e:
            message = _friendly_plugin_error(plugin_name, e, "加载")
            self._errors[plugin_name] = message
            self._status[plugin_name] = PluginBaseStatus.ERROR
            print(f"Failed to load plugin {plugin_name}: {message}")
            return False
        except Exception as e:
            message = _friendly_plugin_error(plugin_name, e, "加载")
            self._errors[plugin_name] = message
            self._status[plugin_name] = PluginBaseStatus.ERROR
            print(f"Unexpected error loading plugin {plugin_name}: {message}")
            return False

    def _discover_metadata(self, plugin_name: str) -> None:
        """Discover plugin metadata from module."""
        try:
            module = importlib.import_module(f"src.plugins.{plugin_name}")

            # Look for PLUGIN_METADATA constant or plugin_info function
            metadata = None

            if hasattr(module, 'PLUGIN_METADATA'):
                metadata = module.PLUGIN_METADATA
            elif hasattr(module, 'plugin_info'):
                metadata = module.plugin_info()

            if metadata:
                # Normalize to PluginMetadata
                if isinstance(metadata, dict):
                    self._metadata[plugin_name] = PluginMetadata(
                        name=label_or_none(metadata.get("name")) or plugin_name,
                        version=label_or_none(metadata.get("version")) or "0.1.0",
                        description=text_or_empty(metadata.get("description")),
                        author=text_or_empty(metadata.get("author"), 128),
                        license=text_or_empty(metadata.get("license"), 128),
                        scopes=capabilities_or_empty(metadata.get("scopes")),
                        minimum_jarvis_version=label_or_none(
                            metadata.get("minimum_jarvis_version")) or "1.0.0",
                        maximum_jarvis_version=label_or_none(
                            metadata.get("maximum_jarvis_version")) or "99.99.99",
                        auto_start=true_flag(metadata.get("auto_start", True))
                        if "auto_start" in metadata else True,
                    )
                elif isinstance(metadata, PluginMetadata):
                    self._metadata[plugin_name] = metadata
            else:
                # Default metadata
                self._metadata[plugin_name] = PluginMetadata(
                    name=plugin_name,
                    version="0.1.0",
                    description=f"Plugin: {plugin_name}",
                )

        except Exception as e:
            # Default metadata on error
            self._metadata[plugin_name] = PluginMetadata(
                name=plugin_name,
                version="0.1.0",
                description=f"Plugin: {plugin_name}",
            )
            print(f"Warning: Could not discover metadata for {plugin_name}: {e}")

    # ==================== Plugin Lifecycle ====================

    async def _lifecycle_plugin(
        self, plugin_name: str, action: str, *, stage: str,
        status: "PluginBaseStatus", stamp_attr: str, done_word: str,
        ensure_initialized: bool = False,
    ) -> bool:
        """initialize/start/stop 唯一判定（backend-five25）：未加载回
        False、成功打时间戳+状态+清错+存盘、失败记友好错误，此前
        三路逐字复制（start 的先初始化前置保留）。"""
        plugin_name = plugin_id_or_none(plugin_name)
        if plugin_name is None or plugin_name not in self._plugins:
            print(f"Plugin {plugin_name} not loaded")
            return False

        plugin = self._plugins[plugin_name]

        if ensure_initialized and plugin.status != PluginBaseStatus.INITIALIZED:
            result = await self.initialize_plugin(plugin_name)
            if not result:
                return False

        try:
            await getattr(plugin, action)()
            setattr(plugin, stamp_attr, __import__('time').time())
            self._status[plugin_name] = status
            self._errors.pop(plugin_name, None)

            self._save_state()
            print(f"Plugin {plugin_name} {done_word} successfully")
            return True

        except Exception as e:
            message = _friendly_plugin_error(plugin_name, e, stage)
            plugin.error = message
            self._status[plugin_name] = PluginBaseStatus.ERROR
            self._errors[plugin_name] = message
            print(f"Failed to {action} plugin {plugin_name}: {message}")
            return False

    async def initialize_plugin(self, plugin_name: str) -> bool:
        """
        Initialize a loaded plugin.

        Called once after loading, before start.
        """
        return await self._lifecycle_plugin(
            plugin_name, "initialize", stage="初始化",
            status=PluginBaseStatus.INITIALIZED, stamp_attr="initialized_at",
            done_word="initialized",
        )

    async def start_plugin(self, plugin_name: str) -> bool:
        """
        Start a plugin.

        Begins plugin operation/execution.
        """
        return await self._lifecycle_plugin(
            plugin_name, "start", stage="启动",
            status=PluginBaseStatus.STARTED, stamp_attr="started_at",
            done_word="started", ensure_initialized=True,
        )

    async def stop_plugin(self, plugin_name: str) -> bool:
        """
        Stop a running plugin.

        Gracefully stops plugin execution.
        """
        return await self._lifecycle_plugin(
            plugin_name, "stop", stage="停止",
            status=PluginBaseStatus.STOPPED, stamp_attr="stopped_at",
            done_word="stopped",
        )

    async def reload_plugin(self, plugin_name: str) -> bool:
        """
        Reload a plugin due to configuration changes.

        Stops, reinitializes, and restarts.
        """
        plugin_name = plugin_id_or_none(plugin_name)
        if plugin_name is None or plugin_name not in self._plugins:
            print(f"Plugin {plugin_name} not loaded")
            return False

        # Every stage must truly succeed (reload-check): a failed
        # stop/initialize/start is a failed reload, never fake success.
        if await self.stop_plugin(plugin_name) is not True:
            return False
        if await self.initialize_plugin(plugin_name) is not True:
            return False
        if await self.start_plugin(plugin_name) is not True:
            return False
        print(f"Plugin {plugin_name} reloaded successfully")
        return True

    # ==================== Plugin Unloading ====================

    async def unload_plugin(self, plugin_name: str, force: bool = False) -> bool:
        """
        Unload a plugin.

        Stops and removes the plugin from the manager.
        """
        plugin_name = plugin_id_or_none(plugin_name)
        if plugin_name is None or plugin_name not in self._plugins:
            print(f"Plugin {plugin_name} not loaded")
            return False

        # Stop if running
        await self.stop_plugin(plugin_name)

        # Remove from tracking
        del self._plugins[plugin_name]
        del self._status[plugin_name]
        # 插件从未报错时 ``_errors`` 里没有这个 key；旧的 ``del`` 会让正常卸载
        # 抛 KeyError（且此时插件已从 _plugins 移除，重试也无从恢复）。
        self._errors.pop(plugin_name, None)
        if plugin_name in self._metadata:
            del self._metadata[plugin_name]

        # Save state
        self._save_state()

        print(f"Plugin {plugin_name} unloaded successfully")
        return True

    # ==================== Utility Methods ====================

    def get_plugin(self, plugin_name: str) -> Optional[Plugin]:
        """Get a plugin instance by name"""
        plugin_name = plugin_id_or_none(plugin_name)
        return self._plugins.get(plugin_name) if plugin_name else None

    def get_plugin_status(self, plugin_name: str) -> Optional[Dict[str, Any]]:
        """Get plugin status information"""
        plugin_name = plugin_id_or_none(plugin_name)
        if plugin_name is not None and plugin_name in self._status:
            plugin = self._plugins.get(plugin_name)
            stats = self._status[plugin_name]
            base_stats = {
                "status": stats,
                "name": plugin_name,
            }
            if plugin:
                base_stats.update(plugin.get_stats())
            return base_stats
        return None

    def list_plugins(self, include_hidden: bool = False) -> List[Dict[str, Any]]:
        """List all plugins with their status"""
        result = []
        for name in self._metadata:
            status_info = self.get_plugin_status(name)
            if status_info or include_hidden:
                result.append({
                    "name": name,
                    **({} if not status_info else status_info),
                })
        return result

    def list_loaded_plugins(self) -> List[Dict[str, Any]]:
        """List only loaded plugins"""
        return self.list_plugins(include_hidden=True)

    def list_errored_plugins(self) -> List[Dict[str, Any]]:
        """List plugins with errors"""
        result = []
        for name, status in self._status.items():
            if status == "error" or name in self._errors:
                result.append({
                    "name": name,
                    "error": self._errors.get(name),
                    "status": status,
                })
        return result

    def get_all_metadata(self) -> Dict[str, PluginMetadata]:
        """Get all plugin metadata"""
        return self._metadata.copy()

    def reload_all_state(self) -> None:
        """Reload all plugin state from persistence"""
        self._load_state()


# Module-level convenience
_default_manager: Optional[PluginManager] = None


def get_plugin_manager() -> PluginManager:
    """Get the default Plugin Manager instance"""
    global _default_manager
    if _default_manager is None:
        _default_manager = PluginManager()
    return _default_manager


def create_plugin(plugin_name: str, **kwargs) -> Optional[Plugin]:
    """Convenience function to load and return a plugin"""
    manager = get_plugin_manager()
    success = manager.load_plugin(plugin_name)
    if success:
        return manager.get_plugin(plugin_name)
    return None


async def reload_plugin(plugin_name: str) -> bool:
    """Convenience function to reload a plugin (async, like the manager)."""
    manager = get_plugin_manager()
    return await manager.reload_plugin(plugin_name)
