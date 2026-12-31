"""异常输入的统一闸口：嵌套深度 / 容器元素数量 / 文本合法性。

模糊测试暴露的三类问题都源出同一处：请求一旦被解析成 Python 对象，
深嵌套或控制字符就会一路渗到 Pydantic、JSON 序列化和磁盘写入，
最终以 500 / 400 / 英文错误体等形式外泄。这里把可判定的规则前置：

* :func:`scan_json_shape` —— 在**解析阶段**（``json.loads`` 之前）扫描原始文本，
  超过 ``MAX_JSON_DEPTH`` / ``MAX_JSON_ELEMENTS`` 立刻拒绝；
* :func:`ensure_json_serializable` —— 落库/写盘前再确认对象可被 JSON 编码，
  避免 ``ValueError: Circular reference detected`` 这类晚期故障；
* :func:`normalize_required_text` / :func:`reject_unsafe_text` ——
  空白内容、NUL、孤立代理对、控制字符的统一判定。

所有消息都是中文，状态码由调用方（网关中间件 / 路由）决定。
"""

from __future__ import annotations

from src.common.policy_value import NEWLINE_TAB_CR_CHARS

import json
from types import UnionType
from typing import Annotated, Any, Union, get_args, get_origin

from .payload_value import clean_label, has_visible_substance, secret_key, secret_text, strict_json_ok, valid_bound
from .payload_value import is_unsafe_text as _payload_is_unsafe_text

#: 请求体允许的最大 JSON 嵌套层级（``{}``/``[]`` 各算一层）。
MAX_JSON_DEPTH = 64

#: 单个容器（对象或数组）允许的最大元素数量。
MAX_JSON_ELEMENTS = 32768

#: 全部容器元素总量上限（guard-check-b：每容器不超帽、
#: 千个容器拼出数百万元素照过，总量须另封顶）。
MAX_JSON_TOTAL_ELEMENTS = 1048576

#: 结构扫描文本上限（guard-check-c：无上限时数十 MB 长字符串
#: 逐字扫描数秒；网关调用方只扫 2 MiB 内文本，超限拒绝）。
MAX_JSON_SCAN_CHARS = 4 * 1024 * 1024

#: 允许出现在自由文本里的空白控制字符（换行/回车/制表符）。
_ALLOWED_CONTROL = frozenset(NEWLINE_TAB_CR_CHARS)


class JsonShapeError(ValueError):
    """请求体结构超出限制；消息已是可直接展示的中文。

    ``invalid`` = 不是合法 JSON（重复键/孤代理/格式），网关
    读 400；深度/元素/数字超限读 422（ci41）。"""

    def __init__(self, message: str, *, invalid: bool = False):
        super().__init__(message)
        self.invalid = invalid is True


class UnsafeTextError(ValueError):
    """文本包含不可接受的控制字符或无效 Unicode；消息已是中文。"""


def _raise_shape(message: str, *, invalid: bool = False) -> None:
    raise JsonShapeError(message, invalid=invalid)


