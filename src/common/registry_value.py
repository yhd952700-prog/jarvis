"""注册表形状判定唯一权威（registry-check-b 20261226）。

版本注册表（plugins/version_registry）与迁移注册表
（upgrade/migration_registry）共用本判定：名称/id/摘要只认有界单行
文本，版本只认 packaging 可解析文本（语义相等即重复），分数/时刻
只认有限数，旗标只认真 bool（``"false"``/容器绝不真值读），
容器绝不 repr 骑行、绝不 unhashable 崩。通用文本/旗标判定委托
upgrade_value，分数有限判定委托 money_amount，不另立副本。
坏形状读 None 由调用方按各自错误口径拒绝（ValueError /
MigrationGateError），读面垃圾行跳过 fail-closed。
"""
from __future__ import annotations

from src.common.principal_names import RESERVED_SPACE_IDS

from src.common.principal_names import RESERVED_IDENTITY_PREFIXES

from src.common.policy_value import JOINER_CHARS, UNSAFE_TEXT_CATEGORIES

from src.common.policy_value import http_status_or_none as _http_status_or_none

import math
import ipaddress as _ipaddress
import re as _re
import time as _time
import unicodedata as _unicodedata
from typing import Any, Optional

from packaging.version import InvalidVersion, Version

from src.common.money_amount import finite_nonnegative
from src.common.upgrade_value import judged_flag
from src.common.policy_value import int_in_range_or_none
from src.common.policy_value import NEWLINE_TAB_CHARS
from src.common.policy_value import KIND_VALUE_KEYS
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
judged_registry_method = _failure_method_or_none

_NAME_CAP = 200
_TEXT_CAP = 2000


def _secret_shaped(text: str) -> bool:
    # A bare email is an identity, not a credential
    # (registry-check-l; principal-check-o keep, vault/context/
    # knowledge faces already keep it).  Labelled email still
    # refuses through the secret/PII authorities below.
    if _re.fullmatch(
            r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
            text):
        return False
    from src.common.grant_value import _split_secret
    from src.common.session_value import secret_shaped_text
    if secret_shaped_text(text):
        return True
    # Split-secret spellings compact back to the plain secret;
    # judgement delegates to the one grant split-secret
    # authority (every punctuation separator, registry-check-k;
    # the local /|:;, compact table copy is deleted).
    # Underscore is a secret character itself, so s_k- judges
    # via the underscore folds (catalog-check-g precedent).
    if _split_secret(text) \
            or secret_shaped_text(text.replace("_", "")) \
            or secret_shaped_text(text.replace("_", "-")):
        return True
    # Encoded split secret (%73k- / &#115;k-) decodes to the
    # plain secret beside it (registry-check-k).
    import html as _html
    from urllib.parse import unquote as _unquote
    for decoded in (_unquote(text), _html.unescape(text)):
        if decoded != text and (secret_shaped_text(decoded)
                                or _split_secret(decoded)):
            return True
    return False


def _invisible(ch: str, *, body: bool = False) -> bool:
    if ch in JOINER_CHARS:
        return False
    if body is True and ch in NEWLINE_TAB_CHARS:
        return False
    if body is True and ("\ufe00" <= ch <= "\ufe0f"):
        return False
    category = _unicodedata.category(ch)
    if category in UNSAFE_TEXT_CATEGORIES:
        return True
    return ch == "\u034f" or ("\ufe00" <= ch <= "\ufe0f") or \
        ("\U000e0100" <= ch <= "\U000e01ef") or \
        ("\U000e0000" <= ch <= "\U000e007f") or \
        ("\ufdd0" <= ch <= "\ufdef") or \
        (ord(ch) & 0xFFFE) == 0xFFFE


# Invisible filler padding (braille blank, Hangul fillers, object
# replacement): a filler suffix is a shadow identity
# (registry-check-j; same set principal_names refuses).
_FILLERS = frozenset("\u2800\u3164\uffa0\u115f\u1160\ufffc\u17b4\u17b5")


def _visible(text: str) -> bool:
    # Pure punctuation (``!!!``) has no substance; a symbol
    # (``★``), letter or digit is required.
    return any(_unicodedata.category(ch)[0] in "LNS" for ch in text)


