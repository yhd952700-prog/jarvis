#!/usr/bin/env python3
"""JARVIS 工作台前端常驻门唯一权威（fe-suggest-d 分片A，2026-12-19）。

两道门，fail-closed，超限/缺失/未登记一律非零退出：
1. 性能预算门 `budget`：首屏体积（raw+gzip）、islands bundle、作者源、
   内嵌图片（总量/单张/张数）、字体（@font-face/外链字体，系统字体栈）、
   外链脚本样式、PWA 图标、entry 静态 import 上限（新 island 超限须改
   动态 import 懒加载分片）、懒加载分片（出货 ui2-clean/assets/*.js 单片
   与总量）、非懒加载 <img> 上限。预算唯一来源
   frontend/gates/perf-budget.json，调预算须同提交登记原因。
2. 视觉回归常驻门 `visual`：Playwright（仓内唯一浏览器栈，deploy-closure
   extra 声明）桌面 1440x900 / 手机 390x844 同场景截图，与
   frontend/gates/visual-baseline/ 基线逐像素对比（Pillow，口径承
   docs/visual-baseline-20261219.md §7：通道差 >8 计变化，单张变化占比
   >0.1% FAIL；缺失/多余/尺寸不一致 FAIL）。基线文件 sha256 必须与
   manifest.json 登记一致——未登记的基线改动直接 FAIL。更新基线只能
   `visual --update-baseline --reason <原因>`，自动追加 REGISTER.md 登记
   （日期/原因/HEAD/文件哈希），无 reason 拒绝执行。

旧散落检查 docs/visual-baseline-diff.py 已并入本文件并删除，不留第二套
像素对比。用法：
  python3 scripts/frontend_gates.py budget
  python3 scripts/frontend_gates.py visual [--shots-dir DIR]
  python3 scripts/frontend_gates.py visual --update-baseline --reason "..."
  python3 scripts/frontend_gates.py self-test
浏览器二进制：默认 Playwright 自带 chromium；$JARVIS_BROWSER_BINARY 可指定。
"""
import argparse
import base64
import datetime
import gzip
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUDGET_PATH = ROOT / "frontend/gates/perf-budget.json"
BASELINE_DIR = ROOT / "frontend/gates/visual-baseline"
MANIFEST_PATH = BASELINE_DIR / "manifest.json"
REGISTER_PATH = BASELINE_DIR / "REGISTER.md"
INDEX_HTML = ROOT / "ui2-clean/index.html"
ENTRY_TS = ROOT / "frontend/src/workbench/entry.ts"
ISLANDS_START = "/*__JARVIS_ISLANDS_START__*/"
ISLANDS_END = "/*__JARVIS_ISLANDS_END__*/"


# ---------------------------------------------------------------- budget
def _gz(data: bytes) -> int:
    return len(gzip.compress(data, 9))


