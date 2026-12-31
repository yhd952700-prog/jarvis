"""Python host ``model.stream`` handler for the OpenClaw
reverse-callback IPC (ruling 2026-12-23, option (a); provider
acceptance slice B).

The sidecar proposes ``model.stream`` with messages only. The real
provider is resolved and constructed exclusively in Python through
the existing Model Hub face
(``src.model_hub.runtime.provider_for_agent``): employee binding /
global default / explicit ``model_pk`` resolve in Model Hub, and
the credential is fetched from the vault-backed secret store into
Python memory only. No Key ever enters the sidecar, argv, logs, or
the returned frame; a sidecar-proposed ``credential_ref`` never
selects a credential (Model Hub binding is the only authority).

Fail-closed, never faked:
- no connected/configured provider -> ``provider_unconfigured``
  refusal (the caller presents not-connected honestly);
- invalid binding / missing credential -> the Model Hub error code
  as refusal reason, generic message (no provider detail echo);
- provider stream errors -> ``provider_error``, sanitised;
- empty stream -> ``provider_empty_response``.

Budget and approval gates live in ``HostCallbackDispatcher`` and
run before this handler; this module only performs the model call.
``agent.step`` stays 503 ``runtime_not_wired`` until the full
ruling acceptance (true provider stream on a Hughes-connected
provider, Windows real machine, pinned Node) is green.
"""
from __future__ import annotations
from src.common.policy_value import TRUTHY_WORDS

import json
import os
from typing import Any, Callable, Optional

from src.common.stream_value import (
    plain_list_or_none,
    plain_mapping_or_none,
    stream_description_or_empty,
    stream_id_or_none,
    stream_model_or_empty,
    stream_params_or_none,
    stream_token_iterable,
)

from .host_callback import Handler
from .runtime import RuntimeContractError

_MAX_MESSAGES = 200
_MAX_MESSAGE_CHARS = 200_000
_MAX_STREAM_CHARS = 1_000_000
# Iteration cap (slice C): empty strings and notice dicts never
# grow the char total, so a flooding provider looped unbounded.
_MAX_STREAM_TOKENS = 100_000
_ROLES = frozenset({"system", "user", "assistant", "tool"})
_MAX_TOOLS = 128
_MAX_TOOL_CALLS = 64


def model_tools_enabled() -> bool:
    """Slice C switch, default OFF (agent.step stays 503)."""
    from src.common.env_parse import truthy_in

    return truthy_in(
        os.environ.get("JARVIS_OPENCLAW_MODEL_TOOLS", ""),
        TRUTHY_WORDS)


def _validate_tools(payload: dict[str, Any]) -> list[dict[str, Any]]:
    tools = payload.get("tools")
    if tools is None:
        return []
    if plain_list_or_none(tools) is None or len(tools) > _MAX_TOOLS:
        raise _refuse("payload_invalid", "tools must be a capped list")
    cleaned, seen = [], set()
    for entry in tools:
        if plain_mapping_or_none(entry) is None:
            raise _refuse("payload_invalid", "tool entries must be objects")
        name = stream_id_or_none(entry.get("name"))
        params = stream_params_or_none(entry.get("parameters", {}))
        if name is None or name in seen or params is None:
            raise _refuse("payload_invalid",
                          "tool needs unique name and object parameters")
        seen.add(name)
        cleaned.append({
            "name": name,
            "description": stream_description_or_empty(
                entry.get("description", "")),
            "parameters": params})
    return cleaned


def _validate_tool_call(raw: Any) -> dict[str, Any]:
    if plain_mapping_or_none(raw) is None:
        raise _refuse("provider_stream_invalid",
                      "malformed tool_call from provider")
    call_id = stream_id_or_none(raw.get("id"))
    name = stream_id_or_none(raw.get("name"))
    args = raw.get("arguments", {})
    if isinstance(args, str):
        if len(args) > _MAX_MESSAGE_CHARS:
            raise _refuse("provider_stream_invalid",
                          "tool_call arguments too large")
        try:
            args = json.loads(args) if args else {}
        except Exception:
            raise _refuse("provider_stream_invalid",
                          "tool_call arguments not JSON") from None
    judged_args = stream_params_or_none(args)
    if call_id is None or name is None or judged_args is None:
        raise _refuse("provider_stream_invalid",
                      "malformed tool_call from provider")
    return {"id": call_id, "name": name, "arguments": judged_args}


# provider_factory(employee_id, model_pk) -> provider | None.
# Default: Model Hub runtime bridge (lazy import keeps this module
# importable in sparse trees / governance tests without the full
# gateway stack).
ProviderFactory = Callable[[str, Optional[str]], Any]


