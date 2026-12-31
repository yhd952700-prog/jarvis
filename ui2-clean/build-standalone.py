#!/usr/bin/env python3
"""构建固定名单文件工作台（真后端版）：源 index.html + standalone
标记 + 开机动画内联。

开机动画内联形态：head 内一个 module script，依次是
assets/boot-animation.js（失败兜底挂载 K0）、
window.__JARVIS_BOOT_MOUNT__=K0; 赋值、然后第五版开机代码
frontend/src/workbench/boot-v5.js（Hughes 2026-12-26 暂定第五版，
唯一权威，旧开机代码已删）原样紧跟赋值之后、同一 script
结束之前，覆盖挂载函数。宿主加载器
见到预置的 window.__JARVIS_BOOT_MOUNT__ 直接使用，不再请求
assets/。

懒加载 chunk 内联（Hughes 2026-12-21 点击修复）：单文件没有
邻居 assets/ 文件夹，相对 import 会拼成
"<文件>.html/assets/secondary-islands.js" 必然失败，桌面菜单
导航/连接应用/工具/技能/设置全部点了没反应。故把全部按需
chunk 源码内嵌，head 预置 window.__JARVIS_LAZY__ blob 注册表，
loader 唯一入口 frontend/src/workbench/lazy-chunk.ts 与 index
内联两处（living-3d/host-settings）先查注册表。Monaco 编辑器
块（数 MB、深层功能）不内嵌，单文件下如实加载失败。

用法：python3 build-standalone.py <输出路径>
"""
import base64, hashlib, importlib.util, json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent
BOOT_V5_SRC = (ROOT.parent / "frontend" / "src" / "workbench"
                / "boot-v5.js")
BOOT_ASSET = ROOT / "assets" / "boot-animation.js"
LAZY_CHUNKS = [
    "secondary-islands.js", "calendar-island.js", "host-settings.js",
    "global-search.js",
    "assist.js", "pinyin.js", "en-dict.js", "org-flow.js",
    "file-preview.js", "rich-text.js", "log-viewer.js",
    "xterm-terminal.js", "living-3d.js",
]


def _load_validate():
    spec = importlib.util.spec_from_file_location(
        "jarvis_build_candidate", ROOT / "build-candidate.py")
    if spec is None or spec.loader is None:
        raise SystemExit("无法加载 build-candidate.py（地基不变量校验真源）")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.validate_source


def expand_chunks(chunks: dict[str, str]) -> dict[str, str]:
    """Embed sibling assets lazy chunks reference relatively.

    Blob-URL chunks have no sibling directory: a dynamic
    import("./uPlot.esm-<hash>.js") (usage chart) or a worker
    resolved via new URL("./file-preview-pdf.worker.js",
    import.meta.url) (PDF preview) would 404 in the single-file
    form. Embed each referenced sibling asset into the registry
    and rewrite the reference to read it from there."""
    out = dict(chunks)
    queue = list(out)
    while queue:
        name = queue.pop()
        code = out[name]
        for target in sorted(set(re.findall(
                r'(?:import\(|new URL\()\s*(?:/\*.*?\*/\s*)?'
                r'"\./([A-Za-z0-9_.-]+\.js)"', code, re.S))):
            if target not in out:
                asset = ROOT / "assets" / target
                assert asset.is_file(), \
                    f"{name} 引用的兄弟资产不存在: {target}"
                out[target] = asset.read_text(encoding="utf-8")
                queue.append(target)
            code = code.replace(
                f'import("./{target}")',
                f'import(window.__JARVIS_LAZY__["{target}"])')
            code = re.sub(
                r'new URL\(\s*(?:/\*.*?\*/\s*)?"\./'
                + re.escape(target)
                + r'",\s*import\.meta\.url\s*\)\.href',
                f'(window.__JARVIS_LAZY__["{target}"])', code,
                flags=re.S)
        out[name] = code
    return out


