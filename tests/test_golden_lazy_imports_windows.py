"""Windows 启动重导入回归（Run 50841878226 L07）。

网关启动链 main.get_app -> golden_api -> golden_regression ->
evaluation.metrics -> rouge_score -> nltk -> numpy 在 Windows 上
240s 无监听。契约：启动路径不得导入 rouge/nltk/numpy/sacrebleu，
首次调用指标才导入；依赖缺失诚实 blocked（抛
MetricDependencyUnavailable），绝不伪造分数。memory_watchdog 在
Windows 无 Unix-only ``resource`` 模块，RSS 走 psutil 唯一权威
（common.system_metrics），读不到返回 0 不猜数。
"""

import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

_BLOCKER = """
import sys

class _Blocker:
    def __init__(self, names):
        self.names = set(names)

    def find_spec(self, name, path=None, target=None):
        if name.split(".")[0] in self.names:
            raise ModuleNotFoundError(f"No module named {name!r} (blocked)")
        return None

sys.meta_path.insert(0, _Blocker(BLOCKED))
"""


def _run_fresh(code: str) -> None:
    env = {**os.environ, "PYTHONPATH": str(ROOT)}
    proc = subprocess.run(
        [sys.executable, "-c", code],
        cwd=ROOT, env=env, capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 0, proc.stderr or proc.stdout


def test_startup_chain_imports_no_heavy_deps():
    _run_fresh(
        "BLOCKED = ['rouge_score', 'nltk', 'numpy', 'sacrebleu']\n"
        + _BLOCKER
        + """
import src.evaluation
import src.evaluation.golden_regression
import src.evaluation.metrics
import src.gateway.golden_api
import src.gateway.memory_watchdog

for heavy in BLOCKED:
    assert heavy not in sys.modules, heavy
# golden_api 本身不得在启动时拉起 evaluation 重链
assert "src.evaluation.metrics" in sys.modules  # 上面显式导入过
"""
    )


def test_golden_api_import_alone_pulls_no_evaluation():
    _run_fresh(
        "BLOCKED = ['rouge_score', 'nltk', 'numpy', 'sacrebleu']\n"
        + _BLOCKER
        + """
import src.gateway.golden_api

assert "src.evaluation" not in sys.modules
assert "src.evaluation.golden_regression" not in sys.modules
assert "src.evaluation.metrics" not in sys.modules
"""
    )


def test_evaluation_package_is_lazy():
    _run_fresh(
        "BLOCKED = ['rouge_score', 'nltk', 'numpy', 'sacrebleu']\n"
        + _BLOCKER
        + """
import src.evaluation as ev

assert "src.evaluation.metrics" not in sys.modules
assert "src.evaluation.human_eval" not in sys.modules
assert "src.evaluation.red_team" not in sys.modules
assert "rouge_n" in dir(ev)
# 属性访问才加载 metrics 本体，且仍不导入重依赖
fn = ev.rouge_n
assert callable(fn)
assert "src.evaluation.metrics" in sys.modules
for heavy in BLOCKED:
    assert heavy not in sys.modules, heavy
# 空输入走既有契约，不需要重依赖
assert fn("", "x") == {"precision": 0.0, "recall": 0.0, "f1": 0.0}
"""
    )


def test_missing_metric_deps_blocked_not_fabricated(monkeypatch):
    for name in ("rouge_score", "sacrebleu", "sacrebleu.metrics"):
        monkeypatch.setitem(sys.modules, name, None)
    from src.evaluation.metrics import (
        MetricDependencyUnavailable,
        bleu_score,
        code_bleu,
        rouge_l,
        rouge_n,
    )

    for call in (
        lambda: rouge_n("the cat", "the cat"),
        lambda: rouge_l("the cat", "the cat"),
        lambda: bleu_score("the cat sat", "the cat sat"),
        lambda: code_bleu("x = 1", "x = 1"),
    ):
        with pytest.raises(MetricDependencyUnavailable, match="blocked"):
            call()


def test_memory_watchdog_windows_without_resource_module():
    _run_fresh(
        "BLOCKED = ['resource']\n"
        + _BLOCKER
        + """
from src.gateway.memory_watchdog import MemoryWatchdog, read_rss_bytes

rss = read_rss_bytes()
assert isinstance(rss, int) and rss >= 0
try:
    import psutil  # noqa: F401
except ImportError:
    assert rss == 0  # 读不到诚实 0，不猜数
else:
    assert rss > 0  # psutil 跨平台取 RSS（Windows 同路）
wd = MemoryWatchdog(rss_fn=lambda: 0)
assert wd.check_once() == "ok"
"""
    )


def test_memory_watchdog_source_has_no_resource_import():
    source = (ROOT / "src" / "gateway" / "memory_watchdog.py").read_text(
        encoding="utf-8")
    assert "import resource" not in source