def measure_budget(root: Path = ROOT) -> dict:
    """实测全部预算项；缺文件/缺标记抛 ValueError（fail-closed）。"""
    index = root / "ui2-clean/index.html"
    if not index.exists():
        raise ValueError(f"首屏文件缺失: {index}")
    raw = index.read_bytes()
    html = raw.decode("utf-8", "replace")
    if ISLANDS_START not in html or ISLANDS_END not in html:
        raise ValueError("islands bundle 注入标记缺失，无法量 bundle（fail-closed）")
    a = html.index(ISLANDS_START)
    b = html.index(ISLANDS_END)
    bundle = html[a:b].encode()
    author = (html[:a] + html[b:]).encode()
    inline_sizes = []
    for m in re.finditer(r"data:image/[\w.+-]+;base64,([A-Za-z0-9+/=]+)", html):
        inline_sizes.append(len(base64.b64decode(m.group(1), validate=False)))
    entry = root / "frontend/src/workbench/entry.ts"
    if not entry.exists():
        raise ValueError(f"entry 缺失: {entry}")
    entry_src = entry.read_text(encoding="utf-8")
    # 真懒 chunk 由各 vite config 出货到 ui2-clean/assets/*.js；
    # 旧口径量构建中间目录 dist-islands（仓内不存在）恒为 0，
    # 预算从未真拦（frontend-gates-fix13）。缺失/空 fail-closed。
    assets = root / "ui2-clean/assets"
    lazy_sizes = [p.stat().st_size for p in sorted(assets.glob("*.js"))] \
        if assets.is_dir() else []
    if not lazy_sizes:
        raise ValueError(f"出货懒 chunk 缺失: {assets}（fail-closed）")
    icons = {}
    for name in ("icon-192.png", "icon-512.png"):
        p = root / "ui2-clean/icons" / name
        if not p.exists():
            raise ValueError(f"PWA 图标缺失: {p}")
        icons[name] = p.stat().st_size
    img_tags = re.findall(r"<img\b[^>]*>", html)
    non_lazy_img = sum(1 for t in img_tags
                       if 'loading="lazy"' not in t and "loading='lazy'" not in t)
    return {
        "first_screen_html_raw_bytes": len(raw),
        "first_screen_html_gzip_bytes": _gz(raw),
        "islands_bundle_raw_bytes": len(bundle),
        "islands_bundle_gzip_bytes": _gz(bundle),
        "author_source_raw_bytes": len(author),
        "inline_images_total_decoded_bytes": sum(inline_sizes),
        "inline_image_max_decoded_bytes": max(inline_sizes, default=0),
        "inline_images_max_count": len(inline_sizes),
        "font_face_max_count": len(re.findall(r"@font-face", html)),
        "external_font_refs_max": len(re.findall(
            r"data:(?:font|application/font)|url\(\s*['\"]?https?://[^)]*\.(?:woff2?|ttf|otf)",
            html)),
        "external_script_or_style_refs_max": len(re.findall(
            r"<(?:script|link)\b[^>]*(?:src|href)=['\"]https?://", html)),
        "icon_192_max_bytes": icons["icon-192.png"],
        "icon_512_max_bytes": icons["icon-512.png"],
        "entry_static_imports_max": len(re.findall(r"^import ", entry_src, re.M)),
        "lazy_chunk_max_raw_bytes": max(lazy_sizes, default=0),
        "lazy_chunks_total_max_raw_bytes": sum(lazy_sizes),
        "non_lazy_img_max": non_lazy_img,
        "_lazy_chunk_count": len(lazy_sizes),
    }


def check_budget(root: Path = ROOT, budget: dict | None = None) -> list[str]:
    if budget is None:
        budget = json.loads((root / "frontend/gates/perf-budget.json")
                            .read_text(encoding="utf-8"))
    measured = measure_budget(root)
    failures = []
    for key, limit in budget.items():
        if key.startswith("$"):
            continue
        if key not in measured:
            failures.append(f"{key}: 预算项无实测口径（fail-closed，禁止无口径预算）")
            continue
        value = measured[key]
        status = "OK " if value <= limit else "FAIL"
        print(f"[{status}] {key}: 实测 {value} / 预算 {limit}")
        if value > limit:
            failures.append(f"{key} 超预算: {value} > {limit}")
    for key in measured:
        if not key.startswith("_") and key not in budget:
            failures.append(f"{key}: 实测项无预算上限（fail-closed，禁止删预算键绕过）")
    print(f"懒加载分片: {measured['_lazy_chunk_count']} 个"
          f"（出货 ui2-clean/assets/*.js；新重 island 须动态 import "
          f"分片或登记调预算）")
    return failures


def cmd_budget(_args) -> int:
    try:
        failures = check_budget()
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"性能预算门 FAIL（fail-closed）: {exc}")
        return 1
    if failures:
        print("性能预算门 FAIL，阻断合并:")
        for f in failures:
            print(" -", f)
        return 1
    print("性能预算门 PASS")
    return 0


# ---------------------------------------------------------------- visual
def diff_pair(base_path, new_path, delta):
    """像素对比（承 docs/visual-baseline-diff.py 口径，唯一实现在此）。

    返回 (变化像素占比, 平均绝对差, 尺寸是否一致)。"""
    from PIL import Image, ImageChops
    a = Image.open(base_path).convert("RGB")
    b = Image.open(new_path).convert("RGB")
    if a.size != b.size:
        return None, None, False
    diff = ImageChops.difference(a, b)
    lut = [0] * (delta + 1) + [255] * (255 - delta)
    mask = None
    for ch in diff.split():
        binary = ch.point(lut)
        mask = binary if mask is None else ImageChops.lighter(mask, binary)
    hist = mask.histogram()
    changed = hist[255] if len(hist) > 255 else 0
    total = a.size[0] * a.size[1]
    ratio = changed / total if total else 0.0
    dhist = diff.histogram()
    ssum = sum(v * dhist[band * 256 + v] for band in range(3) for v in range(256))
    mean_abs = ssum / (total * 3) if total else 0.0
    return ratio, mean_abs, True


