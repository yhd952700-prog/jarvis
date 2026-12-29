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
    for path, suffix in DUAL:
        src = _show(path)
        assert 'prefix="/v1/accounts"' in src and "deprecated=True" in src
        assert 'prefix="/v1/owner"' in src
        lines = src.splitlines()
        hits = [i for i, ln in enumerate(lines)
                if f'.post("/{suffix}")' in ln]
        assert len(hits) == 2, (path, suffix, hits)
        # 两装饰器相邻叠挂同一函数：下一非装饰器行是同一def
        assert hits[1] == hits[0] + 1, (path, suffix)
        nxt = lines[hits[1] + 1]
        assert "def " in nxt, (path, suffix, nxt)
        decos = lines[hits[0]] + lines[hits[1]]
        assert "owner" in decos, (path, suffix, decos)


def test_knowledge_two_handlers_shape_diff():
    src = _show("src/api/routes/knowledge.py")
    assert '@core.post("/search")' in src
    assert '@core.post("/query", deprecated=True)' in src
    # 两独立handler，迁须改读hits[].text不可直换路径
    assert '"sources": [' in src and '"hits"' in src


def test_load_shed_dual_rows_delete_must_clean():
    src = _show("src/gateway/load_shed.py")
    for p in ("/v1/accounts/backup/export", "/v1/owner/backup/export",
              "/v1/accounts/backup/import", "/v1/owner/backup/import"):
        assert p in src, p


def test_delete_list_registers_r16_batch():
    doc = _show("docs/API196-DELETE-LIST-20261225.md")
    if "批 R16" not in doc:
        doc = (ROOT / "docs/API196-DELETE-LIST-20261225.md").read_text()
    assert "批 R16" in doc
    seg = doc.split("批 R16")[1][:1200]
    for token in ("handler", "双挂", "load_shed", "不算还账"):
        assert token in seg, token
