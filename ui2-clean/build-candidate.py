#!/usr/bin/env python3
"""构建单文件候选：源 index.html（网关同源自动 live）+ standalone 标记
注入 = 预览/静态托管永不误连后端的单文件。构建前校验地基不变量：
内联 foundation 与 foundation.inline.js 逐字一致、无 DOM 变更观察器、
静态 ID 无重复、JarvisClean 命名空间在位。用法：
  python3 build-candidate.py <输出路径>"""
import hashlib, pathlib, re, sys
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parent
src = (ROOT / "index.html").read_text(encoding="utf-8")
foundation = (ROOT / "foundation.inline.js").read_text(encoding="utf-8")

assert foundation in src, "inline foundation drifted from foundation.inline.js"
assert "MutationObserver" not in src, "DOM mutation observer forbidden"
assert "window.JarvisClean" in src, "JarvisClean namespace missing"
ids = re.findall(r'(?<![-\w])id="([^"]+)"', src)  # data-*-id 不是静态 id
dups = [k for k, v in Counter(ids).items() if v > 1]
assert not dups, f"duplicate static ids: {dups}"
assert "__JARVIS_STANDALONE__=true" not in src, "source must stay gateway version"

marker = "<script>window.__JARVIS_STANDALONE__=true;</script>\n"
anchor = "<script>\n/* JarvisClean 地基"
assert src.count(anchor) == 1, "foundation anchor not unique"
sha = hashlib.sha256(src.encode()).hexdigest()
out = src.replace(anchor, marker + anchor)
out = out.replace("<title>", f"<!-- clean-redo candidate; source sha256 {sha} -->\n<title>", 1)

dest = pathlib.Path(sys.argv[1]).expanduser()
dest.parent.mkdir(parents=True, exist_ok=True)
dest.write_text(out, encoding="utf-8")
print(f"candidate {dest} {len(out.encode())} bytes source-sha256 {sha[:12]}")