def scan_json_shape(payload: str) -> None:
    """扫描 JSON 文本的嵌套深度与单容器元素数量，超限抛 :class:`JsonShapeError`。

    这是一个不依赖 ``json.loads`` 的轻量词法扫描：字符串内容（含转义）会被整体跳过，
    因此不会把文本里的括号误判成结构；命中上限时立刻中止，不会把攻击样本完整读完。

    Payload-check-b: duplicate and shadow-duplicate object keys
    (``{"a":1,"a":2}`` last-wins data loss, fullwidth/camel
    second identity), giant number tokens (int digit cap /
    1e400 inf downstream), unpaired surrogate escapes and raw
    control characters inside strings refuse here instead of
    riding into loads/storage.
    """

    if type(payload) is not str \
            or len(payload) > MAX_JSON_SCAN_CHARS:
        _raise_shape("请求体不是合法的 JSON，请检查格式后重试。",
                     invalid=True)
    from .catalog_value import decoded_squashed_key

    total_commas = 0
    total_elements = 0
    depth = 0
    #: 每一层容器：[逗号数量, 是否出现过 token, 开括号, 键集, 是否等键,
    #: 元素数量, 是否等值]。元素按值/成员起点计数（input-check：
    #: 缺逗号的容器此前绕过元素帽与重复键判定）。
    frames: list[list[Any]] = [[0, False, "", set(), False, 0, True, False]]

    def count_element(frame: list[Any]) -> None:
        nonlocal total_elements
        frame[5] += 1
        total_elements += 1
        if frame[5] > MAX_JSON_ELEMENTS:
            _raise_shape(
                f"请求中单个容器元素过多，最多允许 {MAX_JSON_ELEMENTS} 个；请分批提交。"
            )
        if total_elements > MAX_JSON_TOTAL_ELEMENTS:
            _raise_shape(
                f"请求中元素过多，最多允许 {MAX_JSON_TOTAL_ELEMENTS} 个；请分批提交。"
            )
    length = len(payload)
    index = 0
    while index < length:
        char = payload[index]
        if char not in "abcdefghijklmnopqrstuvwxyz":
            frames[-1][7] = False
        if char == '"':
            start = index
            index += 1
            closed = False
            while index < length:
                current = payload[index]
                if current == "\\":
                    esc = payload[index + 1:index + 2]
                    if esc == "u":
                        hexpart = payload[index + 2:index + 6]
                        if len(hexpart) == 4 and all(
                                c in "0123456789abcdefABCDEF"
                                for c in hexpart):
                            code = int(hexpart, 16)
                            if 0xD800 <= code <= 0xDBFF:
                                nxt = payload[index + 6:index + 12]
                                paired = len(nxt) == 6 \
                                    and nxt[:2] == "\\u" and all(
                                        c in "0123456789abcdefABCDEF"
                                        for c in nxt[2:]) and \
                                    0xDC00 <= int(nxt[2:], 16) <= 0xDFFF
                                if not paired:
                                    _raise_shape(
                                        "请求体不是合法的 JSON，请检查格式后重试。", invalid=True)
                                index += 12
                                continue
                            if 0xDC00 <= code <= 0xDFFF:
                                _raise_shape(
                                    "请求体不是合法的 JSON，请检查格式后重试。", invalid=True)
                    index += 2
                    continue
                if current == '"':
                    closed = True
                    break
                if ord(current) < 0x20:
                    _raise_shape("请求体不是合法的 JSON，请检查格式后重试。",
                                 invalid=True)
                index += 1
            if closed and frames[-1][2] == "{" \
                    and not frames[-1][6]:
                # Key position, comma or not (input-check:
                # {"a":1 "a":2} skipped the duplicate check).
                try:
                    key = json.loads(payload[start:index + 1])
                except (ValueError, RecursionError):
                    _raise_shape("请求体不是合法的 JSON，请检查格式后重试。",
                                 invalid=True)
                # Key judgement aligns the strict face
                # (payload-check-d): bidi/filler/newline keys
                # passed the scan while strict_json_ok refused
                # them, riding into parsed storage/echoes.
                # Secret-shaped key (input-check-b): a key
                # that is itself a credential rode scan into
                # parsed storage; judgement delegates to
                # payload secret_text, ordinary keys keep.
                if _payload_is_unsafe_text(key) \
                        or secret_text(key) \
                        or any(c in key for c in "\n\r\t"):
                    _raise_shape(
                        "请求体不是合法的 JSON，请检查格式后重试。",
                        invalid=True)
                # Blank/shadow-blank keys squash to empty and
                # slipped the duplicate check (guard-check-c:
                # {"":1," ":2} last-wins); one blank identity.
                squashed = decoded_squashed_key(key) or "\x00blank"
                if squashed in frames[-1][3]:
                    _raise_shape(
                        "请求中存在重复字段，请检查后重试。", invalid=True)
                frames[-1][3].add(squashed)
                frames[-1][4] = False
                count_element(frames[-1])
            elif frames[-1][2] != "{":
                # Discrete value token; object members
                # already counted at the key.
                count_element(frames[-1])
                frames[-1][6] = False
            else:
                frames[-1][6] = False
            frames[-1][1] = True
        elif char in "{[":
            frames[-1][1] = True
            if frames[-1][2] != "{":
                count_element(frames[-1])
            frames[-1][6] = False
            depth += 1
            if depth > MAX_JSON_DEPTH:
                _raise_shape(
                    f"请求嵌套层级过深，最多允许 {MAX_JSON_DEPTH} 层；请拆分后再试。"
                )
            frames.append(
                [0, False, char, set(), char == "{", 0, char == "[", False])
        elif char in "}]":
            if depth <= 0 or len(frames) <= 1:
                _raise_shape("请求体不是合法的 JSON，请检查格式后重试。",
                             invalid=True)
            commas, saw_token, opener = frames.pop()[:3]
            if (opener == "{") != (char == "}"):
                _raise_shape("请求体不是合法的 JSON，请检查格式后重试。",
                             invalid=True)
            elements = commas + 1 if saw_token else 0
            if elements > MAX_JSON_ELEMENTS:
                _raise_shape(
                    f"请求中单个容器元素过多，最多允许 {MAX_JSON_ELEMENTS} 个；请分批提交。"
                )
            if frames:
                frames[-1][1] = True
            depth -= 1
        elif char == ",":
            total_commas += 1
            if total_commas > MAX_JSON_TOTAL_ELEMENTS:
                _raise_shape(
                    f"请求中元素过多，最多允许 {MAX_JSON_TOTAL_ELEMENTS} 个；请分批提交。"
                )
            commas = frames[-1][0]
            commas += 1
            frames[-1][0] = commas
            if commas + 1 > MAX_JSON_ELEMENTS:
                _raise_shape(
                    f"请求中单个容器元素过多，最多允许 {MAX_JSON_ELEMENTS} 个；请分批提交。"
                )
            if frames[-1][2] == "{":
                frames[-1][4] = True
                frames[-1][6] = False
            else:
                frames[-1][6] = True
        elif char == ":":
            if frames[-1][2] == "{":
                frames[-1][6] = True
            else:
                # Stray colon token (input-check-b):
                # [::::...] bypassed the element cap while
                # every other stray token counted.
                count_element(frames[-1])
                frames[-1][6] = False
            frames[-1][1] = True
        elif char in " \t\r\n":
            pass
        elif char == "-" or char in "0123456789":
            # ASCII only (input-check): a fullwidth/Arabic
            # digit satisfied str.isdigit but the ASCII token
            # scan advanced zero chars — infinite loop in
            # the gateway pre-parse gate.
            # JSON number grammar only (input-check-b): the
            # greedy +-0123456789.eE token swallowed a whole
            # comma-less [1e1-1e1-...] array as one element,
            # bypassing the cap; a following '-' now starts
            # the next counted token.
            end = index
            if payload[end] == "-":
                end += 1
            while end < length and payload[end] in "0123456789":
                end += 1
            if end < length and payload[end] == ".":
                end += 1
                while end < length \
                        and payload[end] in "0123456789":
                    end += 1
            if end < length and payload[end] in "eE":
                probe = end + 1
                if probe < length and payload[probe] in "+-":
                    probe += 1
                if probe < length \
                        and payload[probe] in "0123456789":
                    end = probe
                    while end < length \
                            and payload[end] in "0123456789":
                        end += 1
            token = payload[index:end]
            # Magnitude judgement (input-check-b): valid
            # floats with long trailing-zero/tiny mantissas
            # (1 followed by 5000 zeros e-5000, 1.000...0,
            # 0e9999) were refused as oversized; only a
            # giant integer token or a float magnitude past
            # the finite range overflows downstream.
            body = token.lstrip("-")
            oversized = False
            if not any(c in body for c in ".eE"):
                oversized = len(body) > 4300
            else:
                mantissa = body
                exponent = 0
                for marker in ("e", "E"):
                    if marker in body:
                        mantissa, tail = body.rsplit(marker, 1)
                        if len(tail.lstrip("+-")) > 6:
                            exponent = -(10 ** 7) \
                                if tail.startswith("-") else 10 ** 7
                        elif tail.lstrip("+-"):
                            exponent = int(tail)
                        break
                int_part, _dot, frac_part = \
                    mantissa.partition(".")
                digits = int_part + frac_part
                if digits.strip("0"):
                    leading = len(digits) \
                        - len(digits.lstrip("0"))
                    magnitude = exponent + len(int_part) - leading
                    if magnitude > 309:
                        oversized = True
                    elif magnitude == 309:
                        core = digits.lstrip("0")[:800]
                        try:
                            oversized = float(
                                core[0] + "." + core[1:]
                                + "e308") == float("inf")
                        except ValueError:
                            oversized = True
            if oversized:
                _raise_shape(
                    "请求中数字过大，请检查后重试。")
            if frames[-1][2] != "{":
                count_element(frames[-1])
            frames[-1][6] = False
            frames[-1][1] = True
            index = end - 1
        else:
            # Literal letters (true/false/null) count once
            # per contiguous word; other stray tokens count
            # each, comma or not.
            if frames[-1][2] != "{" and not (
                    char in "abcdefghijklmnopqrstuvwxyz"
                    and frames[-1][7]):
                count_element(frames[-1])
            frames[-1][7] = char in "abcdefghijklmnopqrstuvwxyz"
            frames[-1][6] = False
            frames[-1][1] = True
        index += 1

    # 未闭合的容器交给 json.loads 报格式错误，这里只做最后一道元素数量兜底。
    commas, saw_token, _opener = frames[0][:3]
    if (commas + 1 if saw_token else 0) > MAX_JSON_ELEMENTS:
        _raise_shape(
            f"请求中元素过多，最多允许 {MAX_JSON_ELEMENTS} 个；请分批提交。"
        )


