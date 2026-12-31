"""close 后重开扫查负测（2026-12-26）。

口径：长命对象 close/shutdown 后再用，必须重建底层 client/executor
或诚实报不可用，绝不命中已关闭句柄、绝不留永久 queued 的假任务、
同进程重启不得被上次关停信号永久停掉后台。
"""
from __future__ import annotations

import ast
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_etcd_adapter_rebuilds_client_after_close(monkeypatch):
    from src.distribution import coordination

    built = []

    class _Resp:
        status_code = 200
        text = "{}"

        def json(self):
            return {}

    class _Client:
        def __init__(self):
            self.closed = False

        def post(self, url, json=None, timeout=None):
            if self.closed:
                raise RuntimeError("client has been closed")
            return _Resp()

        def close(self):
            self.closed = True

    def _factory(**kwargs):
        client = _Client()
        built.append(client)
        return client

    monkeypatch.setattr(coordination, "httpx_client", _factory)
    adapter = coordination._EtcdHttpAdapter("http://localhost:2379")
    assert adapter.ping() is True
    adapter.close()
    assert built[0].closed is True
    # close 后再用：重建，不在已关 client 上发请求。
    assert adapter.ping() is True
    assert len(built) == 2
    adapter.close()
    adapter.close()  # 幂等


def test_ingest_manager_submit_after_shutdown_reopens_no_stuck_job():
    from src.knowledge.ingest_jobs import IngestJobManager

    class _Service:
        def ingest(self, text, **kwargs):
            return {"committed_chunks": 1}

    manager = IngestJobManager(service_factory=lambda: _Service())
    manager.shutdown()
    job = manager.submit("hello", doc_id="doc-1")
    done = manager.wait(job["job_id"], timeout=10)
    assert done is not None
    assert done["status"] in ("completed", "succeeded", "done") or done.get(
        "result"
    ), done
    manager.shutdown()


def test_lifespan_clears_background_stop_on_reentry():
    src = (ROOT / "src/gateway/main.py").read_text()
    tree = ast.parse(src)
    lifespan = next(
        n for n in ast.walk(tree)
        if isinstance(n, ast.AsyncFunctionDef) and n.name == "lifespan"
    )
    segment = ast.get_source_segment(src, lifespan) or ""
    # 同 app 二次 lifespan（同进程重启）：启动段必须换新事件
    # 对象（_reset_lifespan_events），否则插件/指标/预热/排程器
    # 全见上一轮 stopped 永不跑；clear() 复用旧对象会复活
    # 上一轮延后线程，已由 test_lifespan_restart_events 钉住。
    assert "_reset_lifespan_events(app)" in segment


def test_close_methods_drop_client_reference():
    """AST 守卫：close() 里关 self._client 必须同方法丢引用，
    防后续使用命中已关闭 client（channels 批同类）。"""
    offenders = []
    for path in sorted((ROOT / "src").rglob("*.py")):
        text = path.read_text(errors="ignore")
        try:
            tree = ast.parse(text)
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            for fn in node.body:
                if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue
                if fn.name != "close":
                    continue
                segment = ast.get_source_segment(text, fn) or ""
                if "self._client.close()" not in segment:
                    continue
                drops = (
                    "self._client = None" in segment
                    or "self._client =" in segment
                    or ", self._client =" in segment
                )
                # _HttpStreamResponse 是终态响应对象：_closed 闸先行，
                # 复用被拒，不重开。
                if node.name == "_HttpStreamResponse":
                    continue
                if not drops:
                    offenders.append(f"{path.relative_to(ROOT)}:{fn.lineno} {node.name}")
    assert offenders == []
