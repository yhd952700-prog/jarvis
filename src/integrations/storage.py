"""
ORM-based Storage for Jarvis AI OS

Provides repository pattern access to database-backed storage,
replacing JSON file storage with SQLAlchemy ORM.

Usage:
    from src.integrations.storage import get_storage

    storage = get_storage()
    key = storage.create_api_key(name="MyKey", scopes=["read"])
    model = storage.get_model("openai", "gpt-4")
"""

from typing import Any, Dict, List, Optional, Type, TypeVar, Generic

from src._time import utc_now
from src.common.grant_value import grant_id_or_none
from src.common.query_text import like_contains_pattern
from src.common.storage_value import storage_identity_or_none
from sqlalchemy.orm import Session, selectinload
from sqlalchemy import select, func, and_, or_, desc
import logging

from src.integrations.orm_models import (
    BaseModel, get_session, AIModel, OrmAPIKey, RBACUser, OrmRBACRole, RBACPermission,
    RBACUserRole, RBACRolePermission, OrmPlugin, OrmGoal, OrmTask, OrmSpan,
    OrmMemoryItem, OrmMetric, AuditLog,
)

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


class OrmRepository(Generic[T]):
    """Generic repository pattern for ORM models."""

    def __init__(self, session: Session, model_class: Type[T]):
        self._session = session
        self._model = model_class

    def get(self, id: Any) -> Optional[T]:
        """Get entity by primary key."""
        return self._session.get(self._model, id)

    def get_by_uuid(self, uuid: str) -> Optional[T]:
        """Get entity by UUID."""
        stmt = select(self._model).where(self._model.uuid == uuid)
        return self._session.execute(stmt).scalar_one_or_none()

    def _column(self, key: str):
        columns = self._model.__table__.columns
        if key not in columns:
            # Unknown filter column must fail closed: silently
            # ignoring it returned every row (fail-open filter).
            raise ValueError(f"unknown filter column: {key!r}")
        return columns[key]

    @staticmethod
    def _clamp_limit(limit: Any, default: int = 100) -> int:
        # True int only: bool/float/string never truncate-accept.
        if isinstance(limit, bool) or not isinstance(limit, int):
            return default
        return max(1, min(limit, 1000))

    @staticmethod
    def _clamp_offset(offset: Any) -> int:
        if isinstance(offset, bool) or not isinstance(offset, int):
            return 0
        return max(0, min(offset, 1_000_000))

    def get_all(self, limit: int = 100, offset: int = 0) -> List[T]:
        """Get all entities."""
        stmt = (select(self._model)
                .offset(self._clamp_offset(offset))
                .limit(self._clamp_limit(limit)))
        return self._session.execute(stmt).scalars().all()

    def get_active(self, limit: int = 100) -> List[T]:
        """Get non-deleted entities."""
        stmt = (
            select(self._model)
            .where(self._model.is_deleted.is_(False))
            .order_by(desc(self._model.created_at))
            .limit(self._clamp_limit(limit))
        )
        return self._session.execute(stmt).scalars().all()

    def filter_by(self, **kwargs) -> List[T]:
        """Filter entities by column values."""
        stmt = select(self._model)
        for key, value in kwargs.items():
            stmt = stmt.where(self._column(key) == value)
        return self._session.execute(stmt).scalars().all()

    def search(self, field: str, pattern: str, limit: int = 50) -> List[T]:
        """Search entities by literal substring (LIKE, escaped)."""
        stmt = (
            select(self._model)
            .where(self._column(field).ilike(
                like_contains_pattern(pattern), escape="\\"))
            .limit(self._clamp_limit(limit, default=50))
        )
        return self._session.execute(stmt).scalars().all()

    def count(self, **kwargs) -> int:
        """Count entities matching criteria."""
        stmt = select(func.count()).select_from(self._model)
        for key, value in kwargs.items():
            stmt = stmt.where(self._column(key) == value)
        return self._session.execute(stmt).scalar()

    def create(self, **kwargs) -> T:
        """Create a new entity."""
        entity = self._model(**kwargs)
        self._session.add(entity)
        self._session.commit()
        self._session.refresh(entity)
        return entity

    def create_batch(self, items: List[Dict[str, Any]]) -> List[T]:
        """Create multiple entities in batch."""
        if not isinstance(items, (list, tuple)) or any(
                not isinstance(item, dict) for item in items):
            raise ValueError("batch items must be a list of mappings")
        entities = [self._model(**item) for item in items]
        self._session.add_all(entities)
        self._session.commit()
        for e in entities:
            self._session.refresh(e)
        return entities

    def update(self, entity: T, **kwargs) -> T:
        """Update an entity (real columns only, never dunder/attrs)."""
        columns = self._model.__table__.columns
        for key, value in kwargs.items():
            if key not in columns:
                raise ValueError("unknown update column")
            setattr(entity, key, value)
        self._session.commit()
        self._session.refresh(entity)
        return entity

    def delete(self, entity: T) -> None:
        """Soft delete an entity."""
        entity.is_deleted = True
        entity.deleted_at = utc_now()
        self._session.commit()

    def hard_delete(self, entity: T) -> None:
        """Permanently delete an entity."""
        self._session.delete(entity)
        self._session.commit()

    def to_dict(self, entity: T) -> Dict[str, Any]:
        """Convert entity to dictionary."""
        if hasattr(entity, "to_dict"):
            return entity.to_dict()
        d = entity.__dict__.copy()
        d.pop("_sa_instance_state", None)
        return d


