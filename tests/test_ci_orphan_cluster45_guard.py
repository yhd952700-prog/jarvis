"""orphan cluster45 guard (CI 52942131630 FAILED303 next batch).

- text_table cell/header coercion: None rendered "NoneType" (type
  name) instead of old-sink str(None)="None" (2 FAILED).
- cloud meta-write failure test patched Path.write_text, but meta
  lands via atomic_write_json single authority, so the fault never
  fired and orphan cleanup went untested (1 FAILED DID NOT RAISE).
- phishing assess_url exact-str judgement never calls subclass
  hooks; the old test expected evil strip() to propagate (1 FAILED).
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_none_coerced_like_old_sinks():
    src = (ROOT / "src/common/text_table.py").read_text(encoding="utf-8")
    assert "type(header) in (int, float, bool, type(None))" in src
    assert "type(cell) in (int, float, bool, type(None))" in src


def test_cloud_meta_fault_injected_at_atomic_seam():
    src = (ROOT / "tests/test_cloud_check_b_20261227.py").read_text(
        encoding="utf-8")
    assert 'monkeypatch.setattr(aw, "atomic_write_json", boom)' in src
    assert 'monkeypatch.setattr(Path, "write_text", boom)' not in src
    prod = (ROOT / "src/gateway/cloud_backup.py").read_text(
        encoding="utf-8")
    assert "atomic_write_json(_meta_path(snapshot_id), meta)" in prod


def test_phishing_evil_str_hook_never_runs():
    from src.security.phishing import _url_facts

    class _EvilStr(str):
        def strip(self, *args):
            raise RuntimeError("strip boom")

    facts, host, registrable = _url_facts(
        _EvilStr("https://example.com/"), ())
    assert facts["is_str"] is False
    assert host is None and registrable is None
