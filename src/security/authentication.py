"""
Authentication system for Jarvis AI OS.

Provides API key authentication, token-based auth (JWT interface), session
management, MFA interface, password hashing/verification, login attempt
tracking with lockout, auth event logging, and token refresh/revocation.
"""

from __future__ import annotations

import hmac
import secrets
import time
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional

from .encryption import HashAlgorithm, PasswordHasher, SecureRandom


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------


class AuthMethod(str, Enum):
    """Supported authentication methods."""

    API_KEY = "api_key"
    JWT = "jwt"
    SESSION = "session"
    PASSWORD = "password"
    MFA = "mfa"


class AuthStatus(str, Enum):
    """Authentication status values."""

    SUCCESS = "success"
    FAILURE = "failure"
    LOCKED = "locked"
    PENDING = "pending"
    EXPIRED = "expired"
    REVOKED = "revoked"


class AuthTokenType(str, Enum):
    """Types of authentication tokens."""

    ACCESS = "access"
    REFRESH = "refresh"
    API_KEY = "api_key"
    RESET = "reset"
    VERIFICATION = "verification"


class MfaMethod(str, Enum):
    """Supported MFA methods."""

    TOTP = "totp"
    SMS = "sms"
    EMAIL = "email"
    WEBAUTHN = "webauthn"
    BACKUP_CODE = "backup_code"


# ---------------------------------------------------------------------------
# Dataclasses
# ---------------------------------------------------------------------------


@dataclass
class AuthResult:
    """Result of an authentication attempt."""

    success: bool
    status: AuthStatus
    user_id: Optional[str] = None
    method: Optional[AuthMethod] = None
    token: Optional[str] = None
    expires_at: Optional[float] = None
    message: Optional[str] = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        from src.common.auth_value import (
            auth_metadata_or_none, auth_principal_or_none,
            auth_text_or_none, auth_token_or_none)
        from src.common.session_value import session_epoch_or_none

        if not isinstance(self.success, bool):
            raise ValueError("invalid success")
        if not isinstance(self.status, AuthStatus):
            raise ValueError("invalid status")
        if self.user_id is not None:
            user = auth_principal_or_none(self.user_id)
            if user is None:
                raise ValueError("invalid user_id")
            self.user_id = user
        if self.method is not None and \
                not isinstance(self.method, AuthMethod):
            raise ValueError("invalid method")
        if self.token is not None and \
                auth_token_or_none(self.token) is None:
            raise ValueError("invalid token")
        if self.expires_at is not None and \
                session_epoch_or_none(self.expires_at) is None:
            raise ValueError("invalid expires_at")
        self.message = auth_text_or_none(self.message, 512)
        metadata = auth_metadata_or_none(self.metadata)
        if metadata is None:
            raise ValueError("invalid metadata")
        self.metadata = metadata


@dataclass
class Session:
    """Represents a user session (shape judged at construction).

    Session check 2026-12-27: direct construction previously
    stored container ids/users, NaN expiry (never expires) and
    ``is_active="false"`` (truthy) verbatim.  Judgement delegates
    to ``src.common.session_value`` (sole session authority).
    """

    session_id: str
    user_id: str
    created_at: float
    expires_at: float
    last_activity_at: float
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    is_active: bool = True
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        from src.common.session_value import (
            session_epoch_or_none, session_lookup_key_or_none,
            session_principal_or_none,
            session_text_clean)

        if session_lookup_key_or_none(self.session_id) is None:
            raise ValueError("invalid session_id")
        user = session_principal_or_none(self.user_id)
        if user is None:
            raise ValueError("invalid user_id")
        self.user_id = user
        for name in ("created_at", "expires_at", "last_activity_at"):
            if session_epoch_or_none(getattr(self, name)) is None:
                raise ValueError(f"invalid {name}")
        if not isinstance(self.is_active, bool):
            raise ValueError("invalid is_active")
        for name, cap in (("ip_address", 64), ("user_agent", 512)):
            value = getattr(self, name)
            if value is None:
                continue
            text = session_text_clean(value, cap)
            if not text:
                raise ValueError(f"invalid {name}")
            setattr(self, name, text)
        from src.common.auth_value import auth_metadata_or_none
        metadata = auth_metadata_or_none(self.metadata)
        if metadata is None:
            raise ValueError("invalid metadata")
        self.metadata = metadata


@dataclass
class LoginAttempt:
    """Tracks a login attempt for rate limiting / lockout.

    Shape judged at construction (tracker check 2026-12-27):
    container ids, ``success="false"`` and inf/NaN timestamps
    previously landed verbatim.  Judgement delegates to
    ``src.common.tracker_value`` (sole tracker authority).
    """

    user_id: Optional[str]
    ip_address: str
    success: bool
    timestamp: float
    method: AuthMethod
    reason: Optional[str] = None

    def __post_init__(self) -> None:
        from src.common.tracker_value import (
            tracker_epoch_or_none, tracker_ip_or_none,
            tracker_principal_or_none, tracker_reason_clean)

        if self.user_id is not None:
            user = tracker_principal_or_none(self.user_id)
            if user is None:
                raise ValueError("invalid user_id")
            self.user_id = user
        ip = tracker_ip_or_none(self.ip_address)
        if ip is None:
            raise ValueError("invalid ip_address")
        self.ip_address = ip
        if not isinstance(self.success, bool):
            raise ValueError("invalid success")
        if tracker_epoch_or_none(self.timestamp) is None:
            raise ValueError("invalid timestamp")
        if not isinstance(self.method, AuthMethod):
            raise ValueError("invalid method")
        self.reason = tracker_reason_clean(self.reason) or None


@dataclass
class AuthEvent:
    """Represents an authentication event for audit logging."""

    event_id: str
    event_type: str
    user_id: Optional[str]
    method: AuthMethod
    status: AuthStatus
    timestamp: float
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        from src.common.auth_value import (
            auth_event_type_or_none, auth_metadata_or_none,
            auth_principal_or_none, auth_text_or_none)
        from src.common.session_value import (
            session_epoch_or_none, session_lookup_key_or_none)

        if session_lookup_key_or_none(self.event_id) is None:
            raise ValueError("invalid event_id")
        if auth_event_type_or_none(self.event_type) is None:
            raise ValueError("invalid event_type")
        if self.user_id is not None:
            user = auth_principal_or_none(self.user_id)
            if user is None:
                raise ValueError("invalid user_id")
            self.user_id = user
        if not isinstance(self.method, AuthMethod):
            raise ValueError("invalid method")
        if not isinstance(self.status, AuthStatus):
            raise ValueError("invalid status")
        if session_epoch_or_none(self.timestamp) is None:
            raise ValueError("invalid timestamp")
        self.ip_address = auth_text_or_none(self.ip_address, 64)
        self.user_agent = auth_text_or_none(self.user_agent, 512)
        metadata = auth_metadata_or_none(self.metadata)
        if metadata is None:
            raise ValueError("invalid metadata")
        self.metadata = metadata


