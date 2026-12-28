"""
JWT Token Handler for Jarvis AI OS

Provides:
- JWT issuance and validation
- Access/refresh token patterns
- Token revocation (blocklist)
- Custom claims and scopes
- JWKS support for key rotation
"""

import os
import sqlite3
import threading
import secrets
import logging
import uuid
from typing import Collection, Optional, Dict, Any, List, Set, Union
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

try:
    import jwt
    from jwt import PyJWK, PyJWKSet
    from jwt.algorithms import RSAAlgorithm
    JWT_AVAILABLE = True
except ImportError:
    JWT_AVAILABLE = False
    jwt = None
    PyJWK = None
    PyJWKSet = None
    RSAAlgorithm = None

from .encryption import (
    EncryptionManager,
    MachineBoundKeyError,
    get_encryption_manager,
    is_machine_bound_payload,
    unwrap_machine_bound,
    wrap_machine_bound,
)
from .secret_store import SecretBackendUnavailable
from .posture import is_production  # unified posture source of truth
from .._time import stable_now_epoch
from ..common.atomic_write import exclusive_file_lock
from ..common.duration_value import bounded_duration
from ..common.env_file import parse_env_line
from ..common.redaction import log_fingerprint
from ..common.token_value import (
    algorithm_or_raise,
    audience_clean,
    audience_or_raise,
    cleaned_jwt_info,
    epoch_claim_or_none,
    hs_secret_or_raise,
    judged_jwt_payload,
    claim_list_clean,
    claim_list_or_raise,
    issuer_or_raise,
    jti_or_none,
    leeway_or_raise,
    metadata_clean,
    metadata_or_raise,
    optional_label_or_none,
    rsa_key_pair_or_raise,
    revocation_expiry,
    revocation_kind_or_raise,
    store_path_or_raise,
    subject_or_none,
    token_text_or_none,
    ttl_or_raise,
)

# Defined after the guarded import above on purpose: pycodestyle tolerates a
# module-level import placed after a try/except import guard, but any *other*
# statement before it turns that import into an E402.
logger = logging.getLogger(__name__)

# Hard ceilings on token lifetimes. Callers may request a shorter TTL, but a
# token can never outlive these values -- otherwise a bad call site could mint
# an access token with `exp=9999999999` that survives every password reset.
MAX_ACCESS_TTL_SECONDS = 7 * 24 * 60 * 60
MAX_REFRESH_TTL_SECONDS = 30 * 24 * 60 * 60


def _record_revocation_check_failure() -> None:
    """Expose revocation-store failures as a metric without importing eagerly."""
    try:
        from ..observability.metrics import provider_errors_total

        provider_errors_total.labels(
            provider="security",
            model="jwt",
            error_type="revocation_check_failed",
        ).inc()
    except Exception:  # pragma: no cover - metrics must never break auth
        pass


# ``jwt`` is None when PyJWT is not installed (see the guarded import
# above): the class definition itself must not dereference it, or the
# whole module fails to import and every conftest fixture that touches
# ``src.security`` errors out. With PyJWT present the base is exactly
# ``jwt.InvalidTokenError``, as the docstring requires; without it the
# exception degrades to a plain Exception (no token can be verified in
# that environment anyway).
class IdentityStoreUnavailable(
    jwt.InvalidTokenError if jwt is not None else Exception
):
    """撤销库/身份库读不出来 —— **基础设施故障，不是令牌无效**。

    仍然继承 ``jwt.InvalidTokenError``：验证函数一旦读不出吊销状态就必须
    **拒绝**，而调用方普遍按 ``jwt.InvalidTokenError`` 这一族捕获"令牌不可用"。
    若这里不属该族，异常会从那些 ``except`` 旁边逃逸出去 —— 轻则 500，
    重则被某个"未捕获即放行"的分支当成没事，这正是 fail-closed 名不副实的
    来源。

    但它保持**独立类型**：本进程的网关层（``policy.require_bearer_payload``、
    ``rate_limiter`` 中间件）先按本类型捕获，映射成 503 + 中文可操作文案，
    而不是 401"密码/令牌无效"—— 那会把数据库故障误导成用户凭据问题。
    捕获顺序必须是"先本类型、后 ``InvalidTokenError``"。
    """


class TokenType(Enum):
    """Token type enumeration"""
    ACCESS = "access"
    REFRESH = "refresh"
    API_KEY = "api_key"
    INVITATION = "invitation"
    RESET_PASSWORD = "reset_password"
    EMAIL_VERIFICATION = "email_verification"
    MFA = "mfa"