def _exceeds_depth(value: Any, limit: int) -> bool:
    """迭代式深度检查（不递归，天然免疫 ``RecursionError``），同时跳过循环引用。"""

    # Guard-check-c: a shared container first seen shallow
    # hid its deeper second occurrence from the depth cap;
    # judge expanded visits on the active path, bounded.
    # Container depth only (input-check-b): a scalar inside
    # the 64th container is not a 65th level; scan allows
    # exactly MAX_JSON_DEPTH containers, ensure must agree.
    if type(limit) is not int:
        return True
    _containers = (dict, list, tuple, set, frozenset)
    stack: list[tuple[Any, int, bool]] = [
        (value, 1 if type(value) in _containers else 0, False)]
    active: set[int] = set()
    visits = 0
    while stack:
        current, depth, exiting = stack.pop()
        if exiting:
            active.discard(id(current))
            continue
        visits += 1
        if visits > 262144 or depth > limit:
            return True
        if type(current) is dict:
            if id(current) in active:
                continue
            active.add(id(current))
            stack.append((current, depth, True))
            stack.extend(
                (item,
                 depth + 1 if type(item) in _containers else depth,
                 False)
                for item in current.values())
        elif type(current) in (list, tuple, set, frozenset):
            if id(current) in active:
                continue
            active.add(id(current))
            stack.append((current, depth, True))
            stack.extend(
                (item,
                 depth + 1 if type(item) in _containers else depth,
                 False) for item in current)
    return False


