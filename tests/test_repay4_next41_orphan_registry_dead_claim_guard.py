"""orphan-registry 不得把已真删模块写成保留/活面（repay4-next41）。

删面配套盲区：docs/root/workflows/登记表清完后，orphan-registry.yaml
注释仍称 src/feedback 服务层保留、src/pipelines 是活管道面、
基准=src/evaluation/benchmark_runner，三处指向空气。
历史删除记录可以提已删模块，但不得声称保留/活面，
活面声明引用的路径必须真实存在。
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "orphan-registry.yaml"

DELETED_PACKAGES = (
    "feedback", "pipelines", "audit", "identity", "performance",
    "compliance", "datasets", "errors", "core", "mlops", "monitoring",
    "sre", "prompt_cache", "feature_store", "experiment_tracker", "cost",
)
LIVE_CLAIM = re.compile(r"保留|活面|活管道面|live counterpart|stays")
DELETED_PATH = re.compile(
    r"src/(?:" + "|".join(DELETED_PACKAGES) + r")(?:/|\b)"
)
SRC_TOKEN = re.compile(r"src/[\w./{}*,-]+")


def _lines():
    return REGISTRY.read_text(encoding="utf-8").splitlines()


def _exists(token: str) -> bool:
    token = token.rstrip(".,;:，。；：、)")
    if "{" in token:
        return (ROOT / token.split("{")[0]).is_dir()
    path = ROOT / token
    return path.exists() or path.with_suffix(".py").exists()


def test_no_retained_or_live_claim_for_deleted_packages():
    lines = _lines()
    offenders = []
    for i, line in enumerate(lines):
        if not DELETED_PATH.search(line):
            continue
        window = "\n".join(lines[max(0, i - 1):i + 2])
        if LIVE_CLAIM.search(window) and "已真删" not in window \
                and "已删" not in window:
            offenders.append(f"{i + 1}: {line.strip()}")
    assert offenders == []


def test_live_surface_claims_reference_existing_paths():
    offenders = []
    for i, line in enumerate(_lines(), 1):
        if not re.search(r"活面|活管道面|基准=", line):
            continue
        for token in SRC_TOKEN.findall(line):
            if not _exists(token):
                offenders.append(f"{i}: {token}")
    assert offenders == []
