"""进程级懒单例唯一权威（backend-five15）。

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