def _exact_json_shape(value: Any) -> bool:
    """Exact JSON shapes only (guard-check-b).

    Evil dict/list/str/int subclasses ran hooks (secret text
    echoed) through isinstance checks; giant ints crashed
    dumps mislabelled circular. Iterative, bounded nodes,
    shared sub-objects allowed, cycles refused by caller
    strict check on the exact copy-free walk ids.

    Guard-check-c: shared-subobject DAGs were judged once
    via the seen set, then json.dumps expanded them
    exponentially (depth-25 doubling took ~26s). Expanded
    visits now count toward the node cap; cycles refuse via
    the active path set, small sharing still passes.
    """
    stack: list[tuple[Any, bool]] = [(value, False)]
    active: set[int] = set()
    nodes = 0
    while stack:
        current, exiting = stack.pop()
        if exiting:
            active.discard(id(current))
            continue
        nodes += 1
        if nodes > 262144:
            return False
        kind = type(current)
        if current is None or kind is bool or kind is str:
            continue
        if kind is int:
            if current.bit_length() > 14000:
                return False
            continue
        if kind is float:
            continue
        if kind is dict:
            if id(current) in active:
                return False
            active.add(id(current))
            stack.append((current, True))
            for key, item in current.items():
                if type(key) is not str:
                    return False
                stack.append((item, False))
            continue
        if kind in (list, tuple):
            if id(current) in active:
                return False
            active.add(id(current))
            stack.append((current, True))
            stack.extend((item, False) for item in current)
            continue
        return False
    return True


def ensure_json_serializable(value: Any, field_label: str = "该字段") -> None:
    """确认 ``value`` 能被 JSON 编码且嵌套不过深，否则抛中文 :class:`JsonShapeError`。

    用于知识库 metadata 这类「用户可塞任意结构、落库前必须可序列化」的字段。
    """

    field_label = clean_label(field_label) \
        if type(field_label) is str else "该字段"
    if not _exact_json_shape(value):
        raise JsonShapeError(f"{field_label}包含无法序列化的内容（键须为文本、数字须有限）。")
    if _exceeds_depth(value, MAX_JSON_DEPTH):
        raise JsonShapeError(
            f"{field_label}嵌套层级过深，最多允许 {MAX_JSON_DEPTH} 层；请拆分后再试。"
        )
    if not strict_json_ok(value):
        raise JsonShapeError(f"{field_label}包含无法序列化的内容（键须为文本、数字须有限）。")
    try:
        json.dumps(value, ensure_ascii=False, allow_nan=False)
    except (RecursionError, ValueError, TypeError) as exc:  # pragma: no cover - 兜底分支
        raise JsonShapeError(
            f"{field_label}包含无法序列化的内容（嵌套层级过深或存在循环引用）。"
        ) from exc


def is_unsafe_text(value: str) -> bool:
    """是否包含 NUL、孤立代理对、C1/双向控制等不允许字符（判定在 payload_value）。"""
    if type(value) is not str:
        return True
    return _payload_is_unsafe_text(value)


