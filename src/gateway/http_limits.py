"""Request-body limits and trusted-proxy aware client addressing.

``server.limits.max_body_bytes`` / ``max_upload_bytes`` were declared in
configuration but never enforced by the gateway. This ASGI middleware makes
them real: it rejects oversized ``Content-Length`` up front and, for chunked /
streamed bodies that omit the header, counts bytes as they arrive and aborts
once the cap is crossed.
"""

from __future__ import annotations

import json
from typing import Any, Iterable, Optional, Tuple

from starlette.datastructures import Headers
from starlette.responses import JSONResponse
from starlette.routing import Match

from src.common.gateway_value import (
    body_count,
    field_name_label,
    guard_method,
    limit_or_default,
    message_type,
    path_label,
    prefixes_or_default,
    route_cache_key,
    scope_or_none,
)
from src.common.http_headers import content_type_main, parse_nonneg_int_header
from src.common.size_value import size_or_default
from src.common.input_guard import (
    JsonShapeError,
    body_model_from_field,
    field_label_from_info,
    scan_json_shape,
    translate_validation_error,
)


class _BodyTooLarge(Exception):
    pass


#: Paths that legitimately accept large bodies (file/knowledge ingestion).
DEFAULT_UPLOAD_PREFIXES: Tuple[str, ...] = (
    "/v1/files",
    "/v1/knowledge",
    "/v1/backup",
)
#: 备份包的导入路径不在 ``/v1/backup`` 下，且包本身允许到 ``MAX_BUNDLE_BYTES``
#: （256 MiB，见 ``src/kernels/identity/_backup.py``），因此单独给一档上限。
DEFAULT_BACKUP_PREFIXES: Tuple[str, ...] = (
    "/v1/accounts/backup",
)

#: 单条消息上限（与 ``src/gateway/chat.py::ChatRequest.message`` 的
#: ``max_length=8000`` 对齐）。聊天类请求在进入 Pydantic 校验之前就按字节
#: 提前拒绝：否则 1MB / 9.9MB 的超长输入会被整包读入并原样回显到 422。
DEFAULT_MESSAGE_PREFIXES: Tuple[str, ...] = ("/v1/chat",)
MESSAGE_MAX_CHARS = 8000
#: 8000 字按最坏情况估算的字节上限：UTF-8 每字最多 4 字节，再留出 JSON
#: 转义（``\uXXXX`` 可到 6 字节）与结构开销。宁可略宽，也不能误伤合法消息。
DEFAULT_MESSAGE_BYTES = MESSAGE_MAX_CHARS * 8 + 1024


#: Safe caps when a configured limit is malformed (negative/NaN/
#: inf/bool): fall back to the shipped defaults, never to
#: 0 = unlimited. Explicit 0 remains the documented opt-out.
DEFAULT_MAX_BODY_BYTES = 10 * 1024 * 1024
DEFAULT_MAX_UPLOAD_BYTES = 50 * 1024 * 1024
DEFAULT_MAX_BACKUP_BYTES = 256 * 1024 * 1024


