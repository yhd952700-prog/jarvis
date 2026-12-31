"""SBOM/lock配套簇修红守卫（Hughes 2026-12-30 backlog）。

手工对齐 uv.lock 曾留下：80 处 upload-time 无时区（uv 解析失败）、
argon2-cffi 重复块 + 旧 bindings 块（uv 歧义）、flatbuffers 与
requirements/SBOM 版本漂移。本守卫钉死三者不再复发。
"""
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_uv_lock_parses_and_no_duplicate_packages():
    data = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))
    seen = [(p["name"], p["version"]) for p in data["package"]]
    assert len(seen) == len(set(seen))


def test_uv_lock_upload_times_have_offset():
    text = (ROOT / "uv.lock").read_text(encoding="utf-8")
    bad = re.findall(r'upload-time = "\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}"', text)
    assert bad == []


def test_flatbuffers_lock_matches_requirements():
    req = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    pin = re.search(r"^flatbuffers==([^\s\\]+)", req, re.MULTILINE).group(1)
    data = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))
    versions = [p["version"] for p in data["package"] if p["name"] == "flatbuffers"]
    assert versions == [pin]