def _shadow_identity_refused(text: str) -> bool:
    """Reserved/mixed-homoglyph identity spellings (check-j).

    ``role:``/``principal:``/``human:`` prefixes and the
    ``global_legacy``/``__unassigned__`` markers pose as a
    principal in any shadow spelling; a token mixing ASCII
    letters with Cyrillic/Greek lookalikes (``аdmin``) is a
    second identity beside ``admin``. Pure non-Latin names and
    accented Latin (``café``) are legitimate and kept.
    """
    from src.common.principal_names import shadow_fold_text
    squashed = "".join(shadow_fold_text(text).split())
    if squashed.startswith(RESERVED_IDENTITY_PREFIXES) \
            or squashed in RESERVED_SPACE_IDS:
        return True
    # Leet reserved spelling (gl0bal_legacy) poses beside the
    # placeholder the exact spelling refuses (registry-check-l);
    # judgement delegates to the retention shadow-word authority.
    from src.common.retention_value import shadow_word
    if shadow_word(text) in ("globallegacy", "unassigned"):
        return True
    for token in text.split():
        if not any(ch.isascii() and ch.isalpha() for ch in token):
            continue
        for ch in token:
            if ch.isascii() or not ch.isalpha():
                continue
            folded = shadow_fold_text(ch)
            if len(folded) == 1 and folded.isascii() \
                    and folded.isalpha() \
                    and _unicodedata.normalize("NFKD", ch) == ch:
                return True
    return False


def _identity_shape_refused(text: str) -> bool:
    """Traversal/entity/device/edge identity shapes (check-k).

    Registry identities (plugin/migration/error-code names)
    accepted ``../alice`` / ``c:/alice`` / ``conin$`` /
    ``alice:ads.txt`` / ``&#97;lice`` / ``%61lice`` / ``(null)``
    / ``CON`` beside the bare spelling while the catalog label
    authority already refused them. Traversal/entity/$-device/
    wrapped-reserved judgement delegates to that one shared
    shape judgement; percent-encoded, Windows-alias and
    edge-punctuation spellings refuse here. Ordinary slash /
    colon labels (a/b, llama3:8b, docs/guide: intro) and
    dotted system ids keep.
    """
    from src.common.catalog_value import (
        _encoded_variant_refused, _label_shape_refused)
    from src.common.path_value import _windows_alias_stem
    from src.common.principal_names import (
        overlay_mark_refused, reserved_principal_identity)
    if _label_shape_refused(text):
        return True
    # Variant/overlay/namespace second identity
    # (registry-check-l): alice•bob / a̶lice / subject:alice /
    # human•alice rode registry names beside the bare spelling
    # while catalog/principal faces already refused them.
    # Judgement delegates to those authorities; dotted system
    # ids (system.status, session.open) keep on this registry
    # face, actor namespaces stay refused.
    if _encoded_variant_refused(text) \
            or overlay_mark_refused(text) \
            or reserved_principal_identity(
                text, allow_dotted_system=True):
        return True
    # Pipe variant separators and angle wrapping
    # (registry-check-m): alice|bob / alice│bob / alice<bob>
    # rode registry names and Spaces beside the bare spelling
    # while bullet/slash variants already refused; spaced
    # typography (a | b) keeps.
    if _re.search(r"[A-Za-z0-9][|\u2502\u2016\u00a6]"
                  r"[A-Za-z0-9]", text) \
            or "<" in text or ">" in text:
        return True
    if _re.search(r"%[0-9a-fA-F]{2}", text):
        return True
    if ".." in text or text.endswith((".", ":")) \
            or text.startswith(":") or ":$" in text:
        return True
    if _unicodedata.category(text[0])[0] in "PM" \
            or _unicodedata.category(text[-1])[0] == "P":
        return True
    segments = text.replace("\\", "/").split("/")
    return any(_windows_alias_stem(seg.split(":", 1)[0])
               for seg in segments)


def _identity_text(value: Any, cap: int,
                   *, shape: bool = True) -> Optional[str]:
    """Exact canonical identity text (registry-check-i).

    A str subclass strip() fabricated ``admin``, secret/bidi/CGJ/
    variation-selector/noncharacter spellings rode into registry
    identities, and NFD/NBSP spellings split one visual name into
    two shadow identities. Exact str, NFC, Zs folded and runs of
    spaces collapsed, invisible/secret/pure-mark refused; ZWNJ/ZWJ
    legitimate names kept.
    """
    if type(value) is not str or len(value) > max(cap + 1024, 8192):
        return None
    # NFKC: a fullwidth spelling is the same identity, never a
    # second one beside it (registry-check-j).
    text = _unicodedata.normalize("NFKC", value)
    if any(_invisible(ch) or ch in _FILLERS for ch in text):
        return None
    text = " ".join(
        "".join(" " if _unicodedata.category(ch) == "Zs" else ch
                for ch in text).split())
    # Space-token second identity (registry-check-m):
    # teacher account:alice / lead human<CJK>alice / team
    # nu11 rode registry names and egress text beside the
    # whole-token spellings already refused; judgement
    # delegates to the mascot space-token authority, prose
    # tokens (read:docs guide / modern bullet calm) keep.
    from src.common.mascot_value import (
        _space_token_identity_refused)
    if not text or len(text) > cap or not _visible(text) \
            or _secret_shaped(text) \
            or _space_token_identity_refused(text) \
            or _shadow_identity_refused(text) \
            or (shape is not False and _identity_shape_refused(text)):
        return None
    return text


