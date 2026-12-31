"""线5删旧第三十六批守卫（2026-12-29 Hughes批真删6面）。

认账：真删层，半成品标欠账（未推公开/CI未验不算还账）。
旧6面后端装饰器/handler、openapi、api-client 零残留；
正式面 owner/* 与 knowledge/search 在位。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OLD6 = ["/v1/accounts/backup/export", "/v1/accounts/backup/import",
        "/v1/accounts/delete-my-data", "/v1/accounts/recovery/local",
        "/v1/accounts/export/all", "/v1/knowledge/query"]
NEW = ["/v1/owner/backup/export", "/v1/owner/backup/import",
       "/v1/owner/delete-my-data", "/v1/owner/recovery/local",
       "/v1/owner/export/all", "/v1/knowledge/search"]


def test_old6_absent_openapi_and_client():
    spec = (ROOT / "openapi.yaml").read_text(errors="ignore")
    assert len(spec) > 100000
    for old in OLD6:
        assert f"  {old}:" not in spec, old
    for new in NEW:
        assert f"  {new}:" in spec, new
    clients = list(ROOT.glob("frontend/**/api-client.ts")) + \
        list(ROOT.glob("ui2-clean/**/api-client.ts"))
    assert clients, "api-client.ts missing (sparse?)"
    for c in clients:
        text = c.read_text(errors="ignore")
        for old in OLD6:
            assert old not in text, (c, old)


def test_old6_decorators_gone():
    checks = [
        ("src/gateway/owner_data.py", '@router.post("/backup/export")'),
        ("src/gateway/owner_data.py", '@router.post("/backup/import")'),
        ("src/gateway/owner_data.py", '@router.post("/recovery/local")'),
        ("src/gateway/account_erasure.py", '@router.post("/delete-my-data")'),
        ("src/gateway/data_portability.py", '@accounts_router.post("/export/all")'),
        ("src/api/routes/knowledge.py", '@core.post("/query"'),
        ("src/gateway/load_shed.py", '"/v1/accounts/backup/export"'),
        ("src/gateway/load_shed.py", '"/v1/accounts/backup/import"'),
    ]
    for rel, needle in checks:
        text = (ROOT / rel).read_text(errors="ignore")
        assert len(text) > 1000, rel
        assert needle not in text, (rel, needle)


def test_delete_list_registers_r38_batch():
    doc = (ROOT / "docs/API196-DELETE-LIST-20261225.md").read_text()
    assert "批 R38" in doc
    seg = doc.split("批 R38")[1][:1600]
    for token in ("真删", "Hughes", "不算还账"):
        assert token in seg, token
