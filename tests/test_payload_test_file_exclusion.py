"""vendor 上游测试文件不得进交付树（Windows 卫生门误报根治）。

背景：tier1 把 OpenClaw TS runtime vendor 进
``src/integrations/openclaw/ts_runtime/vendor/``，其中 56 个上游
``*.test.ts`` 随 ``src/`` 整树复制进 payload；其中一个测试文件含
上游脱敏用例的顺序数字假密钥串，触发交付树卫生门「疑似明文密钥」
中止 Windows 构建。假数据不是真密钥，但测试文件本就不该进安装包
（上游 tsconfig 亦 exclude ``src/**/*.test.ts``，sidecar 复制早已
排除 ``*.test.ts``，唯独 ``src/`` 整树复制漏排）。

三层断言：
1. ``stage_payload.SOURCE_TEST_EXCLUDES`` 覆盖 test/spec 全变体，
   且仓库 ``src/`` 下每个真实 test/spec 文件都被它命中（防新
   vendor 包漏网）；
2. 真实 ``_copy_tree`` 组装产物里无 test/spec 文件、生产文件齐全；
3. 卫生门对混入 payload 的 test/spec 文件报专类命中（不再靠
   密钥正则误报才发现），干净树不报该类。
"""

import fnmatch
import importlib.util
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, REPO / rel)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


stage = _load("stage_payload_test_exclusion", "packaging/stage_payload.py")
clean = _load("verify_payload_clean_test_exclusion",
              "packaging/verify_payload_clean.py")

_TEST_SPEC_RE = re.compile(r"\.(test|spec)\.[cm]?[tj]sx?$")


def _excluded(name: str) -> bool:
    return any(fnmatch.fnmatch(name, pattern)
               for pattern in stage.SOURCE_TEST_EXCLUDES)


def test_excludes_cover_test_spec_variants():
    for name in (
        "error-coercion.test.ts", "foo.spec.ts", "foo.test.js",
        "foo.spec.mjs", "foo.test.cjs", "foo.spec.mts",
        "foo.test.cts", "foo.test.tsx", "foo.spec.jsx",
    ):
        assert _excluded(name), f"{name} 未被 SOURCE_TEST_EXCLUDES 命中"
    # 生产文件不得误伤（test_field.py 是生产模块）。
    for name in ("error-coercion.ts", "index.ts", "test_field.py",
                 "contest.ts", "special.ts"):
        assert not _excluded(name), f"生产文件 {name} 被误排"


def test_every_real_src_test_spec_file_is_excluded():
    tracked = subprocess.check_output(
        ["git", "ls-files", "src"], cwd=REPO, text=True).splitlines()
    test_files = [f for f in tracked if _TEST_SPEC_RE.search(f)]
    assert len(test_files) >= 56, (
        f"前提漂移：src 下 test/spec 只剩 {len(test_files)} 个，"
        "vendor 树若已移除请同步本钉子")
    leaked = [f for f in test_files if not _excluded(Path(f).name)]
    assert not leaked, f"这些真实测试文件仍会进 payload：{leaked}"


def test_copy_tree_assembly_contains_no_test_spec(tmp_path):
    src = tmp_path / "src"
    vendor = src / "integrations" / "x" / "vendor" / "pkg" / "src"
    vendor.mkdir(parents=True)
    (vendor / "core.ts").write_text("export const x = 1;\n")
    (vendor / "core.test.ts").write_text("import { it } from 'vitest';\n")
    (vendor / "core.spec.js").write_text("describe('x', () => {});\n")
    tests_dir = vendor / "__tests__"
    tests_dir.mkdir()
    (tests_dir / "helper.ts").write_text("export const h = 1;\n")
    (src / "test_field.py").write_text("VALUE = 1\n")

    out = tmp_path / "app" / "src"
    stage._copy_tree(src, out, extra_ignore=stage.SOURCE_TEST_EXCLUDES)

    assert (out / "integrations/x/vendor/pkg/src/core.ts").is_file()
    assert (out / "test_field.py").is_file()
    leaked = [p.relative_to(out).as_posix() for p in out.rglob("*")
              if p.is_file() and _TEST_SPEC_RE.search(p.name)]
    assert not leaked, f"测试文件误入组装产物：{leaked}"
    assert not (out / "integrations/x/vendor/pkg/src/__tests__").exists()


def test_build_release_uses_same_excludes():
    text = (REPO / "packaging" / "build_release.py").read_text(
        encoding="utf-8")
    assert "SOURCE_TEST_EXCLUDES" in text, (
        "build_release 的 Linux 探测树复制未用同一排除清单，"
        "两条组装路径会漂移")
    cloud = (REPO / "scripts" / "build_cloud_bundle.py").read_text(
        encoding="utf-8")
    for pattern in stage.SOURCE_TEST_EXCLUDES:
        assert f'"{pattern}"' in cloud, (
            f"build_cloud_bundle 排除清单缺 {pattern}，"
            "云包仍会带 vendor 测试文件")


def test_hygiene_gate_flags_leaked_test_file(tmp_path):
    app = tmp_path / "app"
    leaked = (app / "src/integrations/openclaw/ts_runtime/vendor"
              / "openclaw/normalization-core/src/error-coercion.test.ts")
    leaked.parent.mkdir(parents=True)
    # 顺序数字假串（与上游用例同类），只验分类不抄上游原文。
    leaked.write_text('const s = "API_TOKEN=sk-' + "1234567890" * 2 + '";\n')
    problems = clean.check(app)
    categories = {(cat, rel) for cat, rel in problems}
    assert any(cat == "测试文件误入交付树" and rel.endswith(
        "error-coercion.test.ts") for cat, rel in categories), (
        f"卫生门未专类报测试文件泄漏：{sorted(categories)}")

    leaked.unlink()
    problems = clean.check(app)
    assert not [p for p in problems if p[0] == "测试文件误入交付树"]
    assert not [p for p in problems if p[0] == "疑似明文密钥"]
