"""orphan cluster3: src/scripts/.github 里指向 tests/*.py 的指针必须存在。

删/改名测试不同批改指针，注释与登记就指着空气喊守卫（governance
登记、openclaw README、desktop bootstrap 三处实锤）。上游路径/脚手架
模板/示例占位显式登记豁免，豁免本身过期也红。
"""
from __future__ import annotations

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
REF = re.compile(r"tests/[A-Za-z0-9_./-]+\.py")

# (文件, 引用) -> 豁免理由：上游仓路径 / 生成脚手架模板 / 文档示例
ALLOWED = {
    ("scripts/verify_dependency_declaration_surface.py", "tests/x.py"):
        "selector 解析示例占位",
    ("src/gateway/be_suggest_c.py", "tests/test_plugin.py"):
        "plugin 脚手架生成模板路径",
    ("src/integrations/hermes/SBOM-hermes.json",
     "tests/utils/test_ansi_strip.py"): "hermes 上游仓路径登记",
    ("src/integrations/hermes/SBOM-hermes.json",
     "tests/agent/test_runtime_scope.py"): "hermes 上游仓路径登记",
    ("src/integrations/hermes/SBOM-hermes.json",
     "tests/agent/test_runtime_self_protection.py"):
        "hermes 上游仓路径登记",
    ("src/integrations/hermes/THIRD_PARTY_NOTICES.md",
     "tests/utils/test_ansi_strip.py"): "hermes 上游仓路径登记",
    ("src/integrations/hermes/text_sanitize.py",
     "tests/utils/test_ansi_strip.py"): "hermes 上游仓路径登记",
    ("src/selfmod/commands.py", "tests/test_x.py"):
        "命令拒绝示例占位",
}


def _missing():
    found = {}
    for top in ("src", "scripts", ".github"):
        for path in (REPO / top).rglob("*"):
            if not path.is_file() or path.suffix in {
                    ".pyc", ".png", ".jpg", ".ico", ".woff", ".woff2"}:
                continue
            try:
                text = path.read_text(encoding="utf-8", errors="strict")
            except (UnicodeDecodeError, OSError):
                continue
            rel = path.relative_to(REPO).as_posix()
            for ref in REF.findall(text):
                if not (REPO / ref).exists():
                    found[(rel, ref)] = True
    return found


def test_test_pointers_exist_or_registered_upstream():
    missing = _missing()
    unregistered = sorted(set(missing) - set(ALLOWED))
    stale_allow = sorted(set(ALLOWED) - set(missing))
    assert not unregistered, f"指针指向不存在测试: {unregistered}"
    assert not stale_allow, f"豁免已过期须删: {stale_allow}"


def test_desktop_gateway_bootstrap_inserts_app_root_first():
    """v9 真机 code=1 根因守卫：隔离模式下 bootstrap 必须先插
    JARVIS_APP_ROOT 再 run_module，入口链文件必须全在。"""
    service = (REPO / "src/desktop/service.py").read_text(
        encoding="utf-8")
    boot = service.split("_GATEWAY_BOOTSTRAP = (", 1)[1].split("\n)", 1)[0]
    assert boot.index("sys.path.insert") < boot.index("run_module")
    assert "JARVIS_APP_ROOT" in boot
    for rel in ("src/__init__.py", "src/desktop/__init__.py",
                "src/desktop/_runner.py"):
        assert (REPO / rel).exists(), rel
