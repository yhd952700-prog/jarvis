"""全球融合29分片B：本地模型权重管理真装入。

小 fixture / loopback 假上游，不真下载大权重。钉住：登记清单
（大小/sha256/来源）、Range 续传、校验失败不冒充完整、删除/清理、
model_hub 登记为本地 provider 可选（未装诚实拒绝）、API 权限门、
前端设置入口真接单通道。
"""
from __future__ import annotations

import hashlib
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
PAYLOAD = b"GGUF-fixture-" + bytes(range(256)) * 8
SHA = hashlib.sha256(PAYLOAD).hexdigest()


@pytest.fixture()
def mgr(tmp_path):
    from src.model_hub.weights import LocalWeightsManager
    return LocalWeightsManager(root=tmp_path / "weights",
                               validate_target=lambda url: None)


def test_register_local_and_scan(mgr, tmp_path):
    src = tmp_path / "tiny.gguf"
    src.write_bytes(PAYLOAD)
    entry = mgr.register_local(str(src))
    assert entry["status"] == "available"
    assert entry["size_bytes"] == len(PAYLOAD)
    assert entry["sha256"] == SHA
    assert entry["format"] == "gguf"
    assert entry["source"]["kind"] == "local_file"
    # 幂等：同 sha 重复登记不复制第二份
    again = mgr.register_local(str(src))
    assert again["id"] == entry["id"]
    assert len(mgr.list()) == 1
    # scan 登记目录内未登记权重，跳过 .part 与非权重文件
    (mgr.root / "other.safetensors").write_bytes(b"safe")
    (mgr.root / "half.gguf.part").write_bytes(b"half")
    (mgr.root / "notes.txt").write_text("x")
    out = mgr.scan()
    assert [e["filename"] for e in out["registered"]] == ["other.safetensors"]
    assert mgr.summary()["available"] == 2
    assert mgr.summary()["total_bytes"] == len(PAYLOAD) + 4


def test_register_rejects_missing_and_bad_format(mgr, tmp_path):
    from src.model_hub.weights import WeightsError
    with pytest.raises(WeightsError):
        mgr.register_local(str(tmp_path / "nope.gguf"))
    bad = tmp_path / "evil.exe"
    bad.write_bytes(b"x")
    with pytest.raises(WeightsError):
        mgr.register_local(str(bad))


def test_verify_detects_corruption_and_missing(mgr, tmp_path):
    src = tmp_path / "tiny.gguf"
    src.write_bytes(PAYLOAD)
    entry = mgr.register_local(str(src))
    assert mgr.verify(entry["id"])["status"] == "available"
    Path(entry["path"]).write_bytes(b"tampered")
    assert mgr.verify(entry["id"])["status"] == "corrupt"
    Path(entry["path"]).unlink()
    assert mgr.verify(entry["id"])["status"] == "missing"
    assert mgr.list()[0]["available"] is False


class _RangeUpstream(BaseHTTPRequestHandler):
    payload = PAYLOAD
    seen_ranges = []

    def do_GET(self):
        rng = self.headers.get("Range", "")
        type(self).seen_ranges.append(rng)
        if rng.startswith("bytes="):
            start = int(rng[6:].split("-")[0])
            if start >= len(self.payload):
                self.send_response(416)
                self.send_header(
                    "Content-Range", f"bytes */{len(self.payload)}")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            body = self.payload[start:]
            self.send_response(206)
            self.send_header("Content-Range",
                             f"bytes {start}-{len(self.payload)-1}/{len(self.payload)}")
        else:
            body = self.payload
            self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


@pytest.fixture()
def upstream():
    _RangeUpstream.seen_ranges = []
    server = HTTPServer(("127.0.0.1", 0), _RangeUpstream)
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{server.server_address[1]}/tiny.gguf?token=secret"
    server.shutdown()


def test_download_resume_range(mgr, upstream):
    # 预置 .part 前半，续传只取后半
    mgr.root.mkdir(parents=True, exist_ok=True)
    (mgr.root / "tiny.gguf.part").write_bytes(PAYLOAD[:500])
    entry = mgr.download(upstream, "tiny.gguf", expected_sha256=SHA,
                         expected_size=len(PAYLOAD))
    assert _RangeUpstream.seen_ranges == ["bytes=500-"]
    assert entry["status"] == "available"
    assert entry["sha256"] == SHA
    assert Path(entry["path"]).read_bytes() == PAYLOAD
    assert not (mgr.root / "tiny.gguf.part").exists()
    # 来源 URL 不存 query（凭证不落登记）
    assert "secret" not in json.dumps(entry)


