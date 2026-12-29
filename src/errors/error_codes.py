"""
Unified Error Code System for Jarvis AI OS.

Provides a comprehensive error code registry with categories,
severity levels, metadata, and factory functions for creating
consistent error objects across the system.

Error categories:
    - SYSTEM: System-level errors
    - AUTH: Authentication and authorization errors
    - VALIDATION: Input validation errors
    - RATE_LIMIT: Rate limiting errors
    - NOT_FOUND: Resource not found errors
    - AI_PROVIDER: AI provider related errors
    - MEMORY: Memory system errors
    - DATABASE: Database related errors
    - CONFIGURATION: Configuration errors
    - NETWORK: Network related errors
    - INTERNAL: Internal/unknown errors
"""

from dataclasses import dataclass
from enum import Enum
from typing import Optional, Dict, Any
import threading

from src.common.definition_value import (
    clean_message_params, definition_code_identity,
    definition_code_or_none, definition_details, definition_flag,
    definition_http_status, definition_message,
    definition_optional_text, definition_text, judged_enum, registry_rows)
from src.common.registry_value import (
    error_code_or_none, flag_or_none, http_status_or_none,
    registry_optional_text_or_none, registry_text_or_none)


class ErrorCategory(Enum):
    """Error category enumeration.

    Categorizes errors by their domain or origin.

    Attributes:
        SYSTEM: System-level errors (startup, shutdown, runtime).
        AUTH: Authentication and authorization errors.
        VALIDATION: Input validation and schema errors.
        RATE_LIMIT: Rate limiting and quota errors.
        NOT_FOUND: Resource not found errors.
        AI_PROVIDER: AI model provider errors.
        MEMORY: Memory system errors.
        DATABASE: Database and persistence errors.
        CONFIGURATION: Configuration and setup errors.
        NETWORK: Network and connectivity errors.
        INTERNAL: Internal/unknown errors (catch-all).
    """
    SYSTEM = "SYSTEM"
    AUTH = "AUTH"
    VALIDATION = "VALIDATION"
    RATE_LIMIT = "RATE_LIMIT"
    NOT_FOUND = "NOT_FOUND"
    AI_PROVIDER = "AI_PROVIDER"
    MEMORY = "MEMORY"
    DATABASE = "DATABASE"
    CONFIGURATION = "CONFIGURATION"
    NETWORK = "NETWORK"
    INTERNAL = "INTERNAL"


class ErrorSeverity(Enum):
    """Error severity levels.

    Attributes:
        LOW: Informational, no action required.
        MEDIUM: Warning, may need attention.
        HIGH: Error, needs attention but system continues.
        CRITICAL: Critical failure, system may be impaired.
    """
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class ErrorDefinition:
    """Definition of a registered error code.

    Contains metadata about an error type including its code,
    message template, category, severity, and HTTP mapping.

    Attributes:
        code: Unique error code string.
        category: Error category.
        severity: Error severity level.
        message_template: Template string for error messages.
        http_status: HTTP status code to map to (if applicable).
        retryable: Whether the error is transient and retryable.
        description: Human-readable description of the error.
    """
    code: str
    category: ErrorCategory
    severity: ErrorSeverity
    message_template: str = "An error occurred"
    http_status: int = 500
    retryable: bool = False
    description: str = ""

    def __post_init__(self):
        # definition-check: direct construction judged too; garbage
        # code/category/severity refused neutrally, rest fail closed.
        code = definition_code_or_none(self.code)
        category = judged_enum(self.category, ErrorCategory)
        severity = judged_enum(self.severity, ErrorSeverity)
        if code is None or category is None or severity is None:
            raise ValueError("invalid error definition")
        self.code = code
        self.category = category
        self.severity = severity
        self.message_template = definition_text(
            self.message_template, "An error occurred")
        self.http_status = definition_http_status(self.http_status)
        self.retryable = definition_flag(self.retryable)
        self.description = definition_optional_text(self.description)

    def format_message(self, **kwargs: Any) -> str:
        """Format the message template with provided parameters.

        Args:
            **kwargs: Parameters to substitute in the template.

        Returns:
            Formatted error message string.
        """
        # Judgement sole authority template_value (template-check):
        # garbage template/spec/attribute access fails closed to
        # the default text, container values never echo via repr,
        # padding is bounded; a judged template with missing
        # params returns as-is (existing contract).
        from src.common.template_value import (
            judged_template, render_judged_template)

        rendered = render_judged_template(
            self.message_template, kwargs, max_chars=2000)
        if rendered is not None:
            return rendered
        judged = judged_template(self.message_template, max_chars=2000)
        return judged if judged is not None else "An error occurred"