class BodyLimitMiddleware:
    """Enforce ``max_body_bytes`` (ordinary requests) / ``max_upload_bytes``.

    A value of ``0`` means "unlimited" (explicitly disabled).
    """

    def __init__(
        self,
        app,
        max_body_bytes: int = 0,
        max_upload_bytes: int = 0,
        upload_prefixes: Iterable[str] = DEFAULT_UPLOAD_PREFIXES,
        max_backup_bytes: int = 0,
        backup_prefixes: Iterable[str] = DEFAULT_BACKUP_PREFIXES,
        max_message_bytes: int = DEFAULT_MESSAGE_BYTES,
        message_prefixes: Iterable[str] = DEFAULT_MESSAGE_PREFIXES,
        message_max_chars: int = MESSAGE_MAX_CHARS,
    ):
        self.app = app
        self.max_body_bytes = size_or_default(
            max_body_bytes, DEFAULT_MAX_BODY_BYTES)
        self.max_upload_bytes = size_or_default(
            max_upload_bytes, DEFAULT_MAX_UPLOAD_BYTES)
        # Bare string is ONE prefix; garbage entries never widen a cap.
        self.upload_prefixes = prefixes_or_default(
            upload_prefixes, DEFAULT_UPLOAD_PREFIXES)
        self.max_backup_bytes = size_or_default(
            max_backup_bytes, DEFAULT_MAX_BACKUP_BYTES)
        self.backup_prefixes = prefixes_or_default(
            backup_prefixes, DEFAULT_BACKUP_PREFIXES)
        self.max_message_bytes = size_or_default(
            max_message_bytes, DEFAULT_MESSAGE_BYTES)
        self.message_prefixes = prefixes_or_default(
            message_prefixes, DEFAULT_MESSAGE_PREFIXES)
        self.message_max_chars = size_or_default(
            message_max_chars, MESSAGE_MAX_CHARS)

    @staticmethod
    def _matches(path: str, prefixes: Iterable[str]) -> bool:
        clean_path = path_label(path)
        if not clean_path:
            return False
        return any(
            clean_path == p or clean_path.startswith(p.rstrip("/") + "/")
            for p in prefixes_or_default(prefixes, ())
        )

    def _limits(self):
        # Re-judged at use: a tampered limit never crashes/widens.
        return (
            limit_or_default(self.max_body_bytes, DEFAULT_MAX_BODY_BYTES),
            limit_or_default(self.max_upload_bytes, DEFAULT_MAX_UPLOAD_BYTES),
            limit_or_default(self.max_backup_bytes, DEFAULT_MAX_BACKUP_BYTES),
            limit_or_default(self.max_message_bytes, DEFAULT_MESSAGE_BYTES),
            limit_or_default(self.message_max_chars, MESSAGE_MAX_CHARS),
        )

    def _limit_for(self, scope) -> int:
        clean_scope = scope_or_none(scope) or {}
        path = path_label(clean_scope.get("path"))
        try:
            headers = Headers(scope=clean_scope)
        except Exception:  # noqa: BLE001 - garbage headers read as none
            headers = Headers(scope={"headers": []})
        # 主类型精确等值：参数里塞 x=multipart/form-data 不得
        # 把普通路径升到 upload 上限档（子串匹配旧缺陷）。
        multipart = content_type_main(
            headers.get("content-type", "")) == "multipart/form-data"
        body, upload, backup, _msg, _chars = self._limits()
        if self._matches(path, self.backup_prefixes):
            return backup or upload or body
        if multipart or self._matches(path, self.upload_prefixes):
            return upload or body
        return body

    async def __call__(self, scope, receive, send):
        clean_scope = scope_or_none(scope)
        if clean_scope is None or clean_scope.get("type") != "http":
            await self.app(scope, receive, send)
            return
        limit = self._limit_for(clean_scope)
        message_cap = (
            self._limits()[3]
            if self._matches(clean_scope.get("path", ""), self.message_prefixes)
            else 0
        )
        if message_cap and (limit <= 0 or message_cap < limit):
            limit = message_cap
        if limit <= 0:
            await self.app(scope, receive, send)
            return

        try:
            headers = Headers(scope=clean_scope)
        except Exception:  # noqa: BLE001 - garbage headers read as none
            headers = Headers(scope={"headers": []})
        # 严格十进制：5_0/负数/Unicode 数字按未声明处理，
        # 走边读边计数面，不 int() 宽松强转。
        declared_bytes = parse_nonneg_int_header(
            headers.get("content-length"))
        if declared_bytes is not None and declared_bytes > limit:
            # 声明超限：直接拒绝，一个字节的 body 都不读。
            await self._reject(scope, receive, send, limit, message_cap)
            return

        received = 0
        response_started = False

        # If the client sends no Content-Length (chunked), drain *before*
        # dispatch. Waiting for the app to read means an endpoint that ignores
        # the body (or a slow consumer) can accept an unbounded upload.
        buffered: list = []
        if declared_bytes is None:
            prefetched_total = 0
            while True:
                message = await receive()
                buffered.append(message)
                kind = message_type(message)
                if kind == "http.request":
                    count = body_count(message.get("body", b""))
                    # Uncountable (container) body fails closed as over-cap.
                    prefetched_total += limit + 1 if count is None else count
                    if prefetched_total > limit:
                        # 边读边计数：超过上限立刻中断，绝不把整包读完再判断。
                        await self._reject(scope, receive, send, limit, message_cap)
                        return
                    if message.get("more_body") is not True:
                        break
                elif kind == "http.disconnect":
                    break
                else:
                    break

        async def replay_receive():
            if buffered:
                return buffered.pop(0)
            return await receive()

        async def limited_receive():
            nonlocal received
            message = await replay_receive()
            if message_type(message) == "http.request":
                count = body_count(message.get("body", b""))
                received += limit + 1 if count is None else count
                if received > limit:
                    raise _BodyTooLarge()
            return message

        async def tracking_send(message):
            nonlocal response_started
            if message_type(message) == "http.response.start":
                response_started = True
            await send(message)

        try:
            await self.app(scope, limited_receive, tracking_send)
        except _BodyTooLarge:
            if response_started:
                raise
            await self._reject(scope, receive, send, limit, message_cap)

    async def _reject(
        self, scope, receive, send, limit: int, message_cap: int = 0
    ) -> None:
        if message_cap:
            # 与 422 长度校验同一套中文说法：说清上限，不说原文、不回显 input。
            content = {
                "detail": (
                    f"单条消息上限 {self._limits()[4]} 字，"
                    "请求内容过长，未读取完整请求体。"
                ),
                "error": "message_too_long",
                "limit_chars": self._limits()[4],
            }
        else:
            content = {
                "detail": "请求体超过大小限制",
                "error": "request_entity_too_large",
                "limit_bytes": limit,
            }
        response = JSONResponse(content, status_code=413)
        await response(scope, receive, send)


