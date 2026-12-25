#!/usr/bin/env python3
"""构建单文件候选：源 index.html（网关同源自动 live）+ standalone 标记
注入 = 预览/静态托管永不误连后端的单文件。构建前校验地基不变量：
内联 foundation 与 foundation.inline.js 逐字一致、无 DOM 变更观察器、
静态 ID 无重复、JarvisClean 命名空间在位。用法：
  python3 build-candidate.py <输出路径>

地基不变量校验抽为 validate_source()，供 sync-workbench.py（F-01
单源同步）复用同一套口径，不双写校验逻辑。"""
import hashlib, pathlib, re, sys
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parent


def validate_source(src: str, foundation: str,
                    hermes: str | None = None,
                    copy: str | None = None) -> None:
    """地基不变量：源 index.html 必须满足的全部静态纪律。"""
    assert foundation in src, "inline foundation drifted from foundation.inline.js"
    if hermes is None:
        hermes = (ROOT / "hermes.inline.js").read_text(encoding="utf-8")
    assert hermes in src, "inline hermes drifted from hermes.inline.js"
    # copy 片段由 frontend/scripts/inject-copy.mjs 从 copy.ts 生成，
    # 逐字内联于 foundation 后、hermes 前，标记唯一防漂移/重复注入。
    if copy is None:
        copy = (ROOT / "copy.inline.js").read_text(encoding="utf-8")
    assert copy in src, "inline copy drifted from copy.inline.js"
    for marker in ("/*__JARVIS_COPY_START__*/", "/*__JARVIS_COPY_END__*/"):
        assert src.count(marker) == 1, f"copy marker not unique: {marker}"
    assert (src.index(foundation) + len(foundation)
            < src.index("/*__JARVIS_COPY_START__*/")
            < src.index(copy) < src.index(hermes)), \
        "copy fragment must sit after foundation, before hermes"
    # The ban is on workbench host code using DOM observation as a
    # state channel. The injected islands bundle is built from
    # frontend/src (single component authority); mature libraries
    # inside it (e.g. @dnd-kit/core watching drag geometry) may use
    # MutationObserver internally, so that region is exempt.
    host = re.sub(
        r"/\*__JARVIS_ISLANDS_START__\*/.*?/\*__JARVIS_ISLANDS_END__\*/",
        "", src, flags=re.S)
    assert "MutationObserver" not in host, "DOM mutation observer forbidden"
    assert "window.JarvisClean" in src, "JarvisClean namespace missing"
    ids = re.findall(r'(?<![-\w])id="([^"]+)"', src)  # data-*-id 不是静态 id
    dups = [k for k, v in Counter(ids).items() if v > 1]
    assert not dups, f"duplicate static ids: {dups}"
    assert "__JARVIS_STANDALONE__=true" not in src, "source must stay gateway version"


def main(argv: list[str]) -> int:
    src = (ROOT / "index.html").read_text(encoding="utf-8")
    foundation = (ROOT / "foundation.inline.js").read_text(encoding="utf-8")
    validate_source(src, foundation)

    marker = "<script>window.__JARVIS_STANDALONE__=true;</script>\n"
    anchor = "<script>\n/* JarvisClean 地基"
    assert src.count(anchor) == 1, "foundation anchor not unique"
    sha = hashlib.sha256(src.encode()).hexdigest()
    out = src.replace(anchor, marker + anchor)
    out = out.replace("<title>", f"<!-- clean-redo candidate; source sha256 {sha} -->\n<title>", 1)

    dest = pathlib.Path(argv[1]).expanduser()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(out, encoding="utf-8")
    print(f"candidate {dest} {len(out.encode())} bytes source-sha256 {sha[:12]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