class JarvisErrorCodeError(Exception):
    """Exception base class with error code metadata.

    All Jarvis AI OS errors should be created through this class
    or its subclasses to ensure consistent error handling.

    Attributes:
        error_code: The error code string.
        category: Error category.
        severity: Error severity level.
        message: Human-readable error message.
        details: Additional error details.
        http_status: HTTP status code mapping.
        retryable: Whether the error is retryable.
    """

    def __init__(
        self,
        error_code: str,
        message: Optional[str] = None,
        category: ErrorCategory = ErrorCategory.INTERNAL,
        severity: ErrorSeverity = ErrorSeverity.MEDIUM,
        details: Optional[Dict[str, Any]] = None,
        http_status: int = 500,
        retryable: bool = False,
    ):
        """Initialize the error.

        Args:
            error_code: Unique error code.
            message: Human-readable error message.
            category: Error category.
            severity: Error severity level.
            details: Additional error context.
            http_status: HTTP status code.
            retryable: Whether error is transient.
        """
        self.error_code = definition_code_or_none(error_code) or "internal_error"
        self.category = judged_enum(
            category, ErrorCategory, ErrorCategory.INTERNAL)
        self.severity = judged_enum(
            severity, ErrorSeverity, ErrorSeverity.MEDIUM)
        self.message = definition_message(message)
        self.details = definition_details(details)
        self.http_status = definition_http_status(http_status)
        self.retryable = definition_flag(retryable)
        super().__init__(self.message)

    def to_dict(self) -> Dict[str, Any]:
        """Convert error to a dictionary for serialization.

        Returns:
            Dictionary representation of the error.
        """
        # Tampered attributes re-judged; never crash or echo.
        category = judged_enum(
            getattr(self, "category", None), ErrorCategory,
            ErrorCategory.INTERNAL)
        severity = judged_enum(
            getattr(self, "severity", None), ErrorSeverity,
            ErrorSeverity.MEDIUM)
        return {
            "error_code": definition_code_or_none(
                getattr(self, "error_code", None)) or "internal_error",
            "category": category.value,
            "severity": severity.value,
            "message": definition_message(getattr(self, "message", None)),
            "details": definition_details(getattr(self, "details", None)),
            "http_status": definition_http_status(
                getattr(self, "http_status", None)),
            "retryable": definition_flag(getattr(self, "retryable", None)),
        }

    def __repr__(self) -> str:
        """Return string representation."""
        body = self.to_dict()
        return (
            f"{type(self).__name__}("
            f"code={body['error_code']!r}, "
            f"severity={body['severity']}, "
            f"message={body['message']!r})"
        )


def _judged_definition(definition: Any) -> Optional["ErrorDefinition"]:
    """registry-check-c: 定义全判定，垃圾读 None 不骑行 repr。"""
    if not isinstance(definition, ErrorDefinition):
        return None
    if error_code_or_none(definition.code) is None:
        return None
    if not isinstance(definition.category, ErrorCategory):
        return None
    if not isinstance(definition.severity, ErrorSeverity):
        return None
    if registry_text_or_none(definition.message_template) is None:
        return None
    if http_status_or_none(definition.http_status) is None:
        return None
    if flag_or_none(definition.retryable) is None:
        return None
    if registry_optional_text_or_none(definition.description) is None:
        return None
    return definition