_GUARD_METHODS = frozenset({"POST", "PUT", "PATCH"})
#: Unforgeable done-token: a preset ``True`` in scope must not skip
#: the guard (only this module can mint the marker object).
_GUARD_DONE = object()


def _strict_json_loads(text: str):
    """JSON with duplicate keys / NaN / Infinity refused.

    Python's default parser last-wins duplicates and accepts the
    non-standard constants; downstream then sees a different body
    than the guard/preflight judged.
    """
    def _pairs(pairs):
        out = {}
        for key, value in pairs:
            if key in out:
                raise ValueError("duplicate key")
            out[key] = value
        return out

    def _constant(_name):
        raise ValueError("non-standard constant")

    return json.loads(
        text, object_pairs_hook=_pairs, parse_constant=_constant)
#: 结构化扫描只在 2 MiB 以内做；更大的 JSON 包（备份导入）交给
#: ``json.loads`` 的 ``RecursionError`` 兜底，避免每次请求都做一遍全量词法扫描。


STRUCTURE_SCAN_MAX_CHARS = 2 * 1024 * 1024
#: 预检只看小请求体：422 必须抢在身份校验的 503 前面（见 ``BodyPreflightMiddleware``）。
PREFLIGHT_MAX_BYTES = 1024 * 1024


def _headers_or_empty(scope) -> Headers:
    try:
        return Headers(scope=scope_or_none(scope) or {"headers": []})
    except Exception:  # noqa: BLE001 - garbage headers read as none
        return Headers(scope={"headers": []})


def _is_json_content_type(headers: Headers) -> bool:
    main = content_type_main(headers.get("content-type") or "")
    return main == "application/json" or main.endswith("+json")


def _validation_body(loc: list, message: str, err_type: str) -> dict:
    return {
        "detail": [
            {
                "loc": loc,
                "msg": message,
                "type": err_type,
            }
        ]
    }


async def _read_body(receive, max_bytes: Optional[int] = None) -> tuple[bytes, list, bool]:
    """读出整个请求体，返回 ``(body, buffered_messages, truncated)`` 供回放。"""

    buffered: list = []
    chunks: list = []
    total = 0
    truncated = False
    while True:
        message = await receive()
        kind = message_type(message)
        if kind == "http.disconnect":
            break
        if not kind:
            buffered.append(message)
            break
        buffered.append(message)
        raw_chunk = message.get("body", b"")
        if type(raw_chunk) in (bytes, bytearray, memoryview):
            chunk = bytes(raw_chunk)
        elif type(raw_chunk) is str:
            chunk = raw_chunk.encode("utf-8", errors="ignore")
        else:
            # Container body: uncountable, read as truncated garbage.
            truncated = True
            break
        total += len(chunk)
        chunks.append(chunk)
        if max_bytes is not None and total > max_bytes:
            truncated = True
            break
        if message.get("more_body") is not True:
            break
    return b"".join(chunks), buffered, truncated


def _replay(buffered: list, receive):
    if buffered:
        # 回放已缓存的帧；缓存耗尽后继续读上游（此时 body 已经完整读完，
        # 上游返回的只会是后续的 disconnect / 空帧）。
        frames = list(buffered)

        async def _replay_receive():
            if frames:
                return frames.pop(0)
            return await receive()

        return _replay_receive
    return receive