def load_manifest() -> dict:
    if not MANIFEST_PATH.exists():
        raise ValueError(f"视觉基线 manifest 缺失: {MANIFEST_PATH}（fail-closed）")
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def verify_baseline_registered(manifest: dict) -> list[str]:
    """基线文件哈希必须与 manifest 登记一致，未登记改动 FAIL。"""
    failures = []
    registered = manifest.get("files", {})
    on_disk = {p.name for p in BASELINE_DIR.glob("*.png")}
    for name in sorted(set(registered) | on_disk):
        if name not in registered:
            failures.append(f"{name}: 基线文件未登记（须 --update-baseline --reason 登记）")
            continue
        path = BASELINE_DIR / name
        if not path.exists():
            failures.append(f"{name}: 已登记基线文件缺失")
            continue
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != registered[name]:
            failures.append(f"{name}: 基线哈希与登记不一致（未登记改动，阻断）")
    return failures


def capture_scenes(manifest: dict, out_dir: Path) -> list[str]:
    """Playwright 双端截图；pageerror 即失败。返回失败清单。"""
    from playwright.sync_api import sync_playwright
    out_dir.mkdir(parents=True, exist_ok=True)
    url = INDEX_HTML.resolve().as_uri()
    failures = []
    launch_kw = {"args": ["--no-sandbox", "--no-crashpad"]}
    binary = os.environ.get("JARVIS_BROWSER_BINARY")
    if binary:
        launch_kw["executable_path"] = binary
    with sync_playwright() as pw:
        browser = pw.chromium.launch(**launch_kw)
        for scene in manifest["scenes"]:
            page = browser.new_page(
                viewport={"width": scene["width"], "height": scene["height"]},
                reduced_motion="reduce")
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(url)
            page.wait_for_timeout(1200)
            click_text = scene.get("click_text")
            if click_text:
                clicked = page.evaluate(
                    """(txt) => { const els=[...document.querySelectorAll(
                        'button,a,[role=button]')].filter(e =>
                        e.offsetParent !== null &&
                        (e.innerText||'').includes(txt));
                      if (!els.length) return false; els[0].click(); return true; }""",
                    click_text)
                if not clicked:
                    failures.append(f"{scene['name']}: 未找到含「{click_text}」的可点元素")
                # 弹窗入场/聚焦滚动须定格再拍（手机创建实测 800ms 时底部
                # 吉祥物行位置漂移，变化占比 0.0078 假阳性）。
                page.wait_for_timeout(2200)
            page.screenshot(path=str(out_dir / f"{scene['name']}.png"),
                            animations="disabled")
            if errors:
                failures.append(f"{scene['name']}: pageerror {errors[:3]}")
            page.close()
        browser.close()
    return failures


def compare_to_baseline(manifest: dict, shots_dir: Path) -> list[str]:
    threshold = manifest.get("threshold", 0.001)
    delta = manifest.get("delta", 8)
    failures = []
    expected = {f"{s['name']}.png" for s in manifest["scenes"]}
    actual = {p.name for p in shots_dir.glob("*.png")}
    for name in sorted(expected | actual):
        if name not in actual:
            failures.append(f"{name}: 截图缺失")
            continue
        if name not in expected:
            failures.append(f"{name}: 多余截图（基线无此场景）")
            continue
        ratio, mean_abs, same = diff_pair(BASELINE_DIR / name, shots_dir / name, delta)
        if not same:
            failures.append(f"{name}: 尺寸与基线不一致")
            continue
        verdict = "PASS" if ratio <= threshold else "FAIL 新增视觉差异"
        print(f"[{verdict}] {name}: 变化占比 {ratio:.6f} 平均差 {mean_abs:.3f}"
              f"（阈值 {threshold}）")
        if ratio > threshold:
            failures.append(
                f"{name}: 变化占比 {ratio:.6f} > {threshold}，阻断合并；"
                "确属批准的形态变更须 --update-baseline --reason 登记更新")
    return failures


