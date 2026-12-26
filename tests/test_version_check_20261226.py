"""版本核查守卫，登记 docs/VERSION-CHECK-20261226.md。 (2026-12-26): 产品版投影与运行时钉版不得漂移。

既有 test_version_consistency 管 pyproject/frontend/installer/openapi;
本守卫补此前未管三面: uv.lock 根包、README 源码版本、CI Node 钉版
(须与 .nvmrc / sidecar engines 同一钉版, 前端门曾用 Node 22)。
SDK/Jarvis-O/libs 为独立版本面, 不与产品版混同。
"""
import json
import re
import tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
from src.version import APP_VERSION  # noqa: E402


def test_uv_lock_root_and_readme_match_app_version():
    lock = tomllib.loads((REPO / "uv.lock").read_text(encoding="utf-8"))
    roots = [p for p in lock["package"] if p["name"] == "jarvis-ai-os"]
    assert len(roots) == 1 and roots[0]["version"] == APP_VERSION, roots
    readme = (REPO / "README.md").read_text(encoding="utf-8")
    m = re.findall(r"源码版本为 `([^`]+)`", readme)
    assert m == [APP_VERSION], m


def test_node_pin_single_authority_across_ci():
    pin = (REPO / ".nvmrc").read_text().strip()
    assert (REPO / "sidecar" / ".nvmrc").read_text().strip() == pin
    engines = json.loads((REPO / "sidecar" / "package.json").read_text())["engines"]["node"]
    assert pin in engines, engines
    for wf in sorted((REPO / ".github" / "workflows").glob("*.yml")):
        for v in re.findall(r"node-version:\s*['\"]?([^'\"\s]+)", wf.read_text()):
            assert v == pin, f"{wf.name}: node-version {v} != pin {pin}"


def test_python_pin_single_authority():
    assert (REPO / ".python-version").read_text().strip() == "3.12"
    proj = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))
    assert proj["project"]["requires-python"] == ">=3.12,<3.13"
    for wf in sorted((REPO / ".github" / "workflows").glob("*.yml")):
        for v in re.findall(r"python-version:\s*['\"]?([0-9.]+)", wf.read_text()):
            assert v == "3.12", f"{wf.name}: python {v}"