@dataclass
class TokenPayload:
    """JWT Token payload structure"""
    # Standard claims
    sub: str                                    # Subject (user ID)
    iss: str = "jarvis-ai-os"                   # Issuer
    aud: Union[str, List[str]] = "jarvis-api"   # Audience
    exp: int = 0                                # Expiration timestamp
    iat: int = field(default_factory=lambda: int(stable_now_epoch()))  # Issued at
    nbf: int = 0                                # Not before
    jti: str = field(default_factory=lambda: str(uuid.uuid4()))  # JWT ID

    # Custom claims
    token_type: TokenType = TokenType.ACCESS
    scopes: List[str] = field(default_factory=list)
    roles: List[str] = field(default_factory=list)
    permissions: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    # Device/session info
    device_id: Optional[str] = None
    session_id: Optional[str] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JWT encoding"""
        data = {
            "sub": self.sub,
            "iss": self.iss,
            "aud": self.aud,
            "exp": self.exp,
            "iat": self.iat,
            "nbf": self.nbf,
            "jti": self.jti,
            "token_type": self.token_type.value,
            "scopes": self.scopes,
            "roles": self.roles,
            "permissions": self.permissions,
            "metadata": self.metadata,
        }

        if self.device_id:
            data["device_id"] = self.device_id
        if self.session_id:
            data["session_id"] = self.session_id
        if self.ip_address:
            data["ip_address"] = self.ip_address
        if self.user_agent:
            data["user_agent"] = self.user_agent

        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TokenPayload":
        """Create from decoded JWT payload (signed/stored face).

        Garbage claims clean fail-closed (token-check-b): a
        bare-string permissions/roles/scopes reads ``[]``,
        never a substring-matchable string; non-dict metadata
        reads ``{}``; a missing/garbage jti reads ``""`` (the
        validator refuses it) instead of inventing a fresh
        UUID that would bypass revocation.  An unknown
        token_type raises ValueError; validators map it to
        InvalidTokenError.
        """
        if type(data) is not dict:
            raise ValueError("token payload must be an object")
        # Missing token_type must not read access (jwt-check-b):
        # a signed token without a type is malformed, not access.
        raw_type = data.get("token_type")
        if type(raw_type) is TokenType:
            token_type = raw_type
        elif type(raw_type) is str:
            # Exact spelling only: " ACCESS " shadow spellings
            # must not read as the minted type (jwt-check-c).
            try:
                token_type = TokenType(raw_type)
            except ValueError:
                raise ValueError("unknown token_type") from None
        else:
            raise ValueError("unknown token_type")
        iss = optional_label_or_none(data.get("iss"), 128)
        aud = audience_clean(data.get("aud"))
        exp = epoch_claim_or_none(data.get("exp"))
        # Missing iat must not invent "now" (jwt-check-c).
        iat = epoch_claim_or_none(data.get("iat"))
        nbf = epoch_claim_or_none(data.get("nbf", 0))
        if iss is None or aud is None or exp is None \
                or iat is None or nbf is None \
                or exp <= iat or nbf >= exp:
            raise ValueError("token payload claims are malformed")
        return cls(
            sub=subject_or_none(data.get("sub")) or "",
            iss=iss,
            aud=aud,
            exp=exp,
            iat=iat,
            nbf=nbf,
            jti=jti_or_none(data.get("jti")) or "",
            token_type=token_type,
            scopes=claim_list_clean(data.get("scopes")),
            roles=claim_list_clean(data.get("roles")),
            permissions=claim_list_clean(data.get("permissions")),
            metadata=metadata_clean(data.get("metadata")),
            device_id=optional_label_or_none(data.get("device_id"), 128),
            session_id=optional_label_or_none(data.get("session_id"), 128),
            ip_address=optional_label_or_none(data.get("ip_address"), 64),
            user_agent=optional_label_or_none(
                data.get("user_agent"), 512, display=True),
        )

    def is_expired(self, leeway: int = 0) -> bool:
        """Check if token is expired（用抗跳变的时钟，见 ``stable_now_epoch``）"""
        from src.common.expiry import epoch_expired

        # exp 必填：0/NaN/inf/畸形按已过期，不被 falsy 跳过。
        # leeway 是时钟偏差容忍：过期判定用 now-leeway（令牌
        # 过期后 leeway 秒内仍有效），此前误用 now+leeway，
        # 令牌在真正过期前就被拒（token-check-b）。
        exp = epoch_claim_or_none(self.__dict__.get("exp"))
        return exp is None or epoch_expired(
            exp, now=stable_now_epoch() - leeway_or_raise(leeway))

    def is_valid_now(self, leeway: int = 0) -> bool:
        """Check if token is valid at current time"""
        from src.common.expiry import epoch_expired, epoch_not_yet_valid

        judged = leeway_or_raise(leeway)
        now = stable_now_epoch()
        exp = epoch_claim_or_none(self.__dict__.get("exp"))
        nbf = epoch_claim_or_none(self.__dict__.get("nbf", 0))
        return exp is not None and nbf is not None and not \
            epoch_not_yet_valid(nbf, now=now, leeway=judged) and not \
            epoch_expired(exp, now=now - judged)


#: Durable revocation blocklist location. Env-overridable so tests/containers
#: never touch the repo-root default.
JWT_REVOCATION_DB_ENV = "JARVIS_JWT_REVOCATION_DB"


def _default_revocation_path() -> str:
    """吊销库默认路径（Wave 3 P2(a)，裁定 W2M-4；与 P0-8 同口径）。

    优先级：``JARVIS_JWT_REVOCATION_DB`` > ``JARVIS_DATA_DIR`` >
    平台用户数据目录（``platform_data_dir()``）。仓库根不再是默认落盘
    位置；仓库根旧库由 :func:`_adopt_legacy_revocation_db` 一次性领养
    （已吊销的令牌不因改路径而复活）。
    """
    from src.common.data_paths import resolve_store_path
    from src.common.env_compat import platform_data_dir

    return resolve_store_path(
        "jarvis_jwt_revocation.db",
        platform_data_dir() / "jarvis_jwt_revocation.db",
        env_var=JWT_REVOCATION_DB_ENV,
    )


#: 仓库根旧吊销库（P0-8 之前默认位置；只作一次性领养源，永不再默认写入）。
_LEGACY_REVOCATION_DB_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    ".jarvis_jwt_revocation.db",
)


def _adopt_legacy_revocation_db(new_path: str) -> None:
    """仓库根旧吊销库一次性领养（P0-8 同 pattern）。

    只有新位置无库、仓库根有旧库时才复制（copy2，保留时间戳）；新位置
    已有库时不碰，旧文件留作备份不删除。复制失败只记日志、不阻断启动
    （新库空建；旧文件仍在原处可手工取回，但注意：领养失败时旧吊销
    记录不会生效，日志里会明确写出来）。
    """
    import shutil

    if os.path.exists(new_path):
        return
    legacy = _LEGACY_REVOCATION_DB_PATH
    if os.path.abspath(new_path) == os.path.abspath(legacy):
        return
    if not os.path.isfile(legacy):
        return
    try:
        directory = os.path.dirname(os.path.abspath(new_path))
        if directory:
            os.makedirs(directory, exist_ok=True)
        shutil.copy2(legacy, new_path)
        logger.info(
            "jwt revocation store migrated from legacy repo-root DB: %s -> %s",
            log_fingerprint(legacy),
            log_fingerprint(new_path),
        )
    except OSError:
        logger.warning(
            "jwt revocation store legacy adoption failed; starting fresh at %s",
            log_fingerprint(new_path),
            exc_info=True,
        )


class RevocationStore:
    """SQLite-backed JWT revocation blocklist with TTL cleanup.

    The previous blocklist was a ``set`` on the handler instance: a restart
    resurrected every revoked token, and a second worker (``server.workers`` is
    >1 in production) never saw the first worker's revocations. Both are
    security holes, not cache quirks. SQLite is stdlib-only and already the
    deployment's durable local store, so it is the natural home.

    Rows carry ``expires_at``: once the token would have expired anyway,
    validating it fails on ``exp`` and the row is dead weight, so expired rows
    are pruned on every write.
    """

    _SCHEMA = """
        CREATE TABLE IF NOT EXISTS revoked_tokens (
            jti TEXT NOT NULL,
            kind TEXT NOT NULL,
            subject TEXT,
            expires_at REAL NOT NULL,
            PRIMARY KEY (jti, kind)
        );
        CREATE INDEX IF NOT EXISTS idx_revoked_expires
            ON revoked_tokens(expires_at);
    """

    def __init__(self, path: Optional[str] = None):
        explicit = path if path is not None else os.environ.get(
            JWT_REVOCATION_DB_ENV)
        if explicit is not None:
            explicit = store_path_or_raise(explicit)
        self.path = explicit or _default_revocation_path()
        if explicit is None:
            # 只在走默认路径时领养仓库根旧库；显式路径是调用方有意的落点，
            # 绝不往里面悄悄拷旧数据。
            _adopt_legacy_revocation_db(self.path)
        self._lock = threading.Lock()
        #: 每条工作线程一条**长期只读连接**（``threading.local``）。复用连接
        #: 句柄能省掉每次请求的 open/close，但**绝不复用查询结果**：``contains``
        #: 每次都重新 SELECT，别的连接刚提交的吊销立即可见 —— 吊销生效延迟 = 0。
        #: **不得**给这里加 TTL / 缓存 / 快照，那会让已吊销的令牌继续通过。
        self._read_local = threading.local()
        #: 线程 ident -> 连接，供超时路径从**另一个线程** ``interrupt()``。
        self._read_registry: Dict[int, sqlite3.Connection] = {}
        self._registry_lock = threading.Lock()
        directory = os.path.dirname(os.path.abspath(self.path))
        if directory:
            os.makedirs(directory, exist_ok=True)
        with self._connect() as conn:
            conn.executescript(self._SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path, timeout=5.0)

    # ------------------------------------------------------------------
    # per-thread 长期只读连接（④）
    # ------------------------------------------------------------------
    def _read_conn(self) -> sqlite3.Connection:
        """返回**本线程**的只读连接；没有就建一条并登记。

        ``check_same_thread=False`` 只为了允许超时路径从另一个线程
        ``interrupt()/close()``；正常读写仍由创建它的线程独占使用。
        """
        conn = getattr(self._read_local, "conn", None)
        if conn is not None:
            return conn
        conn = sqlite3.connect(self.path, timeout=5.0, check_same_thread=False)
        self._read_local.conn = conn
        with self._registry_lock:
            self._read_registry[threading.get_ident()] = conn
        return conn

    def _drop_read_conn(self) -> None:
        """丢弃本线程的只读连接（出错或已被别的线程掐断时）。"""
        conn = getattr(self._read_local, "conn", None)
        self._read_local.conn = None
        if conn is None:
            return
        with self._registry_lock:
            self._read_registry.pop(threading.get_ident(), None)
        try:
            conn.close()
        except Exception:  # pragma: no cover - 已被关闭/被中断
            pass

    def interrupt_and_close(self, thread_ident: Optional[int]) -> bool:
        """从**另一个线程**掐断某条 lane 上正在执行的语句（④ 超时处置）。

        ``interrupt()`` 是 SQLite 官方支持的跨线程调用；``close()`` **不能**在这里
        调用：实测当目标连接正卡在 busy-wait 的语句上时，``close()`` 会一直等到
        该语句结束（持 EXCLUSIVE 锁时 6.3s），而本函数是在**事件循环线程**上执行
        的 —— 那等于把 D-1 的冻结搬到超时处置路径，2 秒预算变成 7 秒。
        这里只做 ``interrupt()`` + 从注册表摘掉；连接由那条 lane 线程在拿到
        ``sqlite3.Error`` 后自己 ``_drop_read_conn()``（它阻塞在自己的线程里）。
        返回是否拿到了连接句柄 —— 拿不到说明卡在 ``connect()`` 阶段（那里还没有
        conn 对象），只能弃置该 lane。
        """
        if thread_ident is None:
            return False
        with self._registry_lock:
            conn = self._read_registry.pop(int(thread_ident), None)
        if conn is None:
            return False
        try:
            conn.interrupt()
        except Exception:  # pragma: no cover - 尽力而为
            pass
        return True

    def probe(self, timeout: float = 1.0) -> bool:
        """降级自愈探针：用一条**临时**连接在 ``timeout`` 内读一行。

        只用于"撤销库恢复了吗"的判定，不参与请求路径。``SELECT 1 ... LIMIT 1``
        会真的去读表，因此能反映文件/表锁是否已经松开。
        """
        try:
            conn = sqlite3.connect(self.path, timeout=timeout)
        except Exception:  # pragma: no cover - 连不上就是没恢复
            return False
        try:
            conn.execute("SELECT 1 FROM revoked_tokens LIMIT 1").fetchone()
            return True
        except Exception:
            return False
        finally:
            try:
                conn.close()
            except Exception:  # pragma: no cover
                pass

    def add(
        self,
        jti: str,
        kind: str = "access",
        expires_at: Optional[float] = None,
        subject: Optional[str] = None,
    ) -> None:
        # The row must outlive the token, never the reverse: a
        # missing/NaN/garbage expiry falls back to a conservative
        # horizon (token_value), never crashes and never prunes
        # instantly into a silent un-revoke.
        judged_jti = jti_or_none(jti)
        if judged_jti is None:
            raise ValueError("revocation jti must be a bounded label")
        judged_kind = revocation_kind_or_raise(kind)
        judged_subject = None
        if subject is not None:
            judged_subject = subject_or_none(subject)
            if judged_subject is None:
                raise ValueError("revocation subject is malformed")
        expiry = revocation_expiry(
            expires_at, now=stable_now_epoch())
        with self._lock, self._connect() as conn:
            conn.execute(
                "DELETE FROM revoked_tokens WHERE expires_at <= ?",
                (stable_now_epoch(),),
            )
            conn.execute(
                "INSERT OR REPLACE INTO revoked_tokens (jti, kind, subject, expires_at) "
                "VALUES (?, ?, ?, ?)",
                (judged_jti, judged_kind, judged_subject, expiry),
            )

    def add_if_absent(
        self,
        jti: str,
        kind: str = "access",
        expires_at: Optional[float] = None,
        subject: Optional[str] = None,
    ) -> bool:
        """原子吊销：只有第一个写入者返回 True，后来者 False。

        refresh 轮换的 CAS 就靠它——并发拿同一旧 refresh 换新令牌时，
        只有吊销写入成功的那一路能继续签发，其余一律按已吊销拒绝。
        先清过期行再 INSERT OR IGNORE：过期行不算「已吊销」（contains
        本就按未吊销处理），不能让它挡住这次真吊销。
        """
        judged_jti = jti_or_none(jti)
        if judged_jti is None:
            raise ValueError("revocation jti must be a bounded label")
        judged_kind = revocation_kind_or_raise(kind)
        judged_subject = None
        if subject is not None:
            judged_subject = subject_or_none(subject)
            if judged_subject is None:
                raise ValueError("revocation subject is malformed")
        expiry = revocation_expiry(
            expires_at, now=stable_now_epoch())
        with self._lock, self._connect() as conn:
            conn.execute(
                "DELETE FROM revoked_tokens WHERE expires_at <= ?",
                (stable_now_epoch(),),
            )
            cursor = conn.execute(
                "INSERT OR IGNORE INTO revoked_tokens (jti, kind, subject, expires_at) "
                "VALUES (?, ?, ?, ?)",
                (judged_jti, judged_kind, judged_subject, expiry),
            )
            return int(cursor.rowcount or 0) == 1

    def contains(self, jti: str, kind: str = "access") -> bool:
        judged_jti = jti_or_none(jti)
        if judged_jti is None:
            return False
        try:
            judged_kind = revocation_kind_or_raise(kind)
        except ValueError:
            return False
        try:
            conn = self._read_conn()
            row = conn.execute(
                "SELECT 1 FROM revoked_tokens WHERE jti = ? AND kind = ? "
                "AND expires_at > ?",
                (judged_jti, judged_kind, stable_now_epoch()),
            ).fetchone()
        except sqlite3.Error as exc:
            # 读不出来 ≠ 没吊销：fail-closed，并把"基础设施故障"如实上报，
            # 由上层映射成 503（不是 401）。
            self._drop_read_conn()
            raise IdentityStoreUnavailable(
                f"revocation store read failed: {type(exc).__name__}"
            ) from exc
        return row is not None

    def purge(self) -> int:
        with self._lock, self._connect() as conn:
            cursor = conn.execute(
                "DELETE FROM revoked_tokens WHERE expires_at <= ?",
                (stable_now_epoch(),),
            )
            return int(cursor.rowcount or 0)

    def count(self, kind: Optional[str] = None) -> int:
        query = "SELECT COUNT(*) FROM revoked_tokens"
        params: tuple = ()
        if kind:
            try:
                params = (revocation_kind_or_raise(kind),)
            except ValueError:
                return 0
            query += " WHERE kind = ?"
        with self._connect() as conn:
            row = conn.execute(query, params).fetchone()
        return int(row[0] if row else 0)


class JWTHandler:
    """
    JWT Token handler with support for:
    - RS256/RS512 asymmetric signing (recommended for production)
    - HS256 symmetric signing (simpler, for development)
    - Token revocation via blocklist
    - Key rotation via JWKS
    - Refresh token rotation
    """

    DEFAULT_ALGORITHM = "RS256"
    DEFAULT_ACCESS_TTL = 900      # 15 minutes
    DEFAULT_REFRESH_TTL = 604800  # 7 days
    DEFAULT_ISSUER = "jarvis-ai-os"
    DEFAULT_AUDIENCE = "jarvis-api"

    def __init__(
        self,
        algorithm: str = DEFAULT_ALGORITHM,
        private_key: Optional[Union[str, bytes]] = None,
        public_key: Optional[Union[str, bytes]] = None,
        secret_key: Optional[Union[str, bytes]] = None,
        issuer: str = DEFAULT_ISSUER,
        audience: Union[str, List[str]] = DEFAULT_AUDIENCE,
        access_ttl: int = DEFAULT_ACCESS_TTL,
        refresh_ttl: int = DEFAULT_REFRESH_TTL,
        leeway: int = 30,
        encryption: Optional[EncryptionManager] = None,
        key_file: Optional[str] = None,
    ):
        """
        Initialize JWT handler.

        Args:
            algorithm: Signing algorithm (RS256, RS512, HS256, HS512)
            private_key: Private key for signing (PEM format)
            public_key: Public key for verification (PEM format)
            secret_key: Secret key for HS256
            issuer: Token issuer
            audience: Token audience
            access_ttl: Access token TTL in seconds
            refresh_ttl: Refresh token TTL in seconds
            leeway: Clock skew leeway in seconds
            encryption: EncryptionManager for key storage
            key_file: Path to key file (for auto-loading)
        """
        if not JWT_AVAILABLE:
            raise RuntimeError(
                "PyJWT library required. Install: pip install pyjwt[crypto]"
            )

        # Config shapes judged at construction (token-check-b):
        # an unknown algorithm ("none"/"HS999"), garbage TTL or
        # a huge leeway used to crash late, mint 1-second tokens,
        # or silently widen/narrow validity.
        self.algorithm = algorithm_or_raise(algorithm)
        self.issuer = issuer_or_raise(issuer)
        self.audience = audience_or_raise(audience)
        self.access_ttl = ttl_or_raise(access_ttl, "access_ttl")
        self.refresh_ttl = ttl_or_raise(refresh_ttl, "refresh_ttl")
        self.leeway = leeway_or_raise(leeway)
        self.encryption = encryption or get_encryption_manager()

        # Token revocation blocklist: durable SQLite store (survives restart and
        # is shared across worker processes). In-memory sets used to lose
        # revocations on restart and leak them across workers.
        self._revocations = RevocationStore()

        # Subject -> set of JTIs minted for that subject. Maintained in
        # create_token so revoke_all_user_tokens can actually revoke a user's
        # tokens instead of silently doing nothing. In-memory only (see the
        # module note on per-process signing keys).
        self._subject_tokens: Dict[str, Set[str]] = {}
        self._subject_token_expiry: Dict[str, float] = {}

        # Load or generate keys
        self._load_keys(private_key, public_key, secret_key, key_file)
        # Judged config snapshot (jwt-check): tampering the public
        # attributes afterwards (algorithm/issuer/audience/leeway/
        # keys/revocation store) must not widen validation.
        # Audience list is copied into the snapshot as a tuple:
        # appending to the public list must not widen validation
        # through a shared alias (jwt-check-b).  The revocation
        # store path is snapshotted too: repointing the store at
        # an empty DB must not resurrect revoked tokens.
        if type(self.audience) is list:
            self.audience = list(self.audience)
        self._judged_config = (
            self.algorithm, self.issuer,
            tuple(self.audience) if type(self.audience) is list
            else self.audience,
            self.access_ttl, self.refresh_ttl, self.leeway,
            getattr(self, "_private_key", None),
            getattr(self, "_public_key", None),
            getattr(self, "_secret_key", None),
            self._revocations,
            getattr(self._revocations, "path", None),
        )

    def _cfg(self) -> tuple:
        snapshot = self.__dict__.get("_judged_config")
        if type(snapshot) is not tuple or len(snapshot) != 11:
            raise jwt.InvalidTokenError("handler configuration invalid")
        algorithm, issuer, audience, access_ttl, refresh_ttl, \
            leeway, private_key, public_key, secret_key, \
            revocations, revocation_path = snapshot
        try:
            algorithm = algorithm_or_raise(algorithm)
            issuer = issuer_or_raise(issuer)
            audience = audience_or_raise(
                list(audience) if type(audience) is tuple
                else audience)
            access_ttl = ttl_or_raise(access_ttl, "access_ttl")
            refresh_ttl = ttl_or_raise(refresh_ttl, "refresh_ttl")
            leeway = leeway_or_raise(leeway)
        except ValueError:
            raise jwt.InvalidTokenError(
                "handler configuration invalid") from None
        for key in (private_key, public_key, secret_key):
            if key is not None and type(key) is not bytes:
                raise jwt.InvalidTokenError(
                    "handler configuration invalid")
        if type(revocations) is not RevocationStore \
                or type(revocation_path) is not str \
                or revocations.__dict__.get("path") != revocation_path \
                or any(name in revocations.__dict__ for name in (
                    "contains", "add", "add_if_absent", "purge",
                    "count", "probe", "interrupt_and_close",
                    "_connect", "_read_conn", "_drop_read_conn")):
            raise jwt.InvalidTokenError("handler configuration invalid")
        return (algorithm, issuer, audience, access_ttl,
                refresh_ttl, leeway, private_key, public_key,
                secret_key, revocations)

    def _load_keys(
        self,
        private_key: Optional[Union[str, bytes]],
        public_key: Optional[Union[str, bytes]],
        secret_key: Optional[Union[str, bytes]],
        key_file: Optional[str],
    ) -> None:
        """Load or generate signing keys"""
        is_rsa = self.algorithm.startswith("RS")
        is_hs = self.algorithm.startswith("HS")

        if key_file:
            self._load_keys_from_file(key_file)
            return
        if bool(private_key) != bool(public_key):
            raise ValueError(
                "private_key and public_key must be set together")
        if private_key and public_key:
            if not is_rsa:
                raise ValueError(
                    "PEM key pair requires an RS algorithm")
            self._private_key, self._public_key = \
                rsa_key_pair_or_raise(private_key, public_key)
        elif secret_key:
            if not is_hs:
                raise ValueError(
                    "secret_key requires an HS algorithm")
            self._secret_key = hs_secret_or_raise(
                secret_key, self.algorithm)
            self._private_key = self._secret_key
            self._public_key = self._secret_key
        elif is_rsa:
            self._generate_rsa_keys()
        else:
            self._secret_key = secrets.token_bytes(
                64 if self.algorithm == "HS512" else 32)
            self._private_key = self._secret_key
            self._public_key = self._secret_key

    def _load_keys_from_file(self, path: str) -> None:
        """Load keys from PEM files (bounded, never via symlink)."""
        if type(path) is not str or not path.strip():
            raise ValueError("key file path must be a string")
        path = Path(path)
        from src.common.remote_value import bounded_text_file_or_none

        def read_key(target: Path):
            # bounded_text_file_or_none refuses symlinks and
            # oversized files; key material is never unbounded.
            return bounded_text_file_or_none(str(target), 65536)

        if path.suffix == ".pem":
            content = read_key(path)
            if content is None:
                raise ValueError("key file is unreadable or a symlink")
            if "PRIVATE KEY" in content:
                self._private_key = content.encode()
            if "PUBLIC KEY" in content:
                self._public_key = content.encode()
        else:
            if path.is_symlink():
                raise ValueError("key directory must not be a symlink")
            private_text = read_key(path / "private.pem")
            public_text = read_key(path / "public.pem")
            if private_text is not None:
                self._private_key = private_text.encode()
            if public_text is not None:
                self._public_key = public_text.encode()
        # Missing key material used to leave attributes unset
        # and crash later with AttributeError at sign time.
        if self.algorithm.startswith("RS"):
            if not getattr(self, "_private_key", None) \
                    or not getattr(self, "_public_key", None):
                # Never echo the path: it may itself be secret-shaped.
                raise ValueError(
                    "key file does not contain an RSA key pair")
            self._private_key, self._public_key = \
                rsa_key_pair_or_raise(
                    self._private_key, self._public_key)
        else:
            secret = getattr(self, "_private_key", None)
            if not secret or b"PRIVATE KEY" in secret \
                    or b"PUBLIC KEY" in secret:
                # PEM text is not an HS secret: its headers counted
                # toward the byte floor for a weak body.
                raise ValueError(
                    "key file does not contain a signing key")
            self._secret_key = hs_secret_or_raise(
                secret, self.algorithm)
            secret = self._secret_key
            self._public_key = secret

    def _generate_rsa_keys(self, key_size: int = 2048) -> None:
        """Generate RSA key pair"""
        from cryptography.hazmat.primitives.asymmetric import rsa
        from cryptography.hazmat.primitives import serialization

        private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=key_size,
        )

        self._private_key = private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )

        self._public_key = private_key.public_key().public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )

    def save_keys(self, path: str) -> None:
        """Save keys to files"""
        if type(path) is not str or not path.strip():
            raise ValueError("key path must be a string")
        path = Path(path)
        if path.is_symlink() or (path.exists() and not path.is_dir()):
            raise ValueError("key path must be a directory")
        try:
            path.mkdir(parents=True, exist_ok=True)
        except OSError:
            raise ValueError("key directory is not writable") from None
        _alg, _iss, _aud, _at, _rt, _lw, private_key, \
            public_key, _secret, _rev = self._cfg()
        if private_key:
            # 私钥明文落盘必须 owner-only：atomic_write 经 mkstemp
            # 创建（0600）再 replace，不留默认 umask 的可读窗口；
            # Windows 再走 fs_permissions 唯一入口收紧 ACL。
            from src.common.atomic_write import atomic_write_bytes
            from src.common.fs_permissions import restrict_to_current_user

            private_path = path / "private.pem"
            atomic_write_bytes(private_path, private_key)
            restrict_to_current_user(private_path)
        if public_key and _alg.startswith("RS"):
            # HS public_key IS the secret: writing it to
            # public.pem disclosed the signing key to anyone
            # handed the "public" file (jwt-check-c).
            # Atomic replace, never write through a planted
            # public.pem symlink into its target.
            from src.common.atomic_write import atomic_write_bytes
            atomic_write_bytes(path / "public.pem", public_key)

    def get_jwks(self) -> Dict[str, Any]:
        """Get JSON Web Key Set for public key distribution"""
        algorithm = self._cfg()[0]
        if algorithm.startswith("RS"):
            # PyJWT 2.15 has no PyJWK.from_pem (get_jwks crashed);
            # RSAAlgorithm.to_jwk is the supported conversion.
            from cryptography.hazmat.primitives import (
                serialization)
            from jwt.algorithms import RSAAlgorithm
            try:
                jwk = RSAAlgorithm.to_jwk(
                    serialization.load_pem_public_key(
                        self._cfg()[7]), as_dict=True)
            except Exception:
                raise jwt.InvalidTokenError(
                    "public key is not usable") from None
            if type(jwk) is not dict or jwk.get("kty") != "RSA":
                raise jwt.InvalidTokenError(
                    "public key is not usable")
            return {"keys": [jwk]}
        else:
            # For HS256, return key ID only (symmetric key not exposed)
            return {"keys": [{"kty": "oct", "kid": "default", "alg": algorithm}]}

    def _get_signing_key(self) -> Union[str, bytes]:
        """Get key for signing"""
        cfg = self._cfg()
        return cfg[6] if cfg[0].startswith("RS") else cfg[8]

    def _get_verification_key(self) -> Union[str, bytes]:
        """Get key for verification"""
        cfg = self._cfg()
        return cfg[7] if cfg[0].startswith("RS") else cfg[8]

    def create_token(
        self,
        subject: str,
        token_type: TokenType = TokenType.ACCESS,
        scopes: Optional[List[str]] = None,
        roles: Optional[List[str]] = None,
        permissions: Optional[List[str]] = None,
        ttl: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None,
        device_id: Optional[str] = None,
        session_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> tuple[str, TokenPayload]:
        """
        Create a JWT token.

        Returns:
            Tuple of (encoded JWT string, TokenPayload)
        """
        judged_subject = subject_or_none(subject)
        if judged_subject is None:
            raise ValueError("token subject must be a bounded label")
        subject = judged_subject
        if type(token_type) is str:
            try:
                token_type = TokenType(token_type.strip().lower())
            except ValueError:
                raise ValueError("unknown token_type") from None
        if type(token_type) is not TokenType:
            raise ValueError("token_type must be a TokenType")
        cfg = self._cfg()
        scopes = claim_list_or_raise(scopes, "scopes")
        roles = claim_list_or_raise(roles, "roles")
        permissions = claim_list_or_raise(permissions, "permissions")
        metadata = metadata_or_raise(metadata)
        for _name, _value, _cap in (
                ("device_id", device_id, 128),
                ("session_id", session_id, 128),
                ("ip_address", ip_address, 64)):
            if _value is not None and optional_label_or_none(
                    _value, _cap) is None:
                raise ValueError(f"{_name} must be a bounded label")
        if user_agent is not None and optional_label_or_none(
                user_agent, 512, display=True) is None:
            raise ValueError("user_agent must be a bounded label")
        device_id = optional_label_or_none(device_id, 128)
        session_id = optional_label_or_none(session_id, 128)
        ip_address = optional_label_or_none(ip_address, 64)
        user_agent = optional_label_or_none(
            user_agent, 512, display=True)
        now = int(stable_now_epoch())

        if ttl is None:
            ttl = cfg[3] if token_type == TokenType.ACCESS else cfg[4]

        max_ttl = (
            MAX_ACCESS_TTL_SECONDS
            if token_type == TokenType.ACCESS
            else MAX_REFRESH_TTL_SECONDS
        )
        # Invalid ttl falls back to the type default, never the
        # ceiling; inf used to crash int() uncaught (duration-sweep).
        parsed_ttl = bounded_duration(ttl, low=0.0, high=float(max_ttl) * 1000)
        if parsed_ttl is None:
            ttl = cfg[3] if token_type == TokenType.ACCESS else cfg[4]
        else:
            ttl = int(parsed_ttl)
        if ttl <= 0:
            ttl = 1
        if ttl > max_ttl:
            logger.warning(
                "clamping %s token ttl for subject=%s from %ss to %ss",
                token_type.value, log_fingerprint(subject), ttl, max_ttl,
            )
            ttl = max_ttl

        payload = TokenPayload(
            sub=subject,
            iss=cfg[1],
            aud=cfg[2],
            exp=now + ttl,
            iat=now,
            nbf=now,
            jti=str(uuid.uuid4()),
            token_type=token_type,
            scopes=scopes,
            roles=roles,
            permissions=permissions,
            metadata=metadata,
            device_id=device_id,
            session_id=session_id,
            ip_address=ip_address,
            user_agent=user_agent,
        )

        # Track this JTI under its subject so revoke_all_user_tokens can find
        # it later. Append-only: individual revocations do not remove the JTI
        # here (harmless -- revoke_all re-adds to the blacklist idempotently).
        if type(self.__dict__.get("_subject_tokens")) is not dict:
            self._subject_tokens = {}
        if type(self.__dict__.get("_subject_token_expiry")) is not dict:
            self._subject_token_expiry = {}
        tracked = self._subject_tokens.setdefault(subject, set())
        if type(tracked) is not set or len(tracked) > 10000:
            # Tampered/huge index: reset rather than prune with
            # an O(n^2) min() loop (jwt-check-c).
            tracked = set()
            self._subject_tokens[subject] = tracked
        if len(self._subject_token_expiry) > 20000:
            # Global bound: expired entries for subjects that
            # never return otherwise grow without limit.
            for _jti, _exp in list(
                    self._subject_token_expiry.items()):
                if type(_exp) not in (int, float) or _exp <= now:
                    self._subject_token_expiry.pop(_jti, None)
            _excess = len(self._subject_token_expiry) - 10000
            if _excess > 0:
                _doomed = [item for item, _ in sorted(
                    self._subject_token_expiry.items(),
                    key=lambda kv: kv[1]
                    if type(kv[1]) in (int, float) else 0)[:_excess]]
                for _oldest in _doomed:
                    self._subject_token_expiry.pop(_oldest, None)
                _doomed_set = set(_doomed)
                for _set in self._subject_tokens.values():
                    if type(_set) is set:
                        _set.difference_update(_doomed_set)
        # Prune expired JTIs so the in-memory index cannot grow
        # without bound over a long-lived process; cap per
        # subject as a backstop (oldest first).
        for old_jti in list(tracked)[:10000]:
            _expiry = self._subject_token_expiry.get(old_jti, 0)
            if type(_expiry) not in (int, float) or _expiry <= now:
                tracked.discard(old_jti)
                self._subject_token_expiry.pop(old_jti, None)
        tracked.add(payload.jti)
        self._subject_token_expiry[payload.jti] = float(payload.exp)
        while len(tracked) > 1000:
            oldest = min(
                tracked,
                key=lambda item: self._subject_token_expiry.get(item, 0))
            tracked.discard(oldest)
            self._subject_token_expiry.pop(oldest, None)

        # Encode token
        token = jwt.encode(
            payload.to_dict(),
            self._get_signing_key(),
            algorithm=cfg[0],
        )

        # PyJWT >= 2.0 returns string
        if isinstance(token, bytes):
            token = token.decode()

        return token, payload

    def create_token_pair(
        self,
        subject: str,
        scopes: Optional[List[str]] = None,
        roles: Optional[List[str]] = None,
        permissions: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        device_id: Optional[str] = None,
        session_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Create access + refresh token pair.

        Returns:
            Dict with access_token, refresh_token, expires_in, token_type
        """
        access_token, access_payload = self.create_token(
            subject=subject,
            token_type=TokenType.ACCESS,
            scopes=scopes,
            roles=roles,
            permissions=permissions,
            ttl=self._cfg()[3],
            metadata=metadata,
            device_id=device_id,
            session_id=session_id,
            ip_address=ip_address,
            user_agent=user_agent,
        )

        refresh_token, refresh_payload = self.create_token(
            subject=subject,
            token_type=TokenType.REFRESH,
            scopes=scopes,
            roles=roles,
            permissions=permissions,
            ttl=self._cfg()[4],
            # 刷新令牌继承 access 的 metadata（kind / scope / client /
            # account_epoch 等），再补上本次 access 的 jti。旧代码这里只写
            # {"access_jti": ...}，导致 refresh_access_token 把无 kind 的
            # metadata 传进下一对令牌：第一次刷新签出的 access 仍有 kind
            # （原 refresh 自带），第二次刷新签出的 access 即丢 kind，
            # human 门禁端点全拒 403（Wave 3 B 线 run17 实测）。修法选
            # 「创建时保留」而非「刷新流重查身份库」：jwt 层不依赖身份库，
            # 刷新链自带 metadata 即可无限续期且语义不变；access_jti 后写，
            # 调用方 metadata 里即使有同名键也被本次值覆盖。
            #
            # 加强验收补（Hughes 2026-12-10 06:21 PST）：roles/permissions
            # 同样写进 refresh——登录路径（auth._issue_token_pair）本就
            # 直接给 refresh 带 roles/permissions；旧 create_token_pair 只
            # 给 access 写、不给 refresh 写，刷新链第二轮即丢 roles，
            # _is_admin_claim 翻转为 False、管理员在两次刷新后失权。
            # refresh 令牌不能当 access 用（validate_access_token 按类型
            # 拒绝），写进 refresh 的 roles 只在刷新时传回新 access，
            # 不扩大任何令牌的实际权限面。
            metadata={**metadata_or_raise(metadata), "access_jti": access_payload.jti},
            device_id=device_id,
            session_id=session_id,
            ip_address=ip_address,
            user_agent=user_agent,
        )

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "Bearer",
            # Actual (clamped) lifetimes, not the configured
            # values: a configured TTL above the ceiling used
            # to report e.g. 10**9 while exp was clamped.
            "expires_in": access_payload.exp - access_payload.iat,
            "refresh_expires_in": refresh_payload.exp
            - refresh_payload.iat,
            "scope": " ".join(access_payload.scopes),
        }

    def validate_token(
        self,
        token: str,
        expected_type: Optional[TokenType] = None,
        verify_exp: bool = True,
        verify_aud: bool = True,
    ) -> TokenPayload:
        """
        Validate and decode a JWT token.

        Raises:
            jwt.ExpiredSignatureError: Token expired
            jwt.InvalidTokenError: Token invalid
            jwt.InvalidAudienceError: Audience mismatch
        """
        # Check revocation first. If the blocklist cannot be read we must fail
        # CLOSED: treating "unknown" as "not revoked" would let a revoked token
        # through whenever the revocation store is unavailable.
        if type(verify_exp) is not bool or type(verify_aud) is not bool:
            raise jwt.InvalidTokenError("Token is malformed")
        if expected_type is not None \
                and type(expected_type) is not TokenType:
            raise jwt.InvalidTokenError("Token is malformed")
        cfg = self._cfg()
        judged_token = token_text_or_none(token)
        unverified = judged_jwt_payload(judged_token, cfg[0]) \
            if judged_token is not None else None
        if judged_token is None or unverified is None:
            raise jwt.InvalidTokenError("Token is malformed")
        token = judged_token
        try:
            jti = jti_or_none(unverified.get("jti"))
            # Either kind revoking this JTI kills the token:
            # checking only "access" let a revoked refresh
            # token pass validate_token()/introspection.
            if jti and (cfg[9].contains(jti, "access")
                        or cfg[9].contains(jti, "refresh")):
                raise jwt.InvalidTokenError("Token has been revoked")
        except IdentityStoreUnavailable:
            # 基础设施故障必须原样上抛，让上层回 503；绝不能在这里改口说
            # "令牌无效"（那会引导用户去改密码，而问题在本机数据库）。
            # 必须排在 ``except jwt.InvalidTokenError`` **之前**：本类现在
            # 属于该族（保证按"令牌不可用"捕获的调用方也会拒绝），但这里
            # 要保留独立语义与失败指标。
            _record_revocation_check_failure()
            raise
        except jwt.InvalidTokenError:
            raise  # Re-raise revocation check result
        except Exception as exc:
            logger.error(
                "token revocation check failed; rejecting token (fail-closed): %s",
                type(exc).__name__,
                exc_info=True,
            )
            _record_revocation_check_failure()
            raise IdentityStoreUnavailable(
                "Token revocation status unavailable"
            ) from exc

        # Full validation。过期判定**不交给 PyJWT**：它内部直接读系统墙钟，
        # 用户调时间或从休眠恢复时会把一批有效令牌判成过期、全员踢下线。
        # 这里改成先验签名/iss/aud，再用抗跳变的 ``stable_now_epoch`` 比对 exp。
        payload_data = jwt.decode(
            token,
            self._get_verification_key(),
            algorithms=[cfg[0]],
            issuer=cfg[1],
            audience=cfg[2] if verify_aud else None,
            options={
                "verify_exp": False,
                "verify_iat": False,
                # nbf 也不交给 PyJWT：它用**系统墙钟**判断"尚未生效"。用户把
                # 时间往回拨超过 leeway 时，所有已签发令牌的 nbf 都会落到
                # "未来"，已登录会话立刻 401、新登录令牌永远进不来。
                "verify_nbf": False,
                "verify_iss": True,
                "verify_aud": verify_aud,
                "require_exp": True,
                "require_iat": True,
                "require_nbf": False,
            },
            leeway=cfg[5],
        )

        try:
            payload = TokenPayload.from_dict(payload_data)
        except ValueError as exc:
            raise jwt.InvalidTokenError(str(exc)) from exc
        if not payload.sub or not payload.jti:
            raise jwt.InvalidTokenError(
                "Token is missing subject or jti")
        from src.common.expiry import epoch_expired, epoch_not_yet_valid

        now = stable_now_epoch()
        if payload.iat > now + cfg[5]:
            raise jwt.InvalidTokenError(
                "Token is not yet valid (iat is in the future)")
        _max_lifetime = (
            MAX_ACCESS_TTL_SECONDS
            if payload.token_type == TokenType.ACCESS
            else MAX_REFRESH_TTL_SECONDS)
        if payload.exp - payload.iat > _max_lifetime + cfg[5]:
            raise jwt.InvalidTokenError("Token lifetime is too long")
        if verify_exp and epoch_expired(
                payload.exp, now=now - cfg[5]):
            raise jwt.ExpiredSignatureError("Signature has expired")

        # nbf 用与 exp 同一套口径：抗跳变时钟 + leeway 的时钟偏差容忍。
        # 语义：``nbf`` 最多可以比当前稳定时间"快" ``leeway`` 秒；超过才算未来
        # 令牌。这样时间回拨不会把已登录用户锁在门外，也不会放宽真正的伪造。
        if epoch_not_yet_valid(payload.nbf, now=now, leeway=cfg[5]):
            raise jwt.InvalidTokenError(
                "Token is not yet valid (nbf is in the future)"
            )

        # Check token type
        if expected_type and payload.token_type != expected_type:
            raise jwt.InvalidTokenError(f"Expected token type {expected_type.value}, got {payload.token_type.value}")

        return payload

    def validate_access_token(self, token: str) -> TokenPayload:
        """Validate access token"""
        return self.validate_token(token, expected_type=TokenType.ACCESS)

    def decode_signature_only(
        self,
        token: str,
        verify_exp: bool = False,
    ) -> TokenPayload:
        """Verify the signature and standard claims but optionally ignore expiry.

        Used by ``/auth/logout``: revoking an already-expired token is
        harmless and idempotent, but we still refuse forged tokens. No
        revocation lookup is performed here.
        """
        if type(verify_exp) is not bool:
            raise jwt.InvalidTokenError("Token is malformed")
        cfg = self._cfg()
        judged_token = token_text_or_none(token)
        if judged_token is None or judged_jwt_payload(
                judged_token, cfg[0]) is None:
            raise jwt.InvalidTokenError("Token is malformed")
        payload_data = jwt.decode(
            judged_token,
            self._get_verification_key(),
            algorithms=[cfg[0]],
            issuer=cfg[1],
            audience=cfg[2],
            options={
                "verify_exp": False,
                "verify_iat": False,
                "verify_nbf": False,
                "verify_iss": True,
                "verify_aud": True,
                "require_exp": True,
                "require_iat": True,
                "require_nbf": False,
            },
            leeway=cfg[5],
        )
        try:
            payload = TokenPayload.from_dict(payload_data)
        except ValueError as exc:
            raise jwt.InvalidTokenError(str(exc)) from exc
        if not payload.sub or not payload.jti:
            raise jwt.InvalidTokenError(
                "Token is missing subject or jti")
        from src.common.expiry import epoch_expired, epoch_not_yet_valid

        now = stable_now_epoch()
        if payload.iat > now + cfg[5]:
            raise jwt.InvalidTokenError(
                "Token is not yet valid (iat is in the future)")
        _max_lifetime = (
            MAX_ACCESS_TTL_SECONDS
            if payload.token_type == TokenType.ACCESS
            else MAX_REFRESH_TTL_SECONDS)
        if payload.exp - payload.iat > _max_lifetime + cfg[5]:
            raise jwt.InvalidTokenError("Token lifetime is too long")
        if verify_exp and epoch_expired(
                payload.exp, now=now - cfg[5]):
            raise jwt.ExpiredSignatureError("Signature has expired")
        if epoch_not_yet_valid(payload.nbf, now=now, leeway=cfg[5]):
            raise jwt.InvalidTokenError(
                "Token is not yet valid (nbf is in the future)"
            )
        return payload

    def validate_refresh_token(self, token: str) -> TokenPayload:
        """Validate refresh token"""
        payload = self.validate_token(token, expected_type=TokenType.REFRESH)

        # Check refresh token revocation
        if self._cfg()[9].contains(payload.jti, "refresh"):
            raise jwt.InvalidTokenError("Refresh token has been revoked")

        return payload

    def refresh_access_token(
        self,
        refresh_token: str,
        rotate: bool = True,
    ) -> Dict[str, Any]:
        """
        Use refresh token to get new access token.

        Args:
            refresh_token: Refresh token string
            rotate: If True, issue new refresh token and revoke old one

        Returns:
            New token pair dict
        """
        if type(rotate) is not bool:
            raise jwt.InvalidTokenError("rotate must be a boolean")
        # Validate refresh token
        payload = self.validate_refresh_token(refresh_token)

        # 遗留 refresh 令牌（修复前 create_token_pair 签发，metadata 只有
        # access_jti、无 kind）：拒绝刷新，不降级。理由：kind 是 human 门禁
        # 的唯一依据，jwt 层无法凭空补一个 kind；降级会签出无 kind 的
        # access，调用方在 human 端点上拿 403“不是个人账号”，比 401 请
        # 重新登录更误导。影响面：仅持有修复前签发的 refresh（最长 7 天
        # TTL）的会话，刷新时回 401 请重新登录一次；登录路径
        # （_issue_token_pair）签发的 refresh 自带 kind，不受影响。拒绝时
        # 不吊销旧 refresh：它本就换不出可用 access，留到自然过期即可。
        if not (payload.metadata or {}).get("kind"):
            raise jwt.InvalidTokenError(
                "Refresh token predates kind tracking; please sign in again"
            )

        # Revoke old refresh token if rotating. 原子吊销（CAS）：并发
        # 拿同一旧 refresh 来换时只有第一个写入吊销行的能继续签发，
        # 其余在这里按已吊销拒绝——先 validate 后 revoke 的旧顺序下
        # 两路都能通过校验、各换一对，轮换语义在竞态下不成立。
        if rotate:
            claimed = self._cfg()[9].add_if_absent(
                payload.jti,
                kind="refresh",
                expires_at=payload.exp or self._revocation_ttl(),
                subject=payload.sub,
            )
            if not claimed:
                raise jwt.InvalidTokenError("Refresh token has been revoked")

        # Create new token pair. grant=refresh 标记刷新签发：离席锁
        # 的新鲜认证基线只认非 refresh 令牌的 iat，刷新不是再认证、
        # 不破锁（idle_lock.check_locked）。
        return self.create_token_pair(
            subject=payload.sub,
            scopes=payload.scopes,
            roles=payload.roles,
            permissions=payload.permissions,
            metadata={**(payload.metadata or {}), "grant": "refresh"},
            device_id=payload.device_id,
            session_id=payload.session_id,
            ip_address=payload.ip_address,
            user_agent=payload.user_agent,
        )

    def revoke_token(self, token: str) -> bool:
        """Revoke a token by recording its JTI in the durable blocklist.

        The signature is verified first (expiry ignored): an
        unverified decode let anyone who knew a victim JTI
        revoke it with a forged token, and pollute the store
        with arbitrary rows (token-check-b).
        """
        try:
            payload = self.decode_signature_only(
                token, verify_exp=False)
        except Exception:
            return False
        kind = "refresh" if payload.token_type == TokenType.REFRESH \
            else "access"
        try:
            self._cfg()[9].add(
                payload.jti,
                kind=kind,
                expires_at=payload.exp,
                subject=payload.sub,
            )
        except Exception:
            return False
        return True

    def _revocation_ttl(self) -> float:
        """Conservative lifetime for a JTI revoked without a known ``exp``."""
        cfg = self._cfg()
        return stable_now_epoch() + max(
            3600.0, float(cfg[3]), float(cfg[4]))

    def revoke_token_by_jti(self, jti: str) -> None:
        """Revoke an access token by JTI."""
        self._cfg()[9].add(jti, kind="access", expires_at=self._revocation_ttl())

    def revoke_refresh_token(self, jti: str) -> None:
        """Revoke a refresh token by JTI."""
        self._cfg()[9].add(jti, kind="refresh", expires_at=self._revocation_ttl())

    def revoke_all_user_tokens(self, subject: str) -> int:
        """Revoke every token currently minted for ``subject``.

        Works off the in-memory subject->JTI index maintained in
        :meth:`create_token`. Returns the number of JTIs revoked. A ``0`` here
        means the subject had no tracked tokens -- it is an honest "nothing to
        revoke", NOT a silent success pretending tokens were killed.

        Scope/limitations (honest, not hidden):
          * Revocations are durable (SQLite) and therefore survive restarts and
            are visible to every worker process sharing the store.
          * Only tokens minted *after* this handler instance started tracking
            are covered.
        """
        judged = subject_or_none(subject)
        if judged is None:
            return 0
        subject = judged
        if type(self.__dict__.get("_subject_tokens")) is not dict:
            return 0
        tracked = self._subject_tokens.pop(subject, set())
        if type(tracked) is not set or len(tracked) > 10000:
            return 0
        jtis = {jti for jti in
                (jti_or_none(item) for item in tracked) if jti}
        for _jti in jtis:
            self._subject_token_expiry.pop(_jti, None)
        expiry = self._revocation_ttl()
        for jti in jtis:
            self._cfg()[9].add(
                jti, kind="access", expires_at=expiry, subject=subject
            )
            self._cfg()[9].add(
                jti, kind="refresh", expires_at=expiry, subject=subject
            )
        return len(jtis)

    def revoke_all_user_tokens_except(
        self, subject: str, keep_jtis: Collection[str]
    ) -> int:
        """吊销 ``subject`` 名下除 ``keep_jtis`` 外的全部令牌。

        与 :meth:`revoke_all_user_tokens` 同一机制（进程内 subject→JTI
        索引 + 持久吊销表），只多一个"当前这次登录除外"：保留的 JTI
        不进吊销表、仍留在追踪索引里，下次再踢还能踢掉它。
        返回实际吊销的 JTI 数；``0`` = 该账号没有别的、可追踪的令牌，
        是老实的"没什么可踢"，不是假装踢掉了。
        """
        judged = subject_or_none(subject)
        if judged is None:
            return 0
        subject = judged
        # Exact bounded container only: an evil/unbounded iterator
        # previously ran (and secret-scanned) without limit.
        if type(keep_jtis) is str:
            keep_items = [keep_jtis]
        elif type(keep_jtis) in (list, tuple, set, frozenset) \
                and len(keep_jtis) <= 10000:
            keep_items = list(keep_jtis)
        else:
            raise ValueError("keep_jtis must be a bounded collection")
        keep = {item for item in
                (jti_or_none(entry) for entry in keep_items) if item}
        if type(self.__dict__.get("_subject_tokens")) is not dict:
            return 0
        tracked = self._subject_tokens.get(subject, set())
        if type(tracked) is not set or len(tracked) > 10000:
            return 0
        tracked = {jti for jti in
                   (jti_or_none(item) for item in tracked) if jti}
        doomed = {jti for jti in tracked if jti not in keep}
        expiry = self._revocation_ttl()
        for jti in doomed:
            self._cfg()[9].add(
                jti, kind="access", expires_at=expiry, subject=subject
            )
            self._cfg()[9].add(
                jti, kind="refresh", expires_at=expiry, subject=subject
            )
        self._subject_tokens[subject] = set(tracked) - doomed
        for _jti in doomed:
            self._subject_token_expiry.pop(_jti, None)
        return len(doomed)

    def introspect_token(self, token: str) -> Dict[str, Any]:
        """Introspect token (RFC 7662)"""
        try:
            payload = self.validate_token(token, verify_exp=True)
            return {
                "active": True,
                "scope": " ".join(payload.scopes),
                "client_id": optional_label_or_none(
                    (payload.metadata or {}).get("client_id"), 128),
                "username": payload.sub,
                "token_type": payload.token_type.value,
                "exp": payload.exp,
                "iat": payload.iat,
                "nbf": payload.nbf,
                "sub": payload.sub,
                "aud": payload.aud,
                "iss": payload.iss,
                "jti": payload.jti,
            }
        except Exception:
            return {"active": False}

    def get_token_info(self, token: str) -> Optional[Dict[str, Any]]:
        """Get token info without full validation (for debugging)"""
        judged = token_text_or_none(token)
        if judged is None:
            return None
        # Strict segments (duplicate keys / key-injection header
        # params read None) and secret entries never ride out of
        # this unverified debug face.
        payload = judged_jwt_payload(judged, self._cfg()[0])
        return cleaned_jwt_info(payload) if payload else None