class ErrorCodeRegistry:
    """Registry for error code definitions.

    Maintains a central registry of all error codes used in the system,
    providing lookup, validation, and error factory functions.

    Usage::

        registry = ErrorCodeRegistry()
        registry.register(ErrorDefinition(
            code="AUTH_TOKEN_EXPIRED",
            category=ErrorCategory.AUTH,
            severity=ErrorSeverity.HIGH,
            message_template="Authentication token has expired",
            http_status=401,
            retryable=False,
        ))

        error = registry.create_error("AUTH_TOKEN_EXPIRED")
    """

    def __init__(self):
        """Initialize the error code registry."""
        self._definitions: Dict[str, ErrorDefinition] = {}
        self._lock = threading.Lock()

    def _guard(self):
        # errorcode-check: tampered _lock never crashes surfaces;
        # a non-context-manager lock is replaced with a real one.
        lock = getattr(self, "_lock", None)
        if not (hasattr(lock, "__enter__") and hasattr(lock, "__exit__")):
            lock = threading.Lock()
            try:
                self._lock = lock
            except Exception:
                pass
        return lock

    def _rows(self) -> Dict[str, ErrorDefinition]:
        # Tampered store reads empty, never crashes read surfaces.
        return registry_rows(getattr(self, "_definitions", None))

    def _judged_rows(self) -> Dict[str, ErrorDefinition]:
        # definition-check-b: one identity per code across
        # case/wrapped spellings; tampered duplicate rows read
        # as the first judged spelling only.
        out: Dict[str, ErrorDefinition] = {}
        seen = set()
        for code, defn in list(self._rows().items())[:100000]:
            if error_code_or_none(code) is None:
                continue
            if _judged_definition(defn) is None:
                continue
            # definition-check-c: a row keyed B_CODE holding an
            # A_CODE definition listed/looked up/created as B
            # while emitting A, and a second A registration
            # then duplicated the identity; key and definition
            # identities must agree, mismatch reads empty.
            if definition_code_identity(code) != \
                    definition_code_identity(defn.code):
                continue
            identity = definition_code_identity(code)
            if not identity or identity in seen:
                continue
            seen.add(identity)
            out[code] = defn
        return out

    def _lookup(self, code: Any) -> Optional[ErrorDefinition]:
        identity = definition_code_identity(code)
        if not identity:
            return None
        for stored, defn in self._judged_rows().items():
            if definition_code_identity(stored) == identity:
                return defn
        return None

    def register(self, definition: ErrorDefinition) -> None:
        """Register an error code definition.

        Args:
            definition: The error definition to register.

        Raises:
            ValueError: If the error code is already registered.
        """
        if _judged_definition(definition) is None:
            raise ValueError("invalid error definition")
        with self._guard():
            rows = self._rows()
            identity = definition_code_identity(definition.code)
            # definition-check-c: garbage/wrapped/mismatch
            # rows read empty and must not block registering
            # the true code; duplicates judge on judged rows.
            if any(definition_code_identity(stored) == identity
                   for stored in self._judged_rows()):
                raise ValueError(
                    f"Error code '{definition.code}' is already registered"
                )
            rows[definition.code] = definition
            self._definitions = rows

    def register_many(self, definitions: list) -> None:
        """Register multiple error code definitions.

        Args:
            definitions: List of ErrorDefinition instances.
        """
        if not isinstance(definitions, (list, tuple)):
            raise ValueError("invalid error definitions")
        # Atomic: judge all + duplicate check (within batch and
        # against existing) before any registration; no partial.
        for definition in definitions:
            if _judged_definition(definition) is None:
                raise ValueError("invalid error definition")
        codes = [d.code for d in definitions]
        identities = [definition_code_identity(code) for code in codes]
        if len(set(identities)) != len(identities):
            raise ValueError("duplicate error code in batch")
        with self._guard():
            rows = self._rows()
            existing = {definition_code_identity(stored)
                        for stored in self._judged_rows()}
            if any(identity in existing for identity in identities):
                raise ValueError("error code is already registered")
            for definition in definitions:
                rows[definition.code] = definition
            self._definitions = rows

    def unregister(self, code: str) -> bool:
        """Unregister an error code.

        Args:
            code: The error code to unregister.

        Returns:
            True if the code was found and removed.
        """
        identity = definition_code_identity(code)
        if not identity:
            return False
        with self._guard():
            rows = self._rows()
            for stored in self._judged_rows():
                if definition_code_identity(stored) == identity:
                    del rows[stored]
                    self._definitions = rows
                    return True
            return False

    def get(self, code: str) -> Optional[ErrorDefinition]:
        """Get an error definition by code.

        Args:
            code: The error code to look up.

        Returns:
            ErrorDefinition if found, None otherwise.
        """
        with self._guard():
            return self._lookup(code)

    def has(self, code: str) -> bool:
        """Check if an error code is registered.

        Args:
            code: The error code to check.

        Returns:
            True if the code is registered.
        """
        with self._guard():
            return self._lookup(code) is not None

    def list_codes(self, category: Optional[ErrorCategory] = None) -> list:
        """List all registered error codes.

        Args:
            category: Optional filter by category.

        Returns:
            List of error code strings.
        """
        if category is not None:
            # Exact enum only: "auth" string is garbage read
            # surface, not the AUTH category (registry-check-c).
            if type(category) is not ErrorCategory:
                return []
        with self._guard():
            return sorted(
                code for code, defn in self._judged_rows().items()
                if category is None or defn.category == category)

    def create_error(
        self,
        code: str,
        message_params: Optional[Dict[str, Any]] = None,
        details: Optional[Dict[str, Any]] = None,
        custom_message: Optional[str] = None,
    ) -> JarvisErrorCodeError:
        """Create an error instance from a registered error code.

        Args:
            code: The error code.
            message_params: Parameters for message template formatting.
            details: Additional error details.
            custom_message: Override the default message template.

        Returns:
            JarvisErrorCodeError instance.

        Raises:
            KeyError: If the error code is not registered.
        """
        definition = self.get(code)
        if definition is None:
            raise KeyError("error code is not registered")

        judged_custom = registry_text_or_none(custom_message)
        message = judged_custom or definition.format_message(
            **clean_message_params(message_params)
        )

        return JarvisErrorCodeError(
            error_code=definition.code,
            message=message,
            category=definition.category,
            severity=definition.severity,
            details=definition_details(details),
            http_status=definition.http_status,
            retryable=definition.retryable,
        )

    def to_dict(self) -> Dict[str, Dict[str, Any]]:
        """Export all error definitions as a dictionary.

        Returns:
            Dictionary mapping error codes to their metadata.
        """
        with self._guard():
            return {
                code: {
                    "category": defn.category.value,
                    "severity": defn.severity.value,
                    "message_template": defn.message_template,
                    "http_status": defn.http_status,
                    "retryable": defn.retryable,
                    "description": defn.description,
                }
                for code, defn in self._judged_rows().items()
            }

    @property
    def count(self) -> int:
        """Get the total number of registered error codes.

        Returns:
            Number of registered error codes.
        """
        with self._guard():
            return len(self._judged_rows())


