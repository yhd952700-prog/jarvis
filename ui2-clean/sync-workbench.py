#!/usr/bin/env python3
"""F-01 前端单源同步：ui2-clean/（唯一源）→ ui2-workbench/（运行时
副本，网关/桌面/打包只认它）。镜像面：index.html、assets/ 懒加载
chunk、manifest.webmanifest、icons/。禁手改运行时副本（双写漂移
的根源，beauty5 批6/7 运行时 assets 未同步即由此漏）。

同步前复用 build-candidate.py 的地基不变量校验（validate_source），
同步后 md5 断言双入口逐字节相等。--check 只查漂移不写文件，并核
ui2-workbench/sw.js 的 precache revision 与 shell 文件内容哈希一致
（index/manifest/icons 任一改了没跑 build:sw 即漂移，用户会拿到
旧 shell 缓存）。sw.js 本身由 frontend build:sw 生成，本脚本不写它，
同步后若 revision 已过期会明示警告。

用法：
  python3 ui2-clean/sync-workbench.py           # 同步副本
  python3 ui2-clean/sync-workbench.py --check   # 只查漂移，漂移非零退出
"""
import argparse
import hashlib
import importlib.util
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
DEFAULT_SRC = HERE / "index.html"
DEFAULT_DST = HERE.parent / "ui2-workbench" / "index.html"
DEFAULT_FOUNDATION = HERE / "foundation.inline.js"
DEFAULT_HERMES = HERE / "hermes.inline.js"
DEFAULT_ASSETS_SRC = HERE / "assets"
DEFAULT_ASSETS_DST = HERE.parent / "ui2-workbench" / "assets"


def _load_validate():
    spec = importlib.util.spec_from_file_location(
        "jarvis_build_candidate", HERE / "build-candidate.py")
    if spec is None or spec.loader is None:
        raise SystemExit("无法加载 build-candidate.py（地基不变量校验真源）")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.validate_source


def _md5(data: bytes) -> str:
    return hashlib.md5(data, usedforsecurity=False).hexdigest()