def reject_unsafe_text(value: str, field_label: str) -> None:
    """发现危险字符时抛中文 UnsafeTextError；非文本同样拒绝不崩。"""
    field_label = clean_label(field_label) \
        if type(field_label) is str else "该字段"
    if type(value) is not str:
        raise UnsafeTextError(f"{field_label}必须是文本，请检查后重试。")
    if _payload_is_unsafe_text(value):
        raise UnsafeTextError(f"{field_label}包含不允许的控制字符，请检查后重试。")


def _length_prefix(field_label: str) -> str:
    """ASCII 结尾的标签（如「会话 ID」）后补空格，避免「ID过长」的粘连文案。"""
    if field_label and field_label[-1].isascii() and field_label[-1].isalnum():
        return f"{field_label} "
    return field_label


def normalize_required_text(
    value: str,
    field_label: str,
    *,
    min_chars: int = 1,
    max_chars: int | None = None,
) -> str:
    """校验必填自由文本：拒绝控制字符，``strip()`` 后不足 ``min_chars`` 即判空。

    返回原始值（不静默改写用户内容）。
    """

    if type(field_label) is not str:
        field_label = "该字段"
    if not valid_bound(min_chars) or not valid_bound(max_chars, allow_none=True):
        raise ValueError("min_chars/max_chars 须为非负整数")
    if max_chars is not None and min_chars > max_chars:
        raise ValueError("min_chars 不能大于 max_chars")
    reject_unsafe_text(value, field_label)
    if len(value.strip()) < min_chars or not has_visible_substance(value):
        raise UnsafeTextError(f"{field_label}不能为空，请填写有效内容。")
    if max_chars is not None and len(value) > max_chars:
        raise UnsafeTextError(
            f"{_length_prefix(field_label)}过长，最多允许 {max_chars} 个字符（当前 {len(value)} 个）。"
        )
    return value


def normalize_required_name(
    value: str,
    field_label: str,
    *,
    max_chars: int | None = None,
) -> str:
    """名称类字段：除空白判定外还要拒绝换行/制表符（名称不应含换行）。

    语义约定（与项目名、员工名一致）：调用方落库前统一 ``strip()`` 两侧空白，
    因此 ``"\\u3000x"`` 存成 ``"x"`` 是预期结果，不是丢字符；只有 ``strip()``
    后为空才 422「不能为空」。
    """

    if type(field_label) is not str:
        field_label = "该字段"
    if not valid_bound(max_chars, allow_none=True):
        raise ValueError("max_chars 须为非负整数")
    reject_unsafe_text(value, field_label)
    # Guard-check-c: a secret-shaped name (split spelling
    # too) rode into org/project name display; judgement
    # delegates to payload secret_text, ordinary prose such
    # as "password manager" keeps.
    if secret_text(value):
        raise UnsafeTextError(f"{field_label}不能包含密钥内容，请检查后重试。")
    # Guard-check-d: single-token encoded/variant spellings
    # (alice⁄bob, agent˸alice, alice&ampbob, alice=20bob)
    # posed beside the bare name; judgement delegates to
    # the catalog label authority, display phrases keep.
    from .catalog_value import _encoded_variant_refused
    if _encoded_variant_refused(value.strip()):
        raise UnsafeTextError(f"{field_label}格式不符合要求，请检查后重试。")
    for char in value:
        if char in NEWLINE_TAB_CR_CHARS:
            raise UnsafeTextError(f"{field_label}不能包含换行或制表符，请检查后重试。")
    if not value.strip() or not has_visible_substance(value):
        raise UnsafeTextError(f"{field_label}不能为空，请填写有效内容。")
    if max_chars is not None and len(value) > max_chars:
        raise UnsafeTextError(
            f"{_length_prefix(field_label)}过长，最多允许 {max_chars} 个字符（当前 {len(value)} 个）。"
        )
    return value


def _trim_secret_key(key: Any) -> bool:
    """Secret key incl. shadow spelling; sole judgement is
    payload_value.secret_key (local known-set copy deleted,
    payload-check-b)."""
    return secret_key(key)


