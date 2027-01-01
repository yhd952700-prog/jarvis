"""发行依赖锁定与 SBOM 脚本定位回归（2026-12-12 合规修复）。

背景：第 11 次 Windows 构建品牌门禁通过、合规门禁失败——
``requirements.txt``（发行锁）由默认依赖编译、不含 google extra，
而 payload 明确包含 google-genai，workflow 只能临时 pip install
补装，实装集合与 THIRD-PARTY-NOTICES 不一致；同时
``stage_payload._compliance_script`` 找不到实际位于
``release-lock/release-gate/`` 的 ``sbom_audit.py``，workflow 以
复制绕过。

本文件钉死修复后的契约：

* google extra 保持可选语义（不进核心依赖），但正式纳入发行锁，
  且版本与 uv.lock 精确一致；
* payload 显式发行包（EXPLICIT_DISTS）全部在发行锁内，无遗漏；
* 合规脚本定位到 release-lock 正典路径，与工作目录无关；
* NOTICE 生成/校验与实装集合严格一致，多一个、少一个都失败；
* 随仓 THIRD-PARTY-NOTICES 表格版本与发行锁逐项一致。
"""

from __future__ import annotations

import importlib.util
import json
import re
import shutil
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def _normalize(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).strip().lower()


def _requirements_pins() -> dict[str, str]:
    pins: dict[str, str] = {}
    for line in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "==" not in line:
            continue
        name, version = line.split("==", 1)
        pins[_normalize(name.split("[", 1)[0])] = \
            version.split(";", 1)[0].strip().rstrip("\\").strip()
    return pins


def _uv_lock_version(package: str) -> str:
    text = (ROOT / "uv.lock").read_text(encoding="utf-8")
    match = re.search(
        rf'^name = "{re.escape(package)}"\nversion = "([^"]+)"', text, re.MULTILINE
    )
    assert match, f"uv.lock 里找不到 {package}"
    return match.group(1)


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def test_google_extra_stays_optional_but_is_in_release_lock():
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    core = pyproject["project"]["dependencies"]
    assert not any("google-genai" in dep for dep in core), (
        "google-genai 不得提升为核心必需依赖"
    )
    extra = pyproject["project"]["optional-dependencies"]["google"]
    assert any(dep.startswith("google-genai") for dep in extra)

    pins = _requirements_pins()
    assert pins["google-genai"] == _uv_lock_version("google-genai")
    for package in ("google-auth", "pyasn1-modules", "pyasn1"):
        assert pins[package] == _uv_lock_version(package), package


