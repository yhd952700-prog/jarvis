"""隐私形状判定唯一权威（privacy-check 20261226）。

差分隐私预算/小格抑制、密钥轮换元数据、防篡改审计链、摘要/HMAC
验签的形状判定只此一处：NaN/inf/bool epsilon 绝不让预算无限花，
``min_cell<=0`` 绝不绕过小格抑制，NaN/inf 轮换元数据绝不读成
未到期（fail-open），容器 space/key id 绝不 repr 骑行进计划/链，
审计记录只认严格 JSON（NaN/集合/非文本键拒绝），非 ASCII 摘要
绝不崩 compare_digest。通用单行文本/有限数判定委托
capability_value，不另立副本。坏形状读 None/False 由调用方按
各自口径拒绝（写面 ValueError、读面 fail-closed）。
"""
from __future__ import annotations

from src.common.policy_value import UNSAFE_TEXT_CATEGORIES
from src.common.policy_value import JSON_COMPACT_SEPARATORS

import json
import re
import unicodedata
from typing import Any, Optional

from src.common.capability_value import finite_epoch_or_none
from src.common.redaction import contains_secret
from src.common.policy_value import is_noncharacter
from src.common.policy_value import int_in_range_or_default
from src.common.policy_value import SHADOW_IL_VARIANTS

__all__ = [
    "PLAINTEXT_KEY_FIELDS", "has_plaintext_key_field", "judged_count",
    "judged_epoch", "judged_epsilon", "judged_hex64", "judged_hmac_key",
    "judged_key_id", "judged_min_cell", "judged_record", "judged_seed",
    "judged_space_id", "judged_spent", "judged_spent_map",
    "judged_ttl_days",
]

_MAX_EPSILON = 1e6
_MIN_EPSILON = 1e-6  # smaller: Laplace scale overflows to inf noise
_MAX_COUNT = 10**12
_MAX_TTL_DAYS = 36500.0
_MAX_RECORD_CHARS = 1_000_000
_MAX_RECORD_NODES = 100_000
_MAX_PLAINTEXT_NODES = 100_000
_HEX64 = re.compile(r"[0-9a-fA-F]{64}\Z")

#: 轮换元数据里出现即拒绝的明文字段（归一化比对：小写去分隔符，
#: Api-Key/accessToken/client_secret 等变体同判，含常见别名）。
PLAINTEXT_KEY_FIELDS = frozenset({
    "value", "secret", "plaintext", "apikey", "password", "passwd",
    "pwd", "token", "accesstoken", "refreshtoken", "authtoken",
    "privatekey", "credential", "credentials", "clientsecret",
    "secretkey", "sessionkey", "encryptionkey", "keymaterial",
    "seedphrase", "mnemonic", "bearer", "passphrase", "passcode",
    "signature", "csrf", "dsn", "authorization",
    "pin", "otp", "totp", "cookie", "session", "jwt", "key",
    "seed", "auth", "passwort", "motdepasse", "contrasena",
    "senha", "wachtwoord", "haslo", "parola", "sifre", "jelszo",
    "heslo", "geslo", "lozinka", "salasana", "passord",
    "adgangskode", "losenord",
    # privacy-l: reset/magic/invite/activation/license
    # synonyms rode beside the judged names (event/payload
    # authorities already judge them sensitive).
    "resetcode", "magiclink", "invitecode", "activationcode",
    "licensekey",
})
_BANK_PIN_FIELDS = frozenset({
    "bankaccount", "bankaccountnumber", "accountnumber",
    "nationalid", "idnumber", "sshkey", "accesskeyid",
    "pincode", "voterid", "creditscore", "alarmcode",
    "sexualorientation", "hivstatus", "marriagecertificate",
    "passportnumber", "\u4ea4\u6613\u6d41\u6c34\u53f7",
})
_PLAINTEXT_SUFFIXES = (
    "secret", "password", "passwd", "apikey", "accesstoken",
    "refreshtoken", "authtoken", "privatekey", "clientsecret",
    "passphrase", "passcode", "passwort", "motdepasse",
    "contrasena", "wachtwoord", "accesskey", "signingkey",
    "hmackey", "masterkey", "passwordhash", "authcode",
    "verificationcode", "recoverycode", "recoverycodes",
    "backupcode", "backupcodes", "keypem", "decryptionkey",
    "encryptionkey", "secretkey", "sessionkey", "credentials",
    "mnemonicphrase", "recoveryphrase", "backupphrase",
    "walletseed", "privateseed", "masterseed", "otpcode",
    "mfacode", "2facode", "totpcode", "verificationpin", "otppin",
    "authheader", "connectionstring", "databaseurl",
    "resetcode", "magiclink", "invitecode", "activationcode",
    "licensekey",
)
# Cyrillic/Greek lookalikes that spell Latin field names visually
# (p<а>ssword) must judge as the field they impersonate.
_HOMOGLYPHS = str.maketrans({
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "х": "x",
    "у": "y", "і": "i", "ј": "j", "ѕ": "s", "һ": "h", "ԁ": "d",
    "к": "k", "м": "m", "н": "h", "т": "t", "в": "b", "α": "a",
    "ε": "e", "ο": "o", "ρ": "p", "τ": "t", "υ": "u", "χ": "x",
    "ι": "i", "κ": "k", "ν": "v", "μ": "u", "β": "b", "η": "n",
    "ω": "w", "ł": "l", "ø": "o", "đ": "d", "æ": "ae", "ß": "ss",
})