# Convenience functions
_default_handler: Optional[JWTHandler] = None

#: Guards lazy creation of :data:`_default_handler`. Without it, two threads
#: racing the first :func:`get_jwt_handler` call can each build a handler
#: with a different random per-process signing key, and tokens minted by the
#: loser fail verification against the winner's key (401 AUTH_TOKEN_INVALID).
_default_handler_lock = threading.Lock()

#: Environment variables that pin the signing key to something durable.
#:
#: Without these a ``JWTHandler`` generates its keys in ``__init__``, which
#: means the key lives exactly as long as the process. That is fine for a
#: single-process dev run, and quietly wrong for a deployment:
#:
#:   * a restart invalidates every token -- every signed-in user is logged out
#:     for no reason they can see;
#:   * a deployment that runs more than one worker/replica mints tokens in one
#:     process and validates them in another, so a fresh login fails on the
#:     very next request. Login "works" and the console is still unusable.
#:
#: A key supplied through the environment makes every process share the same
#: one, which is the whole requirement. ``JARVIS_JWT_SECRET`` covers the
#: symmetric case (HS256/HS512); the PEM pair covers the asymmetric one
#: (RS256/RS512), where only the public key is ever needed to verify.
JWT_SECRET_ENV = "JARVIS_JWT_SECRET"