# ---------------------------------------------------------------------------
# JWT Authentication Interface
# ---------------------------------------------------------------------------


class JwtManager:
    """JWT token management interface.

    Uses the pyjwt library (already a project dependency).
    Supports access tokens, refresh tokens, and revocation.
    Shapes judged via ``src.common.auth_value`` (auth check
    2026-12-27): extra claims can no longer override reserved
    claims (sub/type/exp/iss/jti), and revoke-all really revokes.
    """

    def __init__(
        self,
        secret_key: str,
        algorithm: str = "HS256",
        access_token_ttl: int = 3600,  # 1 hour
        refresh_token_ttl: int = 604800,  # 7 days
        issuer: str = "jarvis-ai-os",
    ) -> None:
        from src.common.auth_value import (
            HS_ALGORITHMS, auth_hs_secret_or_none,
            auth_issuer_or_none, auth_ttl_or_none)

        algo = algorithm if type(algorithm) is str \
            and algorithm in HS_ALGORITHMS else None
        secret = auth_hs_secret_or_none(secret_key, algo)
        access_ttl = auth_ttl_or_none(access_token_ttl, 30 * 86400)
        refresh_ttl = auth_ttl_or_none(refresh_token_ttl, 366 * 86400)
        iss = auth_issuer_or_none(issuer)
        if secret is None or algo is None or access_ttl is None or \
                refresh_ttl is None or iss is None:
            raise ValueError("invalid jwt manager configuration")
        self._secret = secret
        self._algorithm = algo
        self._access_ttl = access_ttl
        self._refresh_ttl = refresh_ttl
        self._issuer = iss
        self._revoked_tokens: set[str] = set()
        self._revoked_users: dict[str, float] = {}
        # Judged config snapshot: tampering the public/private
        # attributes afterwards (secret/algorithm/ttl/issuer or
        # swapping the revocation containers) must not widen
        # mint/verify (jwt-check-b).
        self._judged_config = (
            secret, algo, access_ttl, refresh_ttl, iss,
            self._revoked_tokens, self._revoked_users)

    def _cfg(self):
        snapshot = self.__dict__.get("_judged_config")
        if type(snapshot) is not tuple or len(snapshot) != 7:
            return None
        secret, algo, access_ttl, refresh_ttl, iss, \
            revoked_tokens, revoked_users = snapshot
        from src.common.auth_value import (
            auth_hs_secret_or_none, auth_issuer_or_none,
            auth_ttl_or_none)
        if auth_hs_secret_or_none(secret, algo) != secret \
                or auth_ttl_or_none(access_ttl, 30 * 86400) \
                != access_ttl \
                or auth_ttl_or_none(refresh_ttl, 366 * 86400) \
                != refresh_ttl \
                or auth_issuer_or_none(iss) != iss \
                or type(revoked_tokens) is not set \
                or type(revoked_users) is not dict \
                or self.__dict__.get("_revoked_tokens") \
                is not revoked_tokens \
                or self.__dict__.get("_revoked_users") \
                is not revoked_users:
            return None
        return snapshot

    def _mint(self, user_id, token_type, ttl, scopes, extra_claims):
        import jwt
        from src.common.auth_value import (
            auth_claims_or_none, auth_principal_or_none,
            auth_scopes_or_none)

        user = auth_principal_or_none(user_id)
        cfg = self._cfg()
        if cfg is None:
            raise ValueError("invalid jwt manager configuration")
        judged_scopes = auth_scopes_or_none(scopes)
        claims = auth_claims_or_none(extra_claims)
        if user is None or judged_scopes is None or claims is None:
            raise ValueError("invalid token request")
        now = time.time()
        expires_at = now + ttl
        payload = dict(claims)
        payload.update({
            "sub": user,
            "iat": int(now),
            "exp": int(expires_at),
            "jti": str(uuid.uuid4()),
            "iss": cfg[4],
            "type": token_type.value,
            "scopes": judged_scopes,
        })
        token = jwt.encode(payload, cfg[0], algorithm=cfg[1])
        return token, expires_at

    def create_access_token(
        self,
        user_id: str,
        scopes: Optional[list[str]] = None,
        extra_claims: Optional[dict[str, Any]] = None,
    ) -> tuple[str, float]:
        """Create a new access token (token, expires_at)."""
        cfg = self._cfg()
        if cfg is None:
            raise ValueError("invalid jwt manager configuration")
        return self._mint(user_id, AuthTokenType.ACCESS,
                          cfg[2], scopes, extra_claims)

    def create_refresh_token(
        self,
        user_id: str,
        extra_claims: Optional[dict[str, Any]] = None,
    ) -> tuple[str, float]:
        """Create a new refresh token."""
        cfg = self._cfg()
        if cfg is None:
            raise ValueError("invalid jwt manager configuration")
        return self._mint(user_id, AuthTokenType.REFRESH,
                          cfg[3], None, extra_claims)

    def verify_token(self, token: str) -> Optional[dict[str, Any]]:
        """Verify a JWT token; None if invalid/expired/revoked."""
        import jwt
        from src.common.auth_value import (
            auth_token_or_none, judged_payload_or_none)

        judged = auth_token_or_none(token)
        cfg = self._cfg()
        if judged is None or cfg is None:
            return None
        # Strict segments first: duplicate keys / jku headers
        # must not ride PyJWT's last-wins decode (jwt-check-b).
        from src.common.token_value import judged_jwt_payload
        if judged_jwt_payload(judged, cfg[1]) is None:
            return None
        try:
            payload = jwt.decode(
                judged,
                cfg[0],
                algorithms=[cfg[1]],
                issuer=cfg[4],
            )
        except jwt.InvalidTokenError:
            return None
        payload = judged_payload_or_none(payload)
        if payload is None:
            return None
        jti = payload.get("jti")
        if jti and jti in cfg[5]:
            return None
        revoked_at = cfg[6].get(payload["sub"])
        if revoked_at is not None:
            iat = payload.get("iat")
            if not isinstance(iat, (int, float)) or iat <= revoked_at:
                return None
        return payload

    def refresh_token(
        self, refresh_token: str
    ) -> Optional[tuple[str, str, float]]:
        """Rotate a refresh token into a new token pair."""
        payload = self.verify_token(refresh_token)
        if payload is None or \
                payload.get("type") != AuthTokenType.REFRESH.value:
            return None
        jti = payload.get("jti")
        cfg = self._cfg()
        if cfg is None:
            return None
        if jti:
            cfg[5].add(jti)
        new_access, exp = self.create_access_token(payload["sub"])
        new_refresh, _ = self.create_refresh_token(payload["sub"])
        return new_access, new_refresh, exp

    def revoke_token(self, token: str) -> bool:
        """Revoke a token by its JTI (signature still verified)."""
        import jwt
        from src.common.auth_value import (
            auth_token_or_none, judged_payload_or_none)

        judged = auth_token_or_none(token)
        cfg = self._cfg()
        if judged is None or cfg is None:
            return False
        from src.common.token_value import judged_jwt_payload
        if judged_jwt_payload(judged, cfg[1]) is None:
            return False
        try:
            payload = jwt.decode(
                judged,
                cfg[0],
                algorithms=[cfg[1]],
                issuer=cfg[4],
                options={"verify_exp": False},
            )
        except jwt.InvalidTokenError:
            return False
        payload = judged_payload_or_none(payload)
        if payload is None or not payload.get("jti"):
            return False
        if len(cfg[5]) >= 100000:
            cfg[5].clear()
        cfg[5].add(payload["jti"])
        return True

    def revoke_all_for_user(self, user_id: str) -> int:
        """Revoke every token minted for a user up to now.

        Previously this only added an unchecked marker and
        returned 1 while tokens stayed valid (fake revocation).
        """
        from src.common.auth_value import auth_principal_or_none

        user = auth_principal_or_none(user_id)
        cfg = self._cfg()
        if user is None or cfg is None:
            return 0
        if len(cfg[6]) >= 100000:
            cfg[6].clear()
        cfg[6][user] = time.time()
        return 1


