"""诊断包与日志共用的文本脱敏 + 独立的自检谓词。

为什么自检不复用脱敏规则
------------------------
如果脱敏漏了一类，拿同一套规则去"自检"必然一起漏。所以这里刻意分成两层：

* :func:`redact_text` —— 把已知敏感形态替换成占位符，尽量保留可读性；
* :func:`leak_violations` —— 一份**独立编写**的泄漏特征清单，正向判断"文本里
  是否还有不该出现的东西"。诊断包只在后者为空时才允许落盘。

覆盖的泄漏类别（脱敏与自检各自实现一遍）：

* 路径里的用户名（``C:\\Users\\张三`` / ``/home/zhangsan`` / ``/root``）；
* 环境变量名（``JARVIS_*`` / ``APP_ENV`` / ``AI_*`` / 全大写三段式常量名）；
* 脚本与安装路径（``scripts/`` / ``packaging/`` / ``installer/`` /
  ``Program Files`` / 仓库名）；
* 层级字段（``parent_id`` / ``root_id`` / ``depth`` / ``ancestor``）；
* 密钥与令牌（PEM、``sk-``、``AIza``、``gsk_``、``ghp_``、``xox?-``、``AKIA``、
  JWT、``Authorization: Basic/Bearer``、URL userinfo、``key=value`` 形式的
  口令 / 恢复码 / 通行短语）；
* 邮箱地址（``name@example.com``）。
"""
from __future__ import annotations

import getpass
import hashlib
import re
from typing import Any, Dict, List, Tuple

#: 占位符变更或规则扩展时递增；诊断包的 manifest 会记录它。
#: v5（0.4.6）：补 Grok ``xai-`` 与 Anthropic ``sk-ant-``（之前只有通用
#: ``sk-`` 规则兜底；显式列出后自检与脱敏各自独立覆盖，漏一类能被发现）。
#: v6（2026-12-25）：邮箱 local-part 扩到 RFC 5322 dot-atom/atext 全集
#: （``{@A.AC``、``{user}@example.com`` 等花括号形态此前漏脱敏，
#: hypothesis 属性测扩面复现）；升版触发旧日志按新规则重扫一轮。
#: v7（2026-12-25）：邮箱 local-part 点异常形态（首点/尾点/连点/全点，
#: 如 ``.@0.aa``、``a.@b.aa``）此前整串漏脱敏或残留点段，CI shard9
#: property 复现；脱敏与自检两层同扩，升版触发旧日志重扫一轮。
REDACTION_VERSION = "7"

REDACTED = "***REDACTED***"
USER_PLACEHOLDER = "<用户>"
ENV_PLACEHOLDER = "<环境变量>"
PATH_PLACEHOLDER = "<程序文件>"
APP_PLACEHOLDER = "<程序目录>"
HIERARCHY_PLACEHOLDER = "<层级字段>"
EMAIL_PLACEHOLDER = "<邮箱>"

# --------------------------------------------------------------------------- #
# 1) 路径中的用户名
# --------------------------------------------------------------------------- #

_USER_PATH_PATTERNS: Tuple[Tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"(?i)([A-Za-z]:[\\/]+Users[\\/]+)[^\\/\r\n\"'<>|]+"), rf"\1{USER_PLACEHOLDER}"),
    (
        re.compile(r"(?i)([A-Za-z]:[\\/]+Documents and Settings[\\/]+)[^\\/\r\n\"'<>|]+"),
        rf"\1{USER_PLACEHOLDER}",
    ),
    (re.compile(r"(/(?:home|Users)/)(?!<用户>)[^/\s\"'<>|]+"), rf"\1{USER_PLACEHOLDER}"),
    # 临时目录会把用户名再拼一次（``pytest-of-Administrator``）。上面的 Users
    # 规则只掩码到 ``Temp`` 为止，这里补掉 ``*-of-<user>`` 这一段。
    (
        re.compile(r"(?i)([\\/](?:pytest|tmp|temp)[-_]of[-_])[^\\/\r\n\"'<>|]+"),
        rf"\1{USER_PLACEHOLDER}",
    ),
    (re.compile(r"(?i)(^|[\s\"'(=/])root(?=/|\s|$)"), rf"\1{USER_PLACEHOLDER}"),
)


