#!/usr/bin/env python3
"""F-01 前端单源同步：ui2-clean/index.html（唯一源）→
ui2-workbench/index.html（运行时副本，网关/桌面/打包只认它）。
懒加载 chunk 同理：ui2-clean/assets/（唯一源）→
ui2-workbench/assets/（/ui2/assets/ 同源按需加载，如 Monaco）。

改前端只改 ui2-clean/index.html，改完跑本脚本同步副本；禁手改
ui2-workbench/index.html（双写漂移的根源）。同步前复用
build-candidate.py 的地基不变量校验（validate_source），同步后
md5 断言双入口逐字节相等。

用法：
  python3 ui2-clean/sync-workbench.py           # 同步副本
  python3 ui2-clean/sync-workbench.py --check   # 只查漂移，漂移非零退出
"""
import argparse
import hashlib
import importlib.util
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
DEFAULT_SRC = HERE / "index.html"
DEFAULT_DST = HERE.parent / "ui2-workbench" / "index.html"
DEFAULT_FOUNDATION = HERE / "foundation.inline.js"
DEFAULT_ASSETS_SRC = HERE / "assets"
DEFAULT_ASSETS_DST = HERE.parent / "ui2-workbench" / "assets"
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
    return hashlib.md5(data).hexdigest()


def _asset_map(root: pathlib.Path) -> dict[str, str]:
    """relative path -> md5 for every file under an assets dir."""
    if not root.is_dir():
        return {}
    return {
        str(path.relative_to(root)): _md5(path.read_bytes())
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def _sync_assets(src: pathlib.Path, dst: pathlib.Path) -> int:
    """Mirror src assets into dst; stale dst files are removed so
    the runtime copy never ships a chunk the source dropped."""
    src_map = _asset_map(src)
    dst_map = _asset_map(dst)
    for rel in sorted(set(dst_map) - set(src_map)):
        (dst / rel).unlink()
    for rel, digest in sorted(src_map.items()):
        if dst_map.get(rel) != digest:
            target = dst / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((src / rel).read_bytes())
    assert _asset_map(dst) == src_map, "assets 同步后仍不一致"
    return len(src_map)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="只校验双入口 md5 相等，漂移时非零退出，不写文件")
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

    asset_files = sorted(
        f for f in DEFAULT_ASSETS_SRC.glob("*") if f.is_file()
    ) if DEFAULT_ASSETS_SRC.is_dir() else []
    if args.check:
        for asset in asset_files:
            copied = DEFAULT_ASSETS_DST / asset.name
            if not copied.is_file() or _md5(copied.read_bytes()) != _md5(asset.read_bytes()):
                print(f"DRIFT: lazy chunk {copied} 与源 {asset} 不一致；"
                      "禁手改副本，改源后跑 sync-workbench.py", file=sys.stderr)
                return 1
        if not args.dst.is_file():
            print(f"DRIFT: 运行时副本缺失 {args.dst}", file=sys.stderr)
            return 1
        dst_md5 = _md5(args.dst.read_bytes())
        if dst_md5 != src_md5:
            print(
                f"DRIFT: {args.dst} md5 {dst_md5} != 源 {args.src} md5 "
                f"{src_md5}；禁手改副本，改源后跑 sync-workbench.py",
                file=sys.stderr,
            )
            return 1
        src_assets = _asset_map(args.assets_src)
        dst_assets = _asset_map(args.assets_dst)
        if src_assets != dst_assets:
            drift = sorted(
                rel for rel in set(src_assets) | set(dst_assets)
                if src_assets.get(rel) != dst_assets.get(rel))
            print(
                f"DRIFT: assets 不一致 {drift}；禁手改副本，"
                "改源后跑 sync-workbench.py",
                file=sys.stderr,
            )
            return 1
        print(f"OK: 双入口 md5 相等 {src_md5}；assets {len(src_assets)} 文件一致")
        return 0

    # Lazy chunks (React Flow/Monaco/xterm slices): ui2-clean/assets/
    # is the sole source, ui2-workbench/assets/ the runtime copy
    # served same-origin under /ui2/assets/. Only files present in
    # the source are copied; sibling slices' chunks are untouched.
    if asset_files:
        DEFAULT_ASSETS_DST.mkdir(parents=True, exist_ok=True)
        for asset in asset_files:
            data = asset.read_bytes()
            copied = DEFAULT_ASSETS_DST / asset.name
            copied.write_bytes(data)
            assert _md5(copied.read_bytes()) == _md5(data), \
                f"lazy chunk 同步后 md5 仍不一致：{copied}"
            print(f"synced {asset} -> {copied} ({len(data)} bytes, md5 {_md5(data)})")
    args.dst.parent.mkdir(parents=True, exist_ok=True)
    args.dst.write_bytes(src_bytes)
    dst_md5 = _md5(args.dst.read_bytes())
    assert dst_md5 == src_md5, f"同步后 md5 仍不一致：{dst_md5} != {src_md5}"
    print(f"synced {args.src} -> {args.dst} ({len(src_bytes)} bytes, md5 {src_md5})")
    count = _sync_assets(args.assets_src, args.assets_dst)
    print(f"synced assets {args.assets_src} -> {args.assets_dst} ({count} files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