def registry_name_or_none(value: Any) -> Optional[str]:
    return _identity_text(value, _NAME_CAP)


def registry_text_or_none(value: Any) -> Optional[str]:
    """Bounded body text: exact str, NFC, secret/bidi refused.

    Multiline templates and emoji variation selectors are
    legitimate body shapes and kept; identity-only shadow
    spellings are refused by registry_name_or_none instead.
    """
    if type(value) is not str or len(value) > _TEXT_CAP + 8192:
        return None
    text = _unicodedata.normalize("NFC", value)
    from src.common.mascot_value import (
        _space_token_identity_refused)
    if not text.strip() or len(text) > _TEXT_CAP \
            or any(_invisible(ch, body=True) or ch in _FILLERS
                   for ch in text) \
            or not _visible(text) or _secret_shaped(text) \
            or _space_token_identity_refused(text):
        return None
    return text


def registry_optional_text_or_none(value: Any) -> Optional[str]:
    """空串合法（无 forward_fix）；容器/超长读 None。"""
    if type(value) is str and value == "":
        return ""
    return registry_text_or_none(value)


def version_or_none(value: Any) -> Optional[Version]:
    # version-check d: delegate shape judging to version_value
    # sole authority (secret/Cf/huge-segment rejection); this
    # module only wraps the judged text as a Version.
    from src.common.version_value import judged_version_text
    text = judged_version_text(value)
    if text is None:
        return None
    try:
        return Version(text)
    except InvalidVersion:
        return None


def version_text_or_none(value: Any) -> Optional[str]:
    from src.common.version_value import judged_version_text
    return judged_version_text(value)


def score_or_none(value: Any) -> Optional[float]:
    """None 原样合法由调用方区分；此处只判有限非负数。"""
    return finite_nonnegative(value)


def timestamp_or_none(value: Any) -> Optional[float]:
    # Exact numeric only: a subclass hook fabricated a stamp and
    # float(10**400) crashed; a far-future stamp pins a row fresh
    # forever, so future (past clock skew) reads None.
    if type(value) not in (int, float):
        return None
    if type(value) is int and value.bit_length() > 63:
        return None
    number = float(value)
    if not math.isfinite(number) or number < 0 \
            or number > _time.time() + 300:
        return None
    return number + 0.0


def flag_or_none(value: Any) -> Optional[bool]:
    """只认真 bool；"false"/1/容器读 None（调用方拒绝，不静默读假）。"""
    if value is True or value is False:
        return value
    return None


__all__ = [
    "error_code_or_none", "flag_or_none", "http_status_or_none",
    "judged_registry_method", "judged_registry_params",
    "judged_registry_space", "registry_error_parts",
    "judged_flag", "registry_name_or_none",
    "registry_optional_text_or_none", "registry_text_or_none",
    "score_or_none", "timestamp_or_none", "version_or_none",
    "version_text_or_none",
    "egress_disclosed_in_or_none", "egress_host_or_none",
    "egress_is_loopback", "egress_personal_data_or_none",
    "egress_text_or_none",
    "capability_verdict_or_none", "judged_model_registry_params",
    "merge_verdict_or_none", "selected_verdict_or_none",
]


def error_code_or_none(value: Any) -> Optional[str]:
    """错误码只认有界单 token 文本（无空白/控制字符）。"""
    text = registry_name_or_none(value)
    if text is None or any(c.isspace() for c in text):
        return None
    return text


http_status_or_none = _http_status_or_none


def judged_registry_space(value: Any) -> Optional[str]:
    """registry-check-e: bounded single-token envelope Space."""
    from src.common.failure_value import failure_space_or_none
    judged = failure_space_or_none(value)
    if judged is None:
        # A bare email Space identity was refused as a secret
        # (registry-check-l, principal-check-o keep).
        if type(value) is str:
            named = registry_name_or_none(value)
            if named is not None and "@" in named \
                    and " " not in named:
                return named
        return None
    if judged == "global_legacy":
        return judged
    # Variant/wrapped/overlay/namespace Space spellings pose
    # beside the bare Space (registry-check-l: [alice] /
    # alice•bob / subject:alice / gl0bal_legacy rode the
    # envelope); identity shape judgement is the one above.
    if _shadow_identity_refused(judged) \
            or _identity_shape_refused(judged):
        return None
    return judged


