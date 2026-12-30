"""CODEX-CONTRACT 不得把已真删模块写成现行入口（repay4-next42）。

删面配套盲区：docs/quickstart/operations/architecture/workflows/
登记表清完后，docs/CODEX-CONTRACT.md 仍四处指已真删的
src/identity（rbac.py/visibility.py），照抄必崩。
历史删除记录可以提已删模块（同行标已真删/不存在），
但现行入口引用的 src 路径必须真实存在。
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = ROOT / "docs" / "CODEX-CONTRACT.md"

DELETED_PACKAGES = (
    "identity", "audit", "performance", "compliance", "pipelines",
    "feedback", "datasets", "errors", "core", "mlops", "monitoring",
    "sre", "storage",
)
DELETED_PATH = re.compile(
    r"src/(?:" + "|".join(DELETED_PACKAGES) + r")(?:/|\b)"
)
SRC_TOKEN = re.compile(r"src/[A-Za-z0-9_./{},-]+")
NEGATED = re.compile(r"已真删|已删|不存在|deleted")


def _lines():
    return CONTRACT.read_text(encoding="utf-8").splitlines()


def _expand(token):
    token = token.rstrip(".,;:")
    if "{" in token and "}" in token:
        head, rest = token.split("{", 1)
        names, tail = rest.split("}", 1)
        return [head + name + tail for name in names.split(",")]
    return [token]


def _exists(token):
    path = ROOT / token.rstrip("/")
    return path.exists() or path.with_suffix(".py").exists()


def test_no_deleted_package_presented_as_current_entry():
    offenders = []
    for i, line in enumerate(_lines(), 1):
        if DELETED_PATH.search(line) and not NEGATED.search(line):
            offenders.append(f"{i}: {line.strip()}")
    assert offenders == []


def test_current_entry_src_paths_exist():
    offenders = []
    for i, line in enumerate(_lines(), 1):
        if NEGATED.search(line):
            continue
        for token in SRC_TOKEN.findall(line):
            if token in ("src/", "src"):
                continue
            for expanded in _expand(token):
                if not _exists(expanded):
                    offenders.append(f"{i}: {expanded}")
    assert offenders == []
