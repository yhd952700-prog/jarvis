#!/usr/bin/env python
"""三端界面可读性审计：对比度 + 运行时异常。

为什么需要它：HTTP 200 与 MIME 校验只能证明「文件被发出来了」。一个主题变量配错，
桌面端可能完好而网页版整页发白 —— 接口测试全绿也发现不了。本脚本用真实 Chromium
渲染三端 × 全部页面，逐条测文字的实际前景色 / 有效背景色，按 WCAG 判对比度。

判据（WCAG 2.1 AA）：
  正文   < 4.5  → 违规
  大字   < 3.0  → 违规   （大字 = ≥24px，或 ≥18.66px 且 bold≥700）

背景含渐变/图片时无法精确求解，这类样本单独归类为「近似」，只报告不判违规，
避免用估算值误伤。

审计双面：根入口 ui2 工作台（默认入口，用户实际界面，必查主面）+
/console/ 旧 console 全部 registry 页（零账号直达，local-session 回环
会话；连模型向导点「先跳过」；旧包在位才查，退役删除落定后只标注
跳过）。任一被查表面未真正渲染/页面未真正切换即覆盖失效、退出 1，
绝不按未登录/错表面继续跑出假覆盖（2026-12-18 CI 教训）。

用法（需要有一个可访问的已发布实例）：
  JARVIS_AUDIT_BASE=http://127.0.0.1:8099/ python scripts/ops/audit_console_readability.py
退出码 0 = 无违规；1 = 有违规或渲染异常；2 = 环境不可用（找不到浏览器 / 连不上服务）。
"""

from __future__ import annotations

import asyncio
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

try:
    import websockets
except ImportError:  # pragma: no cover
    print("缺少 websockets：pip install websockets", file=sys.stderr)
    raise SystemExit(2)

ROOT = Path(__file__).resolve().parents[2]
REGISTRY_TS = ROOT / "console-src" / "src" / "pages" / "registry.ts"

BASE = os.environ.get("JARVIS_AUDIT_BASE", "http://127.0.0.1:8099/")
if not BASE.endswith("/"):
    BASE += "/"
# 旧 console 自默认入口切 ui2 后住在 /console/（console_static.py 契约）；
# 审计双面：根入口 ui2 工作台 + /console/ 旧 console 32 页。
CONSOLE_BASE = os.environ.get("JARVIS_AUDIT_CONSOLE_BASE", BASE + "console/")
if not CONSOLE_BASE.endswith("/"):
    CONSOLE_BASE += "/"
PRINCIPAL = os.environ.get("JARVIS_AUDIT_PRINCIPAL", "ceo")
SECRET = os.environ.get("JARVIS_AUDIT_SECRET", "Boss-Console-Demo-2026")
CDP_PORT = int(os.environ.get("JARVIS_AUDIT_CDP_PORT", "9344"))
OUT = Path(os.environ.get("JARVIS_AUDIT_OUT", r"D:\WorkBuddyFiles\screenshots\audit"))
PROFILE = Path(os.environ.get("JARVIS_AUDIT_PROFILE", r"D:\cache\temp\cdp-audit-profile"))
# Chrome 启动日志统一落盘（CI 上 /tmp/audit-out，会被 failure 时上传），避免 stdout 被吞。
CHROME_LOG = OUT / "chrome.log"

MODES: list[tuple[str, int, int, int, bool]] = [
    ("desktop", 1440, 900, 1, False),
    ("web", 1100, 800, 1, False),
    ("mobile", 390, 844, 2, True),
]

seq = 0
EVENTS: list[dict] = []


def legacy_console_present(
    root: Path = ROOT, env: dict | None = None
) -> bool:
    """旧 console 是否在位（console 退役步1/8 删除落定后为否）。

    在位信号任一成立即照查旧包表面（残缺/未就绪仍 FAIL，不弱化）：
    仓库 console/ 或 CI 构建产物 console-next/ 有文件、
    JARVIS_CONSOLE_DIST 指向有文件的目录、或操作者显式给了
    JARVIS_AUDIT_CONSOLE_BASE（审远端旧包）。全缺席才标注跳过，
    ui2 必查主面不受影响。
    """
    environ = os.environ if env is None else env
    if "JARVIS_AUDIT_CONSOLE_BASE" in environ:
        return True
    candidates = [root / "console", root / "console-next"]
    dist = environ.get("JARVIS_CONSOLE_DIST")
    if dist:
        candidates.append(Path(dist))
    return any(
        candidate.is_dir() and any(p.is_file() for p in candidate.rglob("*"))
        for candidate in candidates
    )