def judged_registry_params(value: Any,
                           max_items: int = 1000) -> Optional[dict]:
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    if type(max_items) is not int or not 1 <= max_items <= 1000000:
        return None
    judged = failure_params_or_none(value, max_items=max_items)
    if judged is None:
        return None
    # Synonym/leet sensitive keys (magic_link / invite_code /
    # passw0rd / session_token) and shadow duplicate keys
    # ([author] / 4uthor beside author) rode judged params
    # (registry-check-l) while other faces already dropped
    # them.  Plaintext-field judgement delegates to privacy,
    # key identity to the retention shadow-word authority;
    # author/token_count/country_code keep, first spelling
    # wins a shadow duplicate.
    from src.common.mascot_value import (
        _space_token_identity_refused)
    from src.common.privacy_value import _is_plaintext_field
    from src.common.retention_value import shadow_word

    def clean(node: Any) -> Any:
        if type(node) is dict:
            out, seen = {}, set()
            for key, item in node.items():
                # Space-token second-identity values rode
                # judged params (registry-check-m); drop the
                # field, author/token_count keep.
                if type(item) is str \
                        and _space_token_identity_refused(item):
                    continue
                if type(key) is str:
                    if _is_plaintext_field(key):
                        continue
                    identity = shadow_word(key)
                    if identity and identity in seen:
                        continue
                    if identity:
                        seen.add(identity)
                out[key] = clean(item)
            return out
        if type(node) is list:
            return [clean(item) for item in node]
        return node

    return clean(judged)


def registry_error_parts(error: Any) -> dict:
    """Judged error parts; neutral registry label, no echo."""
    from src.common.failure_value import fallback_error_parts
    return fallback_error_parts(error, 'registry field core refused')


# --- egress registry (registry-check-f) ---------------------------------
# Host judgement for the outbound-host registry. Loopback itself is
# judged by the sole authority common.loopback; this only adds the
# egress-scan extras (unspecified address, *.localhost) after the host
# shape itself is judged, so lookalikes such as 127.evil.com can never
# read as loopback and slip past the unregistered-egress scan gate.


_HOST_LABEL = _re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")
_EGRESS_UNSPECIFIED = frozenset({"0.0.0.0", "::"})


def egress_host_or_none(value: Any) -> Optional[str]:
    """Exact bounded hostname/IP, normalised lower-case, else None.

    A single trailing dot and a single ``:port`` suffix are stripped;
    paths, userinfo, whitespace/control, containers and evil str
    subclasses (hooks never run) read None.
    """
    if type(value) is not str or len(value) > 259 + 64:
        return None
    if any(_invisible(ch) or _unicodedata.category(ch) == "Zs"
           for ch in value.strip(" \t")):
        return None
    text = value.strip(" \t").lower()
    if not text or len(text) > 259:
        return None
    if text.startswith("["):
        # Bracketed IPv6 with optional :port (``[::1]:8080`` was
        # falsely refused, registry-check-j).
        close = text.find("]")
        if close < 0:
            return None
        rest = text[close + 1:]
        if rest:
            if not rest.startswith(":"):
                return None
            port = rest[1:]
            if not port.isascii() or not port.isdigit() \
                    or len(port) > 5 \
                    or not (0 < int(port) <= 65535):
                return None
        text = text[1:close]
        if ":" not in text:
            # Brackets are IPv6 syntax only; [example.com] /
            # [127.0.0.1] is a wrapped second spelling of the
            # bare host (registry-check-l).
            return None
    elif text.count(":") == 1:
        host, _, port = text.partition(":")
        if not port.isascii() or not port.isdigit() \
                or len(port) > 5 or not (0 < int(port) <= 65535):
            return None
        text = host
    if text.endswith(".."):
        # Only a single trailing dot is the FQDN spelling;
        # example.com.. / 1.2.3.4.. carry an empty label and
        # registered beside the bare host (registry-check-m).
        return None
    if text.endswith("."):
        text = text[:-1]
    if not text or len(text) > 253 or "%" in text:
        # A zone id ([fe80::1%25eth0]) names an interface, not
        # a registrable host (registry-check-k).
        return None
    try:
        return str(_ipaddress.ip_address(text))
    except ValueError:
        pass
    # inet_aton numeric spellings (0x7f000001 / 2130706433 /
    # 0177.0.0.1 / 127.1) registered beside 127.0.0.1 as a
    # second host identity (registry-check-l); canonical form
    # is the dotted quad, judgement delegates to discovery.
    from src.common.discovery_value import (
        _aton_address, _numeric_attempt)
    parts = text.split(".")
    if parts and all(_numeric_attempt(part) for part in parts):
        addr = _aton_address(text)
        if addr is None or (int(addr) == 0 and any(
                part.strip("0xX") for part in parts)):
            return None
        return str(addr)
    # IDN canonical form (registry-check-k): münchen.example
    # was refused while its punycode spelling registered, two
    # identities for one host; both now read the punycode form.
    # IDNA judgement delegates to idna_host (ci40 authority
    # pin: no stdlib IDNA2003 codec in src).
    from src.common.idna_host import to_ascii_hostname

    try:
        text = to_ascii_hostname(text)
    except ValueError:
        return None
    labels = text.split(".")
    if any(not _HOST_LABEL.match(label) for label in labels):
        return None
    text = ".".join(labels)
    # Numeric garbage (999.999.999.999 / 1.2.3.4.5 / 0xzz) is not
    # a DNS name; numeric-host judgement stays with discovery.
    from src.common.discovery_value import numeric_host_ok
    if not numeric_host_ok(text):
        return None
    return text