#: Names older deployments already use for the same secret. ``docker-compose
#: .yml`` sets ``JWT_SECRET`` and ``docker-compose.prod.yml`` sets
#: ``JWT_SECRET_KEY``; until now the code read neither, so those declarations
#: were silently ignored and every process still minted its own key. Honouring
#: them lets an existing deployment stop being broken by editing nothing.
#: 旧名回退：已安装的旧部署仍设 LIUHAO_JWT_SECRET，照收（新名优先）。
JWT_SECRET_ENV_ALIASES = ("LIUHAO_JWT_SECRET", "JWT_SECRET_KEY", "JWT_SECRET")

JWT_PRIVATE_KEY_ENV = "JARVIS_JWT_PRIVATE_KEY"
JWT_PUBLIC_KEY_ENV = "JARVIS_JWT_PUBLIC_KEY"
JWT_ALGORITHM_ENV = "JARVIS_JWT_ALGORITHM"

#: JWT 签名密钥的 DPAPI 熵；与模型/身份密钥不可互换。
JWT_SECRET_DPAPI_PURPOSE = b"jwt-signing-secret-v1"

#: 允许显式指定 app.env 路径（安装器/测试用）。未设置时按数据目录发现。
APP_ENV_FILE_ENV = "JARVIS_APP_ENV_FILE"

