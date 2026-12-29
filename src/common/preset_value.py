"""Preset shape judgement sole authority (preset-check 20261226).

Preset surfaces (vendor presets, MCP preset catalog, subscription
presets) are defaults a caller selects by id; a wrong shape reading
here poisons the shared catalog for every later caller (a live dict
handed out and mutated), splits a bare string into single letters,
crashes on container ids, or echoes a 100k-char id into an error /
audit line. This module only judges shapes, fail-closed, delegating
label/URL judgement to ``catalog_value``: containers are never
str()-ified, a bare string is one entry, and catalog entries are
handed out as copies. Which preset is supported / connected stays
with the existing gates and the TS judgement cores
(``vendor.preset`` / ``mcp.presets``) -- neither is redone here.
"""
from __future__ import annotations

import unicodedata
from types import MappingProxyType
from typing import Any, Optional

from .catalog_value import (
    base_url_or_none, label_or_none, shadow_known_key,
    squashed_key)

MAX_PRESET_ID = 64
MAX_ARGS = 32
MAX_SCOPES = 32
MAX_EXTRA_PARAMS = 32

#: Reserved authorize params (state/PKCE preset = CSRF / PKCE
#: defeat) are judged by the oauth sole authority
#: (``oauth_value._is_reserved_authorize_key``, squashed shadow
#: spellings included); the weaker local copy that let
#: ``code-challenge`` / ``codeChallenge`` ride was deleted
#: (preset-check-e).


def preset_id_or_none(value: Any, *, lower: bool = False) -> Optional[str]:
    """Preset id lookup shape: bounded single-line text or None.

    A list/int id reads unknown, never crashes and never str()-ifies
    into a repr that could match; surrounding whitespace is trimmed
    (the MCP/subscription lookup contract).
    """
    label = label_or_none(value, MAX_PRESET_ID)
    if label is None:
        return None
    # preset-check-d: namespace/reserved (agent:alice,
    # human/alice), Windows alias (CON/con.txt, trailing dot,
    # ADS colon) and percent-encoded shadow ids rode beside
    # the bare preset id; judgement delegates the principal /
    # path authorities. Model-shaped llama3:8b keeps.
    from src.common.path_value import _windows_alias_stem
    from src.common.principal_names import (
        reserved_principal_identity)
    if reserved_principal_identity(label) \
            or _windows_alias_stem(label) \
            or label.endswith(".") or "::$" in label \
            or label.casefold().endswith(":ads") \
            or _percent_encoded(label) \
            or _injection_separator(label):
        return None
    return label.lower() if lower else label


def _injection_separator(text: str) -> bool:
    # preset-check-f: alice;bob / alice|bob / comma / ? / #
    # posed as a second preset/provider/scope/env identity
    # beside the bare name (principal-check-n injection
    # separators); AT&T / llama3:8b / mary-ann keep.
    return any(ch in text for ch in ";|,?#")


def _decoded(text: str) -> str:
    """Entity/percent/escape + QP decoding, one spelling.

    Decoding delegates to the protocol authority; QP is the
    one encoding it does not cover (preset-check-f encoded
    vocabulary / sensitive keys read the true word).
    """
    from src.common.protocol_value import decoded_identity_text
    if type(text) is not str or len(text) > 512:
        return text
    decoded = decoded_identity_text(text)
    if "=" in decoded:
        import re
        decoded = re.sub(
            r"=([0-9a-fA-F]{2})",
            lambda m: chr(int(m.group(1), 16)), decoded)
    return decoded


def _sensitive_key(key) -> bool:
    # Sensitive synonym keys (database_url /
    # connection_string, encoded spellings included) are the
    # same secret field (preset-check-f); judgement delegates
    # to the tracing/event authority. Exact api_key handling
    # stays with each face (crosses for the TS core to refuse
    # on custom/facts, refused outright on MCP catalog).
    from src.common.tracing_value import sensitive_key
    return type(key) is str and (
        sensitive_key(key) or sensitive_key(_decoded(key)))


def _percent_encoded(text: str) -> bool:
    return any(text[i] == "%" and i + 2 < len(text)
               and all(c in "0123456789abcdefABCDEF"
                       for c in text[i + 1:i + 3])
               for i in range(len(text)))


def preset_id_for_message(value: Any) -> str:
    """Bounded id echo for errors/audit: judged id or a placeholder."""
    return preset_id_or_none(value) or "<invalid>"


def _text_or_none(value: Any, high: int, *, empty_ok: bool = False):
    # exact "" only: an evil-eq subclass read garbage as empty
    # (preset-check-c).
    if empty_ok and type(value) is str and value == "":
        return ""
    return label_or_none(value, high)