def egress_is_loopback(value: Any) -> bool:
    """Judged loopback for egress scanning; garbage is not loopback."""
    host = egress_host_or_none(value)
    if host is None:
        return False
    if host in _EGRESS_UNSPECIFIED or host.endswith(".localhost"):
        return True
    from src.common.loopback import is_loopback_host
    return is_loopback_host(host)


def egress_text_or_none(value: Any) -> Optional[str]:
    """Bounded single-line canonical text for egress entry fields.

    Free-text fields (purpose etc.) are sentences, not
    identities, so the identity shape judgement does not apply.
    """
    # ci46/shard35: identity-module label beside a host prefix
    # (``owner_value`` stripping ``telegram.me/``) read as a
    # labelled sender identity and refused; judgement drift in
    # the secret authorities later let the old wording back in
    # (t.me/wa.me entries reintroduced it).  Egress prose names
    # the feature, never the identity module: refuse the label
    # token here so wording, not the validator, carries entries.
    if type(value) is str and _re.search(
            r"(?<![A-Za-z0-9_])owner_value(?![A-Za-z0-9_])", value):
        return None
    judged = _identity_text(value, _TEXT_CAP, shape=False)
    if judged is not None or type(value) is not str:
        return judged
    # Real egress entries describe fields without values
    # (registry-check-l baseline: ``Authorization: Bearer`` at
    # sentence end and ``access/refresh token`` prose read
    # secret-shaped and 105 real entries stopped constructing).
    # Mentioning the header/token kind is not a secret; scrub
    # only the valueless mention and re-judge the remainder, a
    # value after the label still refuses.
    scrubbed = _re.sub(
        r"Authorization:\s*Bearer(?=\s*(?:$|[；;。，,.]))",
        "Authorization", value)
    scrubbed = scrubbed.replace(
        "access/refresh token", "access refresh credential")
    # Field enumerations (client_id、redirect_uri、code_verifier)
    # compact into a fabricated credential in the split-secret
    # scan; enumeration separators are sentence structure, so
    # the scrubbed copy spaces them (a label+value split by
    # them still joins and refuses).
    scrubbed = _re.sub(r"[、；;]", " ", scrubbed)
    if scrubbed != value and _identity_text(
            scrubbed, _TEXT_CAP, shape=False) is not None:
        # Same canonicalisation _identity_text applies; the
        # scrubbed copy already passed every other judgement.
        return " ".join(
            "".join(
                " " if _unicodedata.category(ch) == "Zs" else ch
                for ch in _unicodedata.normalize(
                    "NFKC", value)).split())
    return None


def egress_personal_data_or_none(value: Any) -> Optional[str]:
    # Exact forms only (registry-check-k): 否认/是的/视配置而定
    # start with a judged prefix but say something else; the
    # producer forms are 否/是/视配置 with an optional
    # parenthetical note.
    text = egress_text_or_none(value)
    if text is None or not _re.fullmatch(
            r"(?:否|是|视配置)(?:\([^()]+\)|（[^（）]+）)?", text):
        return None
    return text