# ============================================================================
# Default error codes
# ============================================================================

DEFAULT_ERROR_DEFINITIONS = [
    # SYSTEM errors
    ErrorDefinition(
        code="SYSTEM_INTERNAL_ERROR",
        category=ErrorCategory.SYSTEM,
        severity=ErrorSeverity.HIGH,
        message_template="Internal system error: {detail}",
        http_status=500,
        retryable=False,
        description="A generic internal system error occurred.",
    ),
    ErrorDefinition(
        code="SYSTEM_NOT_INITIALIZED",
        category=ErrorCategory.SYSTEM,
        severity=ErrorSeverity.HIGH,
        message_template="System component '{component}' is not initialized",
        http_status=503,
        retryable=True,
        description="A required system component has not been initialized.",
    ),
    ErrorDefinition(
        code="SYSTEM_SHUTDOWN",
        category=ErrorCategory.SYSTEM,
        severity=ErrorSeverity.MEDIUM,
        message_template="System is shutting down",
        http_status=503,
        retryable=False,
        description="The system is in the process of shutting down.",
    ),

    # AUTH errors
    ErrorDefinition(
        code="AUTH_UNAUTHORIZED",
        category=ErrorCategory.AUTH,
        severity=ErrorSeverity.HIGH,
        message_template="Authentication required",
        http_status=401,
        retryable=False,
        description="No valid authentication credentials provided.",
    ),
    ErrorDefinition(
        code="AUTH_TOKEN_EXPIRED",
        category=ErrorCategory.AUTH,
        severity=ErrorSeverity.HIGH,
        message_template="Authentication token has expired",
        http_status=401,
        retryable=True,
        description="The authentication token has expired and needs renewal.",
    ),
    ErrorDefinition(
        code="AUTH_TOKEN_INVALID",
        category=ErrorCategory.AUTH,
        severity=ErrorSeverity.HIGH,
        message_template="Authentication token is invalid",
        http_status=401,
        retryable=False,
        description="The authentication token is malformed or has an invalid signature.",
    ),
    ErrorDefinition(
        code="AUTH_FORBIDDEN",
        category=ErrorCategory.AUTH,
        severity=ErrorSeverity.HIGH,
        message_template="Access denied: insufficient permissions for '{resource}'",
        http_status=403,
        retryable=False,
        description="The authenticated subject lacks required permissions.",
    ),

    # VALIDATION errors
    ErrorDefinition(
        code="VALIDATION_FAILED",
        category=ErrorCategory.VALIDATION,
        severity=ErrorSeverity.MEDIUM,
        message_template="Validation failed: {detail}",
        http_status=400,
        retryable=False,
        description="Input data failed validation checks.",
    ),
    ErrorDefinition(
        code="VALIDATION_MISSING_FIELD",
        category=ErrorCategory.VALIDATION,
        severity=ErrorSeverity.MEDIUM,
        message_template="Missing required field: '{field}'",
        http_status=400,
        retryable=False,
        description="A required field was not provided.",
    ),
    ErrorDefinition(
        code="VALIDATION_INVALID_FORMAT",
        category=ErrorCategory.VALIDATION,
        severity=ErrorSeverity.MEDIUM,
        message_template="Invalid format for field '{field}': {detail}",
        http_status=400,
        retryable=False,
        description="A field value does not match the expected format.",
    ),

    # RATE_LIMIT errors
    ErrorDefinition(
        code="RATE_LIMIT_EXCEEDED",
        category=ErrorCategory.RATE_LIMIT,
        severity=ErrorSeverity.MEDIUM,
        message_template="Rate limit exceeded for '{resource}'. Try again after {retry_after}s",
        http_status=429,
        retryable=True,
        description="The request rate limit has been exceeded.",
    ),
    ErrorDefinition(
        code="QUOTA_EXCEEDED",
        category=ErrorCategory.RATE_LIMIT,
        severity=ErrorSeverity.HIGH,
        message_template="Quota exceeded for '{resource}'",
        http_status=429,
        retryable=False,
        description="The usage quota has been exceeded for the current period.",
    ),

    # NOT_FOUND errors
    ErrorDefinition(
        code="NOT_FOUND",
        category=ErrorCategory.NOT_FOUND,
        severity=ErrorSeverity.MEDIUM,
        message_template="Resource '{resource}' not found",
        http_status=404,
        retryable=False,
        description="The requested resource does not exist.",
    ),

    # AI_PROVIDER errors
    ErrorDefinition(
        code="AI_PROVIDER_UNAVAILABLE",
        category=ErrorCategory.AI_PROVIDER,
        severity=ErrorSeverity.HIGH,
        message_template="AI provider '{provider}' is unavailable",
        http_status=503,
        retryable=True,
        description="The AI model provider is currently unavailable.",
    ),
    ErrorDefinition(
        code="AI_PROVIDER_RATE_LIMIT",
        category=ErrorCategory.AI_PROVIDER,
        severity=ErrorSeverity.HIGH,
        message_template="AI provider '{provider}' rate limit exceeded",
        http_status=429,
        retryable=True,
        description="The AI provider rate limit has been reached.",
    ),
    ErrorDefinition(
        code="AI_PROVIDER_TIMEOUT",
        category=ErrorCategory.AI_PROVIDER,
        severity=ErrorSeverity.HIGH,
        message_template="AI provider '{provider}' request timed out after {timeout}s",
        http_status=504,
        retryable=True,
        description="The AI provider request timed out.",
    ),
    ErrorDefinition(
        code="AI_PROVIDER_INVALID_RESPONSE",
        category=ErrorCategory.AI_PROVIDER,
        severity=ErrorSeverity.HIGH,
        message_template="AI provider '{provider}' returned invalid response",
        http_status=502,
        retryable=True,
        description="The AI provider returned a malformed or invalid response.",
    ),
    ErrorDefinition(
        code="AI_MODEL_NOT_FOUND",
        category=ErrorCategory.AI_PROVIDER,
        severity=ErrorSeverity.MEDIUM,
        message_template="AI model '{model}' not found on provider '{provider}'",
        http_status=404,
        retryable=False,
        description="The requested AI model is not available from the provider.",
    ),

    # MEMORY errors
    ErrorDefinition(
        code="MEMORY_STORE_ERROR",
        category=ErrorCategory.MEMORY,
        severity=ErrorSeverity.HIGH,
        message_template="Memory store error: {detail}",
        http_status=500,
        retryable=True,
        description="An error occurred in the memory storage system.",
    ),
    ErrorDefinition(
        code="MEMORY_NOT_FOUND",
        category=ErrorCategory.MEMORY,
        severity=ErrorSeverity.LOW,
        message_template="Memory entry '{memory_id}' not found",
        http_status=404,
        retryable=False,
        description="The requested memory entry does not exist.",
    ),
    ErrorDefinition(
        code="MEMORY_CAPACITY_EXCEEDED",
        category=ErrorCategory.MEMORY,
        severity=ErrorSeverity.MEDIUM,
        message_template="Memory capacity exceeded for '{scope}'",
        http_status=413,
        retryable=False,
        description="Memory storage capacity has been exceeded.",
    ),

    # DATABASE errors
    ErrorDefinition(
        code="DATABASE_CONNECTION_ERROR",
        category=ErrorCategory.DATABASE,
        severity=ErrorSeverity.CRITICAL,
        message_template="Database connection error: {detail}",
        http_status=503,
        retryable=True,
        description="Failed to connect to the database.",
    ),
    ErrorDefinition(
        code="DATABASE_QUERY_ERROR",
        category=ErrorCategory.DATABASE,
        severity=ErrorSeverity.HIGH,
        message_template="Database query error: {detail}",
        http_status=500,
        retryable=False,
        description="A database query failed to execute.",
    ),

    # CONFIGURATION errors
    ErrorDefinition(
        code="CONFIG_INVALID",
        category=ErrorCategory.CONFIGURATION,
        severity=ErrorSeverity.HIGH,
        message_template="Invalid configuration: {detail}",
        http_status=500,
        retryable=False,
        description="The system configuration is invalid.",
    ),
    ErrorDefinition(
        code="CONFIG_MISSING",
        category=ErrorCategory.CONFIGURATION,
        severity=ErrorSeverity.HIGH,
        message_template="Missing configuration key: '{key}'",
        http_status=500,
        retryable=False,
        description="A required configuration key is missing.",
    ),

    # NETWORK errors
    ErrorDefinition(
        code="NETWORK_CONNECTION_ERROR",
        category=ErrorCategory.NETWORK,
        severity=ErrorSeverity.HIGH,
        message_template="Network connection error: {detail}",
        http_status=502,
        retryable=True,
        description="A network connection failed.",
    ),
    ErrorDefinition(
        code="NETWORK_TIMEOUT",
        category=ErrorCategory.NETWORK,
        severity=ErrorSeverity.HIGH,
        message_template="Network timeout after {timeout}s",
        http_status=504,
        retryable=True,
        description="A network operation timed out.",
    ),
]