def _qp_decoded(text: str) -> str:
    # Quoted-printable spelling (pass=77ord, =73k-...) is the
    # same text (privacy-l); only =XX sequences decode.
    if not re.search(r"=[0-9A-Fa-f]{2}", text):
        return text
    import quopri
    return quopri.decodestring(
        text.encode("utf-8", "ignore")).decode("utf-8", "ignore")


# ci48: field-name folding is re-run on the same short keys
# thousands of times per judgement chain; bounded memo, exact
# short strings only (keys are field names, not values).
_FOLD_FIELD_CACHE: dict = {}


def _fold_field(key: str) -> str:
    if type(key) is str and len(key) <= 256:
        cached = _FOLD_FIELD_CACHE.get(key)
        if cached is not None:
            return cached
        folded = _fold_field_scan(key)
        if len(_FOLD_FIELD_CACHE) >= 8192:
            _FOLD_FIELD_CACHE.clear()
        _FOLD_FIELD_CACHE[key] = folded
        return folded
    return _fold_field_scan(key)


def _fold_field_scan(key: str) -> str:
    # Entity/percent-encoded spellings (pass&#119;ord, pass%77ord)
    # are the same field (privacy-j).
    # Double-encoded and escape spellings (pass%2577ord,
    # pass\\u0077ord) are the same field (privacy-k);
    # decoding delegates to the protocol authority.
    from src.common.protocol_value import decoded_identity_text
    decoded = decoded_identity_text(_qp_decoded(key))
    folded = unicodedata.normalize("NFKC", decoded).lower()
    folded = folded.translate(_HOMOGLYPHS)
    # Kana/Hangul decompose under NFKD; keep their composed form.
    if any("\u3040" <= ch <= "\u30ff" or "\uac00" <= ch <= "\ud7a3"
           for ch in folded):
        return re.sub(r"[^a-z0-9\u3040-\u30ff\u3400-\u9fff"
                      r"\uac00-\ud7a3]", "", folded)
    folded = unicodedata.normalize("NFKD", folded)
    folded = "".join(ch for ch in folded
                     if unicodedata.category(ch) != "Mn")
    return re.sub(
        r"[^a-z0-9\u3040-\u30ff\u3400-\u9fff\uac00-\ud7a3]", "", folded)