def _mask_system_user(text: str) -> str:
    """把当前系统用户名在自由文本里也遮掉（路径之外的位置）。"""
    try:
        user = getpass.getuser()
    except Exception:  # noqa: BLE001 - 取不到用户名时静默跳过
        return text
    if len(user) < 3:
        return text
    pattern = rf"(?<![A-Za-z0-9_.-]){re.escape(user)}(?![A-Za-z0-9_.-])"
    return re.sub(pattern, USER_PLACEHOLDER, text)


def mask_user_path(text: str) -> str:
    """只处理路径里的用户名；供需要单独复用的调用方使用。"""
    if not text:
        return ""
    out = str(text)
    for pattern, replacement in _USER_PATH_PATTERNS:
        out = pattern.sub(replacement, out)
    return _mask_system_user(out)


# --------------------------------------------------------------------------- #
# 2) 环境变量名 / 3) 脚本与安装路径 / 4) 层级字段
# --------------------------------------------------------------------------- #

_ENV_NAME_PATTERNS: Tuple[re.Pattern[str], ...] = (
    # 必须带下划线后缀：裸 ``JARVIS`` 是产品名（"Jarvis · 贾维斯"），不是变量名。
    re.compile(r"\bJARVIS_[A-Z0-9_]+\b"),
    re.compile(r"\bAPP_ENV\b"),
    re.compile(r"\bAI_[A-Z0-9_]+\b"),
    re.compile(
        r"\b(?:OPENAI|ANTHROPIC|MOONSHOT|DEEPSEEK|OLLAMA|GEMINI|GOOGLE|GROQ|MISTRAL)"
        r"_[A-Z0-9_]+\b"
    ),
    # 通用兜底：三段以上的全大写常量名（JARVIS_AUTH_TTL_SECONDS 之类）。
    re.compile(r"\b[A-Z][A-Z0-9]*(?:_[A-Z0-9]+){2,}\b"),
)

_PATH_PATTERNS: Tuple[Tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(
            r"(?i)[A-Za-z]:[\\/][^\s\"'<>|]*[\\/](?:scripts|packaging|installer)[\\/]"
            r"[^\s\"'<>|]*"
        ),
        PATH_PLACEHOLDER,
    ),
    (
        re.compile(r"(?i)\b(?:scripts|packaging|installer)[\\/][A-Za-z0-9_.\-/\\]+"),
        PATH_PLACEHOLDER,
    ),
    (
        re.compile(r"(?i)[A-Za-z]:[\\/]+Program Files(?: \(x86\))?[\\/][^\s\"'<>|]*"),
        PATH_PLACEHOLDER,
    ),
    (re.compile(r"(?i)[A-Za-z]:[\\/][^\s\"'<>|]*Jarvis-AI-OS[^\s\"'<>|]*"), APP_PLACEHOLDER),
)

#: 任意本机绝对路径。``_PATH_PATTERNS`` 只认安装/脚本目录，日志里的 traceback
#: 还会带出数据目录、虚拟环境等其它绝对路径；这里统一折叠成"<本地路径>/文件名"，
#: 既去掉本机目录结构，又保留"是哪个文件出问题"这个技术线索。
_ABS_PATH_PATTERNS: Tuple[Tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(r"(?<![A-Za-z0-9_])([A-Za-z]:[\\/])(?:[^\\/\s\"'<>|]+[\\/])*([^\\/\s\"'<>|]+)"),
        r"<本地路径>\\\2",
    ),
    (
        re.compile(
            r"(?<![\w/])/(?:home|Users|root|var|opt|tmp|mnt|srv|usr|app|workspace)"
            r"(?:/[^\s\"'<>|]+)*/([^/\s\"'<>|]+)"
        ),
        r"<本地路径>/\1",
    ),
)

#: 内部政策 / 设计编号（OD-010、LHX-C-010、C-2、§10.8.3-1）。日志允许技术细节，
#: 但不允许把内部编号带出去。
_POLICY_ID_PATTERNS: Tuple[re.Pattern[str], ...] = (
    re.compile(r"§\s*\d+(?:\.\d+)*"),
    re.compile(
        r"(?<![A-Za-z0-9])(?:LHX-[A-Z]-|OD-|C-)\d+(?:\.\d+)*(?![A-Za-z0-9])",
        re.I,
    ),
)
POLICY_ID_PLACEHOLDER = "内部编号"