def egress_disclosed_in_or_none(value: Any) -> Optional[tuple]:
    """Tuple/list of bounded repo-relative paths; bare str reads None.

    Canonical duplicates (``./a`` vs ``a``, NFD vs NFC, groups
    concatenated by the producer) dedupe to one disclosure;
    Windows alias/reserved/ADS segments and drive forms refuse.
    """
    if type(value) not in (tuple, list) or len(value) > 32:
        return None
    from src.common.path_value import alias_component_or_none
    out, seen = [], set()
    for item in value:
        if type(item) is not str or len(item) > _TEXT_CAP + 1024:
            return None
        text = _unicodedata.normalize("NFC", item)
        if not text or len(text) > _TEXT_CAP or "\\" in text \
                or text.startswith("/") or ":" in text \
                or any(_invisible(ch)
                       or _unicodedata.category(ch) == "Zs"
                       for ch in text) or _secret_shaped(text):
            return None
        while text.startswith("./"):
            text = text[2:]
        # Encoded traversal/entity/$-device segments address a
        # different file than spelled (registry-check-k:
        # docs/%2e%2e/secret.md, docs/conin$ rode as disclosed
        # paths); shape judgement delegates to the catalog
        # label authority, percent-encoding refuses here.
        from src.common.catalog_value import (
            _encoded_variant_refused, _label_shape_refused)
        if _re.search(r"%[0-9a-fA-F]{2}", text) \
                or _label_shape_refused(text):
            return None
        # Variant/wrapped/overlay members and separator-hidden
        # labelled PII / synonym secret (registry-check-l:
        # docs/alice•bob.txt, docs/[alice].txt, overlay
        # segment, 身份证号-<号码>.txt, magic_link-<value>.txt
        # rode disclosed paths; archive-check-f precedent).
        # Judgement delegates to catalog/principal/redaction/
        # retention authorities on a separator-folded copy.
        from src.common.principal_names import (
            overlay_mark_refused)
        from src.common.redaction import pii_violations
        from src.common.retention_value import _joined_secret
        folded = _re.sub(r"[-_/.]+", " ", text)
        # CJK bracket wrapping, leet-reserved and pipe
        # segments (registry-check-m): docs/【alice】.txt /
        # docs/nu11.txt / docs/alice|bob.txt rode disclosed
        # paths beside the ASCII-bracket spellings already
        # refused; leet judgement delegates to mascot.
        from src.common.mascot_value import _leet_reserved
        if overlay_mark_refused(text) \
                or any(ch in text for ch in
                       "[]{}<>«»【】「」『』《》〈〉") \
                or pii_violations(text) \
                or pii_violations(folded) \
                or _joined_secret(folded):
            return None
        segments = text.split("/")
        if any(alias_component_or_none(seg) is None
               or _encoded_variant_refused(seg)
               or _leet_reserved(seg.rsplit(".", 1)[0])
               or _re.search(
                   r"[A-Za-z0-9][|\u2502\u2016\u00a6]"
                   r"[A-Za-z0-9]", seg)
               for seg in segments):
            return None
        # Case variants are one disclosure on case-insensitive
        # filesystems; dedupe canonical, keep first spelling.
        if text.casefold() in seen:
            continue
        seen.add(text.casefold())
        out.append(text)
    return tuple(out)


# --- gateway model registry verdict refill (registry-check-g) -----------
# TS core is the judgement authority; Python only accepts the exact
# verdict shapes it emits, with indices/tokens reconciled against the
# staged facts. Garbage (negative/wrapping/duplicate/out-of-range
# indices, extra secret keys) reads None and the caller fails closed.


def _exact_keys(value: Any, expected: set) -> bool:
    """Exact dict with exact str keys only.

    ``set(verdict)`` ran evil str-subclass key hash/eq hooks and
    crashed the judgement; hooks must never run.
    """
    return type(value) is dict and len(value) == len(expected) \
        and all(type(key) is str for key in value) \
        and set(value) == expected


def _indices_or_none(value: Any, count: Any) -> Optional[list]:
    if type(count) is not int or count < 0 or count > 1000000:
        return None
    if type(value) is not list or len(value) > count:
        return None
    out = []
    for item in value:
        if type(item) is not int or not 0 <= item < count:
            return None
        if out and item <= out[-1]:
            return None
        out.append(item)
    return out


def selected_verdict_or_none(verdict: Any, present: Any) -> Optional[list]:
    """select_index verdict: exact keys, selected only present rows."""
    if type(present) is not list or len(present) > 1000000:
        return None
    if any(type(p) is not bool for p in present):
        return None
    if not _exact_keys(verdict, {"selected"}):
        return None
    selected = _indices_or_none(verdict["selected"], len(present))
    if selected is None:
        return None
    if any(not present[i] for i in selected):
        return None
    return selected