def lazy_registry(chunks: dict[str, str]) -> str:
    assert set(LAZY_CHUNKS) <= set(chunks), "懒加载 chunk 清单不齐"
    payload = json.dumps(chunks, ensure_ascii=False).replace(
        "</", "<\\/")
    return ("<script>\nwindow.__JARVIS_LAZY__={};\n"
            "for(const [n,s] of Object.entries(" + payload + "))"
            "window.__JARVIS_LAZY__[n]=URL.createObjectURL("
            "new Blob([s],{type:\"text/javascript\"}));\n</script>\n")


def living3d_registry() -> str:
    """Embed living3d assets (world.json + glb, ~2.3MB) as blob
    URLs so the single file can truly enter a space office;
    without them the card click died on Failed to fetch
    (Hughes 2026-12-26). Served form keeps assetBase paths."""
    base = ROOT / "assets" / "living3d"
    files = {}
    for path in sorted(base.rglob("*")):
        if path.is_file() and path.suffix in (".json", ".glb"):
            rel = path.relative_to(base).as_posix()
            files[rel] = base64.b64encode(path.read_bytes()).decode()
    assert "world/world.json" in files, "living3d world.json 缺失"
    assert any(k.startswith("building/") for k in files), \
        "living3d building glb 缺失"
    payload = json.dumps(files)
    return ("<script>\nwindow.__JARVIS_LIVING3D_ASSETS__={};\n"
            "for(const [n,s] of Object.entries(" + payload + ")){"
            "const b=Uint8Array.from(atob(s),c=>c.charCodeAt(0));"
            "window.__JARVIS_LIVING3D_ASSETS__[n]=URL.createObjectURL("
            "new Blob([b],{type:n.endsWith('.json')"
            "?\"application/json\":\"model/gltf-binary\"}))}\n"
            "</script>\n")


def build(src: str, boot_asset: str, boot_v5: str,
          chunks: dict[str, str]) -> str:
    # 兜底 chunk 必须是自包含模块：只有 mountBootAnimation 一个导出。
    assert not re.search(r"^\s*import[\s({]", boot_asset, re.M), \
        "boot-animation.js 出现 import，内联形态不成立"
    m = re.search(r"export\s*\{\s*(\w+)\s+as\s+mountBootAnimation\s*\}\s*;?",
                  boot_asset)
    assert m, "boot-animation.js 缺 mountBootAnimation 导出"
    chunk = boot_asset[:m.start()] + boot_asset[m.end():]
    assert "export" not in chunk, "boot-animation.js 还有其他导出"
    assert "mountJarvisBootV5" in boot_v5, "第五版开机代码缺挂载函数"
    assert "晨会角" in boot_v5, "第五版开机代码缺分屏小场景"
    assert "</script" not in chunk and "</script" not in boot_v5, \
        "内联代码含 </script>，会截断 script 标签"
    assert "__JARVIS_LAZY__" in src, "index 缺懒加载注册表入口"
    inline = (living3d_registry() + lazy_registry(expand_chunks(chunks))
              + "<script type=\"module\">\n" + chunk.rstrip() + "\n"
              f"window.__JARVIS_BOOT_MOUNT__={m.group(1)};\n"
              + boot_v5.rstrip() + "\n</script>\n")
    assert src.count("</head>") == 1, "</head> 不唯一"
    out = src.replace("</head>", inline + "</head>", 1)
    marker = "<script>window.__JARVIS_STANDALONE__=true;</script>\n"
    anchor = "<script>\n/*JarvisClean 地基"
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
    # 定版形态+按键清单双门：不过不构建、不交付（2026-12-21）。
    sys.path.insert(0, str(ROOT))
    from workbench_gate import check as _gate_check
    chunks = {name: (ROOT / "assets" / name).read_text(encoding="utf-8")
              for name in LAZY_CHUNKS}
    _errors = _gate_check(src, chunks["secondary-islands.js"])
    assert not _errors, "定版双门未过，禁止交付: " + "; ".join(_errors)
    out = build(src,
                BOOT_ASSET.read_text(encoding="utf-8"),
                BOOT_V5_SRC.read_text(encoding="utf-8"),
                chunks)
    dest = pathlib.Path(argv[1]).expanduser()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(out, encoding="utf-8")
    print(f"standalone {dest} {len(out.encode())} bytes "
          f"md5 {hashlib.md5(out.encode(), usedforsecurity=False).hexdigest()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
