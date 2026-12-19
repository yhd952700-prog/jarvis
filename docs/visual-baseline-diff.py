#!/usr/bin/env python3
"""JARVIS 工作台视觉基线像素对照工具（2026-12-19 基线锁定批）。

用途：底层替换/升级前后，同尺寸（桌面 1440x900 / 手机 390x844）、同数据、
同脚本复拍两套截图后，逐张像素 diff，判定非预期视觉变化。

判定口径（与 docs/visual-baseline-20261219.md §7 一致）：
- 同名 PNG 配对；缺失/多余/尺寸不一致 = FAIL。
- 变化像素 = 任一通道绝对差 > delta（默认 8）的像素。
- 单张变化像素占比 > threshold（默认 0.001 = 0.1%）= FAIL（非预期变化，
  须修复或经 Hughes 批准形态变更后更新基线，才可合并）。
- 全部 PASS 退出码 0，任一 FAIL 退出码 1。

用法：
  python3 docs/visual-baseline-diff.py <基线截图目录> <新截图目录> \
      [--threshold 0.001] [--delta 8]
  python3 docs/visual-baseline-diff.py --self-test <任一 PNG>
      自测：同图 diff 必须为 0；扰动副本 diff 必须 > 0。
依赖：Pillow（系统 python3 或 ~/workspace/tools-venv/bin/python 均可）。
"""
import argparse
import os
import sys
import tempfile

from PIL import Image, ImageChops


def diff_pair(base_path, new_path, delta):
    """返回 (变化像素占比, 平均绝对差, 尺寸是否一致)。"""
    a = Image.open(base_path).convert("RGB")
    b = Image.open(new_path).convert("RGB")
    if a.size != b.size:
        return None, None, False
    diff = ImageChops.difference(a, b)
    # 任一通道差 > delta 的像素：逐通道二值化后取最大值
    lut = [0] * (delta + 1) + [255] * (255 - delta)
    mask = None
    for ch in diff.split():
        binary = ch.point(lut)
        mask = binary if mask is None else ImageChops.lighter(mask, binary)
    hist = mask.histogram()
    changed = hist[255] if len(hist) > 255 else 0
    total = a.size[0] * a.size[1]
    ratio = changed / total if total else 0.0
    # 平均绝对差（全通道）
    dhist = diff.histogram()
    ssum = 0
    for band in range(3):
        for v in range(256):
            ssum += v * dhist[band * 256 + v]
    mean_abs = ssum / (total * 3) if total else 0.0
    return ratio, mean_abs, True


def compare_dirs(base_dir, new_dir, threshold, delta):
    base = {f for f in os.listdir(base_dir) if f.lower().endswith(".png")}
    new = {f for f in os.listdir(new_dir) if f.lower().endswith(".png")}
    failures = []
    print(f"{'文件':<48} {'变化占比':>10} {'平均差':>8}  判定")
    for name in sorted(base | new):
        if name not in new:
            print(f"{name:<48} {'-':>10} {'-':>8}  FAIL 缺失")
            failures.append(name)
            continue
        if name not in base:
            print(f"{name:<48} {'-':>10} {'-':>8}  FAIL 多余（基线无此图）")
            failures.append(name)
            continue
        ratio, mean_abs, same_size = diff_pair(
            os.path.join(base_dir, name), os.path.join(new_dir, name), delta)
        if not same_size:
            print(f"{name:<48} {'-':>10} {'-':>8}  FAIL 尺寸不一致")
            failures.append(name)
            continue
        verdict = "PASS" if ratio <= threshold else "FAIL 非预期变化"
        if ratio > threshold:
            failures.append(name)
        print(f"{name:<48} {ratio:>10.6f} {mean_abs:>8.3f}  {verdict}")
    print(f"共 {len(base | new)} 张，FAIL {len(failures)} 张"
          f"（阈值 变化占比<={threshold}，通道差>{delta} 计变化）")
    return 1 if failures else 0


def self_test(image_path):
    ratio, mean_abs, same = diff_pair(image_path, image_path, 8)
    print(f"同图 diff: 变化占比={ratio} 平均差={mean_abs} 尺寸一致={same}")
    ok = same and ratio == 0.0 and mean_abs == 0.0
    img = Image.open(image_path).convert("RGB")
    px = img.load()
    for y in range(min(100, img.size[1])):
        for x in range(min(100, img.size[0])):
            r, g, b = px[x, y]
            px[x, y] = (255 - r, 255 - g, 255 - b)
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
        tmp = tf.name
    try:
        img.save(tmp)
        ratio2, mean2, same2 = diff_pair(image_path, tmp, 8)
        print(f"扰动副本 diff: 变化占比={ratio2:.6f} 平均差={mean2:.3f} 尺寸一致={same2}")
        ok = ok and same2 and ratio2 > 0.0
    finally:
        os.unlink(tmp)
    print("SELF-TEST", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description="JARVIS 视觉基线像素对照")
    ap.add_argument("base_dir", nargs="?")
    ap.add_argument("new_dir", nargs="?")
    ap.add_argument("--threshold", type=float, default=0.001)
    ap.add_argument("--delta", type=int, default=8)
    ap.add_argument("--self-test", metavar="PNG")
    args = ap.parse_args()
    if args.self_test:
        return self_test(args.self_test)
    if not args.base_dir or not args.new_dir:
        ap.error("需要 <基线截图目录> <新截图目录>，或 --self-test <PNG>")
    return compare_dirs(args.base_dir, args.new_dir, args.threshold, args.delta)


if __name__ == "__main__":
    sys.exit(main())