def test_requirements_header_documents_google_extra():
    header = (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()[:2]
    assert any("--extra google" in line for line in header), header
    constraints = (ROOT / "packaging" / "google-extra-constraints.txt").read_text(
        encoding="utf-8"
    )
    assert f"google-genai=={_uv_lock_version('google-genai')}" in constraints


def test_explicit_payload_dists_all_pinned_in_release_lock():
    stage = _load_module(
        "stage_payload_lock_test", ROOT / "packaging" / "stage_payload.py"
    )
    pins = _requirements_pins()
    # headroom-ai 本体按裁剪设计不进声明面/发行锁（声明即拉 litellm），
    # 钉版真相在 headroom-minimal-requirements.txt + prepare 脚本
    # --no-deps 装入；其余显式发行包必须全部在发行锁内。
    missing = [d for d in stage.EXPLICIT_DISTS
               if _normalize(d) not in pins and d != "headroom-ai"]
    assert missing == [], f"payload 显式发行包未进发行锁：{missing}"
    assert "headroom-ai" in stage.EXPLICIT_DISTS
    manifest = (ROOT / "packaging"
                / "headroom-minimal-requirements.txt").read_text(
                    encoding="utf-8")
    assert "headroom-ai==0.46.0" in manifest
    prepare = (ROOT / "packaging" / "prepare_release_venv.ps1").read_text(
        encoding="utf-8-sig")
    assert '--no-deps "headroom-ai==0.46.0"' in prepare


def test_codegraph_context_extras_in_release_lock_at_uv_lock_versions():
    """第一梯队A：两引擎 extra 保持可选语义但纳入发行锁默认随包。"""
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    core = pyproject["project"]["dependencies"]
    assert not any("graphifyy" in dep for dep in core)
    extras = pyproject["project"]["optional-dependencies"]
    assert any(dep.startswith("graphifyy") for dep in extras["codegraph"])
    assert any(dep.startswith("tiktoken")
               for dep in extras["context-compression"])
    # headroom 本体绝不进声明面（声明即拉 litellm 全家桶）。
    assert not any("headroom" in dep for dep in core)
    assert not any("headroom" in dep
                   for dep in extras["context-compression"])

    pins = _requirements_pins()
    for package in ("graphifyy", "networkx", "tree-sitter",
                    "tree-sitter-python", "tree-sitter-typescript",
                    "tiktoken", "tomlkit", "filelock"):
        assert pins[package] == _uv_lock_version(package), package
    header = (ROOT / "requirements.txt").read_text(
        encoding="utf-8").splitlines()[:2]
    assert any("--extra codegraph" in line
               and "--extra context-compression" in line
               for line in header), header
    constraints = (ROOT / "packaging"
                   / "codegraph-context-extra-constraints.txt").read_text(
                       encoding="utf-8")
    assert f"graphifyy=={_uv_lock_version('graphifyy')}" in constraints
    assert f"filelock=={_uv_lock_version('filelock')}" in constraints


def test_compliance_script_resolves_release_lock_path(tmp_path, monkeypatch):
    stage = _load_module(
        "stage_payload_sbom_test", ROOT / "packaging" / "stage_payload.py"
    )
    expected = ROOT / "release-lock" / "release-gate" / "sbom_audit.py"
    assert expected.is_file()
    # 仓库根、任意 CI 工作目录下定位结果一致（只依赖 REPO_ROOT）。
    for cwd in (ROOT, tmp_path, ROOT / "packaging"):
        monkeypatch.chdir(cwd)
        assert stage._compliance_script("sbom_audit.py") == expected


def test_compliance_script_missing_fails_closed():
    stage = _load_module(
        "stage_payload_sbom_missing", ROOT / "packaging" / "stage_payload.py"
    )
    with pytest.raises(SystemExit):
        stage._compliance_script("no-such-compliance-script.py")


def _fake_dist(site_packages: Path, name: str, version: str) -> None:
    dist_info = site_packages / f"{name.replace('-', '_')}-{version}.dist-info"
    (dist_info / "licenses").mkdir(parents=True)
    (dist_info / "METADATA").write_text(
        f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n"
        "License: MIT\nHome-page: https://example.invalid/\n",
        encoding="utf-8",
    )
    (dist_info / "licenses" / "LICENSE").write_text(
        "MIT License\n\nCopyright (c) test\n", encoding="utf-8"
    )


def _fake_app(tmp_path: Path) -> Path:
    app = tmp_path / "app"
    site_packages = app / "runtime" / "Lib" / "site-packages"
    site_packages.mkdir(parents=True)
    shutil.copytree(ROOT / "packaging" / "licenses", app / "licenses")
    # Packaged licenses/ is the union of packaging/licenses and
    # docs/compliance/licenses (stage_payload._copy_licenses):
    # frontend texts live only in the latter, copying only the
    # former leaves REQUIRED_LICENSE_FILES frontend entries missing.
    for source in sorted((ROOT / "docs" / "compliance" / "licenses").iterdir()):
        if source.is_file() and not (app / "licenses" / source.name).is_file():
            shutil.copyfile(source, app / "licenses" / source.name)
    _fake_dist(site_packages, "google-genai", _uv_lock_version("google-genai"))
    _fake_dist(site_packages, "tenacity", _requirements_pins()["tenacity"])
    return app


def test_notices_generation_matches_installed_set_exactly(tmp_path):
    notices = _load_module(
        "third_party_notices_lock_test", ROOT / "packaging" / "third_party_notices.py"
    )
    app = _fake_app(tmp_path)
    notices.write(app)
    text = (app / "THIRD-PARTY-NOTICES.txt").read_text(encoding="utf-8")
    assert "google-genai" in text
    assert f"| google-genai | {_uv_lock_version('google-genai')} |" in text
    # 生成结果与实装一致时校验通过。
    assert notices.check(app, app / "THIRD-PARTY-NOTICES.txt") == 0

    # 实装多一个包而清单未更新：校验必须失败（无遗漏）。
    _fake_dist(app / "runtime" / "Lib" / "site-packages", "extra-pkg", "1.0.0")
    assert notices.check(app, app / "THIRD-PARTY-NOTICES.txt") != 0


def test_sbom_audit_notices_consistency_subset(tmp_path):
    notices = _load_module(
        "third_party_notices_sbom_test", ROOT / "packaging" / "third_party_notices.py"
    )
    sbom = _load_module(
        "sbom_audit_lock_test", ROOT / "release-lock" / "release-gate" / "sbom_audit.py"
    )
    app = _fake_app(tmp_path)
    notices.write(app)
    dists = sbom.collect_distributions(app / "runtime" / "Lib" / "site-packages")
    audit = sbom.notices_audit(app, dists)
    assert audit["exists"]
    assert audit["generator_check_exact"], audit.get("generator_error")
    assert audit["missing_from_table"] == []
    assert audit["extra_in_table"] == []
    assert audit["version_diffs"] == []
    assert audit["claimed_package_count"] == len(dists) == 2
    assert audit["table_row_count"] == 2


def test_committed_notices_versions_match_release_lock():
    text = (ROOT / "docs" / "compliance" / "THIRD-PARTY-NOTICES.txt").read_text(
        encoding="utf-8"
    )
    section = text.split("## 2.", 1)[1].split("## 3.", 1)[0]
    rows = re.findall(r"^\| \d+ \| ([^|]+) \| ([^|]+) \|", section, re.MULTILINE)
    assert rows, "随仓 NOTICE 第 2 节表格为空"
    pins = _requirements_pins()
    for name, version in rows:
        key = _normalize(name.strip())
        assert key in pins, f"NOTICE 列示 {name} 但发行锁没有"
        assert pins[key] == version.strip(), (
            f"{name}：NOTICE {version.strip()} != 发行锁 {pins[key]}"
        )
    table = {_normalize(name.strip()): version.strip() for name, version in rows}
    assert table["google-genai"] == _uv_lock_version("google-genai")


def test_committed_sbom_contains_google_genai_at_lock_version():
    data = json.loads(
        (ROOT / "docs" / "compliance" / "sbom-cyclonedx.json").read_text(
            encoding="utf-8"
        )
    )
    components = {
        _normalize(c["name"]): c["version"] for c in data.get("components", [])
    }
    assert components["google-genai"] == _uv_lock_version("google-genai")
    # SBOM = 发行锁钉 + native 组件 8 项（2026-12-12 LGPL 核实补入
    # lxml 静态链入 5 项 + 2026-12-13 runtime cpython/bzip2 + restic
    # 增量去重 exe）+ frontend npm 组件 + dev-gate 工具 2 项
    # （bandit/pip-audit，scope excluded；三类登记表在
    # scripts/generate_sbom.py NATIVE/FRONTEND/DEV_GATE_COMPONENTS）
    # + 五家上游
    # 移植模块（2026-12-17 并入，登记在
    # src/integrations/<家>/SBOM-<家>.json，版本 = 上游 commit；组件名
    # 以登记 component_name 为准、缺省才用 jarvis_path stem，与
    # scripts/generate_sbom.py ported_components 同口径）+ dual-engine
    # 组件（登记 compliance/DUAL-ENGINE-SBOM.json 的 sbom_action=append
    # 项：Node runtime、sidecar 与五家 dual-engine 移植，cpython 为
    # already_registered_native 已在 native 内不重复计）。
    # native/frontend/dev-gate 期望直接派生自 generate_sbom 登记表
    # （唯一权威），不再手抄一份：ci-l 登记 @tanstack/table-core 后
    # 手抄表漏同步即本例红（2026-12-22 CI）。SBOM 未随登记重生成
    # 时仍在此红，钉版真相在登记表 + package-lock 交叉核对。
    gen = _load_module(
        "generate_sbom_registry", ROOT / "scripts" / "generate_sbom.py")
    expected = dict(_requirements_pins())
    for registry in (gen.NATIVE_COMPONENTS, gen.FRONTEND_COMPONENTS,
                     gen.DEV_GATE_COMPONENTS,
                     gen.TRIMMED_COMPONENTS, gen.OSS_FACE_COMPONENTS):
        for entry in registry:
            expected[_normalize(entry[0])] = entry[1]
    for family in ("hermes", "paperclip", "openclaw", "rakazo",
                   "openmausbot"):
        registration = json.loads(
            (ROOT / "src" / "integrations" / family
             / f"SBOM-{family}.json").read_text(encoding="utf-8"))
        for module in registration["modules"]:
            stem = module.get("component_name") or Path(
                module["jarvis_path"]).stem
            expected[_normalize(f"{family}/{stem}")] = (
                registration["upstream"]["commit"])
    dual_registration = json.loads(
        (ROOT / "compliance" / "DUAL-ENGINE-SBOM.json").read_text(
            encoding="utf-8"))
    assert dual_registration["status"] == "bundled"
    for entry in dual_registration["components"]:
        if entry.get("sbom_action") != "append":
            continue
        expected[_normalize(entry["sbom_component_name"])] = entry["version"]
    assert components == expected


def test_sbom_audit_odfpy_multi_license_chooses_apache(tmp_path):
    # odfpy 1.4.1 classifiers 并列 Apache/GPL/LGPL，登记选 Apache-2.0；
    # 取最后一个 classifier 会误判 restrictive 挡出包（2026-12-21 CI）。
    sbom = _load_module(
        "sbom_audit_odfpy_test", ROOT / "release-lock" / "release-gate" / "sbom_audit.py"
    )
    site_packages = tmp_path / "site-packages"
    dist_info = site_packages / "odfpy-1.4.1.dist-info"
    (dist_info / "licenses").mkdir(parents=True)
    (dist_info / "METADATA").write_text(
        "Metadata-Version: 2.1\nName: odfpy\nVersion: 1.4.1\n"
        "Classifier: License :: OSI Approved :: Apache Software License\n"
        "Classifier: License :: OSI Approved :: GNU General Public License (GPL)\n"
        "Classifier: License :: OSI Approved :: GNU Lesser General Public License v2 or later (LGPLv2+)\n",
        encoding="utf-8",
    )
    (dist_info / "licenses" / "LICENSE").write_text(
        "Apache License\nVersion 2.0\n", encoding="utf-8"
    )
    dists = sbom.collect_distributions(site_packages)
    assert len(dists) == 1
    assert dists[0]["declared"] == "Apache-2.0"
    assert dists[0]["license_class"] == "permissive"


def test_tree_sitter_groovy_license_seeded_for_notices(tmp_path):
    """CI 51100396102: tree-sitter-groovy wheel 无许可证文本，
    third_party_notices 中止 Windows payload 组装。seeding 表必须
    补入 MIT 全文后 notices 生成才放行（不绕守卫）。"""
    stage = _load_module(
        "stage_payload_groovy_test", ROOT / "packaging" / "stage_payload.py"
    )
    # seeding 表每项的文本文件必须真实在 packaging/licenses/。
    for name, (file_name, _url) in stage.DIST_INFO_LICENSE_SOURCES.items():
        assert (ROOT / "packaging" / "licenses" / file_name).is_file(), name
    app = _fake_app(tmp_path)
    site_packages = app / "runtime" / "Lib" / "site-packages"
    dist_info = site_packages / "tree_sitter_groovy-0.1.2.dist-info"
    dist_info.mkdir(parents=True)
    (dist_info / "METADATA").write_text(
        "Metadata-Version: 2.1\nName: tree-sitter-groovy\n"
        "Version: 0.1.2\nLicense: MIT\n",
        encoding="utf-8",
    )
    notices = _load_module(
        "third_party_notices_groovy_test",
        ROOT / "packaging" / "third_party_notices.py",
    )
    with pytest.raises(SystemExit):
        notices.write(app)
    assert stage._seed_missing_dist_licenses(app) >= 1
    seeded = dist_info / "licenses" / "tree-sitter-groovy-MIT.txt"
    assert "MIT License" in seeded.read_text(encoding="utf-8")
    notices.write(app)
    text = (app / "THIRD-PARTY-NOTICES.txt").read_text(encoding="utf-8")
    assert "tree-sitter-groovy" in text