def trim_for_error(value: Any, *, max_text: int = 96, max_items: int = 8, _depth: int = 0, _budget: list | None = None) -> Any:
    """把回显用的 ``input`` 截断到安全长度并脱敏，避免错误体泄密/撑爆。

    Guard-check-b: exact shapes only (evil subclass hooks
    crashed/echoed), split/entity-encoded secret delegates
    to distill authority, shadow secret keys mask, giant
    ints judged by bit length (str() itself crashed past
    the digit cap), inf/-0.0 never ride the echo.
    """
    if not valid_bound(max_text) or max_text > 100000:
        max_text = 96 if not valid_bound(max_text) else 100000
    if not valid_bound(max_items) or max_items > 1000:
        max_items = 8 if not valid_bound(max_items) else 1000
    if not valid_bound(_depth):
        _depth = 0
    # Node budget (payload-check-c): a shared-subobject DAG
    # expanded exponentially through the echo (20-wide,
    # depth 5 never finished); expanded visits count here.
    if _budget is None:
        _budget = [10000]
    _budget[0] -= 1
    if _budget[0] < 0:
        return "…"
    if type(value) is str:
        from .distill_value import secret_shaped
        # Probe the whole echoed span (payload-check-b: a
        # secret past the old 20000-char probe rode when a
        # caller raised max_text).
        probe = value[:max_text + 4096]
        if secret_text(probe) or secret_shaped(probe) \
                or _payload_is_unsafe_text(probe):
            return "***"
        if len(value) <= max_text:
            return value
        return value[:max_text] + f"…（已截断，共 {len(value)} 字符）"
    if type(value) is float:
        if value != value or value in (float("inf"), float("-inf")):
            return "…"
        return value + 0.0
    if type(value) is int:
        if value.bit_length() > 106:
            digits = int(value.bit_length() * 0.30103) + 1
            return f"…（大整数，约 {digits} 位）"
        return value
    if type(value) in (bytes, bytearray):
        # Bounded slice (payload-check-c): the whole blob was
        # copied and decoded before trimming.
        head = bytes(value[:max_text + 4096]).decode(
            "utf-8", "replace")
        if len(value) > max_text + 4096:
            head += f"…（共 {len(value)} 字节，已截断）"
        return trim_for_error(
            head,
            max_text=max_text,
            max_items=max_items,
            _depth=_depth,
            _budget=_budget,
        )
    if _depth >= 6:
        return "…（嵌套过深，已省略）"
    if type(value) is dict:
        # Guard-check-c: list(value.items()) materialised a
        # huge dict before slicing, a 5000-char key rode the
        # echo whole, and shadow-duplicate keys (a/fullwidth
        # a) both rode as two identities. Iterate bounded,
        # cap key length, one shadow identity per echo.
        from itertools import islice

        from .catalog_value import decoded_squashed_key

        out: dict[str, Any] = {}
        placeholders: list[tuple[str, Any]] = []
        seen_keys: set[str] = set()
        # Bounded scan (payload-check-c): garbage/unsafe keys
        # ate the echo cap and hid every real row behind them;
        # clean rows collect first, placeholder rows (unsafe/
        # long/shadow-duplicate keys, guard-check-c contract)
        # only fill leftover room.
        for index, (key, item) in enumerate(
                islice(value.items(), 100000)):
            if len(out) >= max_items:
                break
            clean_key = type(key) is str and len(key) <= 64 \
                and not _payload_is_unsafe_text(key) \
                and not any(c in key for c in "\n\r\t") \
                and not secret_text(key)
            squashed = decoded_squashed_key(key) or "\x00blank" \
                if clean_key else ""
            if clean_key and squashed not in seen_keys:
                seen_keys.add(squashed)
                out[key] = "***" if _trim_secret_key(key) \
                    else trim_for_error(
                        item, max_text=max_text,
                        max_items=max_items, _depth=_depth + 1,
                        _budget=_budget)
            elif len(placeholders) < max_items:
                placeholders.append((f"…{index}", item, key))
        for shown, item, key in placeholders:
            if len(out) >= max_items:
                break
            if shown in out:
                continue
            out[shown] = "***" if _trim_secret_key(key) \
                else trim_for_error(
                    item, max_text=max_text,
                    max_items=max_items, _depth=_depth + 1,
                    _budget=_budget)
        return out
    if type(value) in (list, tuple, set, frozenset):
        if max_items == 0:
            return []
        from itertools import islice

        # Bounded scan (payload-check-c): secret/unsafe items
        # ate the echo cap and hid real items behind them.
        items: list[Any] = []
        masked = 0
        for item in islice(value, 100000):
            if len(items) >= max_items:
                break
            trimmed = trim_for_error(
                item, max_text=max_text,
                max_items=max_items, _depth=_depth + 1,
                _budget=_budget)
            if trimmed == "***":
                masked += 1
                continue
            items.append(trimmed)
        while masked and len(items) < max_items:
            items.append("***")
            masked -= 1
        if len(value) > max_items:
            items.append(f"…（共 {len(value)} 项，已截断）")
        return items
    if value is None or type(value) is bool:
        return value
    return "…"