# --------------------------------------------------------------------------- #
# 页面清单从 console-src 的 pages/registry.ts 解析，避免与前端分叉
# --------------------------------------------------------------------------- #
def page_keys() -> list[str]:
    if not REGISTRY_TS.exists():
        raise SystemExit(f"找不到 {REGISTRY_TS}")
    source = REGISTRY_TS.read_text(encoding="utf-8")
    keys = re.findall(r'id:\s*"([^"]+)"', source)
    seen: list[str] = []
    for key in keys:
        if key not in seen:
            seen.append(key)
    if not seen:
        raise SystemExit("registry.ts 里没有解析到任何页面 id —— 护栏本身失效，先修护栏")
    return seen


# --------------------------------------------------------------------------- #
# CDP 最小客户端
# --------------------------------------------------------------------------- #
async def pump(ws) -> None:
    try:
        async for raw in ws:
            EVENTS.append(json.loads(raw))
    except Exception:  # noqa: BLE001
        pass


async def cmd(ws, method, params=None, timeout=45.0):
    global seq
    seq += 1
    mid = seq
    await ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
    deadline = time.time() + timeout
    while time.time() < deadline:
        for event in list(EVENTS):
            if event.get("id") == mid:
                EVENTS.remove(event)
                if "error" in event:
                    raise RuntimeError(f"{method} -> {event['error']}")
                return event.get("result", {})
        await asyncio.sleep(0.04)
    raise TimeoutError(method)


async def evaluate(ws, expression):
    res = await cmd(ws, "Runtime.evaluate", {
        "expression": expression, "returnByValue": True, "awaitPromise": True})
    if "exceptionDetails" in res:
        detail = res["exceptionDetails"]
        raise RuntimeError(detail.get("exception", {}).get("description") or detail.get("text"))
    return res.get("result", {}).get("value")


async def shot(ws, path: Path) -> None:
    res = await cmd(ws, "Page.captureScreenshot", {"format": "png"})
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(base64.b64decode(res["data"]))


def drain_problems() -> list[str]:
    """取出并清空累计的运行时异常 / console.error。"""
    problems: list[str] = []
    for event in list(EVENTS):
        method = event.get("method")
        params = event.get("params") or {}
        if method == "Runtime.exceptionThrown":
            detail = params.get("exceptionDetails") or {}
            text = detail.get("exception", {}).get("description") or detail.get("text")
            problems.append(f"异常: {str(text).splitlines()[0][:200]}")
        elif method == "Runtime.consoleAPICalled" and params.get("type") in ("error", "assert"):
            args = params.get("args") or []
            text = " ".join(str(a.get("value", a.get("description", ""))) for a in args)
            problems.append(f"console.error: {text[:200]}")
    return problems