_HIERARCHY_KV = re.compile(
    r"(?i)\b(parent[_-]?id|root[_-]?id|depth|ancestors?|ancestor[_-]?ids?)\b"
    r"\s*[:=]\s*(\"[^\"]*\"|'[^']*'|[^\s,;\"'）)]+)"
)
_HIERARCHY_WORD = re.compile(
    r"(?i)\b(parent[_-]?id|root[_-]?id|depth|ancestors?|ancestor[_-]?ids?)\b"
)

# --------------------------------------------------------------------------- #
# 5) 密钥与令牌
# --------------------------------------------------------------------------- #

_PRIVATE_KEY_BLOCK = re.compile(
    r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----.*?-----END [A-Z0-9 ]*PRIVATE KEY-----", re.S
)

_KV_SECRET = re.compile(
    # ``key`` 必须单独列出：``?key=`` / ``&key=`` / ``"key":`` 这类查询参数与
    # JSON 字段在真实日志里非常常见，之前不在名单内，凭据会原样落盘。
    # ``(?<![A-Za-z0-9_])`` 防止误伤 ``monkey=``、``hotkey=``，也保证
    # ``key_fp=`` 这类非密字段不被吃掉。
    r"(?i)((?<![A-Za-z0-9_])(?:api[_-]?key|access[_-]?key|secret[_-]?key|"
    r"(?:aws[_-]?)?secret[_-]?access[_-]?key|azure[_-]?key|subscription[_-]?key|"
    r"integrity[_-]?key|"
    r"signing[_-]?key|private[_-]?key|client[_-]?secret|refresh[_-]?token|"
    r"access[_-]?token|session[_-]?token|id[_-]?token|recovery[_-]?code|"
    r"passphrase|pass[_-]?phrase|token|password|passwd|pwd|cookie|authorization|"
    r"credential|secret|key)\s*[\"']?\s*[=:]\s*)"
    r"(\"[^\"]*\"|'[^']*'|[^\s,;\"'）)]+)"
)

#: ``Cookie`` / ``Set-Cookie`` 是整行多段 ``name=value; name=value``，通用
#: kv 规则只能吃掉第一段，后面的会话凭据仍会明文落盘。整行替换最稳妥。
_COOKIE_HEADER = re.compile(r"(?i)\b((?:set-)?cookie\s*:\s*)([^\r\n]+)")

#: URL 查询参数里的凭据（``?key=`` / ``&sig=`` / ``&code=`` ...）。放在
#: ``_KV_SECRET`` 之前：先按参数名精确截断，避免 kv 规则把后续参数一起吞掉。
_QUERY_CRED = re.compile(
    r"(?i)([?&](?:key|api[_-]?key|sig|signature|auth|code|ticket|access|token)"
    r"\s*=\s*)([^\s&#]+)"
)

