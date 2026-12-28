"""点号路径取值唯一权威单出口（委托 jsonpointer / RFC 6901）。

全球扩展第十四批分片 B 真替换：此前三处手写 ``split(".")`` 遍历
重复实现同一职责——``src.pipelines.sources`` 的 FileSource /
APISource（dict-only）与 ``src.workflow.definition.resolve_field``
（dict + list/tuple、空段跳过）；第十五批分片 B 再收第四处
``src.kernels.policy.PolicyCondition._get_nested``（dict-only，旧
非 dict 分支走对象属性解析、``a.__class__`` 可命中 EXISTS，现
fail-closed 按缺失）。现遍历本身（``~`` / ``/`` 转义、
序列索引校验、映射成员判定）委托 jsonpointer（BSD-3-Clause，
随包锁 jsonpointer==3.12，此前仅 jsonschema 链传递依赖、src 零
import）的 ``resolve_pointer`` 为唯一权威，本模块只做容器类型门
保两套调用方契约，不再手写查键/索引逻辑。

契约（探针实测旧面后定版）：
- 默认 dict-only：空段是字面 ``""`` 键；list/str/bytes 不遍历；
  present ``None`` 与缺失可区分（缺失回 :data:`MISSING` 哨兵）。
- ``allow_sequence=True``（workflow）：list/tuple 可按索引遍历；
  ``skip_empty=True`` 时空段跳过、全空路径回文档本身。
- 索引收紧为 RFC 6901 规范形：旧 workflow 面 ``int()`` 放行的
  负索引 / ``+1`` / ``01`` / 带空格索引一律 fail-closed 按缺失
  处理——条件判定「不成立」，绝不默认成功。
- 键含 ``/`` / ``~`` 按字面查（转义归 jsonpointer），int 键不
  冒充字符串键，``defaultdict`` 缺失不被遍历触发写入。
"""

from __future__ import annotations

from typing import Any

from jsonpointer import EndOfList, JsonPointerException, escape, resolve_pointer

from .path_value import exact_bool
from .singleton import SingletonMixin

__all__ = ["MISSING", "resolve_dot_path"]


class _Missing(SingletonMixin):
    """缺失哨兵：与 present ``None`` 严格区分。"""

    _instance = None

    def __repr__(self) -> str:  # pragma: no cover - 调试呈现
        return "MISSING"

    def __bool__(self) -> bool:
        return False


MISSING = _Missing()


def resolve_dot_path(
    document: Any,
    path: str,
    *,
    allow_sequence: bool = False,
    skip_empty: bool = False,
) -> Any:
    """按点号路径取值；取不到回 :data:`MISSING`，绝不猜测。"""
    if type(path) is not str or len(path) > 4096:
        return MISSING
    segments = path.split(".")
    if len(segments) > 128:
        return MISSING
    if exact_bool(skip_empty):
        segments = [segment for segment in segments if segment]
    current = document
    for segment in segments:
        if isinstance(current, dict):
            # Unbound access: subclass hooks never run, defaultdict
            # missing stays unwritten, and a huge mapping is never
            # copied whole for one lookup.  jsonpointer still
            # judges the step, on a plain single-key mapping.
            if not dict.__contains__(current, segment):
                return MISSING
            plain = {segment: dict.__getitem__(current, segment)}
        elif exact_bool(allow_sequence) and isinstance(current, (list, tuple)):
            kind = list if isinstance(current, list) else tuple
            length = kind.__len__(current)
            if segment.isascii() and segment.isdigit() \
                    and len(segment) <= 9 and int(segment) < length:
                idx = int(segment)
                plain = [None] * idx + [kind.__getitem__(current, idx)]
            else:
                plain = []  # jsonpointer judges garbage/"-" index
        else:
            # str/bytes/scalar/None 不遍历（裸 jsonpointer 会把
            # bytes 当序列回 int，出口在此 fail-closed 拦下）。
            return MISSING
        try:
            current = resolve_pointer(plain, "/" + escape(segment))
        except JsonPointerException:
            return MISSING
        if isinstance(current, EndOfList):
            # 段 "-" 是 RFC 6901 末尾之后标记，不是可取值。
            return MISSING
    return current