# --------------------------------------------------------------------------- #
# 页面内探针：用 canvas 解析任意 CSS 颜色，再逐层合成出有效背景
# --------------------------------------------------------------------------- #
PROBE = r"""
(() => {
  const cv = document.createElement('canvas');
  cv.width = 1; cv.height = 1;
  const cx = cv.getContext('2d', { willReadFrequently: true });
  const cache = new Map();
  const parseColor = (str) => {
    if (cache.has(str)) return cache.get(str);
    cx.clearRect(0, 0, 1, 1);
    cx.fillStyle = '#000';
    cx.fillStyle = str;                    // 非法值会被忽略，落到上一个值
    cx.fillRect(0, 0, 1, 1);
    const d = cx.getImageData(0, 0, 1, 1).data;
    const out = [d[0], d[1], d[2], d[3] / 255];
    cache.set(str, out);
    return out;
  };
  const over = (top, bottom) => [                 // top 叠在 bottom 上
    top[0] * top[3] + bottom[0] * (1 - top[3]),
    top[1] * top[3] + bottom[1] * (1 - top[3]),
    top[2] * top[3] + bottom[2] * (1 - top[3]),
    1,
  ];
  const lum = (rgb) => {
    const f = (c) => { c /= 255; return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); };
    return 0.2126 * f(rgb[0]) + 0.7152 * f(rgb[1]) + 0.0722 * f(rgb[2]);
  };
  const ratio = (a, b) => {
    const l1 = lum(a), l2 = lum(b);
    return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
  };
  // 注（Step2-Early E1，2026-12-09 本地实跑发现）：console-src 从不给
  // <html> 写 data-theme/data-mode（主题只切 body 的 jf-on class，
  // 见 src/api.ts setTheme），dataset.theme 恒为 undefined，JSON 会丢掉
  // 该键，run() 的 data["theme"] 即 KeyError —— 脚本按原样一次也跑不完。
  // 此处按同一规则推导：jf-on 在即 future，否则 classic；mode 无对应
  // 的 DOM 事实时保留 null（键仍在，不再丢键）。
  const theme = document.documentElement.dataset.theme || (document.body.classList.contains('jf-on') ? 'future' : 'classic');
  const fallback = theme === 'light' ? [255, 255, 255, 1] : [5, 9, 18, 1];

  const effectiveBg = (el) => {
    const layers = [];
    let approx = false;
    let node = el;
    while (node && node.nodeType === 1) {
      const cs = getComputedStyle(node);
      if (cs.backgroundImage && cs.backgroundImage !== 'none') approx = true;
      const c = parseColor(cs.backgroundColor);
      if (c[3] > 0.001) layers.push(c);
      if (c[3] >= 0.999) break;
      node = node.parentElement;
    }
    let bg = fallback;
    if (!layers.length) approx = true;
    for (let i = layers.length - 1; i >= 0; i -= 1) bg = over(layers[i], bg);
    return { bg, approx };
  };

  const label = (el) => {
    const parts = [];
    let node = el;
    for (let i = 0; i < 4 && node && node.nodeType === 1; i += 1) {
      let s = node.tagName.toLowerCase();
      if (node.id) s += '#' + node.id;
      else if (node.classList.length) s = '.' + [...node.classList].slice(0, 2).join('.');
      parts.unshift(s);
      node = node.parentElement;
    }
    return parts.join(' > ');
  };

  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const seen = new Set();
  const samples = [];
  let node;
  while ((node = walker.nextNode())) {
    const text = (node.nodeValue || '').trim();
    if (!text) continue;
    const el = node.parentElement;
    if (!el || seen.has(el)) continue;
    seen.add(el);
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || Number(cs.opacity) < 0.5) continue;
    const r = el.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) continue;
    if (r.bottom < 0 || r.top > 24000) continue;
    const fontSize = parseFloat(cs.fontSize);
    if (!(fontSize >= 8)) continue;
    if (el.closest('.os-chart, svg')) continue;              // 图表内文字由 SVG 另管
    const fg = parseColor(cs.color);
    if (fg[3] < 0.5) continue;
    const { bg, approx } = effectiveBg(el);
    samples.push({
      path: label(el),
      text: text.slice(0, 30),
      fg: [Math.round(fg[0]), Math.round(fg[1]), Math.round(fg[2])],
      bg: [Math.round(bg[0]), Math.round(bg[1]), Math.round(bg[2])],
      fontSize, fontWeight: Number(cs.fontWeight) || 400,
      contrast: Math.round(ratio(fg, bg) * 1000) / 1000,
      approx,
      scrollY: Math.round(window.scrollY),
      pageY: Math.round(r.top + window.scrollY),
    });
  }
  return {
    mode: document.documentElement.dataset.mode || null,
    theme,
    page: (location.hash.match(/#\/p\/([A-Za-z0-9-]+)/) || [null, 'workbench'])[1],
    samples,
  };
})()
"""


def classify(sample: dict) -> str:
    """返回 '' 表示合格，否则返回违规原因。"""
    size = sample["fontSize"]
    bold = sample["fontWeight"] >= 700
    large = size >= 24 or (size >= 18.66 and bold)
    need = 3.0 if large else 4.5
    if sample["approx"]:
        return ""                      # 背景不确定，不判违规
    return f"对比度 {sample['contrast']} < {need}（{'大字' if large else '正文'}）" \
        if sample["contrast"] < need else ""