def body_model_from_field(body_field: Any) -> Any:
    """从 FastAPI 的 ``ModelField`` 取出请求体 Pydantic 模型类（没有则 ``None``）。

    兼容新旧 FastAPI：新版本把类型放在 ``field_info.annotation``，旧版本在
    ``type_``；``Optional[Model]`` 会自动拆掉 ``None``。
    """

    if body_field is None:
        return None
    try:
        annotation = getattr(
            getattr(body_field, "field_info", None),
            "annotation", None)
        if annotation is None:
            annotation = getattr(body_field, "type_", None)
    except Exception:
        return None
    if annotation is None:
        return None
    for _ in range(8):
        origin = get_origin(annotation)
        if origin is Annotated:
            annotation = get_args(annotation)[0]
        elif origin is Union or isinstance(annotation, UnionType):
            args = [item for item in get_args(annotation) if item is not type(None)]
            if len(args) != 1:
                break
            annotation = args[0]
        else:
            break
    try:
        return annotation if getattr(
            annotation, "model_fields", None) is not None else None
    except Exception:
        return None


def field_label_from_info(info: Any, fallback: str = "") -> str:
    """从 Pydantic ``FieldInfo`` 的 ``title``/``description`` 提炼用户可读字段名。

    绝不回退到 snake_case 内部名：没有可用中文描述时统一叫「该字段」。
    """

    try:
        candidates = (getattr(info, "title", None),
                      getattr(info, "description", None))
    except Exception:
        candidates = ()
    for candidate in candidates:
        if type(candidate) is not str or not candidate.strip():
            continue
        text = candidate.strip()
        for separator in ("（", "(", "：", ":", "，", ",", "。", "."):
            if separator in text:
                text = text.split(separator)[0]
        text = text.strip()
        # Single-line judgement delegates to clean_label
        # (input-check: a newline/tab title rode error
        # labels past it as log injection).
        cleaned = clean_label(text)
        if cleaned != "该字段" or text == "该字段":
            return cleaned
    return clean_label(fallback) if type(fallback) is str else "该字段"


_STRING_TYPES = frozenset({"string_type", "string_unicode"})
_INT_TYPES = frozenset({
    "int_type",
    "int_parsing",
    "int_from_float",
    "int_unsigned",
    "int_negative",
    "int_non_negative",
    "int_non_positive",
})
_FLOAT_TYPES = frozenset({
    "float_type",
    "float_parsing",
    "finite_number",
    "decimal_type",
    "decimal_parsing",
    "decimal_max_digits",
})
_BOOL_TYPES = frozenset({"bool_type", "bool_parsing"})
_LIST_TYPES = frozenset({"list_type", "tuple_type", "set_type", "frozenset_type"})
_DICT_TYPES = frozenset({"dict_type"})


def translate_validation_error(
    err_type: str, label: str, raw_message: str | None = None
) -> str:
    """把 Pydantic 校验错误 ``type`` 映射成中文，禁止透传英文 ``msg``。

    ``raw_message`` 仅在 ``value_error`` 时使用：自写 validator 抛出的中文
    说明会以 ``Value error, ...`` 的形式带出来，去掉前缀后直接复用。
    """

    label = clean_label(label) if type(label) is str else "该字段"
    err_type = err_type if type(err_type) is str else ""
    if err_type == "missing":
        return f"缺少必填字段：{label}"
    if err_type == "model_attributes_type":
        return "请求体必须是 JSON 对象（键值对形式）"
    if err_type == "json_invalid":
        return "请求体不是合法的 JSON，请检查格式后重试。"
    if err_type in _STRING_TYPES:
        return f"{label}必须是文本"
    if err_type in _INT_TYPES:
        return f"{label}必须是整数，请使用半角数字（0-9）"
    if err_type in _FLOAT_TYPES:
        return f"{label}必须是数字，请使用半角数字（0-9）"
    if err_type in _BOOL_TYPES:
        return f"{label}必须是 true 或 false"
    if err_type in _LIST_TYPES:
        return f"{label}必须是列表"
    if err_type in _DICT_TYPES:
        return f"{label}必须是对象"
    if err_type in ("string_pattern_mismatch", "string_too_long", "string_too_short"):
        return f"{label}格式不符合要求，请检查后重试。"
    if err_type in ("enum", "literal_error"):
        return f"{label}取值不在允许范围内"
    if err_type == "extra_forbidden":
        return f"不支持的字段：{label}"
    if err_type in ("date_type", "date_parsing", "datetime_type", "datetime_parsing",
                    "time_type", "time_parsing", "duration_type", "duration_parsing",
                    "uuid_type", "uuid_parsing", "url_type", "url_parsing"):
        return f"{label}格式不正确，请检查后重试。"
    if err_type == "value_error":
        message = raw_message.strip() \
            if type(raw_message) is str else ""
        if message.startswith("Value error, "):
            message = message[len("Value error, "):].strip()
        if message and "\n" not in message and "\r" not in message \
                and "\t" not in message \
                and not secret_text(message) \
                and not _payload_is_unsafe_text(message) \
                and len(message) <= 200:
            return message
        return f"{label}不符合要求，请检查后重试。"
    if err_type in ("less_than", "greater_than", "less_than_equal",
                    "greater_than_equal", "multiple_of"):
        return f"{label}超出允许范围"
    return f"{label}格式不正确，请检查后重试。"