def _is_plaintext_field(key: Any) -> bool:
    if type(key) is not str:
        return False
    if len(key) > 256:
        # Bounded work: only a suffix match is possible at this size.
        return _fold_field(key[-64:]).endswith(_PLAINTEXT_SUFFIXES)
    normalized = _fold_field(key)
    # Leet spellings (p@ssword/s3cret/t0ken/api-k3y) are the
    # same field (privacy-l); judged as a second folding so
    # version digits in plain spellings keep their meaning.
    leet = _fold_field(key.translate(str.maketrans(
        {"@": "a", "$": "s", "3": "e", "0": "o", "1": "i", "4": "a",
         "5": "s", "7": "t", "!": "i"})))
    if leet != normalized and _is_plaintext_field(leet):
        return True
    # Versioned/numbered spellings (secret2, api_key_v2,
    # token_value) are the same plaintext field (privacy-g);
    # stacked spellings (secret_value2, token2value) strip
    # repeatedly, and bearer_token ends in the token field
    # itself (privacy-h).  token_count keeps: it ends in
    # count, not token.
    core = normalized
    while True:
        stripped = re.sub(r"(?:value|v?\d+)$", "", core)
        if stripped == core or not stripped:
            break
        core = stripped
    # Bank/pin/ssh and PII fields (privacy-n): bank_account/
    # pin_code/ssh_key/access_key_id/voter_id/credit_score
    # rode the audit record and rotation metadata beside the
    # mascot/ledger/critique faces that already refused them;
    # display keys name/username/employee_id and
    # author/token_count/license_note/country_code keep (a
    # blanket redaction _is_pii_key delegate refused
    # license_note, privacy-l keep list).
    if normalized in _BANK_PIN_FIELDS or core in _BANK_PIN_FIELDS:
        return True
    return normalized in PLAINTEXT_KEY_FIELDS \
        or core in PLAINTEXT_KEY_FIELDS \
        or normalized in (
            "\u5bc6\u7801", "\u53e3\u4ee4", "\u5bc6\u94a5",
            "\u79c1\u94a5", "\u4ee4\u724c", "\u51ed\u8bc1",
            "\u5bc6\u78bc", "\u5bc6\u9470", "\u79c1\u9470",
            "\u6191\u8b49",
            "\u8bbf\u95ee\u4ee4\u724c",
            "\u5237\u65b0\u4ee4\u724c",
            "\u30d1\u30b9\u30ef\u30fc\u30c9",
            "\ube44\ubc00\ubc88\ud638", "\uc554\ud638") \
        or normalized.endswith(_PLAINTEXT_SUFFIXES + ("token",)) \
        or core.endswith(_PLAINTEXT_SUFFIXES + ("token",)) \
        or normalized.endswith((
            "\u5bc6\u94a5", "\u4ee4\u724c", "\u5bc6\u7801",
            "\u53e3\u4ee4", "\u79c1\u94a5",
            "\u79d8\u5bc6\u9375", "\u30d1\u30b9\u30ef\u30fc\u30c9",
            "\u30c8\u30fc\u30af\u30f3",
            "\ube44\ubc00\ud0a4", "\ube44\ubc00\ubc88\ud638",
            "\ud1a0\ud070"))


_noncharacter = is_noncharacter


