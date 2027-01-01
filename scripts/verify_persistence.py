"""
Cross-session persistence proof for jarvis_ai_os.db:
1. Write a row via one engine/session.
2. Dispose it completely.
3. Open a brand-new engine + session (new connection) and read the row back.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import Session as _S  # noqa: E402
from src.common.sqlite_connection import sqlalchemy_sqlite_engine_kwargs  # noqa: E402
from src.integrations.orm_models import OrmAPIKey, OrmMemoryItem  # noqa: E402

DB_URL = os.environ.get("DATABASE_URL", "sqlite:///./jarvis_ai_os.db")
# Single connection discipline (database-8eb2e562ad4d): sqlite engines
# open through src.common.sqlite_connection creator (FK/no-mmap/
# busy_timeout, check_same_thread=False inside); PostgreSQL URLs get
# {} and keep SQLAlchemy's own driver path -- no second authority.
ENGINE_KWARGS = sqlalchemy_sqlite_engine_kwargs(DB_URL)

# --- Session 1: write ---
e1 = create_engine(DB_URL, **ENGINE_KWARGS)
s1 = e1.connect()
sess1 = _S(bind=s1)
k = OrmAPIKey(name="persist-probe", key_hash="probe-hash", encrypted_key="x", scopes='["read"]', status="active")
m = OrmMemoryItem(content="persist-content", tier="semantic", user_id="probe-user")
sess1.add_all([k, m])
sess1.commit()
kid = k.id
mid = m.id
sess1.close()
s1.close()
e1.dispose()  # fully release connection -> simulates app restart

# --- Session 2: read from a fresh engine (new connection) ---
e2 = create_engine(DB_URL, **ENGINE_KWARGS)
s2 = e2.connect()
sess2 = _S(bind=s2)
k2 = sess2.get(OrmAPIKey, kid)
m2 = sess2.get(OrmMemoryItem, mid)
print("=== CROSS-SESSION PERSISTENCE ===")
print("OrmAPIKey read back:", k2.name if k2 else None, "| scopes:", k2.scopes if k2 else None)
print("OrmMemoryItem read back:", m2.content if m2 else None, "| user_id:", m2.user_id if m2 else None)
ok = k2 is not None and k2.name == "persist-probe" and m2 is not None and m2.content == "persist-content"
print("RESULT:", "PERSISTED OK" if ok else "FAILED")

# cleanup -- tolerate a failed read-back so the exit status carries the verdict
# instead of an AttributeError (see tests/test_guardrail_scripts.py).
if k2 is not None:
    sess2.delete(k2)
if m2 is not None:
    sess2.delete(m2)
sess2.commit()
sess2.close()
s2.close()
e2.dispose()

sys.exit(0 if ok else 1)
