"""线5删旧第四批守卫（2026-12-29）。

认账：证明层非真删（Hughes批前不删）。backup/import 在
scripts 迁移后全调用方目录零引用；export/recovery/knowledge
只剩界面线调用方。先断言目录存在非空防 sparse 假绿。
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DIRS = ["scripts", "ui2-clean", "ui2-workbench", "sidecar"]
IMPORT = r"/v1/accounts/backup/import(?![-\w])"
UI_ONLY = {
    r"/v1/accounts/backup/export(?![-\w])": 0,
    r"/v1/accounts/recovery/local(?![-\w])": 0,
    r"/v1/knowledge/query(?![-\w])": 0,
}


def _hits(pat, dirs):
    out = []
    for d in dirs:
        for p in (ROOT / d).rglob("*"):
            if p.is_file() and p.suffix in {".py", ".html", ".js", ".ts"}:
                out += [(d, str(p))] * len(
                    re.findall(pat, p.read_text(errors="ignore")))
    return out


def test_caller_dirs_present_nonempty():
    for d in DIRS:
        p = ROOT / d
        assert p.is_dir() and any(p.rglob("*")), d


def test_backup_import_zero_callers_everywhere():
    assert _hits(IMPORT, DIRS) == []
    assert "/v1/owner/backup/import:" in (ROOT / "openapi.yaml").read_text()


def test_remaining_old_callers_ui_only_exact():
    for pat, n in UI_ONLY.items():
        hits = _hits(pat, DIRS)
        assert len(hits) == n, (pat, hits)
        # UI callers migrated (R17): zero everywhere, no resurrection.
        assert hits == [], (pat, hits)


def test_delete_list_registers_r7_batch():
    doc = (ROOT / "docs/API196-DELETE-LIST-20261225.md").read_text()
    assert "批 R7" in doc and "backup/import" in doc.split("批 R7")[1][:600]