_SECRET_PATTERNS: Tuple[Tuple[re.Pattern[str], str], ...] = (
    (_PRIVATE_KEY_BLOCK, "***PRIVATE-KEY-REDACTED***"),
    (_COOKIE_HEADER, rf"\1{REDACTED}"),
    (re.compile(r"(?i)\b(sk-[A-Za-z0-9_-]{8,})"), "sk-***REDACTED***"),
    # Anthropic：``sk-ant-api03-...``（通用 sk- 规则已兜底，这里显式列出，
    # 避免将来改短 sk- 下限时悄悄漏掉最长的那一家）。
    (re.compile(r"\b(sk-ant-[A-Za-z0-9_-]{8,})"), "sk-ant-***REDACTED***"),
    # Grok（xAI）：``xai-...``—— 之前两套清单都没有，日志里会明文漏出。
    (re.compile(r"\b(xai-[A-Za-z0-9]{16,})"), "xai-***REDACTED***"),
    # Stripe：``sk_live_`` / ``sk_test_`` / ``rk_live_``（连字符规则覆盖不到）
    (re.compile(r"\b((?:sk|rk)_(?:live|test)_[A-Za-z0-9]{8,})"), "sk_***REDACTED***"),
    (re.compile(r"\b(hf_[A-Za-z0-9]{20,})"), "hf_***REDACTED***"),
    (re.compile(r"\b(r8_[A-Za-z0-9]{20,})"), "r8_***REDACTED***"),
    (re.compile(r"\b(dapi[0-9a-f]{16,})"), "dapi***REDACTED***"),
    (re.compile(r"\b(ya29\.[A-Za-z0-9._-]{10,})"), "ya29.***REDACTED***"),
    (re.compile(r"\b(xapp-[A-Za-z0-9-]{10,})"), "xapp-***REDACTED***"),
    (re.compile(r"\b(npm_[A-Za-z0-9]{20,})"), "npm_***REDACTED***"),
    (re.compile(r"\b(pypi-[A-Za-z0-9._-]{20,})"), "pypi-***REDACTED***"),
    (re.compile(r"\b(github_pat_[A-Za-z0-9_]{20,})"), "github_pat_***REDACTED***"),
    (re.compile(r"\b(glpat-[A-Za-z0-9._-]{16,})"), "glpat-***REDACTED***"),
    (re.compile(r"\b(ATATT[A-Za-z0-9._-]{10,})"), "ATATT***REDACTED***"),
    (re.compile(r"\b(whsec_[A-Za-z0-9]{16,})"), "whsec_***REDACTED***"),
    (re.compile(r"\b(AIza[0-9A-Za-z_\-]{20,})"), "AIza***REDACTED***"),
    (re.compile(r"\b(gsk_[A-Za-z0-9]{16,})"), "gsk_***REDACTED***"),
    (re.compile(r"\b(gh[pousr]_[A-Za-z0-9]{16,})"), "gh***REDACTED***"),
    (re.compile(r"\b(xox[baprs]-[A-Za-z0-9-]{8,})"), "xox-***REDACTED***"),
    (re.compile(r"\b((?:AKIA|ASIA)[0-9A-Z]{12,})"), REDACTED),
    (re.compile(r"(?i)\b(Bearer\s+)[A-Za-z0-9._~+/=-]{8,}"), rf"\1{REDACTED}"),
    (
        re.compile(
            r"(?i)\b((?:authorization|proxy-authorization)\s*:\s*)"
            r"(?:basic|bearer|digest|token)?\s*[A-Za-z0-9._~+/=:-]{6,}"
        ),
        rf"\1{REDACTED}",
    ),
    (
        re.compile(r"\b(eyJ[A-Za-z0-9_-]{6,}\.[A-Za-z0-9_-]{6,}\.[A-Za-z0-9_-]{4,})"),
        "***JWT-REDACTED***",
    ),
    (re.compile(r"(\b[a-z][a-z0-9+.-]*://[^:/\s@]+:)([^@/\s]+)(@)", re.I), rf"\1{REDACTED}\3"),
    (_QUERY_CRED, rf"\1{REDACTED}"),
    (_KV_SECRET, rf"\1{REDACTED}"),
    (re.compile(r"(?i)\b(AI_PROVIDER_KEY\s*=\s*)([^\s\"']+)"), rf"\1{REDACTED}"),
)

#: 邮箱地址本身也是可识别信息；放在密钥规则之后，避免先吃掉 URL userinfo
#: （``https://user:pw@host`` 会先被 userinfo 规则处理成 ``***REDACTED***@host``）。
# local-part 按 RFC 5322 dot-atom：atext 全集（含 {}|~^` 等）以点分段。
# 只认 [A-Za-z0-9._%+-] 会漏掉合法的花括号等形态（{@A.AC）；脱敏方向
# 宁可多吃相邻标点，也不让地址或域名残留。点的位置不设限：首点/尾点/
# 连点/全点（.@0.aa、a.@b.aa、a..b@c.aa）虽非合法 dot-atom，日志里
# 出现即按邮箱形态整串吃掉，否则整串漏脱敏或残留点段。域名仍要求
# 带点 + 字母 TLD，故 "meet @ noon. Tomorrow"、
# "@pytest.mark.parametrize" 等正常文本不误伤。
_ATEXT = r"[\w!#$%&'*+\-/=?^`{|}~]"
_EMAIL_PATTERN = re.compile(rf"(?:{_ATEXT}|\.)+@[A-Za-z0-9.-]+\.[A-Za-z]{{2,}}")


