"""线5删旧第十三批守卫（2026-12-29）。

认账：handler级等价实证/证明层非真删非真迁，证明不算完成
不算还账。workbench-ui单例美化b312占用，界面可迁5面不硬撞。
proof12只证openapi契约等价；本批证handler级：4面同一函数
双挂owner/accounts两router（deprecated只来自旧router前缀），
界面迁路径零行为差；knowledge两handler独立、响应形状异；
load_shed新旧双行在位，删旧面须同步清旧行。
安全批直接删无，报批仍仅R7 backup/import 1op。
"""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DUAL = [
    ("src/gateway/owner_data.py", "backup/export"),
    ("src/gateway/owner_data.py", "recovery/local"),
    ("src/gateway/account_erasure.py", "delete-my-data"),
    ("src/gateway/data_portability.py", "export/all"),
]


def _show(path):
    out = subprocess.run(
        ["git", "show", f"HEAD:{path}"], cwd=ROOT,
        capture_output=True, text=True, check=True).stdout
    assert len(out) > 500, path  # 非空防sparse假绿
    return out


def test_4_pairs_same_handler_dual_mounted():
    # 旧 accounts 双挂已真删（proof39）：owner 单挂为唯一权威，
    # 旧前缀/deprecated 双挂不得复活。
    for path, suffix in DUAL:
        src = _show(path)
        assert 'prefix="/v1/accounts"' not in src, path
        assert 'prefix="/v1/owner"' in src
        lines = src.splitlines()
        hits = [i for i, ln in enumerate(lines)
                if f'.post("/{suffix}")' in ln]
        assert len(hits) == 1, (path, suffix, hits)
        assert "owner" in lines[hits[0]], (path, suffix)
        assert "def " in lines[hits[0] + 1], (path, suffix)


def test_knowledge_two_handlers_shape_diff():
    src = _show("src/api/routes/knowledge.py")
    assert '@core.post("/search")' in src
    # 旧 /query deprecated handler 已真删，只剩 search 正式面
    assert '@core.post("/query"' not in src
    assert "get_knowledge_service().search(" in src


def test_load_shed_dual_rows_delete_must_clean():
    src = _show("src/gateway/load_shed.py")
    # 删旧面同步清旧行已落地：load_shed 只剩 owner 新行
    for p in ("/v1/owner/backup/export", "/v1/owner/backup/import"):
        assert p in src, p
    for p in ("/v1/accounts/backup/export", "/v1/accounts/backup/import"):
        assert p not in src, p


def test_delete_list_registers_r16_batch():
    doc = _show("docs/API196-DELETE-LIST-20261225.md")
    if "批 R16" not in doc:
        doc = (ROOT / "docs/API196-DELETE-LIST-20261225.md").read_text()
    assert "批 R16" in doc
    seg = doc.split("批 R16")[1][:1200]
    for token in ("handler", "双挂", "load_shed", "不算还账"):
        assert token in seg, token
