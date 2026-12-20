#!/usr/bin/env python3
"""F-01 前端单源同步：ui2-clean/index.html（唯一源）→
ui2-workbench/index.html（运行时副本，网关/桌面/打包只认它）；
ui2-clean/assets/（懒加载 ES chunk，如 file-preview 文件预览等）→
ui2-workbench/assets/ 同步镜像，/ui2 同源按需 dynamic import。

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


def _asset_files(root: pathlib.Path) -> dict[str, pathlib.Path]:
    if not root.is_dir():
        return {}
    return {str(f.relative_to(root)): f
            for f in sorted(root.rglob("*")) if f.is_file()}


def _sync_assets(src_dir: pathlib.Path, dst_dir: pathlib.Path,
                 check: bool) -> int:
    """Mirror lazy-chunk assets; source dir is the only authority."""
    src_files = _asset_files(src_dir)
    dst_files = _asset_files(dst_dir)
    if check:
        drift = [rel for rel in sorted(set(src_files) | set(dst_files))
                 if rel not in src_files or rel not in dst_files
                 or _md5(src_files[rel].read_bytes())
                 != _md5(dst_files[rel].read_bytes())]
        if drift:
            print(f"DRIFT: assets 不一致 {drift}；禁手改副本，"
                  "改源后跑 sync-workbench.py", file=sys.stderr)
            return 1
        print(f"OK: assets 双目录一致（{len(src_files)} 文件）")
        return 0
    for rel, f in src_files.items():
        dst = dst_dir / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        data = f.read_bytes()
        dst.write_bytes(data)
        assert _md5(dst.read_bytes()) == _md5(data), f"assets 同步后不一致 {rel}"
    for rel, f in dst_files.items():
        if rel not in src_files:
            f.unlink()
    print(f"synced assets {src_dir} -> {dst_dir} ({len(src_files)} files)")
    return 0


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
                        help="懒加载 chunk 副本目录（默认 ui2-workbench/assets）")
    args = parser.parse_args(argv)

    src_bytes = args.src.read_bytes()
    # 地基不变量与 build-candidate 同一套口径，源不合规绝不同步。
    _load_validate()(
        src_bytes.decode("utf-8"),
        args.foundation.read_text(encoding="utf-8"),
        args.hermes.read_text(encoding="utf-8"),
    )
    src_md5 = _md5(src_bytes)

    if args.check:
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
        print(f"OK: 双入口 md5 相等 {src_md5}")
        return _sync_assets(args.assets_src, args.assets_dst, check=True)

    args.dst.parent.mkdir(parents=True, exist_ok=True)
    args.dst.write_bytes(src_bytes)
    dst_md5 = _md5(args.dst.read_bytes())
    assert dst_md5 == src_md5, f"同步后 md5 仍不一致：{dst_md5} != {src_md5}"
    print(f"synced {args.src} -> {args.dst} ({len(src_bytes)} bytes, md5 {src_md5})")
    return _sync_assets(args.assets_src, args.assets_dst, check=False)


if __name__ == "__main__":
    raise SystemExit(main())