def update_baseline(manifest: dict, reason: str) -> int:
    failures = capture_scenes(manifest, BASELINE_DIR)
    if failures:
        print("基线更新 FAIL（截图失败，不登记）:")
        for f in failures:
            print(" -", f)
        return 1
    files = {}
    for scene in manifest["scenes"]:
        name = f"{scene['name']}.png"
        files[name] = hashlib.sha256((BASELINE_DIR / name).read_bytes()).hexdigest()
    manifest["files"] = files
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                             encoding="utf-8")
    try:
        head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                              capture_output=True, text=True, timeout=10).stdout.strip()
    except OSError:
        head = "unknown"
    today = datetime.date.today().isoformat()
    entry = (f"- {today} HEAD {head} 原因：{reason}；文件："
             + ", ".join(f"{n} sha256:{h[:12]}" for n, h in sorted(files.items())) + "\n")
    if not REGISTER_PATH.exists():
        REGISTER_PATH.write_text(
            "# 视觉基线更新登记\n\n基线只能经 "
            "`python3 scripts/frontend_gates.py visual --update-baseline --reason <原因>` "
            "更新并在此登记；未登记改动被门阻断。\n\n", encoding="utf-8")
    with REGISTER_PATH.open("a", encoding="utf-8") as fh:
        fh.write(entry)
    print("基线已更新并登记:", entry.strip())
    return 0


def cmd_visual(args) -> int:
    try:
        manifest = load_manifest()
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"视觉回归门 FAIL（fail-closed）: {exc}")
        return 1
    if args.update_baseline:
        if not args.reason:
            print("拒绝更新基线：必须 --reason 登记原因（显式登记，fail-closed）")
            return 2
        return update_baseline(manifest, args.reason)
    failures = verify_baseline_registered(manifest)
    if failures:
        print("视觉回归门 FAIL（基线登记核查）:")
        for f in failures:
            print(" -", f)
        return 1
    shots_dir = Path(args.shots_dir) if args.shots_dir else Path(
        tempfile.mkdtemp(prefix="jarvis-visual-gate-"))
    failures = capture_scenes(manifest, shots_dir)
    failures += compare_to_baseline(manifest, shots_dir)
    print(f"截图目录: {shots_dir}")
    if failures:
        print("视觉回归门 FAIL，阻断合并:")
        for f in failures:
            print(" -", f)
        return 1
    print("视觉回归门 PASS")
    return 0


def cmd_self_test(_args) -> int:
    from PIL import Image
    with tempfile.TemporaryDirectory() as td:
        base = Path(td) / "base.png"
        Image.new("RGB", (64, 64), (200, 200, 200)).save(base)
        ratio, mean_abs, same = diff_pair(base, base, 8)
        ok = same and ratio == 0.0 and mean_abs == 0.0
        img = Image.open(base).convert("RGB")
        for y in range(32):
            for x in range(32):
                img.putpixel((x, y), (0, 0, 0))
        perturbed = Path(td) / "perturbed.png"
        img.save(perturbed)
        ratio2, _m, same2 = diff_pair(base, perturbed, 8)
        ok = ok and same2 and ratio2 > 0.001
        print(f"同图 diff={ratio} 扰动 diff={ratio2:.6f}")
    print("SELF-TEST", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser(description="JARVIS 前端常驻门（性能预算+视觉回归）")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("budget", help="性能预算门")
    vis = sub.add_parser("visual", help="视觉回归常驻门")
    vis.add_argument("--shots-dir", help="截图输出目录（默认临时目录）")
    vis.add_argument("--update-baseline", action="store_true",
                     help="更新基线（必须同时 --reason 登记）")
    vis.add_argument("--reason", help="基线更新原因（登记入 REGISTER.md）")
    sub.add_parser("self-test", help="像素对比自测")
    args = ap.parse_args()
    return {"budget": cmd_budget, "visual": cmd_visual,
            "self-test": cmd_self_test}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