# ---------------------------------------------------------------------------
# Session Management
# ---------------------------------------------------------------------------


class SessionManager:
    """Manages user sessions with idle timeout and explicit logout."""

    def __init__(
        self,
        session_ttl: int = 86400,  # 24 hours
        idle_timeout: int = 3600,  # 1 hour idle
    ) -> None:
        """Initialize session manager.

        Args:
            session_ttl: Maximum session lifetime in seconds.
            idle_timeout: Idle timeout in seconds.
        """
        from src.common.session_value import session_timeout_or_none

        ttl = session_timeout_or_none(
            session_ttl, default=86400.0, low=1.0, high=30 * 86400.0)
        idle = session_timeout_or_none(
            idle_timeout, default=3600.0, low=1.0, high=7 * 86400.0)
        if ttl is None or idle is None:
            # Str/bool/NaN ttl previously crashed create or minted
            # a never-expiring session (session check 2026-12-27).
            raise ValueError("invalid session_ttl/idle_timeout")
        self._sessions: dict[str, Session] = {}
        self._session_ttl = ttl
        self._idle_timeout = idle

    def create_session(
        self,
        user_id: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> Session:
        """Create a new session for a user.

        Returns the Session object.
        """
        if type(self._sessions) is not dict:
            raise RuntimeError("session registry unavailable")
        from src.common.session_value import (
            session_lookup_key_or_none, session_timeout_or_none)

        ttl = None if self._session_ttl is None else \
            session_timeout_or_none(
                self._session_ttl, default=86400.0,
                low=1.0, high=30 * 86400.0)
        if ttl is None:
            raise ValueError("invalid session_ttl")
        if len(self._sessions) >= 10000:
            self.cleanup_expired()
        if len(self._sessions) >= 10000:
            raise RuntimeError("session registry full")
        now = time.time()
        session_id = SecureRandom.token_urlsafe(32)
        # A minted id must satisfy its own judgement: ~0.5% of
        # token_urlsafe(32) ids read secret-shaped to
        # session_lookup_key_or_none and Session.__post_init__
        # refused the producer's own id (CI 52942131630
        # test_create_and_get_session).  Re-mint, never weaken
        # the judgement for external ids.
        for _ in range(16):
            if session_lookup_key_or_none(session_id) == session_id \
                    and session_id not in self._sessions:
                break
            session_id = SecureRandom.token_urlsafe(32)
        # Session.__post_init__ judges user/ip/ua/metadata; garbage
        # raises ValueError instead of storing a repr identity.
        session = Session(
            session_id=session_id,
            user_id=user_id,
            created_at=now,
            expires_at=now + ttl,
            last_activity_at=now,
            ip_address=ip_address,
            user_agent=user_agent,
            is_active=True,
            metadata=metadata if metadata is not None else {},
        )
        self._sessions[session_id] = session
        return session

    def _row(self, session_id: Any) -> Optional[Session]:
        from src.common.session_value import (
            session_epoch_or_none, session_lookup_key_or_none,
            session_principal_or_none)

        key = session_lookup_key_or_none(session_id)
        if key is None or type(self._sessions) is not dict:
            return None
        row = self._sessions.get(key)
        # Exact type + re-judged identity/epochs: an evil Session
        # subclass property crashed get, and a tampered row under
        # a mismatched key rode as another session (h).
        if type(row) is not Session \
                or type(row.session_id) is not str \
                or row.session_id != key \
                or type(row.user_id) is not str \
                or session_principal_or_none(row.user_id) != row.user_id \
                or type(row.is_active) is not bool \
                or session_epoch_or_none(row.created_at) is None \
                or session_epoch_or_none(row.expires_at) is None \
                or session_epoch_or_none(row.last_activity_at) is None:
            return None
        return row

    def get_session(self, session_id: str) -> Optional[Session]:
        """Get a session by ID, updating last activity if valid.

        Returns None if session doesn't exist, is expired, or inactive.
        """
        session = self._row(session_id)
        if session is None:
            return None
        if session.is_active is not True:
            return None

        now = time.time()
        from src.common.expiry import epoch_expired

        # Check absolute expiry（NaN/畸形按已过期；expires_at 必填）
        if session.expires_at is None or epoch_expired(
                session.expires_at, now=now):
            session.is_active = False
            return None
        # Check idle timeout
        from src.common.session_value import (
            session_epoch_or_none, session_timeout_or_none)

        last = session_epoch_or_none(session.last_activity_at)
        idle_limit = None if self._idle_timeout is None else \
            session_timeout_or_none(
                self._idle_timeout, default=3600.0,
                low=1.0, high=7 * 86400.0)
        # Future last_activity bypassed idle until that future,
        # and a NaN-tampered idle limit never compared greater
        # (h): both fail closed.
        if last is None or idle_limit is None \
                or last > now + 300 or now - last > idle_limit:
            session.is_active = False
            return None

        session.last_activity_at = now
        return session

    def end_session(self, session_id: str) -> bool:
        """End (log out) a session.

        Returns True if the session was found and ended.
        """
        session = self._row(session_id)
        if session is not None and session.is_active is True:
            session.is_active = False
            return True
        return False

    def end_all_user_sessions(self, user_id: str) -> int:
        """End all active sessions for a user.

        Returns the count of ended sessions.
        """
        from src.common.session_value import session_principal_or_none

        user = session_principal_or_none(user_id)
        if user is None or type(self._sessions) is not dict:
            return 0
        count = 0
        for session in list(self._sessions.values()):
            if type(session) is Session \
                    and type(session.user_id) is str \
                    and session.user_id == user \
                    and session.is_active is True:
                session.is_active = False
                count += 1
        return count

    def list_user_sessions(self, user_id: str) -> list[Session]:
        """List all sessions for a user (active and inactive)."""
        from src.common.session_value import session_principal_or_none

        user = session_principal_or_none(user_id)
        if user is None or type(self._sessions) is not dict:
            return []
        return [s for s in list(self._sessions.values())
                if type(s) is Session and type(s.user_id) is str
                and s.user_id == user]

    def cleanup_expired(self) -> int:
        """Remove expired sessions from memory.

        Returns the count of cleaned sessions.
        """
        if type(self._sessions) is not dict:
            return 0
        now = time.time()
        from src.common.expiry import epoch_expired

        expired_ids = [
            sid
            for sid, s in list(self._sessions.items())
            if type(s) is not Session or s.is_active is not True
            or s.expires_at is None
            or epoch_expired(s.expires_at, now=now)
        ]
        for sid in expired_ids:
            del self._sessions[sid]
        return len(expired_ids)


# ---------------------------------------------------------------------------
# MFA (Multi-Factor Authentication) Interface
# ---------------------------------------------------------------------------


class MfaProvider(ABC):
    """Abstract base class for MFA providers."""

    @abstractmethod
    def generate_secret(self) -> str:
        """Generate a new MFA secret."""
        ...

    @abstractmethod
    def verify_code(self, secret: str, code: str) -> bool:
        """Verify an MFA code against a secret."""
        ...

    @abstractmethod
    def get_provisioning_uri(self, secret: str, user_id: str, issuer: str) -> str:
        """Get a provisioning URI (e.g. for QR code)."""
        ...


class TotpMfaProvider(MfaProvider):
    """TOTP (Time-based One-Time Password) MFA provider.

    pyotp is the sole TOTP authority via ``src.common.totp_core``
    (global-expansion batch 19 shard A); no handwritten HMAC fallback.
    Invalid digits/period fail closed at construction.
    """

    def __init__(self, digits: int = 6, period: int = 30) -> None:
        from src.common.totp_core import valid_params

        if not valid_params(digits, period):
            raise ValueError("invalid TOTP digits/period")
        self._digits = digits
        self._period = period

    def generate_secret(self) -> str:
        """Generate a random base32-encoded TOTP secret."""
        from src.common.totp_core import generate_secret

        return generate_secret()

    def verify_code(self, secret: str, code: str) -> bool:
        """Verify a TOTP code (current and adjacent steps, drift tolerance)."""
        from src.common.totp_core import verify_code_at

        return verify_code_at(
            secret, code, window=1, digits=self._digits, period=self._period
        ) is not None

    def verify_code_step(self, secret: str, code: str):
        """Matched time step or None (replay bookkeeping for callers)."""
        from src.common.totp_core import verify_code_at

        return verify_code_at(
            secret, code, window=1, digits=self._digits, period=self._period
        )

    def get_provisioning_uri(self, secret: str, user_id: str, issuer: str) -> str:
        """Get an otpauth:// URI for QR code generation."""
        from src.common.totp_core import provisioning_uri

        return provisioning_uri(
            secret, user_id, issuer, digits=self._digits, period=self._period
        )


class MfaManager:
    """Manages multi-factor authentication for users.

    Residual judgement (totp-check 20261226): user ids and
    methods are judged via ``src.common.totp_value`` (unhashable
    ids no longer crash lookups, empty ids never enable), a
    matched TOTP step is single-use (replay refused), guessing
    is rate limited (5 failures / 5 minutes, gateway口径), and
    backup codes are 16 hex chars compared in canonical form
    (garbage-wrapped codes refuse instead of stripping to a
    match). Backup codes live in memory only; the gateway
    surface stores hashes and remains the production path.
    """

    _ATTEMPT_LIMIT = 5
    _ATTEMPT_WINDOW = 300.0

    def __init__(self, default_method: MfaMethod = MfaMethod.TOTP) -> None:
        # Garbage default was accepted and never used: enable
        # silently enrolled TOTP whatever was configured
        # (mfa-check 20261228).
        judged_default = self._judged_method(default_method)
        if judged_default is None:
            raise ValueError("invalid default MFA method")
        self._default_method = judged_default
        self._providers: dict[MfaMethod, MfaProvider] = {
            MfaMethod.TOTP: TotpMfaProvider(),
        }
        self._user_secrets: dict[str, dict[MfaMethod, str]] = {}
        self._backup_codes: dict[str, list[str]] = {}
        self._enabled_users: set[str] = set()
        self._last_used_step: dict[str, int] = {}
        self._failures: dict[str, list[float]] = {}

    @staticmethod
    def _judged_user(user_id: object):
        from src.common.totp_value import user_id_or_none

        return user_id_or_none(user_id)

    @staticmethod
    def _judged_method(method: object):
        """Method judgement (totp-check-b).

        Exact enum or exact text shadow-folded: an evil
        ``__eq__`` object fabricated TOTP, a fullwidth
        spelling read unknown, and garbage methods spent
        backup codes because the backup path ran before
        the method was judged at all.
        """
        if method is MfaMethod.TOTP or method is MfaMethod.BACKUP_CODE:
            return method
        if type(method) is not str or len(method) > 64:
            return None
        import unicodedata

        folded = unicodedata.normalize(
            "NFKC", method).strip().casefold()
        for candidate in (MfaMethod.TOTP, MfaMethod.BACKUP_CODE):
            if folded == candidate.value:
                return candidate
        return None

    @staticmethod
    def _mint_backup_codes() -> list[str]:
        # Unique within the batch (mfa-check 20261228): the
        # gateway mint already dedupes; ten copies of one
        # code here would spend once and strand the user.
        codes: list[str] = []
        for _ in range(100):
            if len(codes) >= 10:
                return codes
            candidate = secrets.token_hex(8).upper()
            if candidate not in codes:
                codes.append(candidate)
        raise ValueError("could not mint unique backup codes")

    def _table(self, name: str):
        """Exact dict table or None (tampered container)."""
        table = getattr(self, name, None)
        return table if type(table) is dict else None

    def _enabled_contains(self, judged_user: str) -> bool:
        """Enabled membership, exact set of exact strings.

        A tampered string container read substring membership
        (``"ali" in "alicebob"``) and an evil-eq element
        fabricated an enabled user (mfa-check 20261228).
        """
        enabled = getattr(self, "_enabled_users", None)
        if type(enabled) not in (set, frozenset):
            return False
        return any(type(row) is str and row == judged_user
                   for row in list(enabled)[:10000])

    def _ensure_tables(self) -> None:
        """Mutation surfaces rebuild tampered containers.

        Read surfaces fail closed on a tampered container;
        enable/disable/regenerate replace it with fresh
        exact state instead of crashing on ``.pop``/``.add``
        (mfa-check 20261228).
        """
        for name in ("_user_secrets", "_backup_codes",
                     "_last_used_step", "_failures"):
            if type(getattr(self, name, None)) is not dict:
                setattr(self, name, {})
        if type(getattr(self, "_enabled_users", None)) is not set:
            self._enabled_users = set()

    def enable_mfa(
        self,
        user_id: str,
        method: MfaMethod = None,
    ) -> tuple[str, str]:
        """Enable MFA for a user.

        Returns:
            Tuple of (secret, provisioning_uri).
        """
        judged_user = self._judged_user(user_id)
        if judged_user is None:
            raise ValueError("invalid user_id")
        judged_method = self._judged_method(
            self._default_method if method is None else method)
        providers = self._table("_providers")
        provider = (providers.get(judged_method)
                    if providers is not None
                    and judged_method is not None else None)
        if provider is None:
            raise ValueError("Unsupported MFA method")

        secret = provider.generate_secret()
        uri = provider.get_provisioning_uri(
            secret, judged_user, "Jarvis AI OS")
        self._ensure_tables()
        existing = self._user_secrets.get(judged_user)
        if type(existing) is not dict:
            existing = {}
            self._user_secrets[judged_user] = existing
        existing[judged_method] = secret
        self._enabled_users.add(judged_user)
        self._backup_codes[judged_user] = self._mint_backup_codes()
        self._last_used_step.pop(judged_user, None)
        self._failures.pop(judged_user, None)
        return secret, uri

    def verify(self, user_id: str, code: str, method: MfaMethod = MfaMethod.TOTP) -> bool:
        """Verify an MFA code for a user.

        Also checks backup codes. A matched TOTP step is
        single-use and failures are rate limited.
        """
        judged_user = self._judged_user(user_id)
        if judged_user is None or type(code) is not str or not code:
            return False
        if not self._enabled_contains(judged_user):
            return False
        # Method judged before anything is spent
        # (totp-check-b): garbage methods burned backup
        # codes, and a backup_code method verified TOTP.
        judged_method = self._judged_method(method)
        if judged_method is None:
            return False
        now = time.time()
        # Tampered failure stamps (totp-check-b): garbage
        # crashed the subtraction, future stamps pinned the
        # account forever. Only exact finite stamps inside
        # the window count; the scan is bounded.
        failures_table = self._table("_failures")
        if failures_table is None:
            # Rate-limit state unknown: fail closed instead
            # of crashing or verifying uncounted.
            return False
        raw_failures = failures_table.get(judged_user, [])
        failures = []
        if type(raw_failures) is list:
            # Wide scan, judged stamps only: a garbage prefix
            # must not hide true failures past a slice
            # (code-check-b).
            for stamp in raw_failures[:100000]:
                if type(stamp) in (int, float) and stamp == stamp \
                        and abs(stamp) != float("inf") \
                        and 0 <= now - stamp < self._ATTEMPT_WINDOW:
                    failures.append(float(stamp))
        failures_table[judged_user] = failures
        if len(failures) >= self._ATTEMPT_LIMIT:
            return False

        def fail() -> bool:
            failures.append(now)
            return False

        # Backup codes first, canonical compare, one-time consume.
        from src.common.totp_value import backup_code_canonical_or_none

        canonical = backup_code_canonical_or_none(code)
        backup_table = self._table("_backup_codes")
        raw_backup = backup_table.get(judged_user, []) \
            if backup_table is not None else []
        # Wide scan: garbage prefix must not hide the true
        # backup row past a slice (code-check-b).
        backup_rows = raw_backup[:100000] \
            if type(raw_backup) is list else []
        if canonical is not None:
            # Burn every duplicate row: one code spends once
            # however many copies are stored (code-check).
            kept = []
            matched = False
            for bc in backup_rows:
                stored = backup_code_canonical_or_none(bc)
                if stored is not None and hmac.compare_digest(
                        stored.encode("utf-8"), canonical.encode("utf-8")):
                    matched = True
                else:
                    kept.append(bc)
            if matched:
                backup_table[judged_user] = kept
                failures_table.pop(judged_user, None)
                return True

        if judged_method is not MfaMethod.TOTP:
            return fail()
        providers = self._table("_providers")
        provider = providers.get(judged_method) \
            if providers is not None else None
        if provider is None:
            return fail()
        secrets_table = self._table("_user_secrets")
        secrets_for_user = secrets_table.get(judged_user, {}) \
            if secrets_table is not None else {}
        secret = secrets_for_user.get(judged_method) \
            if type(secrets_for_user) is dict else None
        if type(secret) is not str or not secret:
            return fail()
        # A provider without the step surface has no replay
        # bookkeeping (totp-check-b): refuse instead of
        # accepting the same code forever via verify_code.
        step_fn = getattr(provider, "verify_code_step", None)
        if not callable(step_fn):
            return fail()
        from src.common.totp_value import step_or_none

        # Giant/future steps pin replay bookkeeping forever
        # (mfa-check 20261228); judge against now/period.
        step = step_or_none(
            step_fn(secret, code), now,
            getattr(provider, "_period", None))
        if step is None:
            return fail()
        last_table = self._table("_last_used_step")
        if last_table is None:
            return fail()
        raw_last = last_table.get(judged_user, -1)
        if raw_last == -1 and type(raw_last) is int:
            last_used = -1
        else:
            # Tampered giant/garbage last-used refuses instead
            # of pinning forever or resetting to -1 and
            # reopening the spent step.
            last_used = step_or_none(
                raw_last, now, getattr(provider, "_period", None))
            if last_used is None:
                return fail()
        if step <= last_used:
            return fail()  # replay of a spent step
        last_table[judged_user] = step
        failures_table.pop(judged_user, None)
        return True

    def is_enabled(self, user_id: str) -> bool:
        """Check if MFA is enabled for a user."""
        judged_user = self._judged_user(user_id)
        return judged_user is not None \
            and self._enabled_contains(judged_user)

    def disable_mfa(self, user_id: str) -> bool:
        """Disable MFA for a user.

        Returns True if MFA was previously enabled.
        """
        judged_user = self._judged_user(user_id)
        if judged_user is not None \
                and self._enabled_contains(judged_user):
            self._ensure_tables()
            self._enabled_users.discard(judged_user)
            self._user_secrets.pop(judged_user, None)
            self._backup_codes.pop(judged_user, None)
            self._last_used_step.pop(judged_user, None)
            self._failures.pop(judged_user, None)
            return True
        return False

    def get_backup_codes(self, user_id: str) -> list[str]:
        """Get remaining backup codes for a user."""
        judged_user = self._judged_user(user_id)
        if judged_user is None or not self._enabled_contains(judged_user):
            return []
        backup_table = self._table("_backup_codes")
        rows = backup_table.get(judged_user, []) \
            if backup_table is not None else []
        if type(rows) is not list:
            return []
        # Only canonical backup-code rows echo back: tampered
        # secret/huge rows rode this read verbatim, and
        # duplicate rows double-counted the remainder
        # (mfa-check 20261228).
        from src.common.totp_value import (
            backup_code_canonical_or_none)

        codes = []
        for row in rows[:100000]:
            canonical = backup_code_canonical_or_none(row)
            if canonical is not None and canonical not in codes:
                codes.append(canonical)
        return codes

    def regenerate_backup_codes(self, user_id: str) -> list[str]:
        """Regenerate backup codes for a user."""
        judged_user = self._judged_user(user_id)
        if judged_user is None \
                or not self._enabled_contains(judged_user):
            raise ValueError("MFA not enabled for user")
        self._ensure_tables()
        self._backup_codes[judged_user] = self._mint_backup_codes()
        return list(self._backup_codes[judged_user])


# ---------------------------------------------------------------------------
# Login Attempt Tracking and Lockout
# ---------------------------------------------------------------------------


class LoginAttemptTracker:
    """Tracks login attempts and implements account lockout.

    Supports per-user and per-IP lockout with configurable thresholds
    and lockout duration.
    """

    def __init__(
        self,
        max_attempts: int = 5,
        lockout_duration: int = 900,  # 15 minutes
        window_seconds: int = 300,  # 5 minute window
    ) -> None:
        """Initialize the tracker.

        Args:
            max_attempts: Maximum failed attempts before lockout.
            lockout_duration: Lockout duration in seconds.
            window_seconds: Time window for counting attempts.
        """
        from src.common.tracker_value import (
            LOCKOUT_DURATION_CAP, MAX_ATTEMPTS_CAP, WINDOW_CAP,
            tracker_count_or_none, tracker_seconds_or_none)

        judged_max = tracker_count_or_none(max_attempts, MAX_ATTEMPTS_CAP)
        judged_lock = tracker_seconds_or_none(
            lockout_duration, LOCKOUT_DURATION_CAP)
        judged_window = tracker_seconds_or_none(window_seconds, WINDOW_CAP)
        if judged_max is None or judged_lock is None or judged_window is None:
            raise ValueError("invalid tracker configuration")
        self._max_attempts = judged_max
        self._lockout_duration = judged_lock
        self._window = judged_window

        self._user_attempts: dict[str, list[LoginAttempt]] = {}
        self._ip_attempts: dict[str, list[LoginAttempt]] = {}
        self._user_lockouts: dict[str, float] = {}  # user_id -> unlock_time
        self._ip_lockouts: dict[str, float] = {}  # ip -> unlock_time

    def record_attempt(
        self,
        success: bool,
        user_id: Optional[str] = None,
        ip_address: str = "unknown",
        method: AuthMethod = AuthMethod.PASSWORD,
        reason: Optional[str] = None,
    ) -> AuthResult:
        """Record a login attempt and check lockout status.

        Returns:
            AuthResult indicating success or lockout status.
        """
        from src.common.tracker_value import (
            tracker_ip_or_none, tracker_principal_or_none,
            tracker_reason_clean)

        # Only a real True is success; "false"/1/containers fail
        # closed and still count toward lockout.
        success = success is True
        user_id = tracker_principal_or_none(user_id)
        ip_address = tracker_ip_or_none(ip_address) or "unknown"
        if not isinstance(method, AuthMethod):
            method = AuthMethod.PASSWORD
        reason = tracker_reason_clean(reason) or None
        now = time.time()
        attempt = LoginAttempt(
            user_id=user_id,
            ip_address=ip_address,
            success=success,
            timestamp=now,
            method=method,
            reason=reason,
        )

        # Track per-user
        if user_id:
            if user_id not in self._user_attempts:
                self._user_attempts[user_id] = []
            self._user_attempts[user_id].append(attempt)

        # Track per-IP
        if ip_address not in self._ip_attempts:
            self._ip_attempts[ip_address] = []
        self._ip_attempts[ip_address].append(attempt)

        # Check for lockout on failure
        if not success:
            if user_id and self._check_user_lockout(user_id):
                self._user_lockouts[user_id] = now + self._lockout_duration
            if self._check_ip_lockout(ip_address):
                self._ip_lockouts[ip_address] = now + self._lockout_duration

            status = AuthStatus.FAILURE
            if self.is_locked_out(user_id, ip_address):
                status = AuthStatus.LOCKED

            return AuthResult(
                success=False,
                status=status,
                user_id=user_id,
                method=method,
                message=reason or "Authentication failed",
            )

        return AuthResult(
            success=True,
            status=AuthStatus.SUCCESS,
            user_id=user_id,
            method=method,
        )

    def _failed_in_window(self, rows: Any) -> int:
        from src.common.tracker_value import tracker_attempt_failed

        if not isinstance(rows, list):
            return 0
        now = time.time()
        return sum(1 for a in rows
                   if tracker_attempt_failed(a, now, self._window))

    def _check_user_lockout(self, user_id: str) -> bool:
        """Check if a user has exceeded the attempt threshold."""
        return self._failed_in_window(
            self._user_attempts.get(user_id, [])) >= self._max_attempts

    def _check_ip_lockout(self, ip_address: str) -> bool:
        """Check if an IP has exceeded the attempt threshold."""
        return self._failed_in_window(
            self._ip_attempts.get(ip_address, [])) >= self._max_attempts

    def is_locked_out(self, user_id: Optional[str] = None, ip_address: Optional[str] = None) -> bool:
        """Check if a user or IP is currently locked out."""
        from src.common.tracker_value import (
            tracker_ip_or_none, tracker_lockout_active,
            tracker_principal_or_none)

        now = time.time()
        user_id = tracker_principal_or_none(user_id)
        ip_address = tracker_ip_or_none(ip_address)
        if user_id and user_id in self._user_lockouts:
            if tracker_lockout_active(self._user_lockouts[user_id], now):
                return True
            del self._user_lockouts[user_id]
        if ip_address and ip_address in self._ip_lockouts:
            if tracker_lockout_active(self._ip_lockouts[ip_address], now):
                return True
            del self._ip_lockouts[ip_address]
        return False

    def get_remaining_attempts(self, user_id: Optional[str] = None, ip_address: Optional[str] = None) -> int:
        """Get the number of remaining attempts before lockout."""
        from src.common.tracker_value import (
            tracker_ip_or_none, tracker_principal_or_none)

        user_id = tracker_principal_or_none(user_id)
        ip_address = tracker_ip_or_none(ip_address)
        failed = 0
        if user_id:
            failed = max(failed, self._failed_in_window(
                self._user_attempts.get(user_id, [])))
        if ip_address:
            failed = max(failed, self._failed_in_window(
                self._ip_attempts.get(ip_address, [])))
        return max(0, self._max_attempts - failed)

    def reset_attempts(self, user_id: Optional[str] = None, ip_address: Optional[str] = None) -> None:
        """Reset login attempts for a user and/or IP."""
        from src.common.tracker_value import (
            tracker_ip_or_none, tracker_principal_or_none)

        user_id = tracker_principal_or_none(user_id)
        ip_address = tracker_ip_or_none(ip_address)
        if user_id and user_id in self._user_attempts:
            self._user_attempts[user_id] = []
            self._user_lockouts.pop(user_id, None)
        if ip_address and ip_address in self._ip_attempts:
            self._ip_attempts[ip_address] = []
            self._ip_lockouts.pop(ip_address, None)

    def cleanup_old(self) -> int:
        """Remove old attempt records.

        Returns the count of cleaned entries.
        """
        now = time.time()
        cutoff = now - self._window * 2
        cleaned = 0

        from src.common.tracker_value import (
            tracker_epoch_or_none, tracker_lockout_active)

        def _fresh(rows: Any) -> list:
            if not isinstance(rows, list):
                return []
            kept = []
            for a in rows:
                ts = tracker_epoch_or_none(getattr(a, "timestamp", None))
                if ts is not None and ts > cutoff:
                    kept.append(a)
            return kept

        for user_id in list(self._user_attempts.keys()):
            self._user_attempts[user_id] = _fresh(
                self._user_attempts[user_id])
            if not self._user_attempts[user_id]:
                del self._user_attempts[user_id]
                cleaned += 1

        for ip in list(self._ip_attempts.keys()):
            self._ip_attempts[ip] = _fresh(self._ip_attempts[ip])
            if not self._ip_attempts[ip]:
                del self._ip_attempts[ip]
                cleaned += 1

        # Clean expired/garbage lockouts (never permanent)
        for user_id in list(self._user_lockouts.keys()):
            if not tracker_lockout_active(
                    self._user_lockouts[user_id], now):
                del self._user_lockouts[user_id]
                cleaned += 1
        for ip in list(self._ip_lockouts.keys()):
            if not tracker_lockout_active(self._ip_lockouts[ip], now):
                del self._ip_lockouts[ip]
                cleaned += 1

        return cleaned


# ---------------------------------------------------------------------------
# Auth Event Logging
# ---------------------------------------------------------------------------


class AuthEventLogger:
    """Logs authentication events for audit trail purposes.

    Shapes judged via ``src.common.auth_value`` (auth check
    2026-12-27): garbage events/metadata secrets no longer land,
    limit=0 no longer returns everything, tampered rows are
    skipped instead of killing the whole table.
    """

    def __init__(self, max_events: int = 10000) -> None:
        from src.common.auth_value import auth_count_or_none

        judged = auth_count_or_none(max_events, 100000, minimum=1)
        if judged is None:
            raise ValueError("invalid max_events")
        self._events: list[AuthEvent] = []
        self._max_events = judged

    def log_event(
        self,
        event_type: str,
        user_id: Optional[str],
        method: AuthMethod,
        status: AuthStatus,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> AuthEvent:
        """Record an authentication event (judged at construction)."""
        event = AuthEvent(
            event_id=str(uuid.uuid4()),
            event_type=event_type,
            user_id=user_id,
            method=method,
            status=status,
            timestamp=time.time(),
            ip_address=ip_address,
            user_agent=user_agent,
            metadata=metadata or {},
        )
        self._events.append(event)
        if len(self._events) > self._max_events:
            self._events = self._events[-self._max_events:]
        return event

    def _rows(self) -> list[AuthEvent]:
        return [e for e in self._events if isinstance(e, AuthEvent)]

    def get_events(
        self,
        user_id: Optional[str] = None,
        event_type: Optional[str] = None,
        status: Optional[AuthStatus] = None,
        start_time: Optional[float] = None,
        end_time: Optional[float] = None,
        limit: int = 100,
    ) -> list[AuthEvent]:
        """Filter and return auth events."""
        from src.common.auth_value import (
            auth_count_or_none, auth_event_type_or_none,
            auth_principal_or_none)
        from src.common.session_value import session_epoch_or_none

        judged_limit = auth_count_or_none(limit, 100000)
        if judged_limit is None:
            raise ValueError("invalid limit")
        events = self._rows()
        if user_id is not None:
            user = auth_principal_or_none(user_id)
            events = [e for e in events if user and e.user_id == user]
        if event_type is not None:
            kind = auth_event_type_or_none(event_type)
            events = [e for e in events if kind and e.event_type == kind]
        if status is not None:
            if not isinstance(status, AuthStatus):
                raise ValueError("invalid status")
            events = [e for e in events if e.status == status]
        for bound, is_start in ((start_time, True), (end_time, False)):
            if bound is None:
                continue
            epoch = session_epoch_or_none(bound)
            if epoch is None:
                raise ValueError("invalid time bound")
            if is_start:
                events = [e for e in events if e.timestamp >= epoch]
            else:
                events = [e for e in events if e.timestamp <= epoch]
        if judged_limit == 0:
            return []
        return events[-judged_limit:]

    def get_failure_rate(self, window_seconds: int = 3600) -> float:
        """Calculate the failure rate over a time window."""
        from src.common.auth_value import auth_window_or_none

        window = auth_window_or_none(window_seconds)
        if window is None:
            raise ValueError("invalid window_seconds")
        now = time.time()
        recent = [e for e in self._rows()
                  if 0 <= now - e.timestamp <= window]
        if not recent:
            return 0.0
        failures = sum(1 for e in recent if e.status in
                       (AuthStatus.FAILURE, AuthStatus.LOCKED))
        return failures / len(recent)


# ---------------------------------------------------------------------------
# Password Authentication Service
# ---------------------------------------------------------------------------


class PasswordAuthenticator:
    """Password-based authentication with lockout and event logging."""

    def __init__(
        self,
        hasher: Optional[PasswordHasher] = None,
        attempt_tracker: Optional[LoginAttemptTracker] = None,
        event_logger: Optional[AuthEventLogger] = None,
    ) -> None:
        self._hasher = hasher or PasswordHasher(HashAlgorithm.ARGON2)
        self._tracker = attempt_tracker or LoginAttemptTracker()
        self._logger = event_logger or AuthEventLogger()
        self._passwords: dict[str, str] = {}  # user_id -> hashed_password

    def set_password(self, user_id: str, password: str) -> None:
        """Set a user's password (hashed, shapes judged)."""
        from src.common.auth_value import (
            auth_password_or_none, auth_principal_or_none)

        user = auth_principal_or_none(user_id)
        judged = auth_password_or_none(password)
        if user is None or judged is None:
            raise ValueError("invalid user_id or password")
        self._passwords[user] = self._hasher.hash(judged)

    def authenticate(
        self,
        user_id: str,
        password: str,
        ip_address: str = "unknown",
        user_agent: Optional[str] = None,
    ) -> AuthResult:
        """Authenticate a user with password.

        Checks lockout first, then verifies password.
        Garbage shapes fail closed with a neutral failure result
        (auth check 2026-12-27), never a crash or a bypass.
        """
        from src.common.auth_value import (
            auth_password_or_none, auth_principal_or_none)
        from src.common.tracker_value import tracker_ip_or_none

        user = auth_principal_or_none(user_id)
        judged_pw = auth_password_or_none(password)
        ip = tracker_ip_or_none(ip_address) or "unknown"
        if user is None or judged_pw is None:
            return AuthResult(
                success=False, status=AuthStatus.FAILURE,
                method=AuthMethod.PASSWORD,
                message="Invalid credentials")
        user_id, password, ip_address = user, judged_pw, ip
        # Check if already locked out
        if self._tracker.is_locked_out(user_id=user_id, ip_address=ip_address):
            result = AuthResult(
                success=False,
                status=AuthStatus.LOCKED,
                user_id=user_id,
                method=AuthMethod.PASSWORD,
                message="Account locked due to too many failed attempts",
            )
            self._logger.log_event(
                "login",
                user_id,
                AuthMethod.PASSWORD,
                AuthStatus.LOCKED,
                ip_address,
                user_agent,
            )
            return result

        hashed = self._passwords.get(user_id)
        if not isinstance(hashed, str) or not hashed:
            hashed = None
        if hashed is None:
            result = self._tracker.record_attempt(
                success=False,
                user_id=user_id,
                ip_address=ip_address,
                method=AuthMethod.PASSWORD,
                reason="User not found",
            )
            self._logger.log_event(
                "login",
                user_id,
                AuthMethod.PASSWORD,
                AuthStatus.FAILURE,
                ip_address,
                user_agent,
                {"reason": "user_not_found"},
            )
            return result

        if self._hasher.verify(password, hashed):
            # Check if rehash is needed
            if self._hasher.needs_rehash(hashed):
                self._passwords[user_id] = self._hasher.hash(password)

            self._tracker.reset_attempts(user_id=user_id)
            result = self._tracker.record_attempt(
                success=True,
                user_id=user_id,
                ip_address=ip_address,
                method=AuthMethod.PASSWORD,
            )
            self._logger.log_event(
                "login",
                user_id,
                AuthMethod.PASSWORD,
                AuthStatus.SUCCESS,
                ip_address,
                user_agent,
            )
            return result

        result = self._tracker.record_attempt(
            success=False,
            user_id=user_id,
            ip_address=ip_address,
            method=AuthMethod.PASSWORD,
            reason="Invalid password",
        )
        self._logger.log_event(
            "login",
            user_id,
            AuthMethod.PASSWORD,
            AuthStatus.FAILURE,
            ip_address,
            user_agent,
            {"reason": "invalid_password"},
        )
        return result