# Global default registry instance
_default_registry: Optional[ErrorCodeRegistry] = None
_registry_lock = threading.Lock()


def get_default_registry() -> ErrorCodeRegistry:
    """Get the global default error code registry.

    Creates and populates the registry on first call.

    Returns:
        The global ErrorCodeRegistry instance.
    """
    global _default_registry, _registry_lock
    # errorcode-check: tampered lock/default never crash or ride;
    # garbage default rebuilds from the judged definitions.
    if not (hasattr(_registry_lock, "__enter__")
            and hasattr(_registry_lock, "__exit__")):
        _registry_lock = threading.Lock()
    with _registry_lock:
        if not isinstance(_default_registry, ErrorCodeRegistry):
            _default_registry = ErrorCodeRegistry()
            _default_registry.register_many(DEFAULT_ERROR_DEFINITIONS)
        return _default_registry


def create_error(
    code: str,
    message_params: Optional[Dict[str, Any]] = None,
    details: Optional[Dict[str, Any]] = None,
    custom_message: Optional[str] = None,
) -> JarvisErrorCodeError:
    """Create an error using the default registry.

    This is a convenience function that uses the global default registry.

    Args:
        code: The error code.
        message_params: Parameters for message formatting.
        details: Additional error details.
        custom_message: Override the default message.

    Returns:
        JarvisErrorCodeError instance.
    """
    registry = get_default_registry()
    return registry.create_error(
        code=code,
        message_params=message_params,
        details=details,
        custom_message=custom_message,
    )


def register_error(definition: ErrorDefinition) -> None:
    """Register a custom error code in the default registry.

    Args:
        definition: The error definition to register.
    """
    registry = get_default_registry()
    registry.register(definition)
