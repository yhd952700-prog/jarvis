"""
Plugin Marketplace Module for Jarvis AI OS

Provides:
- Plugin metadata model
- Plugin version model
- Plugin core model
- Marketplace store for persistence
- Convenience functions
"""

from .models import Plugin, PluginMetadata, PluginVersion, PluginStatus, PluginType
from .store import (  # noqa: F401
    PluginMarketplaceStore,
    get,
    get_marketplace_store,
    list,
    register,
)

__all__ = [
    "Plugin",
    "PluginMetadata",
    "PluginVersion",
    "PluginStatus",
    "PluginType",
    "PluginMarketplaceStore",
    "get_marketplace_store",
    "register",
    "get",
    "list",
]