def _unsafe_text(value: str) -> bool:
    return any(
        (unicodedata.category(ch) in ("Cc", "Cf", "Cs", "Zl", "Zp")
         and ch not in ("\u200c", "\u200d"))
        or ch == "\u034f" or "\ufe00" <= ch <= "\ufe0f"
        or "\U000e0100" <= ch <= "\U000e01ef"
        for ch in value)


def _secret(text: str) -> bool:
    # QP secret (=73k-...) rode extra params / hint / facts
    # model while plain secret refused (preset-check-f);
    # judgement delegates to the distill authority (QP /
    # entity / percent / split) and the session authority.
    from src.common.distill_value import secret_shaped
    from src.common.session_value import secret_shaped_text
    return secret_shaped_text(text) or secret_shaped(text)


def mcp_preset_or_none(preset: Any) -> Optional[dict]:
    """MCP catalog entry: judged normalized copy or None.

    The copy is the point: callers must never receive the live
    catalog dict, or one mutation rewrites the command/env every
    later install registers.
    """
    if type(preset) is not dict or len(preset) > 32:
        return None
    # Shadow known keys / any api_key spelling beside the
    # exact keys posed a second catalog entry silently
    # dropped (preset-check-e).
    for key in dict.keys(preset):
        if type(key) is not str or len(key) > 64 \
                or key == "api_key" or shadow_known_key(key, (
                    "id", "name", "title", "description",
                    "transport", "command", "args", "env",
                    "requires_credential", "credential_env",
                    "credential_ref", "api_key")):
            return None
    pid = preset_id_or_none(preset.get("id"))
    name = label_or_none(preset.get("name"), 128)
    title = label_or_none(preset.get("title"), 128)
    description = _text_or_none(preset.get("description"), 512,
                                empty_ok=True)
    # Encoded vocabulary (std&#105;o) reads the true word
    # (preset-check-f), garbage still refuses below.
    transport_raw = preset.get("transport")
    transport = label_or_none(
        _decoded(transport_raw)
        if type(transport_raw) is str else transport_raw, 32)
    command = label_or_none(preset.get("command"), 256)
    args_raw = preset.get("args")
    if None in (pid, name, title, description, transport, command):
        return None
    if type(args_raw) not in (list, tuple) or len(args_raw) > MAX_ARGS:
        return None
    args = []
    for arg in args_raw:
        # "." / ".." are legitimate path arguments (filesystem /
        # excel presets pass --allow-dir .); punctuation-only
        # label judgement must not poison the whole catalog.
        if type(arg) is str and arg in (".", ".."):
            args.append(arg)
            continue
        judged = _text_or_none(arg, 512, empty_ok=True)
        if judged is None:
            return None
        args.append(judged)
    env_raw = preset.get("env")
    if env_raw is None:
        env = None
    elif type(env_raw) is dict and len(env_raw) <= MAX_ARGS:
        env = {}
        for key, val in env_raw.items():
            k = label_or_none(key, 128)
            v = _text_or_none(val, 512, empty_ok=True)
            # normalized duplicates ("A" / " A ") last-won silently
            # case-shadow env keys (PATH/path) both rode; on
            # Windows env names are case-insensitive, so one
            # silently won at install (preset-check-d).
            if k is None or v is None \
                    or _injection_separator(k) or any(
                    k.casefold() == seen.casefold() for seen in env):
                return None
            env[k] = v
    else:
        return None
    requires = preset.get("requires_credential")
    if type(requires) is not bool:
        return None
    credential_env = _text_or_none(preset.get("credential_env"), 128,
                                   empty_ok=True)
    credential_ref = _text_or_none(preset.get("credential_ref"), 256,
                                   empty_ok=True)
    if credential_env is None or credential_ref is None \
            or _injection_separator(credential_env):
        return None
    return {
        "id": pid, "name": name, "title": title,
        "description": description, "transport": transport,
        "command": command, "args": args, "env": env,
        "requires_credential": requires,
        "credential_env": credential_env,
        "credential_ref": credential_ref,
    }


def discovered_tool_name_or_none(tool: Any) -> Optional[str]:
    """Discovered tool row name: bounded label or None (skip row)."""
    if type(tool) is not dict:
        return None
    return label_or_none(tool.get("name"), 128)