def test_download_part_already_full_and_oversized(mgr, upstream):
    from src.model_hub.weights import WeightsError
    mgr.root.mkdir(parents=True, exist_ok=True)
    # .part 已达全长：上游 416 后校验定版
    (mgr.root / "tiny.gguf.part").write_bytes(PAYLOAD)
    entry = mgr.download(upstream, "tiny.gguf", expected_sha256=SHA)
    assert entry["status"] == "available"
    # .part 超长：416 全长不符，拒绝定版、不冒充完整
    (mgr.root / "tiny.gguf.part").write_bytes(PAYLOAD + b"extra")
    with pytest.raises(WeightsError) as ei:
        mgr.download(upstream, "tiny.gguf")
    assert ei.value.code == "range_mismatch"
    assert len(mgr.list()) == 1  # 旧登记不被重复行污染


def test_corrupt_registry_fail_closed(mgr):
    from src.model_hub.weights import WeightsError
    mgr.root.mkdir(parents=True, exist_ok=True)
    (mgr.root / "registry.json").write_text("{broken", encoding="utf-8")
    with pytest.raises(WeightsError) as ei:
        mgr.list()
    assert ei.value.code == "registry_corrupt"


def test_download_checksum_mismatch_never_available(mgr, upstream):
    from src.model_hub.weights import WeightsError
    with pytest.raises(WeightsError) as ei:
        mgr.download(upstream, "tiny.gguf", expected_sha256="0" * 64)
    assert ei.value.code == "checksum_mismatch"
    rows = mgr.list()
    assert rows and rows[0]["status"] != "available"
    assert rows[0]["available"] is False
    assert not (mgr.root / "tiny.gguf").exists()  # 不冒充完整文件


def test_delete_and_cleanup(mgr, tmp_path):
    src = tmp_path / "tiny.gguf"
    src.write_bytes(PAYLOAD)
    entry = mgr.register_local(str(src))
    (mgr.root / "orphan.gguf.part").write_bytes(b"12345")
    out = mgr.cleanup()
    assert out["removed_parts"] == 1
    assert out["freed_bytes"] >= 5
    assert mgr.delete(entry["id"])["deleted"] is True
    assert mgr.list() == []
    assert not Path(entry["path"]).exists()


def test_register_provider_requires_installed_weight(mgr, tmp_path):
    from src.model_hub.service import ModelHubService
    from src.model_hub.weights import WeightsError
    from src.security.secret_store import InMemorySecretStore
    svc = ModelHubService(db_path=str(tmp_path / "mh.db"),
                          secret_store=InMemorySecretStore())
    # 未装权重诚实拒绝，不编造 provider
    with pytest.raises(WeightsError) as ei:
        mgr.register_provider(svc)
    assert ei.value.code == "no_local_weights"
    assert svc.list_providers() == []

    src = tmp_path / "tiny.gguf"
    src.write_bytes(PAYLOAD)
    mgr.register_local(str(src))
    out = mgr.register_provider(svc)
    provider = out["provider"]
    assert provider["adapter_type"] == "local_weights"
    assert provider["auth_kind"] == "none"
    # 未经真实连接测试，诚实 not_connected，不冒充已连接
    assert provider["status"] == "not_connected"
    assert len(out["models"]) == 1
    assert out["models"][0]["source"] == "local_weights"
    # 幂等：再登记不重复建 provider/model
    out2 = mgr.register_provider(svc)
    assert out2["provider"]["provider_id"] == provider["provider_id"]
    assert len(svc.list_providers()) == 1
    assert len(svc.list_models()) == 1
    svc.close()


