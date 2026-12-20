"""
Plugin Dependencies Module for Jarvis AI OS

Provides:
- Dependency specification model
- Dependency resolution model
- Dependency conflict model
- Plugin dependency model
- Dependencies store for persistence
- Convenience functions
"""

from .models import (
    DependencySpec,
    DependencyResolution,
    DependencyConflict,
    PluginDependency,
)
from .store import (  # noqa: F401
    PluginDependenciesStore,
    get_conflict,
    get_dependencies_store,
    get_deps,
    list_deps,
    register_dep,
)

__all__ = [
    "DependencySpec",
    "DependencyResolution",
    "DependencyConflict",
    "PluginDependency",
    "PluginDependenciesStore",
    "get_dependencies_store",
    "register_dep",
    "get_deps",
    "list_deps",
    "get_conflict",
]