STATE = r"""
(() => {
  const main = document.querySelector('main#wb-main');
  const pageEl = document.querySelector('[data-page]');
  const headingEl = main ? main.querySelector('h1, h2') : document.querySelector('h1, h2');
  return {
    login: !!document.querySelector('#login-principal'),
    wizard: !!document.querySelector('.wb-wizard'),
    skeleton: !!document.querySelector('.wb-skeleton'),
    missing: !!document.querySelector('.wb-page-missing'),
    main: !!main,
    ui2: !!document.querySelector('.app > aside#side, .app .stream'),
    workbench: !!document.querySelector('.wb-shell .wb-composer'),
    hash: location.hash,
    dataPage: pageEl ? pageEl.getAttribute('data-page') : null,
    heading: headingEl ? headingEl.textContent.trim().slice(0, 60) : '',
    title: document.title,
    textHead: (document.body ? document.body.innerText : '').trim().slice(0, 200),
  };
})()
"""

WIZARD_CLICK = r"""
(() => {
  const btns = [...document.querySelectorAll('.wb-wizard button')];
  const b = btns.find(x => x.textContent.includes('先跳过'))
    || btns.find(x => x.textContent.includes('完成'));
  if (b) b.click();
  return !!b;
})()
"""


async def page_state(ws) -> dict:
    return await evaluate(ws, STATE)


async def wait_state(ws, predicate, timeout_s: float) -> dict:
    """轮询页面状态直到 predicate(state) 为真或超时；返回最后状态。"""
    deadline = time.time() + timeout_s
    state = await page_state(ws)
    while not predicate(state) and time.time() < deadline:
        await asyncio.sleep(0.5)
        state = await page_state(ws)
    return state


async def boot_ui2(ws) -> str | None:
    """定位 ui2 工作台（根入口优先，JARVIS_DEFAULT_ENTRY=console 时 /ui2/）。

    找不到 .app 壳即返回 None —— 调用方 fail-closed，绝不把别的表面
    当 ui2 审（2026-12-18 CI 教训：根入口切 ui2 后旧脚本把同一欢迎页
    按 32 个 console 页名重复审了 96 次，覆盖是假的）。
    """
    for candidate in (BASE, BASE + "ui2/"):
        await cmd(ws, "Page.navigate", {"url": candidate})
        state = await wait_state(ws, lambda s: s["ui2"], 15.0)
        if state["ui2"]:
            return candidate
    return None


async def boot_console(ws) -> tuple[bool, str]:
    """打开旧 console（/console/）并等它真正就绪。

    零账号口径（2026-12-15）：无登录屏，打开即静默 local-session；
    未配模型时有一屏连模型向导（.wb-wizard），点「先跳过」进控制台。
    若部署仍是旧登录形态，见到 #login-principal 才用种子凭据登录。
    超时未就绪返回 (False, 状态摘要)，调用方 fail-closed 退出，
    不再「未登录将按未登录渲染审计」继续跑出假覆盖。
    """
    await cmd(ws, "Page.navigate", {"url": CONSOLE_BASE})
    deadline = time.time() + 60.0
    login_submitted = False
    state = await page_state(ws)
    while time.time() < deadline:
        if state["main"] and not state["skeleton"] and not state["wizard"]:
            return True, "ready"
        if state["login"] and not login_submitted:
            await evaluate(ws, LOGIN % (json.dumps(PRINCIPAL), json.dumps(SECRET)))
            login_submitted = True
        elif state["wizard"]:
            if not await evaluate(ws, WIZARD_CLICK):
                # 向导在但无跳过/完成按钮 = 错误屏（如非回环 local-session
                # 被拒的「还没打开贾维斯」），继续等也不会好，直接报。
                return False, f"wizard 无可点按钮: {state['textHead']!r}"
        await asyncio.sleep(1.0)
        state = await page_state(ws)
    return False, (
        f"60s 未就绪 login={state['login']} wizard={state['wizard']} "
        f"main={state['main']} skeleton={state['skeleton']} "
        f"title={state['title']!r} text={state['textHead']!r}"
    )


