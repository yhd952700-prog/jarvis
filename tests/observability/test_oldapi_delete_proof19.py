"""线5删旧第十九批守卫（2026-12-29）。

认账：真迁层（main.py 文档串/注释）+ 批删同步项精确盘点钉死，
非真删，证明不算完成不算还账。openapi/生成客户端再生、
load_shed 旧行、api_usage 观察行、release-lock 锁定副本为
批删同步项，Hughes 批前不删、不手改生成物、不代盖章。
"""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OLD6 = [r"accounts/backup/export(?![-\w])", r"accounts/backup/import(?![-\w])",
        r"accounts/delete-my-data(?![-\w])", r"accounts/recovery/local(?![-\w])",
        r"accounts/export/all(?![-\w])", r"knowledge/query(?![-\w])"]
# 批删同步项上限（只许降）：文件 -> 旧6面命中行数上限
SYNC_CAPS = {
    "openapi.yaml": 6,
    "frontend/src/generated/api-client.ts": 6,
    "src/gateway/load_shed.py": 2,
    # R27 epoch 登记 6 行 + knowledge/query 前缀/注释 2 行 = 8，
    # 均为批删同步撤的观察登记行（proof24 漏配套更新上限，
    # proof25 补齐；批删后须降至 0）。
    "src/observability/api_usage.py": 8,
    "release-lock/scripts/acceptance/local_attack_surface_e2e.py": 4,
}


def _hits(rel):
    # git show HEAD 全树读，防 sparse 检出缺文件假绿
    text = subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=ROOT,
                          capture_output=True, text=True).stdout
    assert len(text) > 100, rel
    return sum(1 for line in text.splitlines()
               if any(re.search(f, line) for f in OLD6))


def test_main_py_zero_old_surfaces():
    text = (ROOT / "src/gateway/main.py").read_text(
        encoding="utf-8", errors="ignore")
    assert len(text) > 10000
    assert not any(re.search(f, text) for f in OLD6)


def test_sync_items_pinned_only_decrease():
    for rel, cap in SYNC_CAPS.items():
        assert _hits(rel) <= cap, (rel, _hits(rel), cap)


def test_delete_batch_registered_not_deleted():
    text = (ROOT / "docs/API196-DELETE-LIST-20261225.md").read_text(
        encoding="utf-8", errors="ignore")
    assert "批 R22" in text
    assert "Hughes" in text