def _tree_map(root: pathlib.Path) -> dict[str, str]:
    """relative path -> md5 for every file under a directory."""
    if not root.is_dir():
        return {}
    return {
        str(path.relative_to(root)): _md5(path.read_bytes())
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def _sync_assets(src: pathlib.Path, dst: pathlib.Path) -> int:
    """Mirror src tree into dst; stale dst files are removed so the
    runtime copy never ships a chunk the source dropped."""
    src_map = _tree_map(src)
    dst_map = _tree_map(dst)
    for rel in sorted(set(dst_map) - set(src_map)):
        (dst / rel).unlink()
    for rel, digest in sorted(src_map.items()):
        if dst_map.get(rel) != digest:
            target = dst / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((src / rel).read_bytes())
    assert _tree_map(dst) == src_map, f"{dst} 同步后仍不一致"
    return len(src_map)


def _pair_drift(src: pathlib.Path, dst: pathlib.Path, label: str):
    """None when in sync (or neither side exists, e.g. tmp fixtures
    without a shell); a message when exactly one side exists or the
    bytes differ."""
    if not src.is_file() and not dst.is_file():
        return None
    if not src.is_file():
        return f"DRIFT: {label} 源缺失 {src}，运行时副本 {dst} 无源可依"
    if not dst.is_file():
        return f"DRIFT: {label} 运行时副本缺失 {dst}；跑 sync-workbench.py"
    if _md5(src.read_bytes()) != _md5(dst.read_bytes()):
        return (f"DRIFT: {label} {dst} 与源 {src} 不一致；"
                "禁手改副本，改源后跑 sync-workbench.py")
    return None


def _tree_drift(src: pathlib.Path, dst: pathlib.Path, label: str):
    if not src.is_dir() and not dst.is_dir():
        return None
    src_map, dst_map = _tree_map(src), _tree_map(dst)
    if src_map == dst_map:
        return None
    drift = sorted(
        rel for rel in set(src_map) | set(dst_map)
        if src_map.get(rel) != dst_map.get(rel))
    return (f"DRIFT: {label} 不一致 {drift}；禁手改副本，"
            "改源后跑 sync-workbench.py")


def _sw_stale(src: pathlib.Path, dst: pathlib.Path) -> list[str]:
    """Precache URLs whose revision in dst.parent/sw.js no longer
    matches the shell file content (vite.sw.config.ts hashes the
    author index plus the runtime manifest/icons). Missing sw.js
    (tmp fixtures) is not this script's drift to report."""
    sw = dst.parent / "sw.js"
    if not sw.is_file():
        return []
    shell = {
        "/ui2/": src,
        "/ui2/index.html": src,
        "/ui2/manifest.webmanifest": dst.parent / "manifest.webmanifest",
        "/ui2/icons/icon-192.png": dst.parent / "icons" / "icon-192.png",
        "/ui2/icons/icon-512.png": dst.parent / "icons" / "icon-512.png",
    }
    built = dict(re.findall(
        r'url:"([^"]+)",revision:"([0-9a-f]+)"',
        sw.read_text(encoding="utf-8", errors="ignore")))
    stale = []
    for url, path in shell.items():
        if not path.is_file():
            continue
        expect = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
        if built.get(url) != expect:
            stale.append(url)
    return stale


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="只校验双入口/运行时副本无漂移，漂移时非零退出，不写文件")
    parser.add_argument("--src", type=pathlib.Path, default=DEFAULT_SRC,
                        help="源文件（默认 ui2-clean/index.html）")
    parser.add_argument("--dst", type=pathlib.Path, default=DEFAULT_DST,
                        help="运行时副本（默认 ui2-workbench/index.html）")
    parser.add_argument("--foundation", type=pathlib.Path,
                        default=DEFAULT_FOUNDATION,
                        help="地基源（默认 ui2-clean/foundation.inline.js）")
    parser.add_argument("--hermes", type=pathlib.Path,
                        default=DEFAULT_HERMES,
                        help="Hermes 移植模块源（默认 ui2-clean/hermes.inline.js）")
    parser.add_argument("--assets-src", type=pathlib.Path,
                        default=DEFAULT_ASSETS_SRC,
                        help="懒加载 chunk 源目录（默认 ui2-clean/assets）")
    parser.add_argument("--assets-dst", type=pathlib.Path,
                        default=DEFAULT_ASSETS_DST,
                        help="懒加载 chunk 运行时目录（默认 ui2-workbench/assets）")
    args = parser.parse_args(argv)

    src_bytes = args.src.read_bytes()
    # 地基不变量与 build-candidate 同一套口径，源不合规绝不同步。
    _load_validate()(
        src_bytes.decode("utf-8"),
        args.foundation.read_text(encoding="utf-8"),
        args.hermes.read_text(encoding="utf-8"),
    )
    src_md5 = _md5(src_bytes)
    manifest_src = args.src.parent / "manifest.webmanifest"
    manifest_dst = args.dst.parent / "manifest.webmanifest"
    icons_src = args.src.parent / "icons"
    icons_dst = args.dst.parent / "icons"

    if args.check:
        problems = [
            _pair_drift(args.src, args.dst, "双入口 index.html"),
            _tree_drift(args.assets_src, args.assets_dst, "assets"),
            _pair_drift(manifest_src, manifest_dst, "manifest.webmanifest"),
            _tree_drift(icons_src, icons_dst, "icons"),
        ]
        stale = _sw_stale(args.src, args.dst)
        if stale:
            problems.append(
                f"DRIFT: sw.js precache revision 过期 {stale}；"
                "在 frontend/ 跑 npm run build:sw")
        problems = [p for p in problems if p]
        for problem in problems:
            print(problem, file=sys.stderr)
        if problems:
            return 1
        print(f"OK: 双入口 md5 相等 {src_md5}；"
              f"assets {len(_tree_map(args.assets_src))} 文件一致；"
              "manifest/icons/sw revision 一致")
        return 0

    args.dst.parent.mkdir(parents=True, exist_ok=True)
    args.dst.write_bytes(src_bytes)
    assert _md5(args.dst.read_bytes()) == src_md5, \
        f"同步后 md5 仍不一致：{args.dst}"
    print(f"synced {args.src} -> {args.dst} ({len(src_bytes)} bytes, md5 {src_md5})")
    count = _sync_assets(args.assets_src, args.assets_dst)
    print(f"synced assets {args.assets_src} -> {args.assets_dst} ({count} files)")
    if manifest_src.is_file():
        manifest_dst.write_bytes(manifest_src.read_bytes())
        print(f"synced {manifest_src} -> {manifest_dst}")
    if icons_src.is_dir():
        count = _sync_assets(icons_src, icons_dst)
        print(f"synced icons {icons_src} -> {icons_dst} ({count} files)")
    stale = _sw_stale(args.src, args.dst)
    if stale:
        print(f"WARN: sw.js precache revision 已过期 {stale}；"
              "在 frontend/ 跑 npm run build:sw 后再 --check",
              file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