#: Values that are plainly not secrets. A *known* signing key is worse than a
#: random one -- anyone who has read this repository could mint tokens -- so a
#: placeholder is treated as "not configured" rather than trusted. Compared
#: case-insensitively.
_PLACEHOLDER_SECRETS = frozenset({
    "replace-me", "change-me", "changeme", "your-secret-key",
    "secret", "***", "xxx", "todo", "password",
})


class _UnreadableJwtSecret(Exception):
    """app.env 里的密钥带机器绑定版本头，但本机解不开。

    不向外抛 ``pywintypes.error``，由 :func:`get_jwt_handler` 转成中文告警 +
    本次进程临时密钥（不覆盖磁盘上的旧密文）。
    """

    def __init__(self, name: str, message: str) -> None:
        self.name = name
        super().__init__(message)


def _app_env_candidates() -> List[Path]:
    """可能承载 ``JARVIS_JWT_SECRET`` 的 app.env 路径（去重、保持优先级）。"""
    explicit = (os.environ.get(APP_ENV_FILE_ENV) or "").strip()
    if explicit:
        return [Path(explicit)]
    candidates: List[Path] = []
    data_dir = (os.environ.get("JARVIS_DATA_DIR") or "").strip()
    if data_dir:
        candidates.append(Path(data_dir) / "config" / "app.env")
    local = (os.environ.get("LOCALAPPDATA") or "").strip()
    if local:
        candidates.append(Path(local) / "Jarvis" / "data" / "config" / "app.env")
    repo_root = Path(__file__).resolve().parents[2]
    candidates.append(repo_root / "config" / "app.env")
    seen: Set[str] = set()
    unique: List[Path] = []
    for item in candidates:
        key = str(item)
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return unique