async def run() -> int:
    legacy = legacy_console_present()
    keys = page_keys() if legacy else []
    browser = find_chromium()
    if not browser:
        print("找不到 Chromium/Chrome。设 JARVIS_AUDIT_BROWSER 或安装 playwright chromium。", file=sys.stderr)
        return 2
    if not reachable(BASE):
        print(f"服务不可达：{BASE}", file=sys.stderr)
        return 2
    OUT.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(PROFILE, ignore_errors=True)
    PROFILE.mkdir(parents=True, exist_ok=True)

    print(f"审计目标 {BASE}（ui2 根入口必查 + 旧 console {CONSOLE_BASE}）")
    if legacy:
        print(f"页面清单（自 registry.ts 解析，{len(keys)} 页）：{' '.join(keys)}")
    else:
        print("旧 console 不在位（退役删除已落定）：表面二标注跳过，只审 ui2")
    print(f"形态：{'、'.join(m[0] for m in MODES)}")

    chrome_args = [
        str(browser), "--headless=new", f"--remote-debugging-port={CDP_PORT}",
        f"--user-data-dir={PROFILE}", "--no-first-run", "--no-default-browser-check",
        "--disable-extensions", "--disable-background-networking",
        "--hide-scrollbars", "--force-device-scale-factor=1",
        # 加固：runner 的 /dev/shm 通常很小，headless 审计也不需要 GPU —— 两项均安全。
        "--disable-dev-shm-usage", "--disable-gpu",
    ]
    # 仅在 CI runner（用户命名空间 / AppArmor 受限）上显式解除沙箱；本地默认保留沙箱。
    if os.environ.get("JARVIS_AUDIT_NO_SANDBOX") == "1":
        chrome_args.append("--no-sandbox")
    chrome_args.append("about:blank")
    # Chrome stdout/stderr 落盘而非丢弃：连不上 CDP 时可读日志诊断（见 report_cdp_failure）。
    CHROME_LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(CHROME_LOG, "w", encoding="utf-8", errors="replace") as _clog:
        chrome = subprocess.Popen(chrome_args, stdout=_clog, stderr=subprocess.STDOUT)
    violations: list[tuple[str, str, dict]] = []
    runtime: list[tuple[str, str, str]] = []
    coverage = 0
    try:
        ws_url = await wait_for_target(chrome, CHROME_LOG)
        if not ws_url:
            report_cdp_failure(chrome, CHROME_LOG)
            return 2
        async with websockets.connect(ws_url, max_size=256 * 1024 * 1024) as ws:
            asyncio.create_task(pump(ws))
            await cmd(ws, "Page.enable")
            await cmd(ws, "Runtime.enable")

            async def audit_one(mode: str, label: str) -> None:
                """对当前已就绪页面跑探针并记账（低对比/运行时/覆盖）。"""
                nonlocal coverage
                await evaluate(ws, "window.dispatchEvent(new Event('resize'))")
                await asyncio.sleep(0.5)
                data = await evaluate(ws, PROBE)
                problems = drain_problems()
                for message in problems:
                    runtime.append((mode, label, message))
                if not data["samples"]:
                    # 零样本 = 这一页根本没审到，按覆盖失效记，不许静默 PASS。
                    runtime.append((mode, label, "覆盖失效：文本样本为 0"))
                    problems = problems + ["样本为 0"]
                bad = [s for s in data["samples"] if classify(s)]
                coverage += len(data["samples"])
                approx = sum(1 for s in data["samples"] if s["approx"])
                flag = "OK" if not bad else f"{len(bad)} 处低对比"
                print(f"  [{'PASS' if not bad and not problems else 'FAIL'}] "
                      f"{mode}/{label:<11} [{data['theme']:<5}] 样本 {len(data['samples']):>3}"
                      f"（近似背景 {approx:>2}）  {flag}"
                      + (f"  运行时问题 {len(problems)}" if problems else ""))
                for s in bad:
                    violations.append((f"{mode}/{label}", classify(s), s))
                if bad or problems:
                    await shot(ws, OUT / f"{mode}-{label}.png")

            for mode, w, h, dpr, mobile in MODES:
                await cmd(ws, "Emulation.setDeviceMetricsOverride", {
                    "width": w, "height": h, "deviceScaleFactor": dpr, "mobile": mobile})
                print(f"\n===== {mode}  {w}x{h} @{dpr}x")

                # 表面一：ui2 工作台（默认根入口，用户实际看到的界面）。
                ui2_url = await boot_ui2(ws)
                if ui2_url is None:
                    runtime.append((mode, "ui2", "覆盖失效：根入口与 /ui2/ 均未渲染 ui2 工作台（.app 缺失）"))
                    print(f"  [FAIL] {mode}/ui2         覆盖失效：ui2 工作台未渲染")
                else:
                    await asyncio.sleep(1.5)
                    await audit_one(mode, "ui2")

                # 表面二：旧 console 32 页（/console/，零账号直达）。
                # 旧包缺席（退役删除落定）只标注跳过；在位照查，
                # 未就绪仍覆盖失效 FAIL，不因 ui2 齐全放行。
                if not legacy:
                    print(f"  [SKIP] {mode}/console     旧 console 不在位，跳过")
                    continue
                ok, detail = await boot_console(ws)
                if not ok:
                    runtime.append((mode, "console", f"覆盖失效：旧 console 未就绪（{detail}）"))
                    print(f"  [FAIL] {mode}/console     覆盖失效：{detail}")
                    continue
                # 清掉手动覆盖，保证审计的是各形态的默认主题
                await evaluate(ws, "localStorage.removeItem('jarvis.mode'); localStorage.removeItem('jarvis.theme')")
                prev_heading = None
                for key in keys:
                    await evaluate(ws, f"location.hash = '#/p/{key}'")
                    # 身份校验：hash 到位 + 主区就绪 + 非骨架/非缺失页 +
                    # data-page 或标题证明真的切到了这一页。切不过去即
                    # 覆盖失效记 FAIL，绝不拿上一页的样本冒充这一页。

                    def _arrived(s, key=key, prev=prev_heading):
                        if s["hash"] != f"#/p/{key}" or not s["main"]:
                            return False
                        if s["skeleton"] or s["missing"] or s["wizard"]:
                            return False
                        if key == "workbench":
                            # 工作台无 data-page/h1，以聊天壳+输入区为身份。
                            return s["workbench"]
                        if s["dataPage"] and s["dataPage"].lower() == key.lower():
                            return True
                        return bool(s["heading"]) and s["heading"] != prev
                    state = await wait_state(ws, _arrived, 20.0)
                    if not _arrived(state):
                        msg = (f"覆盖失效：页面未切换到 {key}（hash={state['hash']!r} "
                               f"dataPage={state['dataPage']!r} heading={state['heading']!r} "
                               f"skeleton={state['skeleton']} missing={state['missing']}）")
                        runtime.append((mode, key, msg))
                        print(f"  [FAIL] {mode}/{key:<11} {msg}")
                        await shot(ws, OUT / f"{mode}-{key}.png")
                        continue
                    prev_heading = state["heading"] or prev_heading
                    await asyncio.sleep(1.2)
                    await audit_one(mode, key)
    finally:
        # 若 Chrome 已自行退出（如沙箱受限），不要再 terminate，避免 ProcessLookupError。
        if chrome.poll() is None:
            chrome.terminate()
            try:
                chrome.wait(timeout=10)
            except subprocess.TimeoutExpired:
                chrome.kill()
        shutil.rmtree(PROFILE, ignore_errors=True)

    print("\n" + "=" * 74)
    print(f"覆盖文本样本 {coverage} 条；低对比违规 {len(violations)} 处；运行时问题 {len(runtime)} 条")
    if violations:
        print(f"\n低对比明细（按 前景×背景 聚类，共 {len(violations)} 处）：")
        agg: dict[tuple, dict] = {}
        for where, why, s in violations:
            key = (tuple(s["fg"]), tuple(s["bg"]))
            a = agg.setdefault(key, {"n": 0, "sizes": set(), "where": set(), "samples": []})
            a["n"] += 1
            a["sizes"].add(f"{s['fontSize']:.0f}px/{s['fontWeight']}")
            a["where"].add(where)
            if len(a["samples"]) < 4:
                a["samples"].append((s["text"], s["path"]))
        for (fg, bg), a in sorted(agg.items(), key=lambda kv: kv[1]["n"], reverse=True):
            print(f"  前景 rgb{fg} 背景 rgb{bg}  次数 {a['n']}  字号 {sorted(a['sizes'])}")
            for txt, p in a["samples"]:
                print(f"      {txt!r}  {p}")
    if runtime:
        print("\n运行时问题：")
        for mode, key, message in runtime[:30]:
            print(f"  {mode}/{key}: {message}")
    print("=" * 74)
    return 1 if (violations or runtime) else 0