def _refuse(reason: str, message: str) -> RuntimeContractError:
    return RuntimeContractError(reason, message, status=503)


def _default_provider_factory(service: Any = None) -> ProviderFactory:
    def factory(employee_id: str, model_pk: Optional[str]) -> Any:
        from src.model_hub.runtime import provider_for_agent

        return provider_for_agent(employee_id, service=service,
                                  model_pk=model_pk)

    return factory


def _validate_messages(payload: dict[str, Any]) -> list[dict[str, Any]]:
    messages = payload.get("messages")
    if plain_list_or_none(messages) is None or not messages:
        raise _refuse("payload_invalid",
                      "model.stream requires a non-empty messages list")
    if len(messages) > _MAX_MESSAGES:
        raise _refuse("payload_too_large",
                      "model.stream messages exceed the host cap")
    cleaned: list[dict[str, str]] = []
    total = 0
    for entry in messages:
        if plain_mapping_or_none(entry) is None:
            raise _refuse("payload_invalid",
                          "model.stream messages must be objects")
        role = entry.get("role")
        content = entry.get("content")
        if role not in _ROLES or not isinstance(content, (str, type(None))):
            raise _refuse(
                "payload_invalid",
                "model.stream message needs a known role and text content")
        content = content or ""
        total += len(content)
        if total > _MAX_MESSAGE_CHARS:
            raise _refuse("payload_too_large",
                          "model.stream messages exceed the host cap")
        msg: dict[str, Any] = {"role": role, "content": content}
        if entry.get("tool_calls") is not None:
            if role != "assistant" or plain_list_or_none(
                    entry["tool_calls"]) is None or len(
                    entry["tool_calls"]) > _MAX_TOOL_CALLS:
                raise _refuse("payload_invalid",
                              "tool_calls only on assistant messages")
            msg["tool_calls"] = [
                _validate_tool_call(c) for c in entry["tool_calls"]]
        if entry.get("tool_call_id") is not None:
            tool_call_id = stream_id_or_none(entry["tool_call_id"])
            if role != "tool" or tool_call_id is None:
                raise _refuse("payload_invalid",
                              "tool_call_id only on tool messages")
            msg["tool_call_id"] = tool_call_id
        cleaned.append(msg)
    return cleaned


