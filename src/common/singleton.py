"""进程级懒单例 / 可重载缓存唯一权威（backend-five15/20）。

ai distill/key_limits/model_config/team_store/ops_console 与
workbench.store 此前逐字复制同一判定：锁内懒建、reset 丢弃
（team_store reset 先 close）。工厂以 lambda 传入，调用时才解析
模块全局类名，测试 monkeypatch 类名仍生效。idempotency 按路径
重开、secret_store/company_space/spaces 属 vault/Space 面，
保留各自单例不并入。
"""

from __future__ import annotations

import threading
from typing import Any, Callable, Generic, Optional, TypeVar

from .reload_value import cache_key_or_none, generation_or_zero

T = TypeVar("T")


class SingletonMixin:
    """``__new__`` 型进程单例唯一权威（backend-five16）。

    AIStateManager / ProjectStore（带锁 + ``_initialized`` 标记）与
    ConfigManager / dot_path ``_Missing`` 哨兵此前各写一份逐字相同
    的 ``__new__``。子类保留自己的 ``_instance`` 类属性（互不串扰），
    锁为本 mixin 一把共享锁；首次创建置 ``_initialized=False``，
    供子类 ``__init__`` 判定是否已初始化（不用者忽略该属性）。
    vault/Space 面单例（secret_store/company_space/spaces）与按路径
    重开的 idempotency 不并入，口径同 LazySingleton。
    """

    _instance: Any = None
    _singleton_lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._singleton_lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance


class LazySingleton(Generic[T]):
    """线程安全懒单例：get 懒建复用，reset 丢弃（可选先 close）。"""

    def __init__(
        self, factory: Callable[[], T], *, close_on_reset: bool = False
    ) -> None:
        self._factory = factory
        self._close_on_reset = close_on_reset
        self._lock = threading.Lock()
        self._instance: Optional[T] = None

    def get(self) -> T:
        with self._lock:
            if self._instance is None:
                self._instance = self._factory()
            return self._instance

    def peek(self) -> Optional[T]:
        """当前实例（未建为 None），不触发工厂。供路径键控单例
        在取用前核对实例是否仍绑定当前解析路径。"""
        with self._lock:
            return self._instance

    def reset(self) -> None:
        with self._lock:
            instance, self._instance = self._instance, None
            if instance is not None and self._close_on_reset:
                try:
                    instance.close()  # type: ignore[attr-defined]
                finally:
                    pass

    def set(self, instance: Optional[T]) -> None:
        """注入/清除实例（ops_console set_ops_store 口径）。"""
        with self._lock:
            self._instance = instance


_MISSING = object()


class ReloadableCache(Generic[T]):
    """键控单值缓存唯一权威（backend-five20 分片 B）。

    kernels._enforcement / ai.host_command.enablement /
    ai.host_command.confirm 此前各写一份相同的 ``_lock`` +
    ``_cache`` + ``reload()``（锁内查键、锁外计算、锁内回填）。
    本类是唯一实现：``get(key, loader)`` 键命中直接返回，
    未命中在锁外调用 loader 再回填（与旧口径一致，计算不持锁）；
    ``reload()`` 丢弃缓存使配置变更免重启生效；``set(value)``
    供写入方立即生效（confirm 设置页口径，键为 None）。
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._key: Any = _MISSING
        self._value: Optional[T] = None
        # 世代号：set/reload 递增。慢 loader 在锁外计算期间若有新写入/
        # 失效落盘，旧结果绝不回填覆盖新值（cache-sweep 2026-12-26）。
        self._generation = 0

    def _hit_locked(self, judged_key: Any) -> bool:
        # reload-check-b: only judged exact keys ever compare; an
        # evil/mutable/tampered key can neither hit nor crash.
        if self._key is _MISSING:
            return False
        stored = cache_key_or_none(self._key)
        if stored is None and self._key is not None:
            return False
        return type(stored) is type(judged_key) and stored == judged_key

    def get(self, key: Any, loader: Callable[[], T]) -> T:
        if not callable(loader):
            raise TypeError("loader must be callable")
        judged_key = cache_key_or_none(key)
        cacheable = judged_key is not None or key is None
        with self._lock:
            if cacheable and self._hit_locked(judged_key):
                return self._value  # type: ignore[return-value]
            generation = generation_or_zero(self._generation)
        value = loader()
        if not cacheable:
            return value
        with self._lock:
            if generation_or_zero(self._generation) != generation:
                # 加载期间已被 set/reload：新状态优先，旧结果不回填；
                # 同键已有新值直接返新值，否则返本次结果但不缓存，
                # 下次 get 重新加载。
                if self._hit_locked(judged_key):
                    return self._value  # type: ignore[return-value]
                return value
            self._key = judged_key
            self._value = value
        return value

    def set(self, value: T, key: Any = None) -> None:
        judged_key = cache_key_or_none(key)
        with self._lock:
            self._generation = generation_or_zero(self._generation) + 1
            # Garbage keys store as uncacheable, never as a hit target.
            self._key = judged_key if (
                judged_key is not None or key is None) else _MISSING
            self._value = value

    def reload(self) -> None:
        """Drop the cached value (call after changing the environment)."""
        with self._lock:
            self._generation = generation_or_zero(self._generation) + 1
            self._key = _MISSING
            self._value = None