LOGIN = """
(() => {
  const set = (el, v) => {
    const d = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value');
    d.set.call(el, v);
    el.dispatchEvent(new Event('input', { bubbles: true }));
  };
  const p = document.querySelector('#login-principal');
  const s = document.querySelector('#login-password');
  if (!p || !s) return 'inputs-missing';
  set(p, %s); set(s, %s);
  const btn = document.querySelector('.os-login-card button.wb-primary-btn');
  if (btn) btn.click();
  return 'submitted';
})()
"""


def find_chromium() -> Path | None:
    override = os.environ.get("JARVIS_AUDIT_BROWSER")
    if override and Path(override).exists():
        return Path(override)
    local = os.environ.get("LOCALAPPDATA")
    if local:
        base = Path(local) / "ms-playwright"
        if base.exists():
            for pattern in ("chromium-*/chrome-win64/chrome.exe",
                            "chromium_headless_shell-*/chrome-win64/headless_shell.exe"):
                hits = sorted(base.glob(pattern))
                if hits:
                    return hits[-1]
    for candidate in (r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                      r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                      "/usr/bin/chromium", "/usr/bin/google-chrome"):
        if Path(candidate).exists():
            return Path(candidate)
    # Linux: Playwright-installed Chromium (Chrome for Testing lives under
    # chrome-linux64/; older builds under chrome-linux/). Covers CI/loopback
    # runs where JARVIS_AUDIT_BROWSER is not supplied.
    base = Path.home() / ".cache" / "ms-playwright"
    if base.exists():
        for pattern in ("chromium-*/chrome-linux64/chrome",
                        "chromium-*/chrome-linux/chrome",
                        "chromium_headless_shell-*/chrome-headless-shell-linux64/headless_shell"):
            hits = sorted(base.glob(pattern))
            if hits:
                return hits[-1]
    return None