_BARE_EMAIL = re.compile(
    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\Z")


def _compact_secret(value: str) -> bool:
    """Secret split by spaces/invisibles still reads as a secret."""
    # A bare email is an identity, not a credential (privacy-m;
    # principal-check-o keep); labelled email/PII still refuses
    # through the redaction authority below.
    if _BARE_EMAIL.match(value.strip()):
        return False
    # Variant-separator synonym labels (magic\u2022link <value>,
    # invite\u2044code <value>) rode note/record text while the
    # chaos/compliance faces already refused them (privacy-m);
    # judgement delegates to the retention joined-secret
    # authority.  Labelled PII (\u8eab\u4efd\u8bc1\u53f7/voter id/
    # \u53d6\u4ef6\u7801) likewise rode the audit record; judgement
    # delegates to redaction pii_violations.
    from src.common.redaction import pii_violations
    from src.common.retention_value import _joined_secret
    if _joined_secret(value) or pii_violations(value):
        return True
    # Labelled bank/pin/ssh/PII text (privacy-n):
    # bank_account-<digits>/my pin is 1234/ssh_key-<value>/
    # credit-score-750/magic_link-<value> rode record and
    # metadata text beside the mascot/grant/gdpr faces that
    # already refused them; judgement delegates to the
    # mascot labelled wrapper, prose/bare email keep.
    from src.common.mascot_value import _labelled_bad_text
    if _labelled_bad_text(value):
        return True
    # Non-ASCII separator split secret (sk-<CJK><token>,
    # s<CJK>k-<token>) is the same secret (privacy-m;
    # consent-check-l same shape on the grant face).
    ascii_only = re.sub(r"[^\x00-\x7f]+", "", value)
    if ascii_only != value and contains_secret(ascii_only):
        return True
    compact = "".join(
        ch for ch in value
        if unicodedata.category(ch) not in ("Zs", "Cf", "Zl", "Zp")
        and ch != "\u034f" and not "\ufe00" <= ch <= "\ufe0f"
        and not "\U000e0100" <= ch <= "\U000e01ef")
    if contains_secret(value) or contains_secret(compact):
        return True
    # Entity/percent-encoded secret (&#115;k-..., %73k-...) is
    # the same secret (privacy-j).
    from src.common.protocol_value import decoded_identity_text
    decoded = decoded_identity_text(_qp_decoded(value))
    if decoded != value and (contains_secret(decoded)
                             or _compact_secret(decoded)):
        return True
    # Separator-split secret (s.k-..., sk/-...) is the same
    # secret with punctuation wedged into the prefix
    # (privacy-h; label-check-d same shape).
    # Unicode-hyphen spellings (sk\u2010..., sk\u2212...) are
    # the same secret (privacy-k).
    if contains_secret(re.sub(
            r"[\u2010-\u2015\u2212\ufe58\ufe63\uff0d]", "-",
            compact)):
        return True
    for folded in (re.sub(r"[./\u00b7\u2022|_]", "", compact),
                   re.sub(r"[./\u00b7\u2022|_]", "-", compact),
                   re.sub(r"[./\u00b7\u2022|_]", "_", compact)):
        if contains_secret(folded):
            return True
    return False


def _judged_identity(value: Any) -> Optional[str]:
    # Identity judgement delegates to usage_value (one authority):
    # fullwidth/homoglyph/reserved spellings were second Space/key
    # identities beside the real one (privacy-check-g).
    from src.common.approval_value import (_component_identity,
                                           _invisible,
                                           _reserved_identity)
    from src.common.usage_value import usage_label_or_none
    # A bare email identity was refused as a secret while the
    # principal authority keeps it (privacy-m; knowledge-l /
    # vault-i / context-g same fix).
    if type(value) is str and _BARE_EMAIL.match(value.strip()):
        return value.strip()
    label = usage_label_or_none(value, 200)
    if not label:
        return None
    # Namespace prefixes (agent:/space:/human/...), Windows
    # alias/path spellings (CON, alice., a/b) and enclosing
    # marks rode as second Space/key identities beside the
    # bare one (privacy-h); judgement delegates to the
    # approval/path authorities, café/Chinese/spaces keep.
    if _reserved_identity(label) or _invisible(label) \
            or not _component_identity(label):
        return None
    # QP/variant-punctuation spellings (alice=20bob,
    # alice。bob, agent∶alice), wrapped reserved names
    # («null») and injection separators (alice;bob) rode as
    # second Space/key identities (privacy-l); judgement
    # delegates to the catalog/principal authorities.
    from src.common.catalog_value import _encoded_variant_refused
    from src.common.principal_names import (identity_edge_refused,
                                            identity_shape_refused,
                                            overlay_mark_refused)
    # Overlay/wrapped/edge spellings (a\u0336lice, [alice],
    # \u00abalice\u00bb, alice\u2022) rode as second Space/key
    # identities beside the bare one (privacy-m); judgement
    # delegates to the principal authorities, cafe\u0301 keep.
    if _encoded_variant_refused(label) \
            or identity_shape_refused(label) \
            or overlay_mark_refused(label) \
            or identity_edge_refused(label) \
            or any(ch in label for ch in ";,?#"):
        return None
    return label


def judged_space_id(value: Any) -> Optional[str]:
    return _judged_identity(value)


def judged_key_id(value: Any) -> Optional[str]:
    return _judged_identity(value)


def judged_epsilon(value: Any) -> Optional[float]:
    number = finite_epoch_or_none(value)
    if number is None or number < _MIN_EPSILON \
            or number > _MAX_EPSILON:
        return None
    return number


def judged_spent(value: Any) -> Optional[float]:
    number = finite_epoch_or_none(value)
    if number is None or number < 0 or number > _MAX_EPSILON:
        return None
    return number


def judged_count(value: Any) -> Optional[int]:
    return int_in_range_or_default(value, 0, _MAX_COUNT, None)


def judged_min_cell(value: Any) -> Optional[int]:
    """小格抑制阈值须真 int>=1；0/负数/垃圾是绕过抑制，拒绝。"""
    return int_in_range_or_default(value, 1, _MAX_COUNT, None)


def judged_seed(value: Any) -> tuple:
    """(ok, seed)：None 合法（真随机）；垃圾种子 ok=False。"""
    if value is None:
        return True, None
    if type(value) is not int or abs(value) >= 2**63:
        return False, None
    return True, value


def judged_epoch(value: Any) -> Optional[float]:
    number = finite_epoch_or_none(value)
    if number is None or number < 0:
        return None
    return number


def judged_ttl_days(value: Any) -> Optional[float]:
    number = finite_epoch_or_none(value)
    if number is None or number <= 0 or number > _MAX_TTL_DAYS:
        return None
    return number


def judged_hex64(value: Any) -> Optional[str]:
    """64 位十六进制摘要/签名（小写归一）；非 ASCII/垃圾读 None。"""
    if type(value) is not str:
        return None
    folded = unicodedata.normalize("NFKC", value)
    if not _HEX64.match(folded):
        return None
    return folded.lower()


def has_plaintext_key_field(row: Any, _depth: int = 0,
                            _budget: Optional[list] = None) -> bool:
    """明文字段判定含嵌套 dict/list（有界深度/节点），藏一层也拒。

    只认 exact 容器：evil 子类钩子不跑，异形容器读有（fail-closed，
    绝不因读不了就放行明文）。身份字段只豁免 exact 文本标量——
    容器值藏在 key_id/space_id 名下照样递归判定。
    """
    if _budget is None:
        _budget = [_MAX_PLAINTEXT_NODES]
    _budget[0] -= 1
    if _depth > 8 or _budget[0] < 0:
        return True
    if type(row) is dict:
        return any(
            _is_plaintext_field(k)
            or not (type(k) is str and k in ("key_id", "space_id")
                    and type(v) is str)
            and has_plaintext_key_field(v, _depth + 1, _budget)
            for k, v in row.items())
    if type(row) in (list, tuple):
        return any(
            has_plaintext_key_field(v, _depth + 1, _budget) for v in row)
    # other-b36: an evil dict/list subclass is not exact
    # type, so it fell past this fail-closed check and read
    # clean; isinstance runs no hooks.
    if isinstance(row, (dict, list, tuple)):
        return True
    return False


def has_secret_text_field(row: Any, _depth: int = 0,
                          _budget: Optional[list] = None) -> bool:
    """Secret-shaped text anywhere in a metadata row (privacy-j).

    Field-name judgement alone let a benign ``note`` carry key
    material through key-rotation metadata; values and keys are
    judged with the same compact-secret authority.  Exact
    containers only, bounded;异形读有 (fail-closed).
    """
    if _budget is None:
        _budget = [_MAX_PLAINTEXT_NODES]
    _budget[0] -= 1
    if _depth > 8 or _budget[0] < 0:
        return True
    if type(row) is str:
        return _compact_secret(row)
    if type(row) is dict:
        # Identity fields only exempt exact text scalars (the
        # judged identity face never echoes a secret-shaped id);
        # a container under key_id/space_id still recurses.
        return any(has_secret_text_field(k, _depth + 1, _budget)
                   or not (type(k) is str
                           and k in ("key_id", "space_id")
                           and type(v) is str)
                   and has_secret_text_field(v, _depth + 1, _budget)
                   for k, v in row.items())
    if type(row) in (list, tuple):
        return any(has_secret_text_field(v, _depth + 1, _budget)
                   for v in row)
    if isinstance(row, (dict, list, tuple, str)):
        return True
    return False


def judged_spent_map(value: Any, total: float) -> Optional[dict]:
    """已花账本判定：须真 dict，垃圾行读全额已花，异形读 None。

    篡改实例/存量快照共用：非 dict、条目无界、evil 子类一律
    None 由调用方 fail-closed，绝不把预算退回去。
    """
    if type(value) is not dict or len(value) > 10000:
        return None
    judged_total = judged_epsilon(total)
    if judged_total is None:
        return None
    total = judged_total
    spent: dict = {}
    for raw_space, raw_amount in value.items():
        space = judged_space_id(raw_space)
        if space is None:
            # Unattributable spent row: dropping it refunds budget.
            return None
        amount = judged_spent(raw_amount)
        value = total if amount is None else min(amount, total)
        # Duplicate normalized space keeps the larger spent (no refund).
        # Case variants (Alice/alice/ALICE) are one ledger, not
        # three (privacy-m; grant-check-p same shape): merge
        # casefolded, first spelling wins.  Leet shadow rows
        # (4lice beside alice) were a second ledger refunding
        # budget (privacy-n; grant-check-q same shape): merge
        # leet-folded too, separator spellings stay distinct.

        def _shadow(name):
            folded = name.casefold()
            return {folded.translate(str.maketrans(
                    {"@": "a", "$": "s", "3": "e", "0": "o",
                     "4": "a", "5": "s", "7": "t", "!": "i",
                     "1": one}))
                    for one in SHADOW_IL_VARIANTS}
        existing = next((k for k in spent
                         if _shadow(k) & _shadow(space)), space)
        spent[existing] = min(total, spent.get(existing, 0.0) + value)
    return spent


def judged_hmac_key(value: Any) -> Optional[bytes]:
    """HMAC 密钥须真 bytes 且至少 16 字节，弱密钥拒绝。"""
    if type(value) not in (bytes, bytearray) \
            or not 16 <= len(value) <= 8192:
        return None
    return bytes(value)


def _unsafe_text(value: str) -> bool:
    return any(unicodedata.category(ch) in UNSAFE_TEXT_CATEGORIES
               or ch == "\u034f" or _noncharacter(ch) for ch in value)


def _exact_json_shape(value: Any, _depth: int = 0,
                      _budget: Optional[list] = None) -> bool:
    """记录值只认 exact JSON 形状，evil 子类钩子不跑。

    节点总数有界（分支嵌套/共享引用绝不无界遍历挂死），文本与
    整数有界，secret 形文本（键或值）绝不进审计链——明文字段名
    判定之外，良性字段名下藏的密钥形态同拒（委托 redaction
    唯一权威）。
    """
    if _budget is None:
        _budget = [_MAX_RECORD_NODES, _MAX_RECORD_CHARS]
    _budget[0] -= 1
    if _depth > 32 or _budget[0] < 0:
        return False
    if value is None or type(value) is bool:
        return True
    if type(value) is int:
        # JS-safe range: a larger int reads back as a different
        # number in the sidecar canonical form (privacy-k).
        return abs(value) <= 2 ** 53 - 1
    if type(value) is float:
        return value == value and abs(value) != float("inf")
    if type(value) is str:
        _budget[1] -= len(value)
        return _budget[1] >= 0 and not _unsafe_text(value) \
            and not _compact_secret(value)
    if type(value) is list:
        return len(value) <= 10000 and all(
            _exact_json_shape(v, _depth + 1, _budget) for v in value)
    if type(value) is dict:
        if len(value) > 10000:
            return False
        seen_keys = set()
        for k, v in value.items():
            if type(k) is not str:
                return False
            # Canonical-duplicate keys (NFC/NFD, NBSP/space) are one
            # visual field presented twice: refuse the record.
            # Homoglyph/case/enclosing-mark spellings are the
            # same shadow duplicate (privacy-h); folding
            # delegates to principal_names, one authority.
            from src.common.principal_names import shadow_fold_text
            from src.common.protocol_value import decoded_identity_text
            # Encoded spellings (&#120;/%78/\\u0078 beside x)
            # are the same key presented twice (privacy-k).
            canonical_key = shadow_fold_text(re.sub(
                r" {2,}", " ", "".join(
                    " " if unicodedata.category(ch) == "Zs" else ch
                    for ch in unicodedata.normalize(
                        "NFKC", decoded_identity_text(
                            _qp_decoded(k)))).strip()))
            # Leet shadow keys (4uthor beside author) are the
            # same key presented twice (privacy-m); the leet
            # folding matches _is_plaintext_field.
            leet_key = canonical_key.translate(str.maketrans(
                {"@": "a", "$": "s", "3": "e", "0": "o", "1": "i", "4": "a",
                 "5": "s", "7": "t", "!": "i"}))
            if leet_key != canonical_key and leet_key in seen_keys:
                return False
            if _depth == 0 and re.sub(
                    r"[^a-z0-9]", "", leet_key.strip(
                        "[](){}«»<>")) in ("hash", "prevhash",
                                           "spaceid") \
                    and canonical_key not in ("space_id",):
                # Chain fields are minted by append, never carried
                # in the record body as a second identity.
                return False
            if canonical_key in seen_keys:
                return False
            seen_keys.add(canonical_key)
            seen_keys.add(leet_key)
            _budget[1] -= len(k)
            if _budget[1] < 0 or _unsafe_text(k) or _compact_secret(k):
                return False
            if not _exact_json_shape(v, _depth + 1, _budget):
                return False
        return True
    return False


def judged_record(value: Any) -> Optional[dict]:
    """审计记录须 dict + 合法 space_id + 严格 JSON 有界可序列化。

    NaN/inf、集合、非文本键、代理字符一律拒绝——哈希链的规范
    形式必须是真 JSON，篡改校验才有意义。返回 JSON 往返深拷贝，
    调用方事后改嵌套值毒化不了已入链记录。
    """
    if type(value) is not dict or not _exact_json_shape(value):
        return None
    space = judged_space_id(value.get("space_id"))
    if space is None:
        return None
    if has_plaintext_key_field(value):
        return None
    try:
        canonical = json.dumps(value, sort_keys=True, ensure_ascii=False,
                               separators=JSON_COMPACT_SEPARATORS, allow_nan=False)
        canonical.encode("utf-8")
        record = json.loads(canonical)
    except (TypeError, ValueError, UnicodeEncodeError, RecursionError):
        return None
    if len(canonical) > _MAX_RECORD_CHARS:
        return None

    def _zero(node):
        if type(node) is float:
            return node + 0.0 if node else 0.0
        if type(node) is list:
            return [_zero(v) for v in node]
        if type(node) is dict:
            return {k: _zero(v) for k, v in node.items()}
        return node
    record = _zero(record)
    record["space_id"] = space
    return record