def validate_name_field(value, label: str, *, max_chars: int) -> str:
    """名称字段校验唯一判定（backend-five23）：gateway.org 节点名
    与 gateway.projects 项目名此前各写一份（strip+空名中文报错+
    normalize_required_name）；label/上限由调用方绑定，返回 strip
    后文本。None 的可选字段口径归调用方（org patch）。"""
    label = clean_label(label) if type(label) is str else "该字段"
    if value is not None and type(value) is not str:
        raise ValueError(f"{label}必须是文本")
    cleaned = (value or "").strip()
    if not cleaned:
        raise ValueError(f"{label}不能为空")
    normalize_required_name(cleaned, label, max_chars=max_chars)
    return cleaned


def validate_description_field(value, label: str, *, max_chars: int) -> str:
    """说明字段校验唯一判定（backend-five23）：同上两处此前各写
    一份（超长中文报错+非空才 reject_unsafe_text）；不 strip，
    原文返回。"""
    label = clean_label(label) if type(label) is str else "该字段"
    if value is not None and type(value) is not str:
        raise ValueError(f"{label}必须是文本")
    if not valid_bound(max_chars):
        raise ValueError("max_chars 须为非负整数")
    cleaned = value or ""
    if len(cleaned) > max_chars:
        raise ValueError(f"{label}最多 {max_chars} 个字")
    if cleaned:
        reject_unsafe_text(cleaned, label)
        # Invisible-only description (payload-check-d):
        # ZWJ/VS/combining-only text stored as a description
        # while name/text faces refused it; empty/whitespace
        # optional descriptions keep.
        if cleaned.strip() and not has_visible_substance(cleaned):
            raise ValueError(f"{label}不能为空，请填写有效内容。")
        # Secret-shaped description rode org/project display
        # (payload-check-c; name face already refused).
        if secret_text(cleaned):
            raise ValueError(f"{label}不能包含密钥内容，请检查后重试。")
    return cleaned


def normalize_optional_space_id(space_id: Any) -> str | None:
    """可选 space_id 格式唯一判定（backend-five24）。

    model_gateway.provider_normalization 与 tasks.local_scheduler
    此前逐字复制（另 ProviderRegistration.__post_init__ 内联一份）：
    None 原样返回，非字符串/空白抛 ValueError，合法值 strip 后返回。
    只判格式，不判成员资格（Space 判定归 space_guard）。
    """
    if space_id is None:
        return None
    if type(space_id) is not str or not space_id.strip() \
            or _payload_is_unsafe_text(space_id) \
            or any(ch in space_id for ch in ";|<>?#,"):
        raise ValueError("space_id must be a non-empty string or None")
    # Second-identity spellings (payload-check-b): encoded/
    # wrapped/traversal/namespace/reserved space ids posed
    # beside the bare id. Guard-check-c: slash/colon
    # namespace ids (a/b, a:b) and Windows device ids (con)
    # still passed the principal shape face, and a fullwidth
    # spelling returned uncanonicalised beside the bare id.
    # Judgement and canonical form delegate to the Space
    # authority, no local copy; padded input still strips
    # to the canonical id (existing caller contract).
    from .principal_names import (
        identity_edge_refused, identity_shape_refused,
        reserved_principal_identity)
    from .space_value import space_id_or_none

    judged = space_id_or_none(space_id)
    # Guard-check-d: variant-colon namespace spelling
    # (agent˸alice) passed beside the refused agent:alice;
    # encoded/variant judgement delegates to catalog.
    from .catalog_value import _encoded_variant_refused
    if judged is None \
            or _encoded_variant_refused(judged) \
            or identity_shape_refused(judged) \
            or identity_edge_refused(judged) \
            or reserved_principal_identity(judged):
        raise ValueError("space_id must be a non-empty string or None")
    return judged