def _migrate_app_env_secret(name: str, plain: str) -> bool:
    """把 app.env 里的明文 JWT 密钥原子替换成 DPAPI 包裹形态。

    只改**值恰好等于**当前环境变量值的那一行，避免误改运维手工注入的
    其它配置；文件不存在或没匹配时不写盘（容器/测试用环境变量直连）。
    失败只告警，本次仍用明文密钥正常启动。
    """
    if os.name != "nt":
        return False
    for path in _app_env_candidates():
        if not path.is_file():
            continue
        # 与 app_env_secrets 的迁移共用同一把锁（读全量→替换
        # 自己那行→整份覆盖），防后写者还原先写者的包裹行。
        try:
            lock_ctx = exclusive_file_lock(
                f"{path}.lock", description="app.env")
            lock_ctx.__enter__()
        except Exception:  # noqa: BLE001 - 迁移失败不得阻断启动
            return False
        try:
            try:
                original = path.read_text(encoding="utf-8")
            except OSError:
                continue
            newline = "\r\n" if "\r\n" in original else "\n"
            prefix = f"{name}="
            lines = original.splitlines(keepends=True)
            target = None
            for index, line in enumerate(lines):
                parsed = parse_env_line(line.rstrip("\r\n"))
                if parsed is not None and parsed[0] == name and parsed[1] == plain:
                    target = index
                    break
            if target is None:
                continue
            tmp = None
            try:
                wrapped = wrap_machine_bound(
                    plain.encode("utf-8"), purpose=JWT_SECRET_DPAPI_PURPOSE
                ).decode("ascii")
                lines[target] = prefix + wrapped + newline
                tmp = path.with_name(
                    f".{path.name}.migrate-{os.getpid()}-{secrets.token_hex(4)}.tmp"
                )
                tmp.write_text("".join(lines), encoding="utf-8", newline="")
                try:
                    from ..common.windows_acl import tighten_current_user_only

                    tighten_current_user_only(tmp)
                except Exception:  # noqa: BLE001 - ACL 加固失败不阻断迁移
                    pass
                os.replace(tmp, path)
                tmp = None
                logger.info("JWT 签名密钥已迁移为 DPAPI 机器绑定格式：%s", log_fingerprint(path))
                return True
            except Exception as exc:  # noqa: BLE001 - 迁移失败不得阻断启动
                logger.warning(
                    "JWT 签名密钥自动迁移失败（%s）：%s；本次继续使用明文密钥运行，"
                    "原文件未被覆盖。下次启动会再次尝试。",
                    log_fingerprint(path),
                    type(exc).__name__,
                )
                return False
            finally:
                if tmp is not None:
                    try:
                        tmp.unlink(missing_ok=True)
                    except OSError:
                        pass
        finally:
            lock_ctx.__exit__(None, None, None)
    return False