def reachable(url: str) -> bool:
    # 注（Step2-Early E1，2026-12-09 本地实跑）：1.5 核共享主机高负载时
    # /v1/health 一次可达约 9 秒（P99 告警曾报 22.9 秒），原 4 秒超时会把
    # 活服务误判为不可达；放宽到 30 秒，只影响存活探针，不影响审计判定。
    try:
        with urllib.request.urlopen(url.rstrip("/") + "/v1/health", timeout=30) as r:
            return r.status < 500
    except Exception:  # noqa: BLE001
        return False


def report_cdp_failure(chrome, log_path):
    """CDP 连不上时打印诊断：进程是否已退出、退出码，以及 Chrome 输出尾部（约 40 行）。"""
    print(f"无法连接 CDP（http://127.0.0.1:{CDP_PORT}/json/list）", file=sys.stderr)
    rc = chrome.poll() if chrome is not None else None
    if rc is not None:
        print(f"Chrome 进程已退出，退出码 {rc}（无需等待完整超时，立刻失败）", file=sys.stderr)
    else:
        print("Chrome 进程仍在运行，但 /json/list 无响应", file=sys.stderr)
    log = Path(log_path) if log_path else None
    if log and log.exists():
        try:
            lines = log.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            lines = []
        shown = lines[-40:]
        print(f"--- Chrome 输出尾部（显示 {len(shown)}/{len(lines)} 行，落盘于 {log}）---",
              file=sys.stderr)
        for line in shown:
            print(line, file=sys.stderr)
    else:
        print("（未找到 Chrome 日志文件，无法进一步诊断）", file=sys.stderr)


async def wait_for_target(chrome=None, log_path=None):
    deadline = time.time() + 40
    while time.time() < deadline:
        # Chrome 已在等待期间退出：无需白等满超时，立即让上层诊断退出码。
        if chrome is not None and chrome.poll() is not None:
            return None
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{CDP_PORT}/json/list", timeout=2) as r:
                targets = json.load(r)
            for target in targets:
                if target.get("type") == "page":
                    return target["webSocketDebuggerUrl"]
        except Exception:  # noqa: BLE001
            await asyncio.sleep(0.3)
    return None


if __name__ == "__main__":
    raise SystemExit(asyncio.run(run()))
