"""模型配置中心：持久化 + 密钥加密 + 运行时热加载。

为什么需要它
------------
``src.ai.providers.get_provider()`` 是进程级单例：provider 类型/模型名/密钥全部
来自 ``AI_PROVIDER_*``（``os.environ`` 或 ``.env``），改一次配置必须重启后端。
产品侧要求"在界面上添加模型，保存后立即生效"，这需要一份**可写、可读、免重启**
的配置源，而 ``.env`` 既不是数据库也不该被进程运行时改写。

本模块提供最小可用的模型配置存储：

* **SQLite 落盘**（复用 ``ConversationStore`` 同款约定：stdlib ``sqlite3`` + DELETE journal（无 mmap）+
  ``CREATE TABLE IF NOT EXISTS`` 就地建表，不需要额外迁移框架）；
* **密钥加密后落盘**：AES-256-GCM（``src.security.encryption.AesGcmCipher``），
  AAD 绑定配置 id，密文与行一一对应；接口层只返回脱敏串；
* **不改 ``.env``、不动仓库文件**：``.env`` 继续是初始默认值与兜底，注册表为空时
  ``get_provider()`` 的行为与之前完全一致（向后兼容）。

密钥来源（按优先级）：

1. ``JARVIS_MODEL_CONFIG_KEY``：任意长度口令，内部用 PBKDF2-HMAC-SHA256
   （600k 轮、域盐）派生 32 字节密钥；旧 SHA-256 派生的存量密文解密时自动回退兼容，新写入只用强派生；
2. ``JARVIS_MODEL_CONFIG_KEY_FILE`` 指向的密钥文件（默认 ``data/model_config.key``）：
   首次保存密钥时自动生成，权限 0600；文件不存在且需要加密时创建。

没有密钥就无法加密，此时**拒绝保存带密钥的配置**（fail-closed），而不是把
明文写进数据库或静默丢弃密钥。

路径（B23 主表合并）：

* 默认落 Model Hub catalogue DB（``model_hub.db`` 的
  ``ai_model_configs`` / ``ai_model_config_meta`` 表，与 custom
  presets / key_limits 同库，一职责一权威）；旧独立
  ``data/model_registry.sqlite3`` 只作一次性迁移源，行迁入后旧表
  DROP、文件保留。凭证材料只进 vault，表内只留 ``credential_ref``。
* ``JARVIS_MODEL_CONFIG_DB`` 显式覆盖落点（测试/验收隔离），覆盖时
  不迁旧库，除非 ``JARVIS_MODEL_CONFIG_LEGACY_DB`` 明示迁移源。
"""
from __future__ import annotations

import base64
import hashlib
import logging
import os
from pathlib import Path
import sqlite3
from urllib.parse import urlparse
import threading
from typing import Any, Dict, List, Optional, Sequence

from src.common.sqlite_connection import connect_sqlite
from ..common.data_paths import resolve_store_path
from ..common.sqlite_no_mmap import apply_no_mmap

from ..common.windows_acl import secure_delete_file, tighten_current_user_only
from ..security.encryption import (
    DPAPI_PREFIX,
    LEGACY_DPAPI_PREFIX,
    LEGACY_RAW_PREFIX,
    RAW_PREFIX,
    MachineBoundKeyError,
    is_machine_bound_payload,
    unwrap_machine_bound,
    wrap_machine_bound,
)
from src._time import utc_now_iso_aware_seconds as _now_iso
from src.common.singleton import LazySingleton
from src.common.base64_codec import b64_decode
from src.common.timeout_value import timeout_seconds_judged
from src.common.policy_value import HTTP_SCHEME_PREFIXES

logger = logging.getLogger("jarvis.ai.model_config")

MODEL_CONFIG_DB_ENV = "JARVIS_MODEL_CONFIG_DB"
#: 旧独立注册表文件（一次性迁移源）显式指定；未设时按历史默认解析。
MODEL_CONFIG_LEGACY_DB_ENV = "JARVIS_MODEL_CONFIG_LEGACY_DB"
MODEL_CONFIG_KEY_ENV = "JARVIS_MODEL_CONFIG_KEY"
MODEL_CONFIG_KEY_FILE_ENV = "JARVIS_MODEL_CONFIG_KEY_FILE"
#: 设为 0/off 时跳过"旧 .env 配置迁移"（测试用；生产保持默认开启）。
MODEL_CONFIG_MIGRATE_ENV = "JARVIS_MODEL_CONFIG_MIGRATE"

_REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB_PATH = _REPO_ROOT / "data" / "model_registry.sqlite3"
DEFAULT_KEY_PATH = _REPO_ROOT / "data" / "model_config.key"

#: DPAPI 熵：不同用途的密钥密文不可互换，即使同为本机用户可解。
KEY_DPAPI_PURPOSE = b"model-config-master-key-v1"

#: 主密钥文件缺失且库里仍有密文时的中文告警（文件已缺失，生成新密钥不会
#: 覆盖旧文件，但旧 Key 会失效，必须让用户知道后果）。
_MODEL_KEY_MISSING_TEXT = (
    "本机密钥无法在此机器解密（模型主密钥文件缺失），"
    "请用账号备份包恢复或重新生成。\n"
    "可执行步骤：\n"
    "  1. 若这是从旧电脑拷贝过来的数据目录，请回到原电脑导出带口令的账号备份包；\n"
    "  2. 在新电脑导入前，先把旧的 data\\model_config.key（如有）改名保存，"
    "不要直接删除；\n"
    "  3. 导入备份包后，模型 Key 会用新电脑的主密钥重新加密；\n"
    "  4. 若原电脑已不可用，请在「模型与 Key」逐个重新填写 API Key；\n"
    "  5. 确认放弃旧 Key 后，删除 data\\model_config.key 再重启，"
    "系统会生成新的本机密钥（旧密文将永久无法解密）。"
)

#: 支持的 provider 类型。与 ``ProviderFactory._providers`` 保持一致 —— 这里是
#: 写入口的校验名单，那里是实例化名单；两处必须同源，新增 provider 时同步。
SUPPORTED_PROVIDERS = (
    "mock",
    "openai",
    "anthropic",
    "google",
    "ollama",
    "moonshot",
    "deepseek",
)

#: 不需要 API Key 的类型（本地/模拟）。
PROVIDERS_WITHOUT_KEY = ("mock", "ollama")

_ENC_PREFIX = "enc:v1:"

#: 密文存在但当前密钥解不开时，对外展示的中性、可操作文案。
#: 绝不要把底层异常（InvalidTag / 解密失败 / 文件路径）直接透给用户。
NEEDS_REENTRY_TEXT = "凭据需重新填写"
NEEDS_REENTRY_CODE = "MODEL_KEY_NEEDS_REENTRY"

#: 协议适配器 -> 真实厂商。``provider`` 表达的是"用哪套协议构造请求"，
#: 不等于请求发往哪家厂商：``provider=openai`` + base_url 指向 DeepSeek 时，
#: 实际厂商是 DeepSeek。此映射只供日志/审计/界面展示，不参与路由。
_VENDOR_BY_PROVIDER = {
    "deepseek": "deepseek",
    "moonshot": "moonshot",
    "anthropic": "anthropic",
    "claude": "anthropic",
    "google": "google",
    "gemini": "google",
    "ollama": "ollama",
    "azure": "azure",
    "mock": "mock",
}

#: base_url 主机名 -> 厂商。只收确定性映射，未知主机原样返回主机名。
#: 与 net_guard.TRUSTED_VENDOR_HOSTS 保持同步（见
#: tests/test_ci_orphan_cluster2_guard.py）：
#: 可信厂商域名必须在这里有厂商映射，否则日志/审计会把厂商显示成裸主机名。
#: 下半段 6 家（7-4 候选厂商）只有展示映射：它们还没经过真 Key 实测，
#: 未进预设、未进 TRUSTED_VENDOR_HOSTS、未进 egress 登记表——这三处
#: 只能在某家实测通过、正式进预设时由后续步骤一起补（缺一处同步测试
#: 就会变红）；本映射只让“用户已手填该厂商端点时”日志/界面不显示裸主机名。
_VENDOR_BY_HOST = {
    "api.deepseek.com": "deepseek",
    "integrate.api.nvidia.com": "nvidia",
    "deepseek.com": "deepseek",
    "api.openai.com": "openai",
    "openai.com": "openai",
    "api.anthropic.com": "anthropic",
    "api.moonshot.cn": "moonshot",
    "api.moonshot.ai": "moonshot",
    "generativelanguage.googleapis.com": "google",
    "dashscope.aliyuncs.com": "qwen",
    "open.bigmodel.cn": "glm",
    "ark.cn-beijing.volces.com": "doubao",
    # 7-4 候选厂商（仅展示映射，未实测、未进预设、未进可信列表）：
    "api.minimax.io": "minimax",
    "api.minimaxi.com": "minimax",
    "api.siliconflow.cn": "siliconflow",
    "api.siliconflow.com": "siliconflow",
    "api.groq.com": "groq",
    "api.together.xyz": "together",
    "openrouter.ai": "openrouter",
    "api.x.ai": "xai",
    # Muse Wonder（A2a 第 2 项，仅展示映射，未拿真 Key 实测）：已进预设，
    # 但与 Grok 同例，未进 TRUSTED_VENDOR_HOSTS、未进 egress 登记表；
    # 正式“已验证”仍需 Hughes 的真 Key 实测后由后续步骤一起补。
    "api.meta.ai": "meta",
    # 杰夫AI（A3，仅展示映射，未验证可用）：已进预设，与 Grok / Muse Wonder
    # 同例，未进 TRUSTED_VENDOR_HOSTS、未进 egress 登记表；沙箱实测
    # jiefuai.cc 回 401、jiefuai.vip 连不上，但沙箱解析到内网段、结论不一定准，
    # 正式“已验证”仍需 Hughes 在真 Windows 电脑上实测。
    "jiefuai.cc": "jiefuai",
}

_LOCAL_HOSTS = {"localhost", "127.0.0.1", "0.0.0.0", "::1"}


def vendor_for(provider: Any, base_url: Any = None) -> str:
    """把 ``provider``（协议适配器名）换算成真实厂商。

    ``provider=openai`` 只是"按 OpenAI 兼容协议发请求"，base_url 指向
    ``api.deepseek.com`` 时请求实际发往 DeepSeek；日志里只写 ``provider=openai``
    会让排障与审计误以为是 OpenAI。显式厂商类型（deepseek/anthropic/...）直接
    返回自身；本地端点返回 ``local``；未知主机返回真实主机名，绝不冒用
    ``openai``。本函数是纯展示用途，**不改变路由与鉴权行为**。
    """
    name = provider.strip().lower() if isinstance(provider, str) else ""
    if name in _VENDOR_BY_PROVIDER:
        return _VENDOR_BY_PROVIDER[name]
    host = (urlparse(base_url).hostname or "").lower() if isinstance(base_url, str) else ""
    if host in _VENDOR_BY_HOST:
        return _VENDOR_BY_HOST[host]
    if host in _LOCAL_HOSTS or host.startswith("127.") or host.endswith(".local"):
        return "local"
    if host:
        return host
    return "openai" if name in {"openai", "openai-compatible", "openai_compatible"} else (name or "unknown")