def subscription_fields_or_none(*, pid, display_name, status,
                                authorization_url, token_url, scopes,
                                extra_authorize_params, note, protocol,
                                default_base_url) -> Optional[dict]:
    """Subscription preset construction shape or None (reject).

    ``official_oauth`` must carry real https authorize/token
    endpoints; a garbage status (``"official_oauth "``) must never
    read pending-by-accident or supported-by-accident, scopes are a
    tuple/list of labels (a bare string is never split into
    characters), and extra authorize params are copied into an
    immutable mapping with reserved state/PKCE keys refused, so a
    caller cannot poison the shared preset for the next login.
    """
    judged_id = preset_id_or_none(pid, lower=True)
    name = label_or_none(display_name, 128)
    if judged_id is None or name is None:
        return None
    # Encoded vocabulary (official&#95;oauth) reads the true
    # word (preset-check-f); padded/garbage still refuses.
    if type(status) is str:
        status = _decoded(status)
    if type(status) is not str or status not in (
            "official_oauth", "pending_official"):
        return None
    auth_url = base_url_or_none(authorization_url)
    tok_url = base_url_or_none(token_url)
    base_url = base_url_or_none(default_base_url)
    if auth_url is None or tok_url is None or base_url is None:
        return None
    for url in (auth_url, tok_url, base_url):
        if url and not url.startswith("https://"):
            return None
    if status == "official_oauth" and not (auth_url and tok_url):
        return None
    if type(scopes) not in (list, tuple):
        return None
    if len(scopes) > MAX_SCOPES:
        return None
    judged_scopes = []
    for scope in scopes:
        # Encoded scope (open&#105;d) reads the true word and
        # dedupes with the bare spelling (preset-check-f).
        judged = label_or_none(
            _decoded(scope) if type(scope) is str else scope, 256)
        if judged is None or any(ch.isspace() for ch in judged) \
                or _injection_separator(judged):
            return None
        if judged.casefold() not in (
                s.casefold() for s in judged_scopes):
            judged_scopes.append(judged)
    if type(extra_authorize_params) is not dict:
        return None
    if len(extra_authorize_params) > MAX_EXTRA_PARAMS:
        return None
    from src.common.oauth_value import _is_reserved_authorize_key
    extra = {}
    for key, val in extra_authorize_params.items():
        k = label_or_none(key, 64)
        # Value is bounded exact text, not a label: a
        # legitimate URL resource value was refused by label
        # shape (empty // segment), crashing the built-in
        # subscription preset at oauth import (preset-check-e).
        # Secret / split-secret values still refuse.
        from src.common.grant_value import _split_secret
        v = val if type(val) is str and len(val) <= 512 \
            and not _unsafe_text(val) and not _secret(val) \
            and not _split_secret(val) else None
        if (k is None or v is None
                or any(squashed_key(k) == squashed_key(seen)
                       for seen in extra)
                or _percent_encoded(k)
                or _sensitive_key(k)
                or _is_reserved_authorize_key(k)):
            return None
        extra[k] = v
    judged_note = _text_or_none(note, 512, empty_ok=True)
    judged_protocol = label_or_none(
        _decoded(protocol) if type(protocol) is str else protocol,
        64)
    if judged_note is None or judged_protocol is None:
        return None
    return {
        "id": judged_id, "display_name": name, "status": status,
        "authorization_url": auth_url or None,
        "token_url": tok_url or None,
        "scopes": tuple(judged_scopes),
        "extra_authorize_params": MappingProxyType(extra),
        "note": judged_note, "protocol": judged_protocol,
        "default_base_url": base_url or None,
    }


def supported_providers_or_none(value: Any) -> Optional[list]:
    """Supported-provider collection: bare string is ONE provider.

    ``"openai"`` must never split into single letters (that read
    every built-in preset as unsupported); garbage entries reject
    the whole collection instead of riding into the TS core.
    """
    if type(value) is str:
        label = label_or_none(value, 64)
        if label is None or _injection_separator(label):
            return None
        return [label]
    if type(value) not in (list, tuple, set, frozenset):
        return None
    if len(value) > 256:
        return None
    out = []
    for item in value:
        label = label_or_none(item, 64)
        if label is None or _injection_separator(label):
            return None
        if label.casefold() not in (o.casefold() for o in out):
            out.append(label)
    return out


def _fact_text_or_none(value: Any, high: int):
    """Fact field crossing to the TS core: short exact garbage
    still crosses (the core reports the problem), but secret-
    shaped / invisible / huge / subclass values read None so
    they never ride IPC or a problem line (preset-check-c)."""
    if value is None:
        return None
    if type(value) is not str or len(value) > high:
        return None
    if _unsafe_text(value) or _secret(value):
        return None
    return value


def _fact_keys(preset: dict):
    if len(preset) > 64:
        return None
    keys = []
    for key in preset.keys():
        # Shadow known keys (api-key / apiKey / fullwidth
        # base_url) bypassed the TS core exact api_key check
        # and posed a second field (preset-check-e); exact
        # api_key still crosses for the core to refuse.
        if shadow_known_key(key, (
                "id", "label", "base_url", "model", "hint",
                "api_key")) or (
                    key != "api_key" and _sensitive_key(key)) or any(
                    type(key) is str and type(seen) is str
                    and squashed_key(key) == squashed_key(seen)
                    for seen in keys):
            return None
        judged = _fact_text_or_none(key, 64)
        keys.append(judged if judged is not None else "<invalid>")
    return keys


