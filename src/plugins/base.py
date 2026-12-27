"""
Plugin Base for Jarvis AI OS

Defines the standard interface that all plugins must implement.
Provides:
- Plugin lifecycle methods (initialize, start, stop, reload)
- Plugin metadata schema
- Plugin versioning
- Error handling contracts
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field

from src.common.plugin_value import (
    capabilities_or_empty, label_or_empty, text_or_empty, true_flag)


@dataclass
class PluginMetadata:
    """Metadata describing a plugin."""
    name: str
    version: str
    description: str = ""
    author: str = ""
    license: str = ""
    url: str = ""

    # Capabilities
    scopes: List[str] = field(default_factory=list)
    resource_types: List[str] = field(default_factory=list)

    # Compatibility
    minimum_jarvis_version: str = "1.0.0"
    maximum_jarvis_version: str = "99.99.99"

    # Lifecycle
    auto_start: bool = True
    requires_internet: bool = False
    is_singleton: bool = False

    def __post_init__(self) -> None:
        # Direct-construction shape judgement (plugin-check-b):
        # containers never ride as name/version, bare scopes never
        # split into characters, a stored "false" never auto-starts
        # or grants internet. Defaults stay as declared.
        self.name = label_or_empty(self.name)
        self.version = label_or_empty(self.version)
        self.description = text_or_empty(self.description)
        self.author = label_or_empty(self.author)
        self.license = label_or_empty(self.license)
        self.url = text_or_empty(self.url, 500)
        self.scopes = capabilities_or_empty(self.scopes)
        self.resource_types = capabilities_or_empty(self.resource_types)
        self.minimum_jarvis_version = label_or_empty(
            self.minimum_jarvis_version) or "1.0.0"
        self.maximum_jarvis_version = label_or_empty(
            self.maximum_jarvis_version) or "99.99.99"
        self.auto_start = true_flag(self.auto_start)
        self.requires_internet = true_flag(self.requires_internet)
        self.is_singleton = true_flag(self.is_singleton)


class PluginBaseStatus:
    """Plugin execution status."""
    LOADED = "loaded"
    INITIALIZED = "initialized"
    STARTED = "started"
    STOPPED = "stopped"
    ERROR = "error"
    UNLOADED = "unloaded"


class PluginError(Exception):
    """Base exception for plugin-related errors."""


class PluginLoadError(PluginError):
    """Raised when a plugin fails to load."""


class PluginInitError(PluginError):
    """Raised when a plugin fails to initialize."""


class PluginStartError(PluginError):
    """Raised when a plugin fails to start."""


class Plugin(ABC):
    """
    Abstract base class for all Jarvis AI OS plugins.

    All plugins must extend this class and implement the core lifecycle methods.
    """

    def __init__(self, metadata: PluginMetadata):
        self.metadata = metadata
        self.status = PluginBaseStatus.LOADED
        self.initialized_at: Optional[float] = None
        self.started_at: Optional[float] = None
        self.stopped_at: Optional[float] = None
        self.error: Optional[str] = None
        self.run_count: int = 0

    @abstractmethod
    async def initialize(self) -> None:
        """ called once after loading, before start """
        raise NotImplementedError

    @abstractmethod
    async def start(self) -> None:
        """ called to begin plugin operation """
        raise NotImplementedError

    @abstractmethod
    async def stop(self) -> None:
        """ called to gracefully stop the plugin """
        raise NotImplementedError

    @abstractmethod
    async def reload(self) -> None:
        """ called when plugin configuration changes """
        raise NotImplementedError

    @abstractmethod
    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """ execute the plugin with given context """
        raise NotImplementedError

    def get_metadata(self) -> PluginMetadata:
        """ Return plugin metadata """
        return self.metadata

    def get_status(self) -> str:
        """ Return current plugin status """
        return self.status

    def get_stats(self) -> Dict[str, Any]:
        """ Return plugin execution statistics """
        return {
            "status": self.status,
            "name": self.metadata.name,
            "version": self.metadata.version,
            "run_count": self.run_count,
            "initialized_at": self.initialized_at,
            "started_at": self.started_at,
            "stopped_at": self.stopped_at,
            "has_error": self.error is not None,
        }

    def can_execute(self) -> bool:
        """ Check if plugin is in a state to execute """
        return self.status == PluginBaseStatus.STARTED and self.error is None


# Convenience function
def create_plugin(plugin_type: str, metadata: PluginMetadata, **kwargs) -> "Plugin":
    """Factory function to create plugin instances.

    factory-check: this delegated to ``PluginManager.create_plugin``,
    which does not exist -- every call died with AttributeError. There
    is no plugin-type registry to construct from, so refuse honestly
    (load by name via ``src.plugins.manager.create_plugin`` instead)
    rather than pretending or crashing raw.
    """
    from src.common.factory_value import correlation_id_or_none
    if correlation_id_or_none(plugin_type) is None or \
            type(metadata) is not PluginMetadata or kwargs:
        raise PluginLoadError("invalid plugin factory request")
    raise PluginLoadError(
        "plugin type factory is not available; load plugins by name")