_SCHEMA = """
CREATE TABLE IF NOT EXISTS ai_model_configs (
    id            TEXT PRIMARY KEY,
    name          TEXT NOT NULL UNIQUE,
    provider      TEXT NOT NULL,
    model         TEXT NOT NULL,
    base_url      TEXT,
    credential_ref TEXT,
    owner_principal TEXT NOT NULL DEFAULT '',
    timeout       REAL NOT NULL DEFAULT 120.0,
    is_default    INTEGER NOT NULL DEFAULT 0,
    enabled       INTEGER NOT NULL DEFAULT 1,
    -- 「测试连接」通过的时间；NULL = 没测过或最近一次测试失败。
    -- 只有非 NULL 的模型才允许被用户显式「设为默认」。
    last_verified_at TEXT,
    created_at    TEXT NOT NULL,
    updated_at    TEXT NOT NULL
);

-- 一次性迁移标记：记住"旧 .env 配置已处理过"。没有它的话，用户删掉迁移
-- 出来的那条模型后，下次启动会再次自动加回来 —— 那就不可删了。
CREATE TABLE IF NOT EXISTS ai_model_config_meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


class ModelConfigError(Exception):
    """配置层错误：带 HTTP 状态码与可直接展示的中文原因。

    ``code`` 是稳定的机器可读错误码（账号/Key 归属类错误必填）；普通校验错误
    可以留空，保持既有 ``detail`` 字符串契约不变。
    """

    def __init__(self, status_code: int, detail: str, code: Optional[str] = None):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail
        self.code = code


def mask_secret(secret: Optional[str]) -> Optional[str]:
    """只留首尾各 4 位，其余打码。短串一律 ``****``。"""
    if not isinstance(secret, str) or not secret:
        return None
    if len(secret) <= 8:
        return "****"
    return f"{secret[:4]}…{secret[-4:]}"


def is_masked_placeholder(value: Any) -> bool:
    """是否是"回显用的掩码/占位"，而不是用户新输入的 Key。

    前端编辑时可能把 ``api_key_masked`` 原样回传；若把 ``****`` 或
    ``sk-a…mnop`` 当成新 Key 加密，就会覆盖真实凭据。写库前必须过滤。
    """
    if not isinstance(value, str):
        return False
    text = value.strip()
    if not text:
        return False
    if text in {NEEDS_REENTRY_TEXT, "****", "******", "••••", "••••••"}:
        return True
    if "…" in text or "*" in text or "•" in text:
        return True
    return text.lower() in {
        "redacted",
        "[redacted]",
        "unchanged",
        "<unchanged>",
        "keep",
        "keep-existing",
        "existing",
    }


def _derive_key(passphrase: str) -> bytes:
    """历史兼容派生（裸 SHA-256）：仅用于解开旧密文/旧密钥文件，禁止新写入使用。"""
    return hashlib.sha256(passphrase.encode("utf-8")).digest()


_ENV_KDF_SALT = b"jarvis-model-config-env-key-v2"
_ENV_KDF_ITERATIONS = 600_000


def _derive_env_key(passphrase: str) -> bytes:
    """环境口令强派生：PBKDF2-HMAC-SHA256 600k 轮 + 域盐（OWASP 2023 口径）。"""
    return hashlib.pbkdf2_hmac(
        "sha256", passphrase.encode("utf-8"), _ENV_KDF_SALT,
        _ENV_KDF_ITERATIONS, dklen=32,
    )


#: API Key 长度上限。真实 Key 远短于此；上限只用来把"整段粘贴错内容"挡在
#: 入库/拼头之前，而不是当作安全边界。
MAX_API_KEY_LENGTH = 4096


class ApiKeyFormatError(ValueError):
    """Key 文本形态不合法（夹空格/换行/超长）；消息可直接展示给用户。"""


def normalize_api_key(raw: Any) -> Optional[str]:
    """统一 Key 的文本形态：去首尾空白，并拒绝夹带空白/换行的 Key。

    为什么必须在写库、拼 ``Authorization``、测试连接**三处同源**处理：
    带首尾空格的 Key 会让 ``requests`` 直接抛
    ``Illegal header value b'Bearer   sk-...'``，请求根本没发出去，
    用户却以为"Key 填错了"。

    ``str.strip()`` 覆盖全角空格（U+3000）、制表符与 ``\\r\\n``；中间残留的
    空白/控制字符无法安全猜测，直接拒绝并给出可行动提示，避免把坏 Key
    拼进请求头。
    """
    if raw is None:
        return None
    if not isinstance(raw, str):
        raise ApiKeyFormatError("API Key 形态不对：请只复制 Key 本身的文本。")
    text = raw.strip()
    if not text:
        return None
    if len(text) > MAX_API_KEY_LENGTH:
        raise ApiKeyFormatError(
            f"API Key 过长（{len(text)} 字符，上限 {MAX_API_KEY_LENGTH}），"
            "看起来粘贴了多余内容，请只复制 Key 本身。"
        )
    if any(ch.isspace() or ord(ch) < 32 or ord(ch) == 127 for ch in text):
        raise ApiKeyFormatError(
            "API Key 中间出现了空格、换行或不可见字符：请重新复制 Key，"
            "不要把换行和空格带进来。"
        )
    return text


def _row_owner(row: sqlite3.Row) -> str:
    """安全读取归属列：旧库/测试手工表可能还没有这一列。"""
    try:
        from src.common.principal_names import normalize_principal
        return normalize_principal(row["owner_principal"])
    except (IndexError, KeyError):
        return ""


def _row_verified(row: sqlite3.Row) -> Optional[str]:
    """最近一次「测试连接」通过的时间；NULL/缺列都表示"没测通"。"""
    try:
        value = row["last_verified_at"]
    except (IndexError, KeyError):
        return None
    return str(value) if value else None


def _clean_id(value: Any) -> Optional[str]:
    """Caller/stored model id: bounded label or None, never repr."""
    from src.common.catalog_value import label_or_none

    return label_or_none(value, 64)


def _visible(owner: str, visible_to: Optional[Sequence[str]], allow_unowned: bool) -> bool:
    """Key 可见性：``visible_to=None`` 表示进程内部调用，不设限。

    Shape judgement via src.common.catalog_value (catalog-check
    20261226): a bare string is one principal, never substring /
    character matching; only real True allows unowned.
    """
    if visible_to is None:
        return True
    from src.common.catalog_value import (
        enabled_or_false,
        principals_or_empty,
    )

    if not owner:
        # 空归属 = 账号体系上线前创建，归根账号所有；只有根视角可见。
        return enabled_or_false(allow_unowned)
    return owner in principals_or_empty(visible_to)


def _usable(
    owner: str,
    visible_to: Optional[Sequence[str]],
    allow_unowned: bool,
    allow_owners: Optional[Sequence[str]],
) -> bool:
    """Key **可用性**：在可见的基础上，再要求归属一致（Key 不共用）。

    ``allow_owners`` 是 ``AccountKeyScope.allow_owners`` 的原样传入：根账号包含自己、
    空归属历史模型；成员只有自己。``None`` 表示不追加收窄
    （进程内部 / 旧调用方）。旧的“共享授权”口径已彻底移除
    （Hughes 2026-11-14 亲口定，2026-11-15 清掉开关）：没有任何授权能
    让一个账号用上别人的 Key。
    """
    if not _visible(owner, visible_to, allow_unowned):
        return False
    if allow_owners is None:
        return True
    from src.common.catalog_value import (
        enabled_or_false,
        principals_or_empty,
    )

    if not owner:
        return enabled_or_false(allow_unowned)
    return owner in principals_or_empty(allow_owners)


class ModelConfigStore:
    """模型配置的 SQLite 存储（单文件、线程安全、缺失时零配置）。"""

    def __init__(self, db_path: Optional[str] = None, key_path: Optional[str] = None,
                 vault: Any = None) -> None:
        # B23 主表合并：默认落 Model Hub DB（与 catalogue / custom
        # presets / key_limits 同库）；旧 model_registry.sqlite3 只作
        # 一次性迁移源。显式 db_path / JARVIS_MODEL_CONFIG_DB 为覆盖
        # 落点（测试/验收隔离），覆盖时不迁旧库，除非
        # JARVIS_MODEL_CONFIG_LEGACY_DB 明示迁移源。
        explicit = db_path or os.environ.get(
            MODEL_CONFIG_DB_ENV, "").strip() or None
        legacy_env = os.environ.get(
            MODEL_CONFIG_LEGACY_DB_ENV, "").strip() or None
        if explicit:
            self._db_path = str(explicit)
            self._legacy_db_path: Optional[str] = legacy_env
        else:
            from src.model_hub.store import default_db_path

            self._db_path = str(default_db_path())
            self._legacy_db_path = legacy_env or resolve_store_path(
                "model_registry.sqlite3", DEFAULT_DB_PATH)
        self._key_path = str(
            key_path
            or resolve_store_path(
                "model_config.key",
                DEFAULT_KEY_PATH,
                env_var=MODEL_CONFIG_KEY_FILE_ENV,
            )
        )
        self._lock = threading.RLock()
        self._conn: Optional[sqlite3.Connection] = None
        self._cipher: Any = None
        # B23 凭证列删除门：凭证材料唯一存 vault（secret_store），
        # 表内只留 credential_ref；旧 api_key_enc 列迁移验证后真删。
        self._vault = vault
        # 自建 vault 绑定创建时的数据目录；目录切换后须重解析，
        # 否则凭据读写落到旧实例的保险库。注入的 vault 不动。
        self._vault_owned = vault is None
        self._vault_env_sig: Optional[tuple] = None

    # ------------------------------------------------------------------ #
    # 连接与加密
    # ------------------------------------------------------------------ #
    def _connect(self) -> sqlite3.Connection:
        with self._lock:
            if self._conn is None:
                try:
                    parent = os.path.dirname(os.path.abspath(self._db_path))
                    os.makedirs(parent, exist_ok=True)
                    conn = connect_sqlite(str(self._db_path), check_same_thread=False, timeout=5.0)
                    conn.row_factory = sqlite3.Row
                    apply_no_mmap(conn)  # charter decision 2: never WAL (-shm mmap + quota = SIGBUS)
                    conn.execute("PRAGMA synchronous=NORMAL")
                    # 删除 Key 时把被释放的页就地覆写为零：否则 DELETE 只标记
                    # 空闲，密文仍留在库文件里，拿到密钥文件即可离线解开。
                    conn.execute("PRAGMA secure_delete=ON")
                    conn.executescript(_SCHEMA)
                    # 先迁旧独立注册表（行+meta），再跑本库 schema
                    # 迁移：timeout 地板等标记以迁入的 meta 为准。
                    self._migrate_legacy_registry(conn)
                    self._migrate_schema(conn)
                    conn.commit()
                except (sqlite3.Error, OSError) as exc:
                    raise ModelConfigError(
                        self._storage_status,
                        f"无法打开模型配置库 {self._db_path}：{exc}。"
                        "磁盘可能已满、数据目录只读，或文件被其它程序独占；"
                        "为避免写坏已有配置，本次操作已拒绝。",
                    ) from exc
                self._conn = conn
            return self._conn

    #: 存储不可写（磁盘满/只读/被占用）时对外的状态码与文案前缀。
    _storage_status = 503

    def _storage_error(self, exc: Exception) -> ModelConfigError:
        return ModelConfigError(
            self._storage_status,
            f"无法写入模型配置（磁盘可能已满、数据目录只读或文件被占用）：{exc}。"
            "已有配置保持不变。",
        )

    #: 主表非凭证列（迁移/备份同口径；凭证材料只在 vault）。
    _CONFIG_COLUMNS = (
        "id", "name", "provider", "model", "base_url", "credential_ref",
        "owner_principal", "timeout", "is_default", "enabled",
        "last_verified_at", "created_at", "updated_at",
    )

    def _store_exists(self) -> bool:
        """本库或待迁旧库任一存在即视为有配置（触发连接与迁移）。"""
        if Path(self._db_path).exists():
            return True
        return bool(self._legacy_db_path
                    and Path(self._legacy_db_path).exists())

    def _migrate_legacy_registry(self, conn: sqlite3.Connection) -> None:
        """旧独立 ``model_registry.sqlite3`` 一次性迁入 Hub DB（B23）。

        顺序：旧库先补列 + ``api_key_enc`` 逐行迁 vault（解不开的
        行密文原样保留在旧表）→ 非凭证行 ``INSERT OR IGNORE`` 入
        Hub（Hub 已有行不覆盖；仅补同步此前被拦的
        ``credential_ref``）→ meta 标记迁入 → 全部行确认在 Hub 且
        无残留密文时 DROP 旧两表（文件保留）。同名冲突/密文被拦
        时旧表保留、下次打开重试，绝不假删、绝不把密文写进 Hub。
        旧库缺失/损坏只记日志不带崩模型面（与 key_limits 同口径）。
        """
        legacy = self._legacy_db_path
        if not legacy or not os.path.isfile(legacy):
            return
        if os.path.abspath(legacy) == os.path.abspath(self._db_path):
            return
        try:
            src = connect_sqlite(str(legacy), check_same_thread=False, timeout=5.0)
        except sqlite3.Error:
            logger.warning("legacy model registry %s unreadable", legacy,
                           exc_info=True)
            return
        src.row_factory = sqlite3.Row
        try:
            src.execute("PRAGMA secure_delete=ON")
            tables = {r[0] for r in src.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}
            if "ai_model_configs" not in tables:
                return
            columns = {r[1] for r in src.execute(
                "PRAGMA table_info(ai_model_configs)")}
            for col, ddl in (
                ("credential_ref", "TEXT"),
                ("owner_principal", "TEXT NOT NULL DEFAULT ''"),
                ("last_verified_at", "TEXT"),
            ):
                if col not in columns:
                    src.execute(
                        f"ALTER TABLE ai_model_configs ADD COLUMN {col} {ddl}")
                    columns.add(col)
            src.commit()
            if "api_key_enc" in columns:
                # 凭证先入 vault；全迁完该列在旧库内被 DROP，
                # 被拦行保留列与密文（护凭证）。
                self._migrate_credential_column(src)
                columns = {r[1] for r in src.execute(
                    "PRAGMA table_info(ai_model_configs)")}
            rows = src.execute(
                f"SELECT {', '.join(self._CONFIG_COLUMNS)} "
                "FROM ai_model_configs").fetchall()
            cols = ", ".join(self._CONFIG_COLUMNS)
            marks = ", ".join("?" * len(self._CONFIG_COLUMNS))
            for row in rows:
                conn.execute(
                    f"INSERT OR IGNORE INTO ai_model_configs ({cols}) "
                    f"VALUES ({marks})",
                    tuple(row[c] for c in self._CONFIG_COLUMNS))
                if row["credential_ref"]:
                    # 此前被拦、此次凭证已迁入 vault 的行：只补
                    # credential_ref，不覆盖 Hub 侧后续编辑。
                    conn.execute(
                        "UPDATE ai_model_configs SET credential_ref = ? "
                        "WHERE id = ? AND credential_ref IS NULL",
                        (row["credential_ref"], row["id"]))
            if "ai_model_config_meta" in tables:
                for key, value in src.execute(
                        "SELECT key, value FROM ai_model_config_meta"):
                    conn.execute(
                        "INSERT OR IGNORE INTO ai_model_config_meta "
                        "(key, value) VALUES (?, ?)", (key, value))
            conn.commit()
            present = {r[0] for r in conn.execute(
                "SELECT id FROM ai_model_configs")}
            missing = [r["id"] for r in rows if r["id"] not in present]
            blocked = 0
            if "api_key_enc" in columns:
                blocked = src.execute(
                    "SELECT COUNT(*) FROM ai_model_configs "
                    "WHERE api_key_enc IS NOT NULL AND api_key_enc != ''"
                ).fetchone()[0]
            if missing or blocked:
                logger.warning(
                    "legacy model registry retained (%d row(s) not in "
                    "Hub, %d credential(s) blocked); will retry on "
                    "next open", len(missing), blocked)
                return
            src.execute("DROP TABLE IF EXISTS ai_model_configs")
            src.execute("DROP TABLE IF EXISTS ai_model_config_meta")
            src.commit()
            src.execute("VACUUM")
            logger.info(
                "legacy model registry migrated into Hub DB (%d row(s)); "
                "legacy tables dropped", len(rows))
        except sqlite3.Error:
            logger.warning("legacy model registry %s migration failed",
                           legacy, exc_info=True)
            conn.rollback()
        finally:
            src.close()

    def _migrate_schema(self, conn: sqlite3.Connection) -> None:
        """就地补列（幂等）：旧库没有 ``owner_principal`` 时加上，不重建表。

        用 ``ADD COLUMN ... DEFAULT ''`` 而不是回填：空归属表示"迁移前创建"，
        由可见性规则把它归给根账号，因此不会把历史模型划给错误的账号。
        """
        columns = {row[1] for row in conn.execute("PRAGMA table_info(ai_model_configs)")}
        if "credential_ref" not in columns:
            conn.execute(
                "ALTER TABLE ai_model_configs ADD COLUMN credential_ref TEXT"
            )
            columns.add("credential_ref")
        if "owner_principal" not in columns:
            conn.execute(
                "ALTER TABLE ai_model_configs "
                "ADD COLUMN owner_principal TEXT NOT NULL DEFAULT ''"
            )
        # 老库补"是否测通"：默认 NULL（没测过），于是升级后既有的默认模型
        # 不会被误当作"已验证"，用户点一次「测试连接」即可解锁。
        if "last_verified_at" not in columns:
            conn.execute(
                "ALTER TABLE ai_model_configs ADD COLUMN last_verified_at TEXT"
            )
        # 30 秒是旧版本的默认生成读超时，会把本地模型冷启动（实测约 36 秒）
        # 判成超时。只迁移**恰好等于旧默认值**的行，且只做一次：用户之后
        # 显式改回 30 秒（或任何更短的值）不会再被覆盖。
        #
        # 改值与写迁移标记必须原子：中途失败（磁盘满/只读）时若改值已提交而
        # 标记没写，下次启动会再改一次；反过来标记先落而改值失败，则旧库永远
        # 停在 30 秒。放进同一个事务，失败即整体回滚，下次还能重试。
        migrated = conn.execute(
            "SELECT value FROM ai_model_config_meta WHERE key = ?",
            ("timeout_floor_120",),
        ).fetchone()
        if migrated is None:
            with conn:
                conn.execute(
                    "UPDATE ai_model_configs SET timeout = 120.0 WHERE timeout = 30.0"
                )
                conn.execute(
                    "INSERT OR REPLACE INTO ai_model_config_meta (key, value) "
                    "VALUES (?, ?)",
                    ("timeout_floor_120", "1"),
                )

        # B23 凭证列删除门：旧 api_key_enc 逐行解密 -> vault 落盘 ->
        # 读回校验一致 -> 清列值；全部行迁完才 DROP COLUMN。任一行
        # 解不开/vault 不可用：列与密文原样保留（护凭证不删数据），
        # 状态面 needs_reentry，用户重填后下次打开再迁。
        if "api_key_enc" in columns:
            self._migrate_credential_column(conn)

    # ------------------------------------------------------------------ #
    # 凭证材料（vault 唯一存储，表内只留引用）
    # ------------------------------------------------------------------ #
    @staticmethod
    def _ref_for(model_id: str) -> str:
        return f"model/{model_id}"

    def _vault_store(self) -> Any:
        if getattr(self, "_vault_owned", False):
            sig = (
                os.environ.get("JARVIS_SECRET_STORE_DIR", ""),
                os.environ.get("JARVIS_DATA_DIR", ""),
            )
            if self._vault is not None \
                    and getattr(self, "_vault_env_sig", None) != sig:
                self._vault = None
            if self._vault is None:
                from src.security.secret_store import (
                    LocalEncryptedSecretStore, resolve_secret_store_dir)
                self._vault = LocalEncryptedSecretStore(
                    resolve_secret_store_dir())
                self._vault_env_sig = sig
        elif self._vault is None:
            from src.security.secret_store import (
                LocalEncryptedSecretStore, resolve_secret_store_dir)
            self._vault = LocalEncryptedSecretStore(
                resolve_secret_store_dir())
        return self._vault

    def _store_credential(self, model_id: str, plain: str) -> str:
        ref = self._ref_for(model_id)
        vault = self._vault_store()
        vault.set(ref, plain)
        if vault.get(ref) != plain:
            raise ModelConfigError(
                503, "凭证写入保险库后校验不一致，已拒绝保存。")
        return ref

    @staticmethod
    def _col(row: Any, name: str) -> Any:
        try:
            return row[name]
        except (IndexError, KeyError, TypeError):
            return None

    def _read_credential(self, row: Any) -> Optional[str]:
        ref = self._col(row, "credential_ref")
        if ref:
            plain = self._vault_store().get(str(ref))
            if not plain:
                raise ModelConfigError(
                    409,
                    "该模型已保存的凭据在保险库中缺失（常见于更换机器、"
                    "恢复旧数据后保险库不匹配）。请重新填写该模型的 "
                    "API Key；模型配置本身会保留，不会被清空。",
                    code=NEEDS_REENTRY_CODE,
                )
            return plain
        legacy = self._col(row, "api_key_enc")
        if legacy:
            return self._decrypt_secret(str(row["id"]), legacy)
        return None

    def _has_credential(self, row: Any) -> bool:
        return bool(self._col(row, "credential_ref")
                    or self._col(row, "api_key_enc"))

    def _migrate_credential_column(self, conn: sqlite3.Connection) -> None:
        rows = conn.execute(
            "SELECT id, api_key_enc, credential_ref FROM ai_model_configs "
            "WHERE api_key_enc IS NOT NULL AND api_key_enc != ''"
        ).fetchall()
        blocked = 0
        for row in rows:
            model_id = str(row["id"])
            try:
                plain = self._decrypt_secret(model_id, row["api_key_enc"])
                if not plain:
                    raise ModelConfigError(409, "empty legacy credential")
                ref = self._store_credential(model_id, plain)
            except Exception as exc:  # noqa: BLE001 - 门：迁不了不删
                blocked += 1
                logger.warning(
                    "model config %s credential migration blocked (%s); "
                    "legacy column retained, credential preserved",
                    model_id, type(exc).__name__)
                continue
            conn.execute(
                "UPDATE ai_model_configs SET credential_ref = ?, "
                "api_key_enc = NULL WHERE id = ?", (ref, model_id))
        conn.commit()
        if blocked:
            return
        remaining = conn.execute(
            "SELECT COUNT(*) AS n FROM ai_model_configs "
            "WHERE api_key_enc IS NOT NULL AND api_key_enc != ''"
        ).fetchone()["n"]
        if remaining == 0:
            conn.execute(
                "ALTER TABLE ai_model_configs DROP COLUMN api_key_enc")
            conn.commit()
            logger.info(
                "legacy api_key_enc column dropped after vault migration")

    def _maybe_drop_legacy_column(self, conn: sqlite3.Connection) -> None:
        columns = {r[1] for r in conn.execute(
            "PRAGMA table_info(ai_model_configs)")}
        if "api_key_enc" in columns:
            self._migrate_credential_column(conn)

    def _db_has_encrypted_rows(self) -> bool:
        """库里是否还有密文行（密钥文件缺失时据此给出"旧 Key 会失效"的告警）。

        用独立只读连接，避免 ``_connect()`` 的建表/迁移副作用；库不存在或暂时
        读不了时按"没有"处理，让正常的新装流程仍能生成密钥。
        """
        # 本库与待迁旧库都查：被拦的旧密文仍在旧表里。
        for candidate in (self._db_path, self._legacy_db_path):
            if candidate and Path(candidate).exists() and \
                    self._file_has_encrypted_rows(Path(candidate)):
                return True
        return False

    @staticmethod
    def _file_has_encrypted_rows(db_path: Path) -> bool:
        try:
            # 只读查询：库文件已存在时 connect 不会新建库；不执行任何 DDL/DML。
            conn = connect_sqlite(str(db_path), timeout=2)
            try:
                cols = {r[1] for r in conn.execute(
                    "PRAGMA table_info(ai_model_configs)")}
                if "api_key_enc" not in cols:
                    return False
                row = conn.execute(
                    "SELECT 1 FROM ai_model_configs "
                    "WHERE api_key_enc IS NOT NULL AND api_key_enc != '' LIMIT 1"
                ).fetchone()
            finally:
                conn.close()
            return row is not None
        except sqlite3.Error:
            return False

    @staticmethod
    def _interpret_legacy_key(raw: bytes) -> tuple[bytes, str]:
        """解析历史（无版本头）密钥文件，返回 ``(32 字节密钥, 形态标签)``。

        这里的判定顺序是**升级前真实行为**的确定性复刻，不再靠"长度猜"：

        * 恰好 32 字节 → 原样当密钥（首尾空白也是密钥的一部分）；
        * 32 字节 + 行尾换行 → 去掉换行当密钥；
        * 其余（包括 33 字节、文本口令）→ 按历史兼容当作口令 SHA-256 派生。

        33 字节文件曾经落进"当口令"分支；把这条语义固化成显式标签后，
        迁移到新格式仍能解开旧密文。解析结果长度为 32，调用方再做校验。
        """
        if len(raw) == 32:
            return raw, "legacy-raw-32"
        trimmed = raw.rstrip(b"\r\n")
        if len(trimmed) == 32:
            return trimmed, "legacy-raw-32-newline"
        return _derive_key(raw.strip().decode("utf-8", "ignore")), "legacy-passphrase"

    def _migrate_legacy_key_file(self, path: Path, key: bytes, label: str) -> bool:
        """把旧形态密钥文件原子替换为带版本头的机器绑定形态。

        失败只告警并返回 ``False``，调用方继续用内存里的旧密钥完成本次启动；
        绝不因为迁移失败把用户挡在门外，也绝不覆盖原文件。
        """
        tmp: Optional[Path] = None
        try:
            payload = wrap_machine_bound(key, purpose=KEY_DPAPI_PURPOSE)
            check, _mode = unwrap_machine_bound(
                payload, purpose=KEY_DPAPI_PURPOSE
            )
            if check != key:
                raise ValueError("roundtrip mismatch")
            tmp = path.with_name(
                f".{path.name}.migrate-{os.getpid()}-{os.urandom(4).hex()}.tmp"
            )
            fd = os.open(
                str(tmp), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600
            )
            try:
                os.write(fd, payload)
                os.fsync(fd)
            finally:
                os.close(fd)
            if not tighten_current_user_only(tmp):
                raise PermissionError("could not tighten ACL on migration temp file")
            os.replace(tmp, path)
            tmp = None
            logger.info(
                "模型主密钥文件已从旧格式（%s）迁移为 DPAPI 机器绑定格式：%s",
                label,
                path,
            )
            return True
        except Exception as exc:  # noqa: BLE001 - 迁移失败不得阻断启动
            logger.warning(
                "模型主密钥文件自动迁移失败（%s）：%s；"
                "本次继续使用旧密钥运行，原文件未被覆盖。"
                "下次启动会再次尝试；若持续失败请检查数据目录权限。",
                path,
                exc,
            )
            if tmp is not None:
                try:
                    secure_delete_file(tmp)
                except Exception:  # noqa: BLE001
                    pass
            return False

    def _read_key_file(self, path: Path) -> bytes:
        """读取密钥文件：新格式解封 / 旧格式迁移。"""
        try:
            from src.common.atomic_write import read_bounded_bytes

            raw = read_bounded_bytes(path, 1024 * 1024)
        except OSError as exc:
            raise ModelConfigError(
                503,
                "无法读取模型密钥文件，已保存的凭据无法解密。"
                "请检查数据目录权限，或从备份恢复该密钥文件后重启。"
                f"（{path.name}）",
            ) from exc

        if is_machine_bound_payload(raw):
            try:
                key, mode = unwrap_machine_bound(
                    raw, purpose=KEY_DPAPI_PURPOSE
                )
            except MachineBoundKeyError as exc:
                # 换机/换 Windows 用户/密文损坏：给中文提示，不暴露底层异常，
                # 也绝不生成新密钥把旧密文彻底废掉。
                logger.error(
                    "模型主密钥无法在本机解封（reason=%s），已拒绝自动重新生成：%s",
                    exc.reason,
                    path,
                )
                raise ModelConfigError(503, str(exc)) from None
            if len(key) != 32:
                raise ModelConfigError(
                    503,
                    "模型密钥文件格式不正确（解出的密钥不是 32 字节），"
                    "请用账号备份包恢复，或在确认放弃旧 Key 后重新生成。",
                )
            if mode == "raw" and os.name == "nt":
                logger.warning(
                    "模型密钥文件是 RAW 降级格式（未经 DPAPI 包裹），"
                    "拷到其它机器仍可解密：%s",
                    path,
                )
            return key

        key, label = self._interpret_legacy_key(raw)
        if len(key) != 32:
            raise ModelConfigError(
                503,
                "模型密钥文件内容不合法（无法得到 32 字节密钥），"
                "请用账号备份包恢复，或删除该文件后重新生成。",
            )
        self._migrate_legacy_key_file(path, key, label)
        return key

    def _encryption_key(self) -> bytes:
        """解析/生成 32 字节主密钥；无法获得密钥时抛 ``ModelConfigError``。

        落盘形态用**显式版本头**区分，不再靠长度猜：

        * ``JARVIS-DPAPI-1:`` + DPAPI(CurrentUser) 密文 —— Windows 正式形态；
        * ``JARVIS-RAW-1:`` + 原文 —— 仅非 Windows 开发/CI 的显式降级；
        * 无版本头 —— 升级前的历史形态，读取时自动迁移（失败不阻断启动）。

        历史形态的语义固定为：32 字节原样使用；32 字节 + 换行去换行；
        其它（含 33 字节）当口令派生。这样旧密文在迁移后仍能解开。
        """
        configured = os.environ.get(MODEL_CONFIG_KEY_ENV)
        if configured:
            return _derive_env_key(configured)
        path = Path(self._key_path)
        if path.exists():
            # 老安装留下的密钥文件也要补收紧：Windows 的 0600 只是只读位，
            # 真正生效的是显式 DACL。失败只告警，不阻断已有密文的读取。
            if not tighten_current_user_only(path):
                logger.warning(
                    "模型密钥文件 ACL 未能收紧为仅当前用户：%s（建议手工修复）",
                    path,
                )
            return self._read_key_file(path)
        if self._db_has_encrypted_rows():
            # 文件已经不在磁盘上了：这里生成新密钥不会覆盖任何旧密钥文件
            # （旧密文本就已经解不开），但必须大声说明后果，不能静默。
            logger.warning(
                "模型主密钥文件缺失但模型中仍有加密配置，将生成新的本机密钥；"
                "旧模型 Key 需要重新填写。\n%s",
                _MODEL_KEY_MISSING_TEXT,
            )
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            key = os.urandom(32)
            payload = wrap_machine_bound(key, purpose=KEY_DPAPI_PURPOSE)
            fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            try:
                # 先落盘再收紧：Windows 上 0o600 不改变 DACL，必须显式设置。
                os.write(fd, payload)
                os.fsync(fd)
            finally:
                os.close(fd)
            if not tighten_current_user_only(path):
                # 主密钥可解全部模型凭据，宁可不生成也不能留在他人可读的位置。
                secure_delete_file(path)
                raise ModelConfigError(
                    503,
                    "模型密钥文件无法收紧为仅当前用户可读，已拒绝生成。"
                    "请检查数据目录权限后重试。",
                )
            logger.info("model config encryption key generated at %s", path)
            return key
        except FileExistsError:
            # 并发/竞态：别人已经创建，按新格式重新读取，不覆盖对方。
            return self._read_key_file(path)
        except ModelConfigError:
            raise
        except Exception as exc:  # pragma: no cover - 文件系统故障
            raise ModelConfigError(
                503,
                "无法创建模型密钥文件（缺少加密密钥，拒绝保存明文密钥）："
                f"{type(exc).__name__}",
            ) from exc

    def _get_cipher(self):
        with self._lock:
            if self._cipher is None:
                from src.security.encryption import AesGcmCipher

                self._cipher = AesGcmCipher(self._encryption_key())
            return self._cipher

    def _encrypt_secret(self, model_id: str, secret: str) -> str:
        cipher = self._get_cipher()
        encrypted = cipher.encrypt(
            secret.encode("utf-8"), associated_data=f"ai-model:{model_id}".encode()
        )
        nonce = base64.b64encode(encrypted.nonce).decode()
        body = base64.b64encode(encrypted.ciphertext).decode()
        return f"{_ENC_PREFIX}{nonce}:{body}"

    def _decrypt_secret(self, model_id: str, stored: Optional[str]) -> Optional[str]:
        if not stored:
            return None
        if not stored.startswith(_ENC_PREFIX):
            # 只可能来自手工改库；不猜测、不当作明文使用。
            raise ModelConfigError(
                500, f"模型 {model_id} 的密钥字段格式不合法（拒绝按明文使用）"
            )
        from src.security.encryption import EncryptedData

        payload = stored[len(_ENC_PREFIX):]
        nonce_b64, _, body_b64 = payload.partition(":")
        try:
            nonce = b64_decode(nonce_b64)
            ciphertext = b64_decode(body_b64)
        except Exception as exc:
            raise ModelConfigError(500, f"模型 {model_id} 的密钥密文损坏") from exc
        cipher = self._get_cipher()
        data = EncryptedData(
            ciphertext=ciphertext,
            nonce=nonce,
            algorithm="AES-256-GCM",
            key_id="model-config",
            associated_data=f"ai-model:{model_id}".encode(),
        )
        try:
            return cipher.decrypt(data).decode("utf-8")
        except Exception as exc:  # noqa: BLE001 - InvalidTag/解码失败统一收敛
            # 存量兼容：环境口令旧版裸 SHA-256 派生的密文回退解一次；
            # 新写入已走 PBKDF2 强派生，回退只读不写。
            configured = os.environ.get(MODEL_CONFIG_KEY_ENV)
            if configured:
                from src.security.encryption import AesGcmCipher

                legacy = AesGcmCipher(_derive_key(configured))
                try:
                    return legacy.decrypt(data).decode("utf-8")
                except Exception:
                    pass
            # 典型场景：换机器、恢复旧数据，或数据目录里的密钥文件被替换，
            # 导致密文与完整性密钥不匹配。给用户下一步动作，不抛内部异常。
            raise ModelConfigError(
                409,
                "该模型已保存的凭据无法在当前数据目录解密（常见于更换机器、"
                "恢复旧数据后密钥不匹配）。请重新填写该模型的 API Key；"
                "模型配置本身会保留，不会被清空。",
                code=NEEDS_REENTRY_CODE,
            ) from exc

    # ------------------------------------------------------------------ #
    # 读
    # ------------------------------------------------------------------ #
    def _row_to_public(self, row: sqlite3.Row) -> Dict[str, Any]:
        # Stock-shape judgement (config-check-b 20261226): stored
        # "false"/garbage never reads enabled/default, a stored
        # javascript:/credential base_url never rides to the UI,
        # garbage timeout reads the safe default, containers
        # never repr. Shapes via src.common.catalog_value.
        from src.common.catalog_value import (
            base_url_or_none,
            enabled_or_false,
            label_or_empty,
            timeout_or_none,
        )

        provider = label_or_empty(row["provider"], 64)
        base_url = base_url_or_none(row["base_url"]) or None
        timeout = timeout_or_none(row["timeout"])
        return {
            "id": label_or_empty(row["id"], 64),
            "name": label_or_empty(row["name"], 64),
            "provider": provider,
            "model": label_or_empty(row["model"], 128),
            "base_url": base_url,
            # 真实厂商（由 provider 协议名 + base_url 推断），只供展示/日志。
            "vendor": vendor_for(provider, base_url),
            "owner_principal": _row_owner(row),
            "timeout": timeout if timeout is not None else 120.0,
            "is_default": enabled_or_false(row["is_default"]),
            "enabled": enabled_or_false(row["enabled"]),
            #: 是否通过过「测试连接」：只有 True 才允许显式设为默认。
            "verified": bool(_row_verified(row)),
            "last_verified_at": _row_verified(row),
            "api_key_set": self._has_credential(row),
            # missing: 未填写；ok: 可读；needs_reentry: 材料在但解不开。
            "api_key_status": "missing" if not self._has_credential(row) else "ok",
            "api_key_masked": None,
            "created_at": label_or_empty(row["created_at"], 64),
            "updated_at": label_or_empty(row["updated_at"], 64),
        }

    @staticmethod
    def _masked_from_cipher(
        store: "ModelConfigStore", row: sqlite3.Row
    ) -> tuple[Optional[str], str]:
        """返回 ``(脱敏串, api_key_status)``；解密失败绝不暴露内部错误。"""
        if not store._has_credential(row):
            return None, "missing"
        try:
            plain = store._read_credential(row)
        except Exception as exc:  # noqa: BLE001 - 用户可见面必须保持中性
            logger.warning(
                "model config %s credential cannot be decrypted (%s: %s)",
                row["id"],
                type(exc).__name__,
                exc,
            )
            return NEEDS_REENTRY_TEXT, "needs_reentry"
        return mask_secret(plain), "ok"

    def list_models(
        self,
        *,
        visible_to: Optional[Sequence[str]] = None,
        allow_unowned: bool = False,
    ) -> List[Dict[str, Any]]:
        """列出配置；给定 ``visible_to`` 时只返回该视角可见的 Key 归属。

        默认（``visible_to=None``）与旧行为完全一致，供进程内部与旧调用方使用。
        """
        with self._lock:
            if not self._store_exists():
                return []
            conn = self._connect()
            rows = conn.execute(
                "SELECT * FROM ai_model_configs ORDER BY is_default DESC, created_at ASC"
            ).fetchall()
        out = []
        for row in rows:
            if not _visible(_row_owner(row), visible_to, allow_unowned):
                continue
            item = self._row_to_public(row)
            item["api_key_masked"], item["api_key_status"] = self._masked_from_cipher(
                self, row
            )
            out.append(item)
        return out

    def get_public(self, model_id: str) -> Dict[str, Any]:
        model_id = _clean_id(model_id) or ""
        with self._lock:
            conn = self._connect()
            row = conn.execute(
                "SELECT * FROM ai_model_configs WHERE id = ?", (model_id,)
            ).fetchone()
        if row is None:
            raise ModelConfigError(404, "模型配置不存在")
        item = self._row_to_public(row)
        item["api_key_masked"], item["api_key_status"] = self._masked_from_cipher(self, row)
        return item

    def default_id(
        self,
        *,
        visible_to: Optional[Sequence[str]] = None,
        allow_unowned: bool = False,
    ) -> Optional[str]:
        """当前视角下的默认模型 id。

        受限视角下不能直接返回全局 ``is_default`` 行 —— 那会把别人的 Key 当成
        "默认"用掉。若不可见，退而选择可见范围内最新的启用模型；全都不可见时
        返回 ``None``。
        """
        with self._lock:
            if not self._store_exists():
                return None
            conn = self._connect()
            rows = conn.execute(
                "SELECT * FROM ai_model_configs WHERE enabled = 1 "
                "ORDER BY is_default DESC, updated_at DESC"
            ).fetchall()
        from src.common.catalog_value import enabled_or_false, label_or_empty

        rows.sort(key=lambda r: (enabled_or_false(r["is_default"]),
                                 label_or_empty(r["updated_at"], 64)),
                  reverse=True)
        for row in rows:
            if _visible(_row_owner(row), visible_to, allow_unowned):
                return label_or_empty(row["id"], 64) or None
        return None

    def _limit_block(
        self, config_id: str, model_name: str
    ) -> Optional[Dict[str, Any]]:
        """Key 级限额校验（S3-3 A1）：吊销/超范围/达上限 → 返回拦截原因。

        没有限额行 = 无限制（存量行为不变）。限额存储本身故障时记 warning
        并放行：限额面坏掉不能把全部模型调用一起带走；花费数据仍在账本里，
        恢复后可追溯。
        """
        try:
            from src.ai.key_limits import evaluate_key

            return evaluate_key(config_id, model_name)
        except Exception:  # noqa: BLE001
            logger.warning(
                "key limit evaluation failed for config %s; allowing",
                config_id,
                exc_info=True,
            )
            return None

    def resolve(
        self,
        model_id: Optional[str] = None,
        *,
        visible_to: Optional[Sequence[str]] = None,
        allow_unowned: bool = False,
        allow_owners: Optional[Sequence[str]] = None,
    ) -> Optional[Dict[str, Any]]:
        """解析出可直接构造 provider 的配置（含**解密后**密钥，仅供进程内使用）。

        * ``model_id`` 为空：用当前视角下的默认模型；没有可用模型时返回
          ``None``，调用方回退到 ``.env``（向后兼容）。
        * ``model_id`` 可传配置 id 或名称；找不到返回 ``None``。
        * 给定 ``visible_to`` 且命中**他人 Key** 时一律 403 ``KEY_OWNER_DENIED``。
          绝不静默改用它 Key —— 静默替换就是 Key 冒用。
        * 给定 ``allow_owners`` 时，命中可见但**不属于调用者**的 Key 返回
          403 ``ACCOUNT_KEY_NOT_OWNED``：显式 ``model_id`` 与自动路由
          必须用同一套归属口径（Key 不共用，没有任何授权能打开别人的 Key）。
        禁用（``enabled=0``）的模型不参与解析。
        """
        if model_id is not None:
            model_id = _clean_id(model_id)
            if model_id is None:
                return None
        with self._lock:
            if not self._store_exists():
                return None
            conn = self._connect()
            if model_id:
                row = conn.execute(
                    "SELECT * FROM ai_model_configs WHERE (id = ? OR name = ?) AND enabled = 1",
                    (model_id, model_id),
                ).fetchone()
            else:
                rows = conn.execute(
                    "SELECT * FROM ai_model_configs WHERE enabled = 1 "
                    "ORDER BY is_default DESC, updated_at DESC"
                ).fetchall()
                row = next(
                    (
                        r
                        for r in rows
                        if _usable(
                            _row_owner(r), visible_to, allow_unowned, allow_owners
                        )
                        and self._limit_block(r["id"], r["model"]) is None
                    ),
                    None,
                )
        if row is None:
            return None
        owner = _row_owner(row)
        if not _visible(owner, visible_to, allow_unowned):
            raise ModelConfigError(
                403, "无权使用该模型配置", code="ACCOUNT_KEY_NOT_OWNED"
            )
        if not _usable(owner, visible_to, allow_unowned, allow_owners):
            raise ModelConfigError(
                403,
                "该模型配置属于其他账号，不能使用",
                code="ACCOUNT_KEY_NOT_OWNED",
            )
        if model_id:
            # 显式指定某把 Key 时，限额拦截必须报错而不是静默换 Key
            # （与归属口径一致：静默替换就是冒用/误用）。
            block = self._limit_block(row["id"], row["model"])
            if block is not None:
                raise ModelConfigError(403, block["detail"], code=block["code"])
        public = self._row_to_public(row)
        if (public["provider"] not in SUPPORTED_PROVIDERS
                or not public["model"] or not public["enabled"]):
            return None
        return {
            "id": public["id"],
            "name": public["name"],
            "provider": public["provider"],
            "model": public["model"],
            "base_url": public["base_url"],
            "owner_principal": owner,
            "timeout": public["timeout"],
            "api_key": self._read_credential(row),
        }

    # ------------------------------------------------------------------ #
    # 备份导出 / 导入（密文原样搬运，不在备份里解密）
    # ------------------------------------------------------------------ #
    # B23：备份行不再带凭证列（Key 不随包；材料在 vault）。
    _BACKUP_COLUMNS = (
        "id", "name", "provider", "model", "base_url",
        "owner_principal", "timeout", "is_default", "enabled",
        "created_at", "updated_at",
    )

    def export_encrypted_rows(
        self, owners: Optional[Sequence[str]] = None
    ) -> List[Dict[str, Any]]:
        """导出模型配置行（不带凭证材料）；``owners`` 限定归属。"""
        from src.common.catalog_value import principals_or_empty

        allowed = (principals_or_empty(owners)
                   if owners is not None else None)
        with self._lock:
            rows = self._connect().execute(
                "SELECT * FROM ai_model_configs"
            ).fetchall()
        exported: List[Dict[str, Any]] = []
        for row in rows:
            owner = _row_owner(row)
            if allowed is not None and owner and owner not in allowed:
                continue
            exported.append({key: row[key] for key in self._BACKUP_COLUMNS})
        return exported

    def import_encrypted_rows(self, rows: List[Dict[str, Any]]) -> int:
        """恢复模型配置行；只写密文，不触碰明文。返回成功条数。

        Row judgement (config-check-b 20261226): backup rows pass
        the same write-surface judgement as create/update --
        unsupported provider, javascript:/credential base_url,
        garbage timeout and written "false" flags skip the row
        instead of landing as an enabled default. Extra keys
        (approval_id etc.) never enter the table.
        """
        if not isinstance(rows, (list, tuple)):
            return 0
        from src.common.catalog_value import label_or_none

        written = 0
        with self._lock:
            connection = self._connect()
            for row in rows:
                if not isinstance(row, dict):
                    continue
                model_id = _clean_id(row.get("id"))
                if model_id is None:
                    continue
                try:
                    judged = self._validate(
                        {"name": row.get("name"),
                         "provider": row.get("provider"),
                         "model": row.get("model"),
                         "base_url": row.get("base_url"),
                         "timeout": (120.0 if row.get("timeout") is None
                                     else row.get("timeout")),
                         "enabled": row.get("enabled"),
                         "is_default": row.get("is_default"),
                         "owner_principal": row.get("owner_principal")},
                        require_key=False)
                except ModelConfigError:
                    continue
                enabled = judged.get("enabled", True)
                is_default = bool(judged.get("is_default")) and enabled
                created = label_or_none(row.get("created_at"), 64) or _now_iso()
                updated = label_or_none(row.get("updated_at"), 64) or created
                values = [model_id, judged["name"], judged["provider"],
                          judged["model"], judged["base_url"],
                          judged.get("owner_principal", ""),
                          judged["timeout"], 1 if is_default else 0,
                          1 if enabled else 0, created, updated]
                # 旧包行可能带 api_key_enc：本机能解开才迁入 vault，
                # 解不开降级为"配置保留、Key 待重填"，不阻断其它功能。
                ref = None
                encrypted_key = row.get("api_key_enc")
                if isinstance(encrypted_key, str) and encrypted_key:
                    try:
                        plain = self._decrypt_secret(model_id, encrypted_key)
                        if plain and not is_masked_placeholder(plain):
                            ref = self._store_credential(model_id, plain)
                    except Exception:  # noqa: BLE001 - 解不开＝不是本机密钥
                        ref = None
                columns = list(self._BACKUP_COLUMNS) + ["credential_ref"]
                try:
                    if is_default:
                        connection.execute(
                            "UPDATE ai_model_configs SET is_default = 0")
                    connection.execute(
                        "INSERT OR REPLACE INTO ai_model_configs ("
                        + ", ".join(columns) + ") VALUES ("
                        + ", ".join(["?"] * len(columns)) + ")",
                        [*values, ref],
                    )
                    written += 1
                except sqlite3.Error as exc:
                    logger.warning("could not restore model row %s: %s", model_id, exc)
            connection.commit()
        return written

    def export_key_material(self) -> Optional[bytes]:
        """旧主密钥（仅旧列未迁完时还有意义；凭证已入 vault 后无此材料）。"""
        try:
            if not self._db_has_encrypted_rows():
                return None
            return self._encryption_key()
        except Exception as exc:  # noqa: BLE001
            logger.warning("could not export model key material: %s", exc)
            return None

    def export_plaintext_secrets(
        self, rows: List[Dict[str, Any]]
    ) -> Dict[str, str]:
        """把待导出行的 Key 在本机解密，交给备份包用口令重新封装。

        主密钥不出机：备份包里存的是「口令派生 KEK 包裹的密文」，不是明文
        Key；目标机导入时用同一口令解封，再用**本机**主密钥重新加密，从而
        做到"原来的 Key 还能用"。
        """
        secrets: Dict[str, str] = {}
        if not isinstance(rows, (list, tuple)):
            return secrets
        for row in rows:
            if not isinstance(row, dict):
                continue
            model_id = _clean_id(row.get("id")) or ""
            if not model_id:
                continue
            try:
                plain = self._vault_store().get(self._ref_for(model_id))
                if not plain and isinstance(row.get("api_key_enc"), str):
                    plain = self._decrypt_secret(
                        model_id, row.get("api_key_enc"))
            except Exception as exc:  # noqa: BLE001 - 单行失败不阻断整包
                logger.warning("model config %s credential not portable: %s", model_id, exc)
                continue
            if plain:
                secrets[model_id] = plain
        return secrets

    def import_plaintext_secrets(self, secrets: Any) -> int:
        """用本机主密钥重新加密导入的 Key；返回成功更新条数。

        Masked placeholders / whitespace garbage / unknown ids
        never overwrite or orphan a credential (config-check-b).
        """
        if not isinstance(secrets, dict) or not secrets:
            return 0
        written = 0
        with self._lock:
            connection = self._connect()
            for raw_id, secret in secrets.items():
                model_id = _clean_id(raw_id)
                if model_id is None or is_masked_placeholder(secret):
                    continue
                try:
                    plain = normalize_api_key(secret)
                except ApiKeyFormatError:
                    continue
                if not plain:
                    continue
                exists = connection.execute(
                    "SELECT 1 FROM ai_model_configs WHERE id = ?",
                    (model_id,)).fetchone()
                if exists is None:
                    continue
                try:
                    ref = self._store_credential(model_id, plain)
                    cols = {r[1] for r in connection.execute(
                        "PRAGMA table_info(ai_model_configs)")}
                    clear = ", api_key_enc = NULL" if "api_key_enc" in cols else ""
                    cursor = connection.execute(
                        "UPDATE ai_model_configs SET credential_ref = ?"
                        + clear + " WHERE id = ?",
                        (ref, model_id),
                    )
                    written += int(cursor.rowcount or 0)
                except Exception as exc:  # noqa: BLE001 - 单行失败不阻断整包
                    logger.warning("could not re-encrypt model row %s: %s", model_id, exc)
            connection.commit()
            self._maybe_drop_legacy_column(connection)
        return written

    def import_key_material(self, raw: bytes) -> bool:
        """写回模型主密钥；环境变量已显式配置时不覆盖。

        旧备份包里的 ``key_material`` 是原始 32 字节；落盘时必须立即包成
        本机 DPAPI 形态，避免"恢复完成后磁盘上又出现一把可拷走的裸密钥"。
        """
        if os.environ.get(MODEL_CONFIG_KEY_ENV):
            return False
        if not raw or len(raw) != 32:
            return False
        path = Path(self._key_path)
        if path.exists():
            return True
        # nosemgrep: jarvis-swallow-exception-return-success
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            payload = wrap_machine_bound(bytes(raw), purpose=KEY_DPAPI_PURPOSE)
            fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            try:
                os.write(fd, payload)
                os.fsync(fd)
            finally:
                os.close(fd)
            try:
                os.chmod(str(path), 0o600)
            except OSError:
                pass
            if not tighten_current_user_only(path):
                secure_delete_file(path)
                logger.warning("restored model key material could not be ACL-tightened")
                return False
            return True
        except FileExistsError:
            # 结辩：FileExistsError 来自 O_CREAT|O_EXCL —— 目标已被前次恢复或
            # 并发进程占位，密钥正文已落在目标位置，恢复目标达成（幂等成功），
            # 不是谎报成功；其余异常一律 False 并告警（见下一个分支）。
            return True
        except Exception as exc:  # noqa: BLE001
            logger.warning("could not restore model key material: %s", exc)
            return False

    # ------------------------------------------------------------------ #
    # 写
    # ------------------------------------------------------------------ #
    @staticmethod
    def _validate(payload: Dict[str, Any], *, require_key: bool) -> Dict[str, Any]:
        """Write-surface shape judgement (catalog-check-b 20261226).

        Shapes via src.common.catalog_value: containers are never
        str()-ified into repr names, a written "false" never enables
        or claims default, base_url must be a real http(s) URL with
        a host and no embedded credentials. Returns judged values;
        callers write only those.
        """
        from src.common.catalog_value import (
            base_url_or_none,
            flag_or_none,
            label_or_none,
            timeout_or_none,
        )

        if not isinstance(payload, dict):
            raise ModelConfigError(400, "模型配置必须是对象")
        provider_raw = payload.get("provider")
        provider = (provider_raw.strip().lower()
                    if isinstance(provider_raw, str) else "")
        if provider not in SUPPORTED_PROVIDERS:
            raise ModelConfigError(
                400,
                f"不支持的服务商类型：{provider or '(空)'}；"
                f"可选：{', '.join(SUPPORTED_PROVIDERS)}",
            )
        name = label_or_none(payload.get("name"), 64)
        if name is None:
            raise ModelConfigError(400, "名称不能为空、最长 64 个字符且不能含控制字符")
        model = label_or_none(payload.get("model"), 128)
        if model is None:
            raise ModelConfigError(400, "模型名不能为空、最长 128 个字符且不能含控制字符")
        base_url = base_url_or_none(payload.get("base_url"))
        if base_url is None:
            raise ModelConfigError(
                400, "base_url 必须是带主机名的 http:// 或 https:// 地址，且不能内嵌账号密码")
        timeout = timeout_or_none(payload.get("timeout", 120.0))
        if timeout is None:
            raise ModelConfigError(400, "timeout 必须是 1–600 秒之间的数字")
        judged: Dict[str, Any] = {
            "name": name, "provider": provider, "model": model,
            "base_url": base_url or None, "timeout": timeout,
        }
        for flag in ("enabled", "is_default"):
            if flag in payload and payload[flag] is not None:
                value = flag_or_none(payload[flag])
                if value is None:
                    raise ModelConfigError(400, f"{flag} 必须是 true 或 false")
                judged[flag] = value
        if "owner_principal" in payload and payload["owner_principal"] is not None:
            # principal-check-f: owner is a principal, not a label --
            # human: spellings fold, role: reserved names refused.
            from src.common.principal_names import principal_or_none
            raw_owner = payload["owner_principal"]
            if isinstance(raw_owner, str) and not raw_owner.strip():
                judged["owner_principal"] = ""
            else:
                owner = principal_or_none(raw_owner)
                if owner is None:
                    raise ModelConfigError(400, "归属账号格式不正确")
                judged["owner_principal"] = owner
        # Key 形态在此统一收口：写库、拼 Authorization、测试连接都从这里过，
        # 避免"入库时带空格 → 请求头非法 → 用户以为 Key 填错"。
        raw_key = payload.get("api_key")
        if raw_key is not None and not is_masked_placeholder(raw_key):
            try:
                normalize_api_key(raw_key)
            except ApiKeyFormatError as exc:
                raise ModelConfigError(400, str(exc)) from exc
        return judged

    def create(
        self,
        payload: Dict[str, Any],
        actor: str,
        *,
        owner_principal: Optional[str] = None,
    ) -> Dict[str, Any]:
        judged = self._validate(payload, require_key=False)
        import uuid as _uuid

        model_id = _uuid.uuid4().hex[:12]
        # 生成的 id 必须能过读侧同一判定（_clean_id）：12 位 hex
        # 约 0.035% 抽中「0 开头纯数字」的电话形（如
        # 090998315768），label 判定按 PII 拒绝，行已落库却
        # get/update/delete 全 404、名字被永久占用（CI
        # 53218272052 shard15）。抽中就重抽，不落不可达行。
        while _clean_id(model_id) is None:
            model_id = _uuid.uuid4().hex[:12]
        now = _now_iso()
        if owner_principal is not None:
            from src.common.principal_names import principal_or_none

            if isinstance(owner_principal, str) \
                    and not owner_principal.strip():
                owner = ""
            else:
                owner = principal_or_none(owner_principal)
                if owner is None:
                    raise ModelConfigError(400, "归属账号格式不正确")
        else:
            owner = judged.get("owner_principal", "")
        if judged.get("is_default"):
            # 新建模型还没经过「测试连接」，不能直接占默认位；否则界面上写着
            # "默认"，实际一调用就失败。先保存、测通，再设为默认。
            raise ModelConfigError(
                409,
                "新建的模型还没有测试通过，不能直接设为默认："
                "请先保存，点「测试连接」通过后再设为默认。",
            )
        with self._lock:
            conn = self._connect()
            if conn.execute(
                    "SELECT 1 FROM ai_model_configs WHERE name = ?",
                    (judged["name"],)).fetchone():
                raise ModelConfigError(409, "同名的模型配置已存在")
            has_default = conn.execute(
                "SELECT 1 FROM ai_model_configs WHERE is_default = 1 AND enabled = 1 LIMIT 1"
            ).fetchone()
            # A disabled first model must not occupy the default slot.
            is_default = 0 if (has_default
                               or not judged.get("enabled", True)) else 1
            credential_ref = None
            raw_key = normalize_api_key(payload.get("api_key"))
            if raw_key and not is_masked_placeholder(raw_key):
                credential_ref = self._store_credential(model_id, raw_key)
            if is_default:
                conn.execute("UPDATE ai_model_configs SET is_default = 0")
            try:
                conn.execute(
                    "INSERT INTO ai_model_configs (id, name, provider, model, base_url, "
                    "credential_ref, owner_principal, timeout, is_default, enabled, "
                    "created_at, updated_at) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        model_id,
                        judged["name"],
                        judged["provider"],
                        judged["model"],
                        judged["base_url"],
                        credential_ref,
                        owner,
                        judged["timeout"],
                        is_default,
                        1 if judged.get("enabled", True) else 0,
                        now,
                        now,
                    ),
                )
                conn.commit()
            except sqlite3.IntegrityError as exc:
                conn.rollback()
                if credential_ref:
                    try:
                        self._vault_store().delete(credential_ref)
                    except Exception:  # noqa: BLE001
                        pass
                raise ModelConfigError(409, "同名的模型配置已存在") from exc
            except sqlite3.OperationalError as exc:
                conn.rollback()
                if credential_ref:
                    try:
                        self._vault_store().delete(credential_ref)
                    except Exception:  # noqa: BLE001
                        pass
                raise self._storage_error(exc) from exc
        self._audit("ai.model_config.create", actor, model_id, {**payload, "owner": owner})
        return self.get_public(model_id)

    def update(self, model_id: str, payload: Dict[str, Any], actor: str) -> Dict[str, Any]:
        # 读-改-写必须在同一把锁内完成：两个窗口同时改同一个模型的不同字段时，
        # 若在读与写之间插入另一次更新，后写者会把先写者的字段整行覆盖回去
        # （典型 lost update）。这里把读取挪进锁内，SQLite 层也只有一个写者。
        if not isinstance(payload, dict):
            raise ModelConfigError(400, "模型配置必须是对象")
        with self._lock:
            current = self.get_public(model_id)
            merged = {
                "name": payload.get("name", current["name"]),
                "provider": payload.get("provider", current["provider"]),
                "model": payload.get("model", current["model"]),
                "base_url": payload.get("base_url", current["base_url"]),
                "timeout": payload.get("timeout", current["timeout"]),
                "api_key": payload.get("api_key"),
                "enabled": payload.get("enabled"),
                "is_default": payload.get("is_default"),
                "owner_principal": payload.get("owner_principal"),
            }
            judged = self._validate(merged, require_key=False)
            conn = self._connect()
            now = _now_iso()
            wants_default = judged.get("is_default")
            enabled = judged.get("enabled")
            raw_key = None
            if payload.get("api_key") and not is_masked_placeholder(payload["api_key"]):
                raw_key = normalize_api_key(payload["api_key"])
            # 改了密钥/协议/模型名/地址，之前的"测通"就不再代表这套配置能用了。
            material_change = bool(
                raw_key
                or judged["provider"] != current["provider"]
                or judged["model"] != current["model"]
                or judged["base_url"] != (current["base_url"] or None)
            )
            if wants_default and material_change:
                raise ModelConfigError(
                    409,
                    "这次修改了密钥、模型名或地址，需要重新点「测试连接」通过后"
                    "才能设为默认。",
                )
            if wants_default and not current.get("verified"):
                raise ModelConfigError(
                    409,
                    "该模型还没有测试通过，不能设为默认："
                    "请先点「测试连接」，通过后再设为默认。",
                )
            if conn.execute(
                    "SELECT 1 FROM ai_model_configs "
                    "WHERE name = ? AND id != ?",
                    (judged["name"], model_id)).fetchone():
                raise ModelConfigError(409, "同名的模型配置已存在")
            sets = [
                "name = ?",
                "provider = ?",
                "model = ?",
                "base_url = ?",
                "timeout = ?",
                "updated_at = ?",
            ]
            params: List[Any] = [
                judged["name"],
                judged["provider"],
                judged["model"],
                judged["base_url"],
                judged["timeout"],
                now,
            ]
            if material_change:
                sets.append("last_verified_at = NULL")
            # 只有"用户真的输入了新值"才更新；掩码/占位值一律视为未修改。
            if raw_key:
                params.append(self._store_credential(model_id, raw_key))
                sets.append("credential_ref = ?")
                cols = {r[1] for r in conn.execute(
                    "PRAGMA table_info(ai_model_configs)")}
                if "api_key_enc" in cols:
                    sets.append("api_key_enc = NULL")
            if "owner_principal" in judged:
                params.append(judged["owner_principal"])
                sets.append("owner_principal = ?")
            if enabled is not None:
                params.append(1 if enabled else 0)
                sets.append("enabled = ?")
                if not enabled:
                    params.append(0)
                    sets.append("is_default = ?")
            if wants_default:
                conn.execute(
                    "UPDATE ai_model_configs SET is_default = 0 WHERE id != ?", (model_id,)
                )
                params.append(1)
                sets.append("is_default = ?")
            try:
                conn.execute(
                    f"UPDATE ai_model_configs SET {', '.join(sets)} WHERE id = ?",
                    (*params, model_id),
                )
                conn.commit()
            except sqlite3.IntegrityError as exc:
                conn.rollback()
                raise ModelConfigError(409, "同名的模型配置已存在") from exc
            except sqlite3.OperationalError as exc:
                conn.rollback()
                raise self._storage_error(exc) from exc
            if raw_key:
                self._maybe_drop_legacy_column(conn)
        self._audit("ai.model_config.update", actor, model_id, merged)
        return self.get_public(model_id)

    def delete(self, model_id: str, actor: str) -> Dict[str, Any]:
        self.get_public(model_id)
        with self._lock:
            conn = self._connect()
            row = conn.execute(
                "SELECT is_default FROM ai_model_configs WHERE id = ?", (model_id,)
            ).fetchone()
            try:
                conn.execute("DELETE FROM ai_model_configs WHERE id = ?", (model_id,))
            except sqlite3.OperationalError as exc:
                conn.rollback()
                raise self._storage_error(exc) from exc
            promoted = None
            from src.common.catalog_value import enabled_or_false

            if row and enabled_or_false(row["is_default"]):
                nxt = conn.execute(
                    "SELECT id FROM ai_model_configs WHERE enabled = 1 "
                    "ORDER BY created_at ASC LIMIT 1"
                ).fetchone()
                if nxt:
                    conn.execute(
                        "UPDATE ai_model_configs SET is_default = 1 WHERE id = ?",
                        (nxt["id"],),
                    )
                    promoted = nxt["id"]
            try:
                conn.commit()
            except sqlite3.OperationalError as exc:
                conn.rollback()
                raise self._storage_error(exc) from exc
            try:
                self._vault_store().delete(self._ref_for(model_id))
            except Exception:  # noqa: BLE001 - 行已删，材料清理失败只告警
                logger.warning(
                    "model config %s vault credential cleanup failed",
                    model_id)
            # DELETE journal（charter decision 2）没有 -wal 帧：旧 WAL 帧在开库
            # 时已由 apply_no_mmap checkpoint 并切走模式，secure_delete=ON 覆写
            # 本库释放页即够，无需再截断。
        self._audit("ai.model_config.delete", actor, model_id, {})
        return {"deleted": model_id, "default_id": promoted}

    def set_default(
        self,
        model_id: str,
        actor: str,
        *,
        visible_to: Optional[Sequence[str]] = None,
        allow_unowned: bool = False,
    ) -> Dict[str, Any]:
        current = self.get_public(model_id)
        if visible_to is not None and not _visible(
                current["owner_principal"], visible_to, allow_unowned):
            raise ModelConfigError(
                403, "无权使用该模型配置", code="ACCOUNT_KEY_NOT_OWNED")
        if not current["enabled"]:
            raise ModelConfigError(409, "禁用的模型不能设为默认")
        if not current.get("last_verified_at"):
            # 「设为默认」必须与实际调用一致：没测通的模型一旦成为默认，
            # 界面写着"默认"，聊天却立刻失败，用户会以为系统坏了。
            raise ModelConfigError(
                409,
                "该模型还没有测试通过，不能设为默认："
                "请先点「测试连接」，通过后再设为默认。",
            )
        with self._lock:
            conn = self._connect()
            if visible_to is None:
                conn.execute("UPDATE ai_model_configs SET is_default = 0")
            else:
                # 受限视角只能在自己的可见集合内改默认，绝不重置别人的默认。
                ids = [
                    r["id"]
                    for r in conn.execute("SELECT id, owner_principal FROM ai_model_configs")
                    if _visible(_row_owner(r), visible_to, allow_unowned)
                ]
                if ids:
                    conn.execute(
                        "UPDATE ai_model_configs SET is_default = 0 WHERE id IN "
                        f"({', '.join('?' for _ in ids)})",
                        ids,
                    )
            try:
                conn.execute(
                    "UPDATE ai_model_configs SET is_default = 1, updated_at = ? WHERE id = ?",
                    (_now_iso(), model_id),
                )
                conn.commit()
            except sqlite3.OperationalError as exc:
                conn.rollback()
                raise self._storage_error(exc) from exc
        self._audit("ai.model_config.set_default", actor, model_id, {})
        return self.get_public(model_id)

    def mark_verified(
        self, model_id: str, ok: bool, *, actor: str = "model-probe"
    ) -> None:
        """记录一次「测试连接」结果。

        成功写入时间戳，失败**清空**：之前通过不代表现在还能用（Key 可能刚
        被吊销）。只有带时间戳的模型才允许被设为默认。
        """
        self.get_public(model_id)
        with self._lock:
            conn = self._connect()
            try:
                conn.execute(
                    "UPDATE ai_model_configs SET last_verified_at = ? WHERE id = ?",
                    (_now_iso() if ok is True else None, model_id),
                )
                conn.commit()
            except sqlite3.OperationalError as exc:
                conn.rollback()
                raise self._storage_error(exc) from exc
        self._audit(
            "ai.model_config.probe", actor, model_id, {"ok": ok is True}
        )

    def _audit(self, action: str, actor: str, model_id: str, payload: Dict[str, Any]) -> None:
        """审计只记录元数据；**绝不**带 api_key / 密文。"""
        try:
            from src.ai.audit import emit

            from src.common.catalog_value import label_or_empty

            safe = payload if isinstance(payload, dict) else {}
            emit(
                action,
                module="src.ai.model_config",
                actor=label_or_empty(actor, 64) or "capability",
                # target 是"对什么做的"：审计列表要能直接显示模型 id。
                target=label_or_empty(model_id, 64),
                model_config_id=label_or_empty(model_id, 64),
                name=label_or_empty(safe.get("name"), 64),
                provider=label_or_empty(safe.get("provider"), 64),
                model=label_or_empty(safe.get("model"), 128),
            )
        except Exception as exc:  # pragma: no cover - 审计不可用不阻断
            logger.warning("model config audit emit failed: %s", exc)

    def encryption_posture(self) -> Dict[str, Any]:
        source = "env" if os.environ.get(MODEL_CONFIG_KEY_ENV) else "file"
        protection = "env-passphrase" if source == "env" else "missing"
        if source == "file":
            try:
                from src.common.atomic_write import read_prefix_bytes

                head = read_prefix_bytes(self._key_path, len(DPAPI_PREFIX) + 8)
            except OSError:
                head = b""
            if head.startswith(
                (DPAPI_PREFIX.encode("ascii"), LEGACY_DPAPI_PREFIX.encode("ascii"))
            ):
                protection = "dpapi-current-user"
            elif head.startswith(
                (RAW_PREFIX.encode("ascii"), LEGACY_RAW_PREFIX.encode("ascii"))
            ):
                protection = "raw-fallback"
            elif head:
                protection = "legacy-unmigrated"
        return {
            "algorithm": "AES-256-GCM",
            "key_source": source,
            "key_protection": protection,
        }


# --------------------------------------------------------------------------- #
# 旧 .env 配置 -> 可编辑模型记录（一次性、幂等、可删）
# --------------------------------------------------------------------------- #
_ENV_MIGRATION_MARKER = "env_config_migrated"

#: 旧版通过 ``AI_PROVIDER_TYPE`` 选一套配置；这里只取那一套，不凭空造配置。
_LEGACY_BASE_URL_ENVS: Dict[str, tuple] = {
    "openai": ("OPENAI_BASE_URL",),
    "anthropic": ("ANTHROPIC_BASE_URL",),
    "google": ("GOOGLE_BASE_URL", "GEMINI_BASE_URL"),
    "ollama": ("OLLAMA_BASE_URL", "OLLAMA_HOST"),
    "moonshot": ("MOONSHOT_BASE_URL",),
    "deepseek": ("DEEPSEEK_BASE_URL",),
}

_LEGACY_PROVIDER_LABELS = {
    "openai": "OpenAI 兼容",
    "anthropic": "Anthropic",
    "google": "Google Gemini",
    "ollama": "本地 Ollama",
    "moonshot": "Moonshot",
    "deepseek": "DeepSeek",
}


def _legacy_env(key: str, default: str = "") -> str:
    """读旧配置：``os.environ`` 优先，其次 ``.env``（经 ConfigManager）。"""
    value = os.environ.get(key)
    if value:
        return str(value).strip()
    try:
        from ..config_manager import get as _cfg_get

        value = _cfg_get(key)
        if value:
            return str(value).strip()
    except Exception:  # noqa: BLE001 - 配置源不可用按未配置处理
        pass
    return default


def _migration_skipped() -> bool:
    from src.common.bool_value import parse_bool_or_none
    return parse_bool_or_none(
        os.environ.get(MODEL_CONFIG_MIGRATE_ENV)) is False


def env_model_configured() -> bool:
    """旧 ``AI_PROVIDER_*`` env 是否已构成一套可用模型配置。

    供 ``needs_model_setup`` 判定：env 已配好真实模型时，哪怕迁移被
    开关跳过或一时失败，界面也不该继续提示「连模型」（验收 D1）。
    """
    provider = _legacy_env("AI_PROVIDER_TYPE").lower()
    if provider == "claude":
        provider = "anthropic"
    elif provider in {"gemini", "google-genai"}:
        provider = "google"
    return (
        provider in SUPPORTED_PROVIDERS
        and provider != "mock"
        and bool(_legacy_env("AI_PROVIDER_MODEL"))
    )


def migrate_env_config_to_store(
    store: Optional[ModelConfigStore] = None,
) -> Optional[Dict[str, Any]]:
    """把旧版 ``AI_PROVIDER_*`` 那一套配置搬进可编辑列表（只搬一次）。

    设计约束（与"可改可删、兼容旧数据"直接相关）：

    * **不覆盖用户数据**：库里已有任何模型时只写迁移标记，绝不改写/删除；
    * **只迁移真实存在的一套配置**：``AI_PROVIDER_TYPE`` 缺失、为 ``mock``、
      未知类型或没有模型名时什么都不加；注册表保持为空，
      ``get_provider()`` 诚实 mock（B23 env 兜底已删，env 只作迁移源）；
    * **可删**：迁移成功后写 ``env_config_migrated`` 标记；用户删除这条记录后，
      下次启动不会再自动加回来；
    * **密钥同样加密**：走 ``ModelConfigStore.create``，与界面添加完全同一条路径；
    * **失败不阻断启动**：任何存储异常都只记日志，网关照常启动。
    """
    if _migration_skipped():
        return None
    target = store or get_model_config_store()
    try:
        with target._lock:
            conn = target._connect()
            marker = conn.execute(
                "SELECT value FROM ai_model_config_meta WHERE key = ?",
                (_ENV_MIGRATION_MARKER,),
            ).fetchone()
            existing = conn.execute(
                "SELECT COUNT(*) AS n FROM ai_model_configs"
            ).fetchone()["n"]
            if marker is not None:
                # 旧版标记值恒为 "1"，且旧版在「当时没有 env 配置」时也
                # 落标记——先无 env 启动、后带 env 启动时迁移被永久跳过
                # （验收 D1 附带缺陷）。旧标记 + 空库按「还没判定」自愈
                # 重跑；新标记（migrated/already_configured）才是终局，
                # 用户删掉迁移记录后不会被加回来。
                if str(marker["value"]) != "1" or existing:
                    return None
            if existing:
                _set_migration_marker(conn, "already_configured")
                return {"migrated": False, "reason": "already_configured"}

            provider = _legacy_env("AI_PROVIDER_TYPE").lower()
            model = _legacy_env("AI_PROVIDER_MODEL")
            if provider == "claude":
                provider = "anthropic"
            elif provider in {"gemini", "google-genai"}:
                provider = "google"
            if (
                provider not in SUPPORTED_PROVIDERS
                or provider == "mock"
                or not model
            ):
                # 没有旧配置时**不落标记**：之后带 env 配置再启动还要能
                # 迁移（验收 D1）。落标记只发生在真正迁移或已有配置时。
                return {"migrated": False, "reason": "no_legacy_config"}

            api_key = _legacy_env("AI_PROVIDER_KEY")
            if not api_key:
                from .providers import PROVIDER_KEY_ALIASES

                for alias in PROVIDER_KEY_ALIASES.get(provider, ()):
                    api_key = _legacy_env(alias)
                    if api_key:
                        break

            base_url = ""
            for env_name in _LEGACY_BASE_URL_ENVS.get(provider, ()):
                base_url = _legacy_env(env_name)
                if base_url:
                    break
            if (
                provider == "ollama"
                and base_url
                and not base_url.startswith(HTTP_SCHEME_PREFIXES)
            ):
                base_url = f"http://{base_url}"

            label = _LEGACY_PROVIDER_LABELS.get(provider, provider)
            # 调优 env 随迁移入记录（非凭证兜底）：非法值回落 120 并告警。
            timeout = 120.0
            timeout_raw = _legacy_env("AI_PROVIDER_TIMEOUT")
            if timeout_raw:
                # timeout-check-b: "inf"/"nan"/negative/huge parsed
                # fine via float() and rode into the stored record;
                # judged via timeout_value, garbage reads default.
                timeout = timeout_seconds_judged(
                    timeout_raw, 120.0, high=3600.0)
                if timeout == 120.0 and timeout_raw.strip() not in (
                        "120", "120.0"):
                    logger.warning(
                        "invalid AI_PROVIDER_TIMEOUT=%r; using default",
                        timeout_raw)
            payload: Dict[str, Any] = {
                "name": f"旧配置 · {label}",
                "provider": provider,
                "model": model,
                "base_url": base_url or None,
                "timeout": timeout,
                "enabled": True,
                # 不显式传 is_default：新建的模型还没测试通过，不能直接占默认位。
                # 这里库里必为空（上面的 existing 检查），create 会让它成为首个
                # 默认模型，迁移结果与以前一致。
            }
            if api_key:
                payload["api_key"] = api_key
            created = target.create(payload, "env-migration", owner_principal="")
            _set_migration_marker(conn, "migrated")
        logger.info(
            "legacy AI_PROVIDER_* config migrated into editable model %s (%s/%s)",
            created["id"],
            provider,
            model,
        )
        return {"migrated": True, "model": created}
    except Exception as exc:  # noqa: BLE001 - 迁移失败绝不影响网关启动
        logger.warning(
            "legacy model config migration skipped (%s: %s)",
            type(exc).__name__,
            exc,
        )
        return {"migrated": False, "reason": "migration_failed"}


def _set_migration_marker(conn: sqlite3.Connection, value: str = "migrated") -> None:
    conn.execute(
        "INSERT OR REPLACE INTO ai_model_config_meta (key, value) VALUES (?, ?)",
        (_ENV_MIGRATION_MARKER, value),
    )
    conn.commit()


_store_singleton: LazySingleton[ModelConfigStore] = LazySingleton(
    lambda: ModelConfigStore())


def _expected_store_paths() -> tuple[str, str]:
    """当前环境解析出的 (db_path, key_path)，与 ``ModelConfigStore()``
    无参构造同口径（不建库、不迁移）。"""
    explicit = os.environ.get(MODEL_CONFIG_DB_ENV, "").strip() or None
    if explicit:
        db_path = str(explicit)
    else:
        from src.model_hub.store import default_db_path

        db_path = str(default_db_path())
    key_path = str(
        resolve_store_path(
            "model_config.key",
            DEFAULT_KEY_PATH,
            env_var=MODEL_CONFIG_KEY_FILE_ENV,
        )
    )
    return db_path, key_path


def get_model_config_store() -> ModelConfigStore:
    """进程级存储单例（只持有连接，不持有 provider）。

    单例按当前解析路径键控：数据目录/环境切换（备份导入切实例、
    测试隔离）后旧单例绑定的是另一个实例的库与密钥文件，继续
    返回会读写错库（凭据在错 vault 里查不到/串号）。路径变了
    就丢弃旧单例重建，与 company_space 单例同口径。
    """
    existing = _store_singleton.peek()
    if existing is not None:
        db_path, key_path = _expected_store_paths()
        if os.path.abspath(str(getattr(existing, "_db_path", ""))) \
                != os.path.abspath(db_path) \
                or os.path.abspath(str(getattr(existing, "_key_path", ""))) \
                != os.path.abspath(key_path):
            _store_singleton.reset()
    return _store_singleton.get()


def reset_model_config_store() -> None:
    _store_singleton.reset()
