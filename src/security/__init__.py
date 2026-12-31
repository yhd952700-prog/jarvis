"""Security module for Jarvis AI OS.

Provides comprehensive security capabilities including:
- Encryption and key management (encryption.py)
- Authentication and session management (authentication.py)
- Input sanitization and validation (input_sanitizer.py)
- Rate limiting (rate_limit.py)
- Audit: the only authoritative audit is ``src/kernels/audit``
  (SQLite + hash chain); the legacy ``audit_trail.py`` /
  ``audit_logger.py`` helpers are no longer re-exported from this
  package root since 2026-11-12 (they are not evidence-grade).

Legacy public API (jwt_handler / api_keys / vault_crypto
and the EncryptionManager compatibility layer in encryption.py) is re-exported
here as well: the gateway, the health probe and the existing test suite import
these names from the package root. Where the new modules define a name that
already exists in the legacy surface (``TokenType``), the LEGACY definition
wins the package-level name; the new-style definition remains importable
from its submodule (e.g. ``src.security.authentication.AuthTokenType``).
Permission decisions live in ``src.permission_center`` (sole write surface);
the legacy rbac/authorization/abac engines were deleted in B-05.

Import order matters to avoid circular imports: dependency-free base modules
(encryption) are imported before dependents (jwt_handler / vault_crypto).

Package-root lazy loading (PEP 562, cold-start 2026-12-29 line3):
the root used to eagerly import encryption/authentication/
input_sanitizer/rate_limit/api_keys/jwt_handler/vault_crypto, so
gateway health importing three getters from the root dragged the
whole family (cumulative ~2.1s importtime at load ~7-9) into
startup. Submodule imports now load only the submodule; root
names import their submodule on first use. Public API and
__all__ unchanged; TokenType stays the JWT one.
"""

from importlib import import_module as _import_module

_LAZY_EXPORTS = {
    "AesGcmCipher": ".encryption",
    "DataAtRestEncryption": ".encryption",
    "EncryptedData": ".encryption",
    "EncryptionConfig": ".encryption",
    "EncryptionManager": ".encryption",
    "EncryptionMode": ".encryption",
    "HashAlgorithm": ".encryption",
    "HashUtils": ".encryption",
    "HmacUtils": ".encryption",
    "InMemoryKeyManager": ".encryption",
    "KeyDerivation": ".encryption",
    "KeyManager": ".encryption",
    "KeyMaterial": ".encryption",
    "KeyType": ".encryption",
    "PasswordHasher": ".encryption",
    "RsaCipher": ".encryption",
    "SecureRandom": ".encryption",
    "decrypt_data": ".encryption",
    "encrypt_data": ".encryption",
    "generate_key": ".encryption",
    "get_encryption_manager": ".encryption",
    "AuthEvent": ".authentication",
    "AuthEventLogger": ".authentication",
    "AuthMethod": ".authentication",
    "AuthResult": ".authentication",
    "AuthStatus": ".authentication",
    "JwtManager": ".authentication",
    "LoginAttempt": ".authentication",
    "LoginAttemptTracker": ".authentication",
    "MfaManager": ".authentication",
    "MfaMethod": ".authentication",
    "MfaProvider": ".authentication",
    "PasswordAuthenticator": ".authentication",
    "Session": ".authentication",
    "SessionManager": ".authentication",
    "TotpMfaProvider": ".authentication",
    "CommandInjectionGuard": ".input_sanitizer",
    "FileUploadCheckResult": ".input_sanitizer",
    "FileUploadSecurity": ".input_sanitizer",
    "InputValidator": ".input_sanitizer",
    "PathTraversalGuard": ".input_sanitizer",
    "SanitizationLevel": ".input_sanitizer",
    "SqlInjectionGuard": ".input_sanitizer",
    "ValidationResult": ".input_sanitizer",
    "ValidationStatus": ".input_sanitizer",
    "XssGuard": ".input_sanitizer",
    "FixedWindowLimiter": ".rate_limit",
    "MemoryRateLimitBackend": ".rate_limit",
    "RateLimitBackend": ".rate_limit",
    "RateLimitConfig": ".rate_limit",
    "RateLimitHeaders": ".rate_limit",
    "RateLimitManager": ".rate_limit",
    "RateLimitResult": ".rate_limit",
    "RateLimitStatus": ".rate_limit",
    "RateLimitStrategy": ".rate_limit",
    "RateLimitTier": ".rate_limit",
    "SlidingWindowLimiter": ".rate_limit",
    "TieredRateLimits": ".rate_limit",
    "TokenBucketLimiter": ".rate_limit",
    "APIKeyManager": ".api_keys",
    "KeyScope": ".api_keys",
    "KeyStatus": ".api_keys",
    "get_api_key_manager": ".api_keys",
    "IdentityStoreUnavailable": ".jwt_handler",
    "JWTHandler": ".jwt_handler",
    "TokenType": ".jwt_handler",
    "get_jwt_handler": ".jwt_handler",
    "JWT_SECRET_ENV": ".jwt_handler",
    "JWT_SECRET_ENV_ALIASES": ".jwt_handler",
    "JWT_PRIVATE_KEY_ENV": ".jwt_handler",
    "JWT_PUBLIC_KEY_ENV": ".jwt_handler",
    "JWT_ALGORITHM_ENV": ".jwt_handler",
    "VaultTransitCrypto": ".vault_crypto",
}