def make_model_stream_handler(
    provider_factory: Optional[ProviderFactory] = None,
    *,
    service: Any = None,
) -> Handler:
    """Build the ``model.stream`` host handler.

    ``provider_factory`` is injectable for tests; production uses
    the Model Hub bridge. The handler returns
    ``{text, chunks, chunk_count, model}`` -- text only, never any
    credential field (the dispatcher additionally scans results).
    """
    factory = provider_factory or _default_provider_factory(service)

    def handler(req: dict[str, Any]) -> dict[str, Any]:
        if plain_mapping_or_none(req) is None:
            raise _refuse("payload_invalid",
                          "model.stream request must be an object")
        payload = req.get("payload")
        if payload is None:
            payload = {}
        if plain_mapping_or_none(payload) is None:
            raise _refuse("payload_invalid",
                          "model.stream payload must be an object")
        if "apiKey" in payload or "api_key" in payload:
            raise _refuse("payload_invalid",
                          "credentials never enter model.stream options")
        messages = _validate_messages(payload)
        tools = _validate_tools(payload)
        wants_tools = bool(tools) or any(
            m.get("tool_calls") or m.get("tool_call_id") for m in messages)
        if wants_tools and not model_tools_enabled():
            raise _refuse(
                "tools_unsupported",
                "structured tool_calls switch is off; refusing "
                "instead of silently dropping tools")
        model_pk = payload.get("model_pk")
        if model_pk is not None:
            model_pk = stream_id_or_none(model_pk)
            if model_pk is None:
                raise _refuse("payload_invalid",
                              "model_pk must be a bounded id")
        employee_id = stream_id_or_none(req.get("employee_id"))
        if employee_id is None:
            raise _refuse("payload_invalid",
                          "employee_id must be a bounded id")
        try:
            provider = factory(employee_id, model_pk)
        except RuntimeContractError:
            raise
        except Exception as exc:  # Model Hub BindingInvalidError etc.
            code = getattr(exc, "code", None)
            if isinstance(code, str) and code:
                # Reason code only; upstream/provider detail (which
                # may name endpoints) never echoes into the sidecar.
                raise _refuse(code, "model provider binding invalid") \
                    from None
            raise _refuse("provider_error",
                          "model provider resolution failed") from None
        if provider is None:
            raise _refuse(
                "provider_unconfigured",
                "no model provider connected for this employee; "
                "refusing instead of faking a stream")
        try:
            supports = getattr(provider, "supports_tool_calls", False)
        except Exception:
            supports = False
        if tools and supports is not True:
            raise _refuse(
                "tools_unsupported",
                "connected provider has no structured tool_calls "
                "surface; refusing instead of dropping tools")
        chunks: list[str] = []
        tool_calls: list[dict[str, Any]] = []
        total = 0
        tokens = 0
        try:
            stream = (provider.chat_stream(messages, tools=tools)
                      if tools else provider.chat_stream(messages))
            if not stream_token_iterable(stream):
                raise _refuse("provider_stream_invalid",
                              "provider stream is not a token stream")
            for token in stream:
                tokens += 1
                if tokens > _MAX_STREAM_TOKENS:
                    raise _refuse("provider_stream_too_large",
                                  "provider stream exceeds the host cap")
                if isinstance(token, dict):
                    if plain_mapping_or_none(token) is None:
                        raise _refuse(
                            "provider_stream_invalid",
                            "provider stream yielded a malformed event")
                    if token.get("type") == "tool_call":
                        if len(tool_calls) >= _MAX_TOOL_CALLS:
                            raise _refuse(
                                "provider_stream_too_large",
                                "tool_calls exceed the host cap")
                        tool_calls.append(_validate_tool_call(token))
                    # Retry/notice events are host-side only.
                    continue
                if not isinstance(token, str):
                    raise _refuse("provider_stream_invalid",
                                  "provider stream yielded a non-text chunk")
                total += len(token)
                if total > _MAX_STREAM_CHARS:
                    raise _refuse("provider_stream_too_large",
                                  "provider stream exceeds the host cap")
                if token:
                    chunks.append(token)
        except RuntimeContractError:
            raise
        except Exception:
            raise _refuse("provider_error",
                          "model provider stream failed") from None
        finally:
            close = getattr(provider, "close", None)
            if callable(close):
                try:
                    close()
                except Exception:
                    pass
        text = "".join(chunks)
        if not text and not tool_calls:
            raise _refuse("provider_empty_response",
                          "model provider returned an empty stream")
        try:
            model = getattr(provider, "model", "")
        except Exception:
            model = ""
        return {"text": text, "chunks": chunks,
                "chunk_count": len(chunks), "tool_calls": tool_calls,
                "model": stream_model_or_empty(model)}

    return handler


def make_budget_check_handler(budget_checker: Any = None) -> Handler:
    """``budget.check`` host handler: reports the host verdict only.

    No checker installed refuses fail-closed instead of reporting a
    fabricated allowance."""
    def handler(req: dict[str, Any]) -> dict[str, Any]:
        if budget_checker is None:
            raise _refuse("budget_unverifiable",
                          "no host budget checker installed")
        try:
            verdict = budget_checker(req)
        except RuntimeContractError:
            raise
        except Exception:
            raise _refuse("budget_unverifiable",
                          "host budget check failed") from None
        allowed = (verdict.get("allowed")
                   if plain_mapping_or_none(verdict) is not None
                   else verdict if not isinstance(verdict, dict)
                   else None)
        # Literal True only (slice B): truthy non-True is not a yes.
        return {"allowed": allowed is True}

    return handler


def make_approval_check_handler(approval_verifier: Any = None) -> Handler:
    """``approval.check`` host handler: reports the host verdict only."""
    def handler(req: dict[str, Any]) -> dict[str, Any]:
        if approval_verifier is None:
            raise _refuse("approval_unverifiable",
                          "no host approval verifier installed")
        try:
            approved = approval_verifier(req)
        except RuntimeContractError:
            raise
        except Exception:
            raise _refuse("approval_unverifiable",
                          "host approval verification failed") from None
        return {"approved": approved is True}

    return handler


def build_host_handlers(
    *,
    provider_factory: Optional[ProviderFactory] = None,
    service: Any = None,
    budget_checker: Any = None,
    approval_verifier: Any = None,
    tool_registry_factory: Any = None,
) -> dict[str, Handler]:
    """Assemble model/approval/budget/tool host handlers.

    ``tool.execute`` (slice B) is assembled behind its own
    default-off switch in host_tool_execute; dispatcher budget/
    approval gates still run first."""
    from .host_tool_execute import make_tool_execute_handler

    return {
        "model.stream": make_model_stream_handler(
            provider_factory, service=service),
        "budget.check": make_budget_check_handler(budget_checker),
        "approval.check": make_approval_check_handler(approval_verifier),
        "tool.execute": make_tool_execute_handler(tool_registry_factory),
    }