def _configured_secret() -> Optional[tuple]:
    """Return ``(name, value)`` for the first usable secret in the environment.

    Skips empty values and known placeholders (loudly -- a placeholder that is
    quietly ignored is how the deployment got here). Returns ``None`` when no
    variable supplies a usable secret.

    值可以带 ``JARVIS-DPAPI-1:`` 版本头（第一启动时由本函数把明文迁移成
    这种形态）。带版本头但本机解不开时抛 :class:`_UnreadableJwtSecret`，
    调用方据此给中文提示，而不是把底层 traceback 甩给用户。
    """
    for name in (JWT_SECRET_ENV, *JWT_SECRET_ENV_ALIASES):
        raw = os.environ.get(name, "").strip()
        if not raw:
            continue
        if is_machine_bound_payload(raw):
            try:
                secret_bytes, _mode = unwrap_machine_bound(
                    raw, purpose=JWT_SECRET_DPAPI_PURPOSE
                )
            except MachineBoundKeyError as exc:
                raise _UnreadableJwtSecret(name, str(exc)) from None
            secret = secret_bytes.decode("utf-8", "ignore")
        else:
            secret = raw
            _migrate_app_env_secret(name, raw)
        if secret.lower() in _PLACEHOLDER_SECRETS:
            logger.warning(
                "%s is a placeholder, not a secret; ignoring it. A known "
                "signing key would let anyone forge tokens. value=%s",
                name, log_fingerprint(secret),
            )
            continue
        return name, secret
    return None


