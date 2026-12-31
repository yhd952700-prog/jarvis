"""构建期品牌门禁必须能真的拦住旧主名/错字/死域名/旧版本号。"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

GUARD_PATH = Path(__file__).resolve().parent.parent / "packaging" / "brand_guard.py"
SPEC = importlib.util.spec_from_file_location("brand_guard", GUARD_PATH)
assert SPEC and SPEC.loader
brand_guard = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(brand_guard)

LOCKUP = brand_guard.brand_lockup()


def _clean_payload(root: Path) -> Path:
    files = {
        "START-HERE.txt": f"{LOCKUP} —— 先看这里\n",
        "BEFORE-INSTALL.txt": f"{LOCKUP}\n不含任何模型权重。\n",
        "THIRD-PARTY-NOTICES.txt": f"{LOCKUP}\n第三方商标归其各自所有者所有。\n",
        "ui2-workbench/index.html": "<title>贾维斯工作台</title>\n",
        "ui2-workbench/manifest.webmanifest": json.dumps(
            {"name": "贾维斯工作台", "short_name": "贾维斯"},
            ensure_ascii=False,
        ),
        "ui2-workbench/sw.js": "/* service worker */\n",
        "console/index.html": f"<title>{LOCKUP}</title>\n",
        "console/manifest.webmanifest": json.dumps(
            {"name": LOCKUP, "short_name": "贾维斯"}, ensure_ascii=False
        ),
        "console/sw.js": "/* service worker */\n",
    }
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return root


def test_repo_surfaces_pass():
    assert brand_guard.scan() == []


def test_clean_payload_passes(tmp_path: Path):
    payload = _clean_payload(tmp_path)
    assert brand_guard.scan(payload=payload, skip_repo=True) == []


def test_old_main_name_fails(tmp_path: Path):
    payload = _clean_payload(tmp_path)
    with (payload / "START-HERE.txt").open("a", encoding="utf-8") as handle:
        handle.write("旧版自称：LIUHAO X\n")
    violations = brand_guard.scan(payload=payload, skip_repo=True)
    assert any("LIUHAO X" in item for item in violations)


def test_typo_and_dead_domain_fail(tmp_path: Path):
    payload = _clean_payload(tmp_path)
    with (payload / "THIRD-PARTY-NOTICES.txt").open("a", encoding="utf-8") as handle:
        handle.write("镭灏 / api.liuhao-ai-os.com\n")
    violations = brand_guard.scan(payload=payload, skip_repo=True)
    assert any("镭灏" in item for item in violations)
    assert any("api.liuhao-ai-os.com" in item for item in violations)


def test_old_name_hidden_deep_in_payload_fails(tmp_path: Path):
    payload = _clean_payload(tmp_path)
    deep = payload / "src" / "ai" / "legacy.py"
    deep.parent.mkdir(parents=True, exist_ok=True)
    deep.write_text('"""旧主名 LIUHAO X"""\n', encoding="utf-8")
    violations = brand_guard.scan(payload=payload, skip_repo=True)
    assert any("src/ai/legacy.py" in item and "LIUHAO X" in item for item in violations)


def test_repo_tree_scan_reports_file_and_line(tmp_path: Path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "legacy_brand.py").write_text(
        "# 旧主名\nbrand = 'LIUHAO X'\n", encoding="utf-8"
    )
    violations = brand_guard.scan(repo_root=tmp_path)
    assert any(
        "src/legacy_brand.py:2" in item and "LIUHAO X" in item for item in violations
    )


def test_repo_tree_allowlist_keeps_history(tmp_path: Path):
    archive = tmp_path / "docs" / "archive"
    archive.mkdir(parents=True)
    (archive / "old.md").write_text("LIUHAO X\n", encoding="utf-8")
    violations = brand_guard.scan(repo_root=tmp_path)
    assert not any("docs/archive/old.md" in item for item in violations)


def test_current_version_passes():
    # 合法当前版本（取真源 APP_VERSION）在各版本字段出现都应通过；
    # 不写死字面量，升版时本测试自动跟随。
    version = brand_guard.app_version()
    assert version == "2.0.2"
    assert brand_guard._check_forbidden(
        "openapi.yaml", f"info:\n  version: {version}\n"
    ) == []
    assert brand_guard._check_forbidden(
        "installer/jarvis.iss", f'#define AppVersion "{version}"\n'
    ) == []
    assert brand_guard._check_forbidden(
        "src/gateway/main.py", f'app = FastAPI(version="{version}")\n'
    ) == []


def test_wrong_version_claims_fail():
    # 真正错误的版本宣称（旧版/未来版写死）仍被拦截。
    hits = brand_guard._check_forbidden("openapi.yaml", "info:\n  version: 0.6.0\n")
    assert any("0.6.0" in item for item in hits)
    hits = brand_guard._check_forbidden(
        "installer/jarvis.iss", '#define AppVersion "0.8.0"\n'
    )
    assert any("0.8.0" in item for item in hits)
    hits = brand_guard._check_forbidden(
        "src/gateway/main.py", 'app = FastAPI(version="9.9.9")\n'
    )
    assert any("9.9.9" in item for item in hits)


def test_wrong_brand_claim_still_fails():
    hits = brand_guard._check_forbidden("openapi.yaml", "title: LIUHAO X Gateway\n")
    assert any("LIUHAO X" in item for item in hits)


def test_version_fields_missing_fail_closed():
    # 适用文件内三字段缺失一律拦截（fail-closed）。
    hits = brand_guard._check_forbidden("openapi.yaml", "info:\n  title: Jarvis\n")
    assert any("缺失" in item for item in hits)
    hits = brand_guard._check_forbidden("installer/jarvis.iss", '#define AppName "Jarvis"\n')
    assert any("缺失" in item for item in hits)
    hits = brand_guard._check_forbidden("src/gateway/main.py", "app = FastAPI()\n")
    assert any("缺失" in item for item in hits)


def test_version_fields_duplicate_fail_closed():
    # 重复字段拦截，即使第一处合法、第二处错误也不漏检。
    hits = brand_guard._check_forbidden(
        "openapi.yaml", "info:\n  version: 1.0.0\n  version: 0.6.0\n"
    )
    assert any("重复" in item for item in hits)
    assert any("0.6.0" in item for item in hits)
    hits = brand_guard._check_forbidden(
        "installer/jarvis.iss",
        '#define AppVersion "1.0.0"\n#define AppVersion "1.0.0"\n',
    )
    assert any("重复" in item for item in hits)
    hits = brand_guard._check_forbidden(
        "src/gateway/main.py",
        'app = FastAPI(version=APP_VERSION, version="0.6.0")\n',
    )
    assert any("重复" in item for item in hits)
    assert any("0.6.0" in item for item in hits)


def test_version_fields_wrong_value_fail_closed():
    hits = brand_guard._check_forbidden(
        "src/gateway/main.py", "app = FastAPI(version=SOME_VERSION)\n"
    )
    assert any("SOME_VERSION" in item for item in hits)


def test_fastapi_app_version_reference_passes():
    # 现行 main.py 写法 version=APP_VERSION 合法通过。
    assert brand_guard._check_forbidden(
        "src/gateway/main.py", "app = FastAPI(version=APP_VERSION)\n"
    ) == []


def test_ordinary_files_not_required_to_have_version_fields():
    # 普通文件不要求三字段存在，表达式写法不误伤；错字面值仍拦截。
    assert brand_guard._check_forbidden("src/desktop/about.py", "version=_package_version\n") == []
    assert brand_guard._check_forbidden("LICENSE", "Jarvis\n") == []
    hits = brand_guard._check_forbidden("src/desktop/about.py", 'version="0.6.0"\n')
    assert any("0.6.0" in item for item in hits)