def capability_verdict_or_none(verdict: Any, count: Any) -> Optional[dict]:
    """find_capability verdict: exact keys, bounded error index."""
    if not _exact_keys(verdict, {"compare_error_index", "selected"}):
        return None
    selected = _indices_or_none(verdict["selected"], count)
    error = verdict["compare_error_index"]
    if selected is None or type(error) is not int:
        return None
    if error == -1:
        return {"compare_error_index": -1, "selected": selected}
    if type(count) is int and 0 <= error < count and not selected:
        return {"compare_error_index": error, "selected": []}
    return None


def merge_verdict_or_none(verdict: Any, *, id_tokens: Any,
                          label_tokens: Any,
                          item_count: Any) -> Optional[dict]:
    """merge verdict: exact keys, tokens reconciled with staged facts."""
    if not _exact_keys(verdict, {"merged", "by_provider",
                                 "by_status", "group_error_item"}):
        return None
    if type(id_tokens) not in (set, frozenset) \
            or type(label_tokens) not in (set, frozenset) \
            or len(id_tokens) > 1000000 or len(label_tokens) > 1000000 \
            or any(type(t) is not int or not 0 <= t <= 1000000000
                   for t in id_tokens) \
            or any(type(t) is not int or not 0 <= t <= 1000000000
                   for t in label_tokens) \
            or type(item_count) is not int \
            or not 0 <= item_count <= 1000000:
        return None
    merged_raw = verdict["merged"]
    if type(merged_raw) is not list or len(merged_raw) > len(id_tokens):
        return None
    merged, seen, seen_index = [], set(), set()
    for entry in merged_raw:
        if not _exact_keys(entry, {"id_token", "item_index"}):
            return None
        token, index = entry["id_token"], entry["item_index"]
        if type(token) is not int or token not in id_tokens \
                or token in seen or type(index) is not int \
                or not 0 <= index < item_count \
                or index in seen_index:
            return None
        seen.add(token)
        seen_index.add(index)
        merged.append({"id_token": token, "item_index": index})
    groups = {}
    for key in ("by_provider", "by_status"):
        raw = verdict[key]
        if type(raw) is not list or len(raw) > len(label_tokens):
            return None
        # One id in two groups of the same dimension is a
        # fabricated grouping (registry-check-k): an item has
        # one provider and one status.
        out, group_seen, ids_seen = [], set(), set()
        for group in raw:
            if not _exact_keys(group, {"token", "ids"}):
                return None
            token = group["token"]
            if type(token) is not int or token not in label_tokens \
                    or token in group_seen:
                return None
            ids = group["ids"]
            if type(ids) is not list or len(ids) > len(seen) \
                    or any(type(i) is not int or i not in seen
                           for i in ids) \
                    or len(set(ids)) != len(ids) \
                    or ids_seen.intersection(ids):
                return None
            group_seen.add(token)
            ids_seen.update(ids)
            out.append({"token": token, "ids": list(ids)})
        groups[key] = out
    error = verdict["group_error_item"]
    if type(error) is not int or not (
            error == -1 or 0 <= error < item_count):
        return None
    if error != -1 and (groups["by_provider"] or groups["by_status"]):
        return None
    return {"merged": merged, "by_provider": groups["by_provider"],
            "by_status": groups["by_status"],
            "group_error_item": error}


def _token_or_none(value: Any) -> Optional[int]:
    return int_in_range_or_none(value, 0, 1000000000)


def _bool_list_or_none(value: Any, cap: int = 100000) -> Optional[list]:
    if type(value) is not list or len(value) > cap:
        return None
    if any(type(item) is not bool for item in value):
        return None
    return list(value)


def _num_fact_or_none(value: Any) -> Optional[dict]:
    if type(value) is not dict:
        return None
    if not all(type(key) is str for key in value):
        return None
    kind = value.get("kind")
    if type(kind) is not str:
        return None
    if kind == "finite" and set(value) == KIND_VALUE_KEYS:
        number = value["value"]
        if type(number) is int and number.bit_length() <= 1024:
            return {"kind": "finite", "value": number}
        if type(number) is float and math.isfinite(number):
            return {"kind": "finite", "value": number + 0.0}
        return None
    if kind in ("nan", "other") and set(value) == {"kind"}:
        return {"kind": kind}
    if kind == "inf" and set(value) == {"kind", "sign"} \
            and type(value["sign"]) is int \
            and value["sign"] in (1, -1):
        return {"kind": "inf", "sign": value["sign"]}
    return None