def _contains_lone_surrogate(value: Any) -> bool:
    """JSON ``\\ud800`` 类孤代理转义解析后是无法 UTF-8 编码的 str，
    下游 encode/hash/落盘会抛 UnicodeEncodeError 变 500。合法代理对
    （\\ud83d\\ude00）json.loads 已合并为单码点，不误伤。迭代走，
    深嵌套不递归。"""
    stack = [value]
    while stack:
        item = stack.pop()
        if type(item) is str:
            if any(0xD800 <= ord(ch) <= 0xDFFF for ch in item):
                return True
        elif type(item) is dict:
            stack.extend(item.keys())
            stack.extend(item.values())
        elif type(item) in (list, tuple):
            stack.extend(item)
    return False


class JsonBodyGuardMiddleware:
    """在**解析阶段**拦住深嵌套 / 超大容器 / 非法编码的 JSON 请求体。

    位置在 ``BodyLimitMiddleware`` 内层，所以读到的字节已受大小上限约束；
    命中 ``MAX_JSON_DEPTH`` / ``MAX_JSON_ELEMENTS`` 时直接 422，绝不把请求交给
    Pydantic —— 否则 ``json.loads`` / 序列化会在几层之后抛 ``RecursionError``
    变成 500。
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        clean_scope = scope_or_none(scope)
        if (
            clean_scope is None
            or clean_scope.get("type") != "http"
            or not guard_method(clean_scope.get("method"))
            or clean_scope.get("jarvis_json_guard_done") is _GUARD_DONE
        ):
            await self.app(scope, receive, send)
            return
        headers = _headers_or_empty(scope)
        if not _is_json_content_type(headers):
            await self.app(scope, receive, send)
            return

        body, buffered, _truncated = await _read_body(receive)
        try:
            text = body.decode("utf-8", errors="strict") if body else ""
        except UnicodeDecodeError:
            response = JSONResponse(
                {"detail": "请求体编码无效（必须是 UTF-8），请重新提交。"},
                status_code=400,
            )
            await response(scope, _replay(buffered, receive), send)
            return

        if text.strip():
            if len(text) <= STRUCTURE_SCAN_MAX_CHARS:
                try:
                    scan_json_shape(text)
                except JsonShapeError as exc:
                    response = JSONResponse(
                        _validation_body(["body"], str(exc), "json_nesting_too_deep"),
                        status_code=400 if getattr(exc, "invalid", False) else 422,
                    )
                    await response(scope, _replay(buffered, receive), send)
                    return
            try:
                parsed = _strict_json_loads(text)
            except RecursionError:
                response = JSONResponse(
                    _validation_body(
                        ["body"],
                        "请求嵌套层级过深，请拆分后再试。",
                        "json_nesting_too_deep",
                    ),
                    status_code=422,
                )
                await response(scope, _replay(buffered, receive), send)
                return
            except ValueError:
                response = JSONResponse(
                    {"detail": "请求体不是合法的 JSON，请检查格式后重试。"},
                    status_code=400,
                )
                await response(scope, _replay(buffered, receive), send)
                return
            # 孤代理只可能来自 \\uD800-\\uDFFF 转义（原始字节已 strict
            # UTF-8 解码），无此转义时跳过全结构走查。
            if ("\\ud" in text or "\\uD" in text) and _contains_lone_surrogate(parsed):
                response = JSONResponse(
                    {"detail": "请求体含无法编码的孤代理字符，请重新提交。"},
                    status_code=400,
                )
                await response(scope, _replay(buffered, receive), send)
                return

        scope["jarvis_json_guard_done"] = _GUARD_DONE
        await self.app(scope, _replay(buffered, receive), send)


class BodyPreflightMiddleware:
    """把「必填字段缺失 / 请求体不是对象」的 422 抢在身份校验 503 之前。

    ``RateLimitMiddleware`` 在最内层解析身份，并发风暴时会先吐
    ``503 IDENTITY_UNAVAILABLE``，把一个明确的参数错误伪装成身份问题。
    这里只对小请求体（``Content-Length <= 1 MiB``）做**无副作用**的结构预检：
    不发消息、不查库、不写库，只确认必填键在不在。
    """

    def __init__(self, app, fastapi_app=None):
        self.app = app
        self.fastapi_app = fastapi_app
        self._routes = None
        self._route_cache: dict = {}

    def _iter_api_routes(self, routes):
        for route in routes:
            original = getattr(route, "original_router", None)
            if original is not None:
                yield from self._iter_api_routes(original.routes)
                continue
            if hasattr(route, "body_field"):
                yield route

    def _route_for(self, scope):
        if self.fastapi_app is None:
            return None
        cache_key = route_cache_key(scope)
        if cache_key is not None and cache_key in self._route_cache:
            return self._route_cache[cache_key]
        if self._routes is None:
            self._routes = list(self._iter_api_routes(self.fastapi_app.router.routes))
        found = None
        for route in self._routes:
            try:
                match, _child = route.matches(scope)
            except Exception:
                continue
            if match == Match.FULL:
                found = route
                break
        if cache_key is not None and len(self._route_cache) < 4096:
            self._route_cache[cache_key] = found
        return found

    @staticmethod
    def _required_labels(model) -> list[tuple[str, str]]:
        fields = getattr(model, "model_fields", None)
        if not isinstance(fields, dict) or not fields:
            return []
        labels = []
        for name, info in list(fields.items())[:512]:
            is_required = getattr(info, "is_required", None)
            if not callable(is_required):
                continue
            try:
                if is_required() is not True:
                    continue
            except Exception:  # noqa: BLE001 - garbage field info skipped
                continue
            alias = field_name_label(getattr(info, "alias", None)) \
                or field_name_label(name)
            if not alias:
                continue
            labels.append(
                (alias, field_label_from_info(info, fallback="该字段")))
        return labels

    async def __call__(self, scope, receive, send):
        clean_scope = scope_or_none(scope)
        if (
            clean_scope is None
            or clean_scope.get("type") != "http"
            or not guard_method(clean_scope.get("method"))
            or clean_scope.get("jarvis_json_guard_done") is _GUARD_DONE
        ):
            await self.app(scope, receive, send)
            return
        route = self._route_for(scope)
        body_field = getattr(route, "body_field", None) if route is not None else None
        model = body_model_from_field(body_field)
        required = self._required_labels(model)
        if not required:
            await self.app(scope, receive, send)
            return

        headers = _headers_or_empty(scope)
        declared_bytes = parse_nonneg_int_header(
            headers.get("content-length"))
        # 只预检明确的小包；chunked / 大包不在身份风暴之外再读一遍。
        if declared_bytes is None or declared_bytes > PREFLIGHT_MAX_BYTES:
            await self.app(scope, receive, send)
            return

        body, buffered, truncated = await _read_body(receive, max_bytes=PREFLIGHT_MAX_BYTES)
        replay = _replay(buffered, receive)
        if truncated:
            # 声明长度撒谎或 chunked 大包：不在这里做预检，交给内层大小闸与解析闸。
            await self.app(scope, replay, send)
            return
        if not _is_json_content_type(headers) and body.strip():
            await self.app(scope, replay, send)
            return

        parsed: Any
        if not body.strip():
            parsed = {}
        else:
            try:
                text = body.decode("utf-8", errors="strict")
            except UnicodeDecodeError:
                response = JSONResponse(
                    {"detail": "请求体编码无效（必须是 UTF-8），请重新提交。"},
                    status_code=400,
                )
                await response(scope, replay, send)
                return
            if len(text) <= STRUCTURE_SCAN_MAX_CHARS:
                try:
                    scan_json_shape(text)
                except JsonShapeError as exc:
                    response = JSONResponse(
                        _validation_body(["body"], str(exc), "json_nesting_too_deep"),
                        status_code=400 if getattr(exc, "invalid", False) else 422,
                    )
                    await response(scope, replay, send)
                    return
            try:
                parsed = _strict_json_loads(text)
            except RecursionError:
                response = JSONResponse(
                    _validation_body(
                        ["body"],
                        "请求嵌套层级过深，请拆分后再试。",
                        "json_nesting_too_deep",
                    ),
                    status_code=422,
                )
                await response(scope, replay, send)
                return
            except ValueError:
                response = JSONResponse(
                    {"detail": "请求体不是合法的 JSON，请检查格式后重试。"},
                    status_code=400,
                )
                await response(scope, replay, send)
                return
            scope["jarvis_json_guard_done"] = _GUARD_DONE

        if not isinstance(parsed, dict):
            message = translate_validation_error("model_attributes_type", "请求体")
            response = JSONResponse(
                _validation_body(["body"], message, "model_attributes_type"),
                status_code=422,
            )
            await response(scope, replay, send)
            return

        missing_errors = []
        for field_name, label in required:
            if field_name not in parsed:
                missing_errors.append(
                    {
                        "loc": ["body", field_name],
                        "msg": translate_validation_error("missing", label),
                        "type": "missing",
                    }
                )
        if missing_errors:
            response = JSONResponse({"detail": missing_errors}, status_code=422)
            await response(scope, replay, send)
            return

        await self.app(scope, replay, send)
