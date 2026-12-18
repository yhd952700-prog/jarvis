#!/usr/bin/env python3
"""Build the self-contained single-file workbench HTML.

The clean-baseline index.html is self-contained (adapter inlined, no
external scripts); the legacy shape referencing adapter.js and
rig/rig-engine.js as separate files is still inlined when present.
The file handed to
Hughes is opened standalone, where those siblings do not exist and the
page fails to boot. This script inlines both scripts and strips the
PWA manifest/icon/service-worker references (absolute /ui2/ paths that
only exist when served), producing one file that opens anywhere.
"""
import hashlib
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def inline(html: str, src: str, path: Path) -> str:
    tag = f'<script src="{src}"></script>'
    if tag not in html:
        raise SystemExit(f"missing script tag for {src}")
    code = path.read_text(encoding="utf-8")
    if "</script>" in code:
        raise SystemExit(f"{path} contains </script>, cannot inline safely")
    return html.replace(tag, f"<script>\n{code}\n</script>", 1)


def build(version: str = "", commit: str = "", branch: str = "") -> str:
    html = (HERE / "index.html").read_text(encoding="utf-8")
    # 构建身份注入（确定性：只含 version+commit，不含墙钟时间——同一 HEAD
    # 现算 md5 恒定，packaging/build_info.py preflight 靠它识别旧产物）。
    # 未显式传参时读环境变量；都没有则不注入（源码直开场景）。
    version = version or os.environ.get("JARVIS_BUILD_VERSION", "")
    commit = commit or os.environ.get("JARVIS_BUILD_COMMIT", "")
    branch = branch or os.environ.get("JARVIS_BUILD_BRANCH", "")
    if version or commit:
        # meta + 注释双写（设计机制 5）：无戳产物视为未验收。
        meta = (
            f'<meta name="jarvis-build" content="version={version} '
            f'commit={commit} branch={branch}">\n'
            f"<!-- jarvis-build version={version} commit={commit} "
            f"branch={branch} -->\n"
        )
        if "</head>" not in html:
            raise SystemExit("index.html missing </head>, cannot inject build meta")
        html = html.replace("</head>", meta + "</head>", 1)
    # Standalone marker: the single file is opened via file:// or a
    # preview/static host where same-origin has NO backend. Without it
    # the adapter mistook any https host for the gateway (live mode)
    # and create-space/create-Bot all died with Failed to fetch
    # (Hughes 2026-12-17). Marker must precede the adapter logic;
    # explicit ?live=1 / ?api=<loopback> can still reach a real backend.
    marker = "<script>window.__JARVIS_STANDALONE__=true;</script>\n"
    if '<script src="adapter.js"></script>' in html:
        html = inline(html, "adapter.js", HERE / "adapter.js")
        anchor = "<script>\n/* JARVIS 2.0"
        if anchor not in html:
            raise SystemExit("adapter inline anchor missing, cannot mark standalone")
        html = html.replace(anchor, marker + anchor, 1)
    else:
        # 清理版基线 index 自包含（adapter 已内嵌、零外部 script）：
        # standalone 标记注入地基 script 之前，模式判定仍只在 adapter 内。
        anchor = "<script>\n/* JarvisClean 地基"
        if html.count(anchor) != 1:
            raise SystemExit("clean foundation anchor missing, cannot mark standalone")
        if "__JARVIS_STANDALONE__=true" in html:
            raise SystemExit("source index must stay gateway version, no standalone marker")
        html = html.replace(anchor, marker + anchor, 1)
    if '<script src="rig/rig-engine.js"></script>' in html:
        html = inline(html, "rig/rig-engine.js", HERE / "rig" / "rig-engine.js")
    # PWA bits only exist when served under /ui2/; standalone they 404.
    html = re.sub(r'<link rel="manifest"[^>]*>', "", html)
    html = re.sub(r'<link rel="apple-touch-icon"[^>]*>', "", html)
    html = re.sub(
        r'<script>if\("serviceWorker" in navigator\)\{.*?\}</script>',
        "",
        html,
        flags=re.S,
    )
    leftovers = re.findall(r'<script src="[^"]+"></script>', html)
    if leftovers:
        raise SystemExit(f"external scripts remain: {leftovers}")
    return html


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "single-file.html"
    # 禁直写交付位（设计机制 9）：latest 只许经发布流程入仓复核后进入，
    # 构建产物先落 staging。your_files 预览副本同理不由构建脚本直写。
    parts = out.resolve().parts
    if "releases" in parts and "latest" in parts:
        raise SystemExit(
            f"拒绝直写交付位 {out}：单文件先落 staging，"
            "经 manifest 复核后由发布流程入 releases/latest"
        )
    data = build().encode("utf-8")
    out.write_bytes(data)
    print(
        f"wrote {out} ({len(data)} bytes) "
        f"sha256={hashlib.sha256(data).hexdigest()} "
        f"md5={hashlib.md5(data).hexdigest()}"
    )