def judged_model_registry_params(method: Any,
                                 params: Any) -> Optional[dict]:
    """Exact typed-fact params for the model-registry TS core.

    No free text crosses IPC, so secret-named generic cleaning must
    not drop the opaque ``*_token`` fact keys; instead every field
    is judged to its exact typed shape and anything else reads None.
    """
    if type(params) is not dict or type(method) is not str:
        return None
    if method == "select_index":
        if not _exact_keys(params, {"present"}):
            return None
        present = _bool_list_or_none(params["present"])
        return {"present": present} if present is not None else None
    if method == "find_capability":
        if not _exact_keys(params, {"matches", "entries", "min", "max"}):
            return None
        matches = _bool_list_or_none(params["matches"], 5)
        if matches is None or len(matches) != 5:
            return None
        raw_entries = params["entries"]
        if type(raw_entries) is not list or len(raw_entries) > 100000:
            return None
        entries = []
        for raw in raw_entries:
            if not _exact_keys(raw, {"supports", "context",
                                     "min_cmp", "max_cmp"}):
                return None
            supports = _bool_list_or_none(raw["supports"], 5)
            context = _num_fact_or_none(raw["context"])
            if supports is None or len(supports) != 5 \
                    or context is None:
                return None
            entry = {"supports": supports, "context": context}
            for key, flag in (("min_cmp", "lt"), ("max_cmp", "gt")):
                cmp_raw = raw[key]
                if cmp_raw is None:
                    entry[key] = None
                elif _exact_keys(cmp_raw, {flag, "error"}) and type(
                        cmp_raw[flag]) is bool and type(
                        cmp_raw["error"]) is bool:
                    entry[key] = {flag: cmp_raw[flag],
                                  "error": cmp_raw["error"]}
                else:
                    return None
            entries.append(entry)
        bounds = {}
        for key in ("min", "max"):
            if params[key] is None:
                bounds[key] = None
            else:
                bounds[key] = _num_fact_or_none(params[key])
                if bounds[key] is None:
                    return None
        return {"matches": matches, "entries": entries, **bounds}
    if method == "merge":
        if not _exact_keys(params, {"disk_mode", "disk", "deleted",
                                    "memory", "items"}):
            return None
        if type(params["disk_mode"]) is not str \
                or params["disk_mode"] not in ("none", "dict", "list"):
            return None

        def entries(raw):
            if type(raw) is not list or len(raw) > 100000:
                return None
            out = []
            for item in raw:
                if not _exact_keys(item, {"id_token", "item_index",
                                          "included"}):
                    return None
                id_token = _token_or_none(item["id_token"])
                item_index = _token_or_none(item["item_index"])
                if id_token is None or item_index is None \
                        or type(item["included"]) is not bool:
                    return None
                out.append({"id_token": id_token,
                            "item_index": item_index,
                            "included": item["included"]})
            return out

        disk = entries(params["disk"])
        memory = entries(params["memory"])
        deleted_raw = params["deleted"]
        if disk is None or memory is None \
                or type(deleted_raw) is not list \
                or len(deleted_raw) > 100000:
            return None
        deleted = [_token_or_none(v) for v in deleted_raw]
        if any(v is None for v in deleted) \
                or len(set(deleted)) != len(deleted):
            return None
        raw_items = params["items"]
        if type(raw_items) is not list or len(raw_items) > 100000:
            return None
        items = []
        for raw in raw_items:
            if not _exact_keys(raw, {"provider_token", "provider_truthy",
                                     "status_token", "status_truthy",
                                     "item_error"}):
                return None
            item = {}
            for key in ("provider_token", "status_token"):
                if raw[key] is None:
                    item[key] = None
                else:
                    item[key] = _token_or_none(raw[key])
                    if item[key] is None:
                        return None
            for key in ("provider_truthy", "status_truthy",
                        "item_error"):
                if type(raw[key]) is not bool:
                    return None
                item[key] = raw[key]
            items.append(item)
        # Cross-field staged consistency (registry-check-k):
        # the producer stages disk_mode none only with no disk
        # entries, and every entry's item_index addresses a
        # distinct staged item; contradictions never cross IPC.
        # Duplicate disk id_token (historical list) still stages.
        indices = [e["item_index"] for e in disk + memory]
        if (params["disk_mode"] == "none" and disk) \
                or len(set(indices)) != len(indices) \
                or any(i >= len(items) for i in indices):
            return None
        return {"disk_mode": params["disk_mode"], "disk": disk,
                "deleted": deleted, "memory": memory, "items": items}
    return None