def preset_table_facts_or_none(provider_presets, compat_presets):
    """Vendor preset tables -> TS facts, or None on garbage shape.

    Fact extraction only (key names + judged fields, api_key value
    never crosses); a non-dict table/entry or non-string key is a
    shape refusal here instead of an AttributeError crash, while
    field-value judgement stays with the TS core. Exact containers
    only (evil dict/list hooks fabricated entries), and secret /
    huge / invisible names, keys and fields never cross
    (preset-check-c).
    """
    if type(provider_presets) is not dict:
        return None
    if type(compat_presets) not in (list, tuple):
        return None
    if len(provider_presets) > 256 or len(compat_presets) > 256:
        return None
    provider_facts = []
    for name, preset in provider_presets.items():
        if type(preset) is not dict:
            return None
        keys = _fact_keys(preset)
        if keys is None:
            return None
        judged_name = _fact_text_or_none(name, 128)
        provider_facts.append({
            "name": judged_name if judged_name is not None else "<invalid>",
            "keys": keys,
            "base_url": _fact_text_or_none(preset.get("base_url"), 2000),
            "model": _fact_text_or_none(preset.get("model"), 256),
        })
    compat_facts = []
    for item in compat_presets:
        if type(item) is not dict:
            return None
        keys = _fact_keys(item)
        if keys is None:
            return None
        compat_facts.append({
            "keys": keys,
            "id": _fact_text_or_none(item.get("id"), 128),
            "base_url": _fact_text_or_none(item.get("base_url"), 2000),
            "model": _fact_text_or_none(item.get("model"), 256),
        })
    return provider_facts, compat_facts


def custom_preset_item_or_none(item: Any) -> Optional[dict]:
    """Runtime custom-preset registration item shape or None.

    Bounds mirror the gateway payload (id 64 / label 128 /
    base_url 512 / model 128 / hint 512) so a direct caller cannot
    ride a 100k-char id into the TS refusal text or the store;
    candidate normalisation/judgement stays with the TS core.
    """
    if type(item) is not dict or len(item) > 32:
        return None
    keys = []
    for key in item.keys():
        # api_key key name must cross (TS refuses it); secret-shaped
        # or invisible key names refuse the whole item.
        if _fact_text_or_none(key, 64) is None:
            return None
        # Shadow known keys (base-url / baseUrl / api-key)
        # crossed beside the exact keys the TS core judges,
        # bypassing its exact api_key refusal (preset-check-e);
        # exact api_key still crosses for the core to refuse.
        # Shadow duplicate keys (id / fullwidth id) crossed as
        # two keys for one field (preset-check-d).
        if shadow_known_key(key, (
                "id", "label", "base_url", "model", "hint",
                "api_key")) or (
                    key != "api_key" and _sensitive_key(key)):
            return None
        folded = squashed_key(key)
        if any(squashed_key(seen) == folded for seen in keys):
            return None
        keys.append(key)
    if item.get("id") is not None \
            and preset_id_or_none(item.get("id")) is None:
        return None
    bounds = {"id": 64, "label": 128, "base_url": 512,
              "model": 128, "hint": 512}
    for field, high in bounds.items():
        value = item.get(field)
        if value is None:
            continue
        if type(value) is not str or len(value) > high:
            return None
        if _unsafe_text(value) or _secret(value):
            return None
        # separator split-secret (s.k-<token>) rode the hint
        # while exact secret was refused (preset-check-d);
        # judgement delegates the grant authority.
        from src.common.grant_value import _split_secret
        if _split_secret(value):
            return None
    return {"keys": keys,
            "item": {f: item.get(f) for f in bounds}}


# --- dual-engine MCP preset adapter shapes (preset-check-b) ---
# Residual hand-rolled mcp.presets adapter took tampered
# shapes straight through: a container space stringified
# (secret fields included) into the IPC envelope, a huge
# space rode, an unhashable method crashed build_request,
# an unknown method echoed, bare-string params crashed,
# secret-named params rode into the request, non-mapping
# responses/errors crashed unwrap_response while container
# error name/message rode repr into the raised error and
# refusal params kept secret keys, transport/sidecar
# exceptions echoed raw text, a garbage envelope touched
# the sidecar, a non-mapping outcome crashed, and judge()
# bare-dict()ed params. Garbage now fails closed; judgement
# delegates to failure_value (params cleaning drops
# secret-named keys; true typed facts -- booleans, counts,
# status labels -- survive). Subscription/MCP catalog/
# vendor preset surfaces (preset-check 20261226) and the
# TS mcp.presets core are not redone.

def judged_preset_space(value):
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_preset_method(value, methods):
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_preset_params(value):
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def preset_error_parts(error, label: str) -> dict:
    """Judged error parts; neutral message carries the core label."""
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = f"{label} core refused"
    return parts