def redact_text(text: str) -> str:
    """把常见敏感形态替换为固定占位串（幂等）。"""
    if not text:
        return ""
    out = str(text)
    for pattern, replacement in _SECRET_PATTERNS:
        out = pattern.sub(replacement, out)
    out = _EMAIL_PATTERN.sub(EMAIL_PLACEHOLDER, out)
    for pattern, replacement in _PATH_PATTERNS:
        out = pattern.sub(replacement, out)
    out = mask_user_path(out)
    for pattern in _POLICY_ID_PATTERNS:
        out = pattern.sub(POLICY_ID_PLACEHOLDER, out)
    for pattern in _ENV_NAME_PATTERNS:
        out = pattern.sub(ENV_PLACEHOLDER, out)
    out = _HIERARCHY_KV.sub(rf"\1={HIERARCHY_PLACEHOLDER}", out)
    out = _HIERARCHY_WORD.sub(HIERARCHY_PLACEHOLDER, out)
    return out


def sanitize_text(text: str) -> str:
    """语义化别名：所有要进诊断包的文本都走这里。"""
    return redact_text(text)


def redact_log_text(text: str) -> str:
    """``error.log`` 落盘前的脱敏：比诊断包更严，任意本机绝对路径都折叠。

    诊断包需要保留 ``C:\\Users\\<用户>\\...`` 这类可读路径用于排障；日志不需要，
    只要保留"是哪个文件出的问题"。所以这里先把整个绝对路径折叠成
    ``<本地路径>/文件名``，再走通用脱敏（密钥、环境变量、层级字段、政策编号）。
    """
    if not text:
        return ""
    out = str(text)
    for pattern, replacement in _ABS_PATH_PATTERNS:
        out = pattern.sub(replacement, out)
    return redact_text(out)