_LAZY_SUBMODULES = frozenset({"api_keys", "authentication", "encryption", "input_sanitizer", "jwt_handler", "rate_limit", "vault_crypto"})


def __getattr__(name):
    module = _LAZY_EXPORTS.get(name)
    if module is not None:
        value = getattr(_import_module(module, __name__), name)
        globals()[name] = value
        return value
    if name in _LAZY_SUBMODULES:
        value = _import_module("." + name, __name__)
        globals()[name] = value
        return value
    raise AttributeError(
        f"module {__name__!r} has no attribute {name!r}")


def __dir__():
    return sorted(set(globals()) | set(_LAZY_EXPORTS)
                  | set(_LAZY_SUBMODULES))


__all__ = [
    "AesGcmCipher",
    "DataAtRestEncryption",
    "EncryptedData",
    "EncryptionConfig",
    "EncryptionManager",
    "EncryptionMode",
    "HashAlgorithm",
    "HashUtils",
    "HmacUtils",
    "InMemoryKeyManager",
    "KeyDerivation",
    "KeyManager",
    "KeyMaterial",
    "KeyType",
    "PasswordHasher",
    "RsaCipher",
    "SecureRandom",
    "decrypt_data",
    "encrypt_data",
    "generate_key",
    "get_encryption_manager",
    "AuthEvent",
    "AuthEventLogger",
    "AuthMethod",
    "AuthResult",
    "AuthStatus",
    "JwtManager",
    "LoginAttempt",
    "LoginAttemptTracker",
    "MfaManager",
    "MfaMethod",
    "MfaProvider",
    "PasswordAuthenticator",
    "Session",
    "SessionManager",
    "TotpMfaProvider",
    "CommandInjectionGuard",
    "FileUploadCheckResult",
    "FileUploadSecurity",
    "InputValidator",
    "PathTraversalGuard",
    "SanitizationLevel",
    "SqlInjectionGuard",
    "ValidationResult",
    "ValidationStatus",
    "XssGuard",
    "FixedWindowLimiter",
    "MemoryRateLimitBackend",
    "RateLimitBackend",
    "RateLimitConfig",
    "RateLimitHeaders",
    "RateLimitManager",
    "RateLimitResult",
    "RateLimitStatus",
    "RateLimitStrategy",
    "RateLimitTier",
    "SlidingWindowLimiter",
    "TieredRateLimits",
    "TokenBucketLimiter",
    "APIKeyManager",
    "KeyScope",
    "KeyStatus",
    "get_api_key_manager",
    "IdentityStoreUnavailable",
    "JWTHandler",
    "TokenType",
    "get_jwt_handler",
    "JWT_SECRET_ENV",
    "JWT_SECRET_ENV_ALIASES",
    "JWT_PRIVATE_KEY_ENV",
    "JWT_PUBLIC_KEY_ENV",
    "JWT_ALGORITHM_ENV",
    "VaultTransitCrypto",
]