@pytest.fixture()
def client(tmp_path):
    from src.gateway import model_hub_api
    from src.model_hub.service import ModelHubService
    from src.model_hub.weights import LocalWeightsManager
    from src.security.secret_store import InMemorySecretStore
    svc = ModelHubService(db_path=str(tmp_path / "mh.db"),
                          secret_store=InMemorySecretStore())
    model_hub_api._service = svc
    model_hub_api._weights_manager = LocalWeightsManager(
        validate_target=lambda url: None,
        root=tmp_path / "weights")
    app = FastAPI()
    app.include_router(model_hub_api.router)
    from src.gateway.account_context import (AccountContext,
                                             _standalone_node,
                                             require_account_principal,
                                             require_write_account_principal)
    _ctx = lambda: AccountContext(  # noqa: E731
        principal="alice", node=_standalone_node("alice"),
        subtree=("alice",), standalone=True)
    app.dependency_overrides[require_account_principal] = _ctx
    # ci35: write routes take the viewer write gate; the owner
    # fixture must override it too (same standalone owner).
    app.dependency_overrides[require_write_account_principal] = _ctx
    yield TestClient(app), tmp_path
    model_hub_api._service = None
    model_hub_api._weights_manager = None
    svc.close()


def test_api_flow(client):
    c, tmp_path = client
    r = c.get("/api/v2/model-hub/local-weights")
    assert r.status_code == 200, r.text
    assert r.json()["weights"] == []
    assert r.json()["summary"]["available"] == 0
    # 未装权重登记 provider 诚实 400
    r = c.post("/api/v2/model-hub/local-weights/register-provider", json={})
    assert r.status_code == 400
    src = tmp_path / "tiny.gguf"
    src.write_bytes(PAYLOAD)
    r = c.post("/api/v2/model-hub/local-weights/register",
               json={"path": str(src)})
    assert r.status_code == 201, r.text
    wid = r.json()["id"]
    r = c.post(f"/api/v2/model-hub/local-weights/{wid}/verify")
    assert r.json()["status"] == "available"
    r = c.post("/api/v2/model-hub/local-weights/register-provider", json={})
    assert r.status_code == 200, r.text
    assert r.json()["provider"]["adapter_type"] == "local_weights"
    r = c.delete(f"/api/v2/model-hub/local-weights/{wid}")
    assert r.json()["deleted"] is True
    assert c.get("/api/v2/model-hub/local-weights").json()["weights"] == []


def test_frontend_settings_entry_wired_single_channel():
    island = (ROOT / "frontend/src/workbench/settings-island.tsx") \
        .read_text(encoding="utf-8")
    page = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8") + (ROOT / "ui2-clean/assets/host-settings.js").read_text(encoding="utf-8")  # ci-i
    assert "本地模型权重" in island
    assert "localWeights" in island
    # adapter 单通道：宿主只经 A.localWeights* 调后端
    # opsSnapshot 必须定义 ntf（基线漏定义致设置页 live 崩溃，权重行同面）
    assert "var ntf=opsNotifyView();" in page
    assert page.count('"/api/v2/model-hub/local-weights"') >= 1
    # ci-i: localWeights adapter key is zero-call in the定版 host
    # (settings row copy only) -- UI-owner gap, exact-locked.
    assert page.count("A.localWeights(") == 0
    for item in ("工作", "组织架构", "连接模型", "设置"):
        assert item in page


def test_download_rejects_private_target_by_default(tmp_path):
    from src.model_hub.weights import LocalWeightsManager, WeightsError
    mgr = LocalWeightsManager(root=tmp_path / "weights")
    with pytest.raises(WeightsError) as exc:
        mgr.download("http://169.254.169.254/latest/meta-data/",
                     "tiny.gguf")
    assert exc.value.code == "download_target_rejected"


def test_download_redirect_to_private_rejected(tmp_path):
    import httpx
    from src.model_hub.weights import LocalWeightsManager, WeightsError
    seen = []

    def validate(url):
        seen.append(url)
        if "169.254" in url:
            raise ValueError("private")

    def handler(request):
        return httpx.Response(
            302, headers={"location": "http://169.254.169.254/x"})

    mgr = LocalWeightsManager(
        root=tmp_path / "weights",
        transport=httpx.MockTransport(handler),
        validate_target=validate)
    with pytest.raises(WeightsError):
        mgr.download("https://example.com/tiny.gguf", "tiny.gguf")
    assert len(seen) == 2
