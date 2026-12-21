#!/usr/bin/env python3
"""构建固定名单文件工作台（真后端版）：源 index.html + standalone
标记 + 开机动画内联。

开机动画内联形态（Hughes 2026-12-21 契约）：head 内一个 module
script，依次是 assets/boot-animation.js（失败兜底挂载 K0）、
window.__JARVIS_BOOT_MOUNT__=K0; 赋值、然后覆盖代码
frontend/src/workbench/jarvis-mascot-family-boot-override.js 原样
紧跟赋值之后、同一 script 结束之前，覆盖挂载函数。宿主加载器
见到预置的 window.__JARVIS_BOOT_MOUNT__ 直接使用，不再请求
assets/。其余懒加载 chunk 与网关版一致（相对 assets/ 按需加载）。

用法：python3 build-standalone.py <输出路径>
"""
import hashlib, importlib.util, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent
OVERRIDE_SRC = (ROOT.parent / "frontend" / "src" / "workbench"
                / "jarvis-mascot-family-boot-override.js")
BOOT_ASSET = ROOT / "assets" / "boot-animation.js"


def _load_validate():
    spec = importlib.util.spec_from_file_location(
        "jarvis_build_candidate", ROOT / "build-candidate.py")
    if spec is None or spec.loader is None:
        raise SystemExit("无法加载 build-candidate.py（地基不变量校验真源）")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.validate_source


def build(src: str, boot_asset: str, override: str) -> str:
    # 兜底 chunk 必须是自包含模块：只有 mountBootAnimation 一个导出。
    assert not re.search(r"^\s*import[\s({]", boot_asset, re.M), \
        "boot-animation.js 出现 import，内联形态不成立"
    m = re.search(r"export\s*\{\s*(\w+)\s+as\s+mountBootAnimation\s*\}\s*;?",
                  boot_asset)
    assert m, "boot-animation.js 缺 mountBootAnimation 导出"
    chunk = boot_asset[:m.start()] + boot_asset[m.end():]
    assert "export" not in chunk, "boot-animation.js 还有其他导出"
    assert "mountJarvisMascotFamilyBoot" in override, "覆盖代码缺挂载函数"
    assert "repeat(7" in override, "覆盖代码家族网格不是 7 列"
    assert "</script" not in chunk and "</script" not in override, \
        "内联代码含 </script>，会截断 script 标签"
    inline = ("<script type=\"module\">\n" + chunk.rstrip() + "\n"
              f"window.__JARVIS_BOOT_MOUNT__={m.group(1)};\n"
              + override.rstrip() + "\n</script>\n")
    assert src.count("</head>") == 1, "</head> 不唯一"
    out = src.replace("</head>", inline + "</head>", 1)
    marker = "<script>window.__JARVIS_STANDALONE__=true;</script>\n"
    anchor = "<script>\n/* JarvisClean 地基"
    assert out.count(anchor) == 1, "foundation anchor not unique"
    out = out.replace(anchor, marker + anchor)
    sha = hashlib.sha256(src.encode()).hexdigest()
    out = out.replace(
        "<title>",
        f"<!-- standalone workbench; source sha256 {sha} -->\n<title>", 1)
    return out


def main(argv: list[str]) -> int:
    src = (ROOT / "index.html").read_text(encoding="utf-8")
    foundation = (ROOT / "foundation.inline.js").read_text(encoding="utf-8")
    _load_validate()(src, foundation)
    out = build(src,
                BOOT_ASSET.read_text(encoding="utf-8"),
                OVERRIDE_SRC.read_text(encoding="utf-8"))
    dest = pathlib.Path(argv[1]).expanduser()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(out, encoding="utf-8")
    print(f"standalone {dest} {len(out.encode())} bytes "
          f"md5 {hashlib.md5(out.encode()).hexdigest()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
