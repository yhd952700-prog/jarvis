"""线5删旧第十二批守卫（2026-12-29）。

认账：等价实证/证明层非真删非真迁，证明不算完成不算还账。
workbench-ui 单例美化 b312 占用，界面可迁 5 面不硬撞；
本批实证 5 面 owner/正式替代契约等价：同方法、同请求 schema、
旧面 deprecated 替代面不 deprecated；knowledge 例外响应形状
sources[].content 与 hits[].text 差异钉死，界面迁时须改读。
安全批直接删无，报批仍仅 R7 backup/import 1 op。
"""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAIRS = [
    ("/v1/accounts/backup/export", "/v1/owner/backup/export",
     "BackupExportRequest"),
    ("/v1/accounts/delete-my-data", "/v1/owner/delete-my-data",
     "DeleteMyDataRequest"),
    ("/v1/accounts/export/all", "/v1/owner/export/all",
     "ExportAllRequest"),
    ("/v1/accounts/recovery/local", "/v1/owner/recovery/local", None),
    ("/v1/knowledge/query", "/v1/knowledge/search", "SearchRequest"),
]


def _blocks():
    spec = (ROOT / "openapi.yaml").read_text().splitlines()
    assert len(spec) > 1000  # openapi 非空防 sparse 假绿
    paths, cur = {}, None
    for ln in spec:
        m = re.match(r"  (/\S+):$", ln)
        if m:
            cur = m.group(1)
            paths[cur] = []
        if cur:
            paths[cur].append(ln)
    return paths


def test_5_migratable_owner_contract_equivalence():
    paths = _blocks()
    for old, new, schema in PAIRS:
        assert old in paths and new in paths, (old, new)
        ob, nb = "\n".join(paths[old]), "\n".join(paths[new])
        assert "    post:" in ob and "    post:" in nb
        assert "deprecated: true" in ob
        assert "deprecated: true" not in nb
        orefs = set(re.findall(r"\$ref: '([^']+)'", ob))
        nrefs = set(re.findall(r"\$ref: '([^']+)'", nb))
        assert orefs == nrefs, (old, orefs, nrefs)
        if schema:
            assert f"#/components/schemas/{schema}" in orefs


def test_knowledge_response_shape_diff_pinned():
    handler = subprocess.run(
        ["git", "show", "HEAD:src/api/routes/knowledge.py"],
        cwd=ROOT, capture_output=True, text=True, check=True).stdout
    assert len(handler) > 1000
    # 盲抽差异：旧读 sources[].content，新读 hits[].text，
    # 界面迁须改读不可直换路径；openapi 响应无类型如实钉死
    assert '"sources": [' in handler and '"hits"' in handler


def test_delete_list_registers_r15_batch():
    doc = subprocess.run(
        ["git", "show", "HEAD:docs/API196-DELETE-LIST-20261225.md"],
        cwd=ROOT, capture_output=True, text=True, check=True).stdout
    if "批 R15" not in doc:
        doc = (ROOT / "docs/API196-DELETE-LIST-20261225.md").read_text()
    assert "批 R15" in doc
    seg = doc.split("批 R15")[1][:1200]
    for token in ("等价", "5 面", "hits", "不算还账"):
        assert token in seg, token