def _handler_from_env() -> Optional[JWTHandler]:
    """Build a handler from a signing key pinned in the environment.

    Returns ``None`` when nothing usable is configured, so the caller can fall
    back to per-process keys exactly as before. Raises when the configuration
    is self-contradictory (a symmetric secret paired with an asymmetric
    algorithm): that is a misconfiguration which would otherwise be discovered
    only as "every login fails", so it fails loudly and early instead.
    """
    configured = _configured_secret()
    private_key = os.environ.get(JWT_PRIVATE_KEY_ENV, "").strip()
    public_key = os.environ.get(JWT_PUBLIC_KEY_ENV, "").strip()
    algorithm = os.environ.get(JWT_ALGORITHM_ENV, "").strip()

    if private_key and public_key:
        return JWTHandler(algorithm=algorithm or "RS256",
                          private_key=private_key, public_key=public_key)
    if private_key or public_key:
        raise RuntimeError(
            f"{JWT_PRIVATE_KEY_ENV} and {JWT_PUBLIC_KEY_ENV} must be set together"
        )
    if configured:
        name, secret = configured
        if algorithm.startswith("RS"):
            raise RuntimeError(
                f"{name} is set but {JWT_ALGORITHM_ENV}={algorithm} is "
                f"asymmetric; provide {JWT_PRIVATE_KEY_ENV}/{JWT_PUBLIC_KEY_ENV} "
                "instead of a secret"
            )
        if name != JWT_SECRET_ENV:
            logger.warning(
                "using %s for the JWT signing key; prefer %s so the intent is "
                "explicit.", name, JWT_SECRET_ENV,
            )
        return JWTHandler(algorithm=algorithm or "HS256", secret_key=secret)
    return None


def _create_default_handler() -> JWTHandler:
    """Build the process-wide default handler (called once, under ``_default_handler_lock``).

    Prefers a signing key pinned in the environment (see the ``*_ENV``
    constants above); falls back to a per-process key and says so, because an
    ephemeral key silently drops sessions on restart and cannot be shared
    between workers.
    """
    unreadable: Optional[_UnreadableJwtSecret] = None
    try:
        handler = _handler_from_env()
    except _UnreadableJwtSecret as exc:
        unreadable = exc
        handler = None
    if unreadable is not None:
        # 换机器/换 Windows 用户：app.env 里的密文本机解不开。这里用
        # 本次进程的临时随机密钥继续启动（不写盘、不覆盖旧密文），并把
        # 恢复步骤用中文说清楚；绝不能静默生成新密钥覆盖旧值。
        logger.warning(
            "本机密钥无法在此机器解密，请用账号备份包恢复或重新生成。\n"
            "       变量：%s\n"
            "       可执行步骤：\n"
            "         1) 回到原电脑，在「设置 → 账号与备份」导出带口令的账号备份包；\n"
            "         2) 在新电脑导入该备份包后重启；\n"
            "         3) 若原电脑不可用，请重新注册管理员账号，系统会用新电脑的密钥重新签发令牌。\n"
            "       注意：本次不会覆盖 app.env 里的旧密文，但所有旧登录令牌已失效，需要重新登录。",
            unreadable.name,
        )
        handler = JWTHandler()
    if handler is None:
        if is_production():
            # Fail-CLOSED: an ephemeral, per-process signing key silently
            # drops every session on restart and cannot be shared across
            # workers. Refuse autonomous execution rather than degrade
            # security by minting tokens with a throwaway key.
            raise SecretBackendUnavailable(
                f"no durable JWT signing key configured (set {JWT_SECRET_ENV} "
                "or the RSA key env vars). Refusing to run in production "
                "with an ephemeral, per-process key."
            )
        logger.warning(
            "no %s in the environment: signing keys are generated for this "
            "process only, so tokens do not survive a restart and are not "
            "shared across workers. Set %s for a durable deployment.",
            JWT_SECRET_ENV, JWT_SECRET_ENV,
        )
        handler = JWTHandler()
    return handler


def get_jwt_handler() -> JWTHandler:
    """Get the process-wide default JWT handler.

    Double-checked locking: without the lock, two threads racing the first
    call can each build a handler with a different random per-process key,
    and tokens minted by the loser fail verification against the winner's
    key (401 AUTH_TOKEN_INVALID). Creation itself lives in
    :func:`_create_default_handler`, called exactly once under the lock.
    """
    global _default_handler
    if _default_handler is None:
        with _default_handler_lock:
            if _default_handler is None:
                _default_handler = _create_default_handler()
    return _default_handler


def create_access_token(
    subject: str,
    scopes: Optional[List[str]] = None,
    **kwargs
) -> tuple[str, TokenPayload]:
    """Create access token"""
    return get_jwt_handler().create_token(
        subject=subject,
        token_type=TokenType.ACCESS,
        scopes=scopes,
        **kwargs
    )


def create_refresh_token(
    subject: str,
    scopes: Optional[List[str]] = None,
    **kwargs
) -> tuple[str, TokenPayload]:
    """Create refresh token"""
    return get_jwt_handler().create_token(
        subject=subject,
        token_type=TokenType.REFRESH,
        scopes=scopes,
        **kwargs
    )


def validate_token(token: str, **kwargs) -> TokenPayload:
    """Validate token"""
    return get_jwt_handler().validate_token(token, **kwargs)