class StorageManager:
    """
    High-level storage manager providing repository access
    to all ORM-backed tables.

    Replaces JSON file storage with SQLAlchemy ORM.
    """

    def __init__(self, session: Optional[Session] = None):
        self._session = session or get_session()
        self._repos: Dict[str, OrmRepository] = {}

    @property
    def session(self) -> Session:
        return self._session

    def get_repository(self, model_class: Type[T]) -> OrmRepository[T]:
        """Get or create a repository for a model class."""
        name = model_class.__name__
        if name not in self._repos:
            self._repos[name] = OrmRepository(self._session, model_class)
        return self._repos[name]

    # --- API Key Management ---

    @property
    def api_keys(self) -> OrmRepository[OrmAPIKey]:
        return self.get_repository(OrmAPIKey)

    def list_active_keys(self) -> List[OrmAPIKey]:
        """List all active (non-expired, non-revoked) API keys."""
        stmt = (
            select(OrmAPIKey)
            .where(
                and_(
                    OrmAPIKey.status == "active",
                    or_(
                        OrmAPIKey.expires_at.is_(None),
                        OrmAPIKey.expires_at > utc_now(),
                    ),
                )
            )
            .order_by(desc(OrmAPIKey.created_at))
        )
        return self._session.execute(stmt).scalars().all()

    def increment_key_usage(self, key_id: str) -> None:
        """Increment usage counter for an API key."""
        key_id = grant_id_or_none(key_id)
        if key_id is None:
            return
        key = self.api_keys.get(key_id)
        if key:
            count = key.usage_count
            key.usage_count = (count if isinstance(count, int)
                               and not isinstance(count, bool)
                               and count >= 0 else 0) + 1
            key.last_used_at = utc_now()
            self._session.commit()

    # --- AI Model Management ---

    @property
    def models(self) -> OrmRepository[AIModel]:
        return self.get_repository(AIModel)

    def get_model(self, provider: str, model_name: str) -> Optional[AIModel]:
        """Get a specific model by provider and name."""
        provider = storage_identity_or_none(provider)
        model_name = storage_identity_or_none(model_name)
        if provider is None or model_name is None:
            return None
        stmt = (
            select(AIModel)
            .where(
                and_(
                    func.lower(AIModel.provider) == func.lower(provider),
                    func.lower(AIModel.model) == func.lower(model_name),
                )
            )
        )
        return self._session.execute(stmt).scalar_one_or_none()

    def get_active_models(self) -> List[AIModel]:
        """Get all active models."""
        stmt = select(AIModel).where(AIModel.is_active)
        return self._session.execute(stmt).scalars().all()

    # --- RBAC Management ---

    @property
    def rbac_users(self) -> OrmRepository[RBACUser]:
        return self.get_repository(RBACUser)

    @property
    def rbac_roles(self) -> OrmRepository[OrmRBACRole]:
        return self.get_repository(OrmRBACRole)

    @property
    def rbac_permissions(self) -> OrmRepository[RBACPermission]:
        return self.get_repository(RBACPermission)

    def get_user_roles(self, user_id: str) -> List[OrmRBACRole]:
        """Get roles for an active, non-deleted user.

        rbac-check: deleted roles and inactive/deleted users never
        grant; only canonical boolean rows count.
        """
        user_id = grant_id_or_none(user_id)
        if user_id is None:
            return []
        stmt = (
            select(OrmRBACRole)
            .join(RBACUserRole, RBACUserRole.role_id == OrmRBACRole.id)
            .join(RBACUser, RBACUser.id == RBACUserRole.user_id)
            .where(
                RBACUserRole.user_id == user_id,
                RBACUser.is_active.is_(True),
                RBACUser.is_deleted.is_(False),
                OrmRBACRole.is_deleted.is_(False),
            )
        )
        return self._session.execute(stmt).scalars().all()

    def get_role_permissions(self, role_id: str) -> List[RBACPermission]:
        """Get permissions for a non-deleted role."""
        role_id = grant_id_or_none(role_id)
        if role_id is None:
            return []
        stmt = (
            select(RBACPermission)
            .join(
                RBACRolePermission,
                RBACRolePermission.permission_id == RBACPermission.id,
            )
            .join(OrmRBACRole, OrmRBACRole.id == RBACRolePermission.role_id)
            .where(
                RBACRolePermission.role_id == role_id,
                OrmRBACRole.is_deleted.is_(False),
            )
        )
        return self._session.execute(stmt).scalars().all()

    # --- Plugin Management ---

    @property
    def plugins(self) -> OrmRepository[OrmPlugin]:
        return self.get_repository(OrmPlugin)

    def get_plugin_with_versions(self, plugin_name: str) -> Optional[OrmPlugin]:
        """Get plugin with all versions loaded."""
        plugin_name = storage_identity_or_none(plugin_name)
        if plugin_name is None:
            return None
        stmt = (
            select(OrmPlugin)
            .options(selectinload(OrmPlugin.versions))
            .where(OrmPlugin.name == plugin_name)
        )
        return self._session.execute(stmt).scalar_one_or_none()

    # --- OrmGoal/OrmTask Management ---

    @property
    def goals(self) -> OrmRepository[OrmGoal]:
        return self.get_repository(OrmGoal)

    @property
    def tasks(self) -> OrmRepository[OrmTask]:
        return self.get_repository(OrmTask)

    def get_user_goals(self, user_id: str) -> List[OrmGoal]:
        """Get all goals for a user."""
        user_id = grant_id_or_none(user_id)
        if user_id is None:
            return []
        stmt = select(OrmGoal).where(OrmGoal.user_id == user_id)
        return self._session.execute(stmt).scalars().all()

    # --- Observability ---

    @property
    def spans(self) -> OrmRepository[OrmSpan]:
        return self.get_repository(OrmSpan)

    @property
    def metrics(self) -> OrmRepository[OrmMetric]:
        return self.get_repository(OrmMetric)

    @property
    def audit_logs(self) -> OrmRepository[AuditLog]:
        return self.get_repository(AuditLog)

    def list_recent_spans(self, limit: int = 100) -> List[OrmSpan]:
        """Get recent spans ordered by start time."""
        if self._session is None:
            return []
        stmt = (
            select(OrmSpan)
            .order_by(desc(OrmSpan.start_time))
            .limit(OrmRepository._clamp_limit(limit))
        )
        return self._session.execute(stmt).scalars().all()

    # --- Memory ---

    @property
    def memory_items(self) -> OrmRepository[OrmMemoryItem]:
        return self.get_repository(OrmMemoryItem)

    def get_memories_by_user(self, user_id: str) -> List[OrmMemoryItem]:
        """Get memories by user ID."""
        user_id = grant_id_or_none(user_id)
        if user_id is None:
            return []
        stmt = select(OrmMemoryItem).where(OrmMemoryItem.user_id == user_id)
        return self._session.execute(stmt).scalars().all()


# Singleton storage manager
_storage_manager: Optional[StorageManager] = None


def get_storage(session: Optional[Session] = None) -> StorageManager:
    """Get the singleton StorageManager."""
    global _storage_manager
    if _storage_manager is None:
        _storage_manager = StorageManager(session=session)
    return _storage_manager


def reset_storage():
    """Reset the singleton storage manager (for testing)."""
    global _storage_manager
    if _storage_manager:
        _storage_manager._session.close()
    _storage_manager = None
