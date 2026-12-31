"""close-check guards: residual close shapes fail closed."""
import threading

from src.ai.jarvis import JarvisAssistant
from src.ai.providers import FailoverProvider
from src.ai.tools.browser_tools import BotBrowserHandle, BrowserSession
from src.common.http_client import _HttpStreamResponse
from src.company_space.store import CompanySpaceStore
from src.computer.lease import ComputerLeaseRegistry
from src.desktop.service import _GatewayLogCapture
from src.gateway.idempotency import IdempotencyStore


class _Fake:
    def __init__(self):
        self.closed = 0
    def close(self):
        self.closed += 1
    def __exit__(self, *a):
        self.closed += 10


def test_http_close_false_string_and_garbage():
    client, cm = _Fake(), _Fake()
    r = object.__new__(_HttpStreamResponse)
    r._closed, r._client, r._stream_cm = "false", client, cm
    r.close()
    assert client.closed == 1 and cm.closed == 10 and r._closed is True
    r.close()
    assert client.closed == 1
    r2 = object.__new__(_HttpStreamResponse)
    r2._closed, r2._client, r2._stream_cm = False, {"secret": 1}, None
    r2.close()  # garbage never crashes, never echoes
    assert r2._closed is True


def test_store_close_garbage_conn_and_lock():
    for cls in (CompanySpaceStore, IdempotencyStore):
        s = object.__new__(cls)
        s._conn = {"secret": 1}
        s.close()
        assert s._conn is None
        s.close()
    lease = object.__new__(ComputerLeaseRegistry)
    lease._lock, lease._conn = "garbage", None
    lease.close()
    assert lease._conn is None
    fake = _Fake()
    lease._conn = fake
    lease.close()
    assert fake.closed == 1 and lease._conn is None


def test_failover_close_garbage_providers():
    c = object.__new__(FailoverProvider)
    c._providers = None
    c.close()
    good = _Fake()
    c._providers = "abc"
    c.close()
    c._providers = [{"secret": 1}, None, good, good]
    c.close()
    assert good.closed == 1


def test_browser_close_tampered_pages_and_handle():
    b = object.__new__(BrowserSession)
    b._storage_state_path = None
    b._context = {"secret": 1}
    b._pages = 123
    b._browser = _Fake()
    b._playwright = {"secret": 1}
    b._page = object()
    b._snapshot = {}
    b.close()
    assert b._pages == [] and b._browser is None
    h = object.__new__(BotBrowserHandle)
    h._closed, h._executor, h._session = "false", {"secret": 1}, {"secret": 1}
    h.close()
    assert h._closed is True


def test_desktop_writer_close_tampered():
    w = object.__new__(_GatewayLogCapture)
    w._lock, w._closed, w._writer, w._thread = "garbage", "false", {"secret": 1}, "garbage"
    w.close()
    assert w._closed is True
    w.write("hello")  # closed: no crash on garbage writer


def test_jarvis_close_garbage_retired():
    a = object.__new__(JarvisAssistant)
    good = _Fake()
    a.provider = good
    a._retired_providers = "abc"
    a._provider_lock = threading.RLock()
    a.close()
    assert good.closed == 1
    a.provider = None
    a._retired_providers = [{"secret": 1}, None, good]
    a._provider_lock = "garbage"
    a.close()
    assert good.closed == 2