# --------------------------------------------------------------------------- #
# 独立自检：正向的"泄漏特征清单"
# --------------------------------------------------------------------------- #
# 这个元组刻意不复用上面的正则以保证独立性；修改脱敏规则时，这里必须单独
# 复核。每个条目是 (类别标签, 正则)。命中即视为仍有泄漏。
_LEAK_FEATURES: Tuple[Tuple[str, re.Pattern[str]], ...] = (
    # 用户名路径
    (
        "用户名路径",
        re.compile(r"(?i)[A-Za-z]:[\\/]+Users[\\/]+(?!<用户>)[^\\/\r\n\"'<>|]+"),
    ),
    (
        "用户名路径",
        re.compile(r"(?i)[A-Za-z]:[\\/]+Documents and Settings[\\/]+(?!<用户>)[^\\/\r\n\"'<>|]+"),
    ),
    ("用户名路径", re.compile(r"/(?:home|Users)/(?!<用户>)[^/\s\"'<>|]+")),
    (
        "用户名路径",
        re.compile(
            r"(?i)[\\/](?:pytest|tmp|temp)[-_]of[-_](?!<用户>)[^\\/\s\"'<>|]+"
        ),
    ),
    # 环境变量名
    ("环境变量名", re.compile(r"\bJARVIS_[A-Z0-9_]+\b")),
    ("环境变量名", re.compile(r"\bAPP_ENV\b")),
    ("环境变量名", re.compile(r"\bAI_[A-Z0-9_]+\b")),
    ("环境变量名", re.compile(r"\b[A-Z][A-Z0-9]*(?:_[A-Z0-9]+){2,}\b")),
    # 脚本与安装路径
    (
        "脚本或安装路径",
        re.compile(r"(?i)\b(?:scripts|packaging|installer)[\\/][^\s\"'<>|]+"),
    ),
    (
        "脚本或安装路径",
        re.compile(r"(?i)\b[A-Za-z]:[\\/][^\s\"'<>|]*(?:scripts|packaging|installer)[\\/]"),
    ),
    (
        "脚本或安装路径",
        re.compile(r"(?i)\b[A-Za-z]:[\\/]+Program Files(?: \(x86\))?[\\/]"),
    ),
    ("脚本或安装路径", re.compile(r"(?i)Jarvis-AI-OS[\\/][^\s\"'<>|]+")),
    # 层级字段
    (
        "层级字段",
        re.compile(r"(?i)\b(parent[_-]?id|root[_-]?id|depth|ancestors?|ancestor[_-]?ids?)\b"),
    ),
    # 密钥与令牌（各家独立模式，避免与脱敏共用同一条正则）
    ("密钥或令牌", re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")),
    ("密钥或令牌", re.compile(r"(?i)\bsk-[A-Za-z0-9_-]{8,}")),
    ("密钥或令牌", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{8,}")),
    ("密钥或令牌", re.compile(r"\bxai-[A-Za-z0-9]{16,}")),
    # 下面这批前缀与 ``_SECRET_PATTERNS`` 一一对应，但正则各写一遍：
    # 自检必须独立于脱敏，否则"漏一类"会被同一份规则原样漏过去。
    ("密钥或令牌", re.compile(r"\b(?:sk|rk)_(?:live|test)_[A-Za-z0-9]{8,}")),
    ("密钥或令牌", re.compile(r"\bhf_[A-Za-z0-9]{20,}")),
    ("密钥或令牌", re.compile(r"\br8_[A-Za-z0-9]{20,}")),
    ("密钥或令牌", re.compile(r"\bdapi[0-9a-f]{16,}")),
    ("密钥或令牌", re.compile(r"\bya29\.[A-Za-z0-9._-]{10,}")),
    ("密钥或令牌", re.compile(r"\bxapp-[A-Za-z0-9-]{10,}")),
    ("密钥或令牌", re.compile(r"\bnpm_[A-Za-z0-9]{20,}")),
    ("密钥或令牌", re.compile(r"\bpypi-[A-Za-z0-9._-]{20,}")),
    ("密钥或令牌", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}")),
    ("密钥或令牌", re.compile(r"\bglpat-[A-Za-z0-9._-]{16,}")),
    ("密钥或令牌", re.compile(r"\bATATT[A-Za-z0-9._-]{10,}")),
    ("密钥或令牌", re.compile(r"\bwhsec_[A-Za-z0-9]{16,}")),
    ("密钥或令牌", re.compile(r"\bAIza[0-9A-Za-z_\-]{20,}")),
    ("密钥或令牌", re.compile(r"\bgsk_[A-Za-z0-9]{16,}")),
    ("密钥或令牌", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{16,}")),
    ("密钥或令牌", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{12,}")),
    ("密钥或令牌", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{8,}")),
    ("密钥或令牌", re.compile(r"\beyJ[A-Za-z0-9_-]{6,}\.[A-Za-z0-9_-]{6,}\.[A-Za-z0-9_-]{4,}")),
    (
        "密钥或令牌",
        re.compile(r"(?i)\b(?:Bearer|Basic)\s+[A-Za-z0-9._~+/=:-]{8,}"),
    ),
    (
        "密钥或令牌",
        re.compile(
            r"(?i)\b(?:recovery[_-]?code|passphrase|pass[_-]?phrase)\s*"
            r"[\"']?\s*[=:]\s*(?![\*<])"
        ),
    ),
    (
        "密钥或令牌",
        re.compile(
            r"(?i)(?<![A-Za-z0-9_])(?:api[_-]?key|access[_-]?key|secret[_-]?key|"
            r"(?:aws[_-]?)?secret[_-]?access[_-]?key|azure[_-]?key|subscription[_-]?key|"
            r"integrity[_-]?key|"
            r"signing[_-]?key|private[_-]?key|token|password|passwd|pwd|"
            r"client[_-]?secret|refresh[_-]?token|session[_-]?token|cookie|key)\s*"
            r"[\"']?\s*[=:]\s*(?![\*<])(?!\S*REDACTED)\S{4,}"
        ),
    ),
    # URL 查询参数里的凭据（``?key=`` / ``&sig=`` ...）。脱敏后值是
    # ``***REDACTED***``，负向断言保证自检不会把占位符当泄漏。
    (
        "密钥或令牌",
        re.compile(
            r"(?i)[?&](?:key|api[_-]?key|sig|signature|auth|code|ticket|access|token)"
            r"\s*=\s*(?![\*<])[^\s&#]{3,}"
        ),
    ),
    # Cookie / Set-Cookie 整行多段。
    (
        "密钥或令牌",
        re.compile(r"(?i)\b(?:set-)?cookie\s*:\s*(?!\s*\*)\S"),
    ),
    (
        "密钥或令牌",
        re.compile(r"(?i)\b[a-z][a-z0-9+.-]*://[^:/\s@]+:(?![\*<])[^@/\s]+@"),
    ),
    # 邮箱（独立正则，不复用上面的脱敏规则；local-part 同样按
    # RFC 5322 atext 全集独立写一遍，花括号形态不得只漏在自检层；
    # 点异常形态 .@0.aa / a.@b.aa 同样独立覆盖，点直接进字符集）
    (
        "邮箱地址",
        re.compile(
            r"[\w!#$%&'*+\-/=?^`{|}~.]+"
            r"@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"
        ),
    ),
)


def leak_violations(text: str) -> List[str]:
    """返回命中的泄漏类别（去重、稳定顺序）；空列表表示通过。"""
    if not text:
        return []
    found: List[str] = []
    for label, pattern in _LEAK_FEATURES:
        if pattern.search(text) and label not in found:
            found.append(label)
    return found


def contains_secret(text: str) -> bool:
    """兼容旧接口：文本里是否仍有疑似密钥形态。"""
    return any(label == "密钥或令牌" for label in leak_violations(text))


def log_fingerprint(value: object) -> str:
    """日志用不可逆指纹：只记 sha256 前 12 位，原文永不入日志。

    clear-text-logging 断 taint 唯一权威：敏感值（密钥/主体/路径/异常文案）
    进日志前一律先过这里；同值同指纹可关联排障，无法反推原文。
    """
    if value is None:
        return "none"
    raw = value if isinstance(value, bytes) else str(value).encode("utf-8", "replace")
    if not raw:
        return "empty"
    return "sha256:" + hashlib.sha256(raw).hexdigest()[:12]


__all__ = [
    "EMAIL_PLACEHOLDER",
    "POLICY_ID_PLACEHOLDER",
    "REDACTION_VERSION",
    "contains_secret",
    "leak_violations",
    "log_fingerprint",
    "mask_user_path",
    "pii_violations",
    "redact_log_text",
    "redact_pii_obj",
    "redact_pii_text",
    "redact_pii_with_report",
    "redact_secrets",
    "redact_text",
    "sanitize_text",
]


def redact_secrets(details: Dict[str, Any]) -> Dict[str, Any]:
    """Redact sensitive values from a details dictionary.

    Moved here 2026-11-12 (audit unification): the helper itself is a
    generic dict redactor, not audit-specific. Sole authority since
    backend-five11 shard D -- ``src.security.audit_logger`` re-exports
    this implementation instead of carrying a second copy. Any key containing 'secret', 'key', 'token', 'password',
    or 'passphrase' (case-insensitive) has its value replaced with
    '[REDACTED]'. String values longer than 512 characters are truncated
    to 128 + '...[truncated]' (142 chars total).
    """
    safe_details: Dict[str, Any] = {}
    if details:
        for k, v in details.items():
            if any(word in k.lower() for word in ("secret", "key", "token", "password", "passphrase")):
                safe_details[k] = "[REDACTED]"
            elif isinstance(v, str) and len(v) > 512:
                safe_details[k] = v[:128] + "...[truncated]"
            else:
                safe_details[k] = v
    return safe_details


# --------------------------------------------------------------------------- #
# 6) PII 补面（安全组候选 2026-12-23；140cov B38/S6）
# --------------------------------------------------------------------------- #
# 既有 redact_text 管密钥/邮箱/路径；这里补确定性 PII：大陆手机号、
# 身份证（校验位验证后才掩码）、银行卡（Luhn 验证后才掩码）。
# 校验不过的数字串不冒充证件脱敏，避免误伤订单号。
# Presidio（MIT）NLP 识别作 E 触发增强（模型/权重许可逐件核后 POC），
# ARX（Apache-2.0）表格匿名化 F 参考；云 DLP 数据出境 H 不接。
# 原文不出 Space：本层纯本地正则+校验位，零网络零新依赖。

PHONE_PLACEHOLDER = "<电话>"
ID_CARD_PLACEHOLDER = "<身份证>"
BANK_CARD_PLACEHOLDER = "<银行卡>"

_PHONE_RE = re.compile(r"(?<![0-9])(?:\+?86[-\s]?)?1[3-9]\d{9}(?![0-9])")
_ID_CARD_RE = re.compile(r"(?<![0-9A-Za-z])\d{17}[\dXx](?![0-9A-Za-z])")
_BANK_CARD_RE = re.compile(
    r"(?<![0-9])(?:\d[ -]?){12,18}\d(?![0-9])")

_ID_WEIGHTS = (7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2)
_ID_CHECK = "10X98765432"


def _valid_id_card(value: str) -> bool:
    if len(value) != 18 or not value[:17].isdigit():
        return False
    total = sum(int(d) * w for d, w in zip(value[:17], _ID_WEIGHTS))
    return _ID_CHECK[total % 11] == value[17].upper()


def _luhn_ok(digits: str) -> bool:
    if not 13 <= len(digits) <= 19 or not digits.isdigit():
        return False
    total = 0
    for i, ch in enumerate(reversed(digits)):
        d = int(ch)
        if i % 2 == 1:
            d = d * 2 - 9 if d * 2 > 9 else d * 2
        total += d
    return total % 10 == 0


def redact_pii_with_report(text: str) -> Tuple[str, Dict[str, int]]:
    """PII 脱敏 + 计数报告（可审计：只记类别计数，不记原文）。"""
    counts = {"phone": 0, "id_card": 0, "bank_card": 0}
    if not text:
        return "", counts
    out = str(text)

    def _id_sub(m: "re.Match[str]") -> str:
        if _valid_id_card(m.group(0)):
            counts["id_card"] += 1
            return ID_CARD_PLACEHOLDER
        return m.group(0)

    def _bank_sub(m: "re.Match[str]") -> str:
        digits = re.sub(r"[ -]", "", m.group(0))
        if _luhn_ok(digits):
            counts["bank_card"] += 1
            return BANK_CARD_PLACEHOLDER
        return m.group(0)

    # 顺序：身份证（18 位）先于银行卡（13-19 位）与手机号，
    # 避免长串被短规则先吃掉一部分。
    out = _ID_CARD_RE.sub(_id_sub, out)
    out = _BANK_CARD_RE.sub(_bank_sub, out)
    out, n = _PHONE_RE.subn(PHONE_PLACEHOLDER, out)
    counts["phone"] = n
    return redact_text(out), counts


def redact_pii_text(text: str) -> str:
    """密钥脱敏 + PII 脱敏的出口合流（日志/报表/导出共用）。"""
    return redact_pii_with_report(text)[0]


def pii_violations(text: str) -> List[str]:
    """独立自检：文本里是否仍有可识别 PII（类别标签，去重）。"""
    if not text:
        return []
    found: List[str] = []
    if any(_valid_id_card(m.group(0)) for m in _ID_CARD_RE.finditer(text)):
        found.append("身份证")
    if any(_luhn_ok(re.sub(r"[ -]", "", m.group(0)))
           for m in _BANK_CARD_RE.finditer(text)):
        found.append("银行卡")
    if _PHONE_RE.search(text):
        found.append("电话")
    return found


_PII_KEY_HINTS = ("phone", "mobile", "id_card", "idcard", "bank_card",
                  "bankcard", "card_no", "身份证", "银行卡", "电话", "手机")


def redact_pii_obj(obj: Any) -> Any:
    """结构化脱敏：递归 dict/list；PII 字段名整值掩码，字符串走文本层。

    不改原对象（返回新结构）。"""
    if isinstance(obj, dict):
        out: Dict[Any, Any] = {}
        for key, value in obj.items():
            if any(h in str(key).lower() for h in _PII_KEY_HINTS):
                out[key] = REDACTED
            else:
                out[key] = redact_pii_obj(value)
        return out
    if isinstance(obj, (list, tuple)):
        return [redact_pii_obj(v) for v in obj]
    if isinstance(obj, str):
        return redact_pii_text(obj)
    return obj
