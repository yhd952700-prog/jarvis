"""六个页面存在性检查（只在测试目录实例上跑）。

为什么要单独写这一支：仓库现有的 ``scripts/acceptance/a11y_console_acceptance.py``
用 ``root / acceptance-pass`` 这套 dev 夹具登录，并且只读仓库、不在本轮文件域；
自升级测试目录装出来的实例，管理员是冒烟脚本新建的 ``jarvis-smoke``。这里用
Playwright 走同一套登录选择器（``#os-principal`` / ``#os-secret``），只验证
「登录后六个页面都在、点得进、点完不白屏」，不重复做无障碍专项。

退出码沿用全局三态：

* ``0`` PASS：六个页面全部可点且主区仍渲染；
* ``1`` 有差异：缺页 / 点击后白屏；
* ``2`` 参数或环境不具备（未安装 playwright、浏览器起不来）——不是通过。
"""

from __future__ import annotations
from src.common.cli_value import argv_or_raise

import argparse
import os

#: 与 ``scripts/acceptance/a11y_console_acceptance.py`` 保持同一份侧栏文案。
PAGES = ["总览", "贾维斯", "我的员工", "目标与任务", "工作区文件", "系统设置"]

NAV_SELECTOR = ".os-nav-item, .os-bottom-item"
LOGIN_TIMEOUT = 60_000


def _launch(playwright):  # noqa: ANN001 - playwright 类型不便在此处导入
    for kwargs in ({"channel": "msedge"}, {}):
        try:
            return playwright.chromium.launch(headless=True, **kwargs)
        except Exception:  # noqa: BLE001 - 换下一个浏览器再试
            continue
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="六个页面存在性检查")
    parser.add_argument("--base", required=True, help="例如 http://127.0.0.1:18080/")
    parser.add_argument("--principal", default="jarvis-smoke")
    parser.add_argument("--password-env", default="JARVIS_PAGES_PASSWORD")
    args = parser.parse_args(argv_or_raise(argv))

    # playwright-check: the smoke password is filled into the base
    # page, so the base must be a loopback test instance and the
    # password may only come from its dedicated env var; an
    # arbitrary base/env name exfiltrated any environment secret.
    from src.common.browser_value import (
        label_or_none, locator_count_or_none, pages_base_or_none,
        pages_password_env_or_none)

    base = pages_base_or_none(args.base)
    if base is None:
        print("[SKIP] 参数不具备：--base 只认本机回环 http/https 实例")
        return 2
    if pages_password_env_or_none(args.password_env) is None:
        print("[SKIP] 参数不具备：--password-env 只认 JARVIS_PAGES_PASSWORD")
        return 2
    principal = label_or_none(args.principal, 128)
    if not principal or principal.strip() != principal:
        print("[SKIP] 参数不具备：--principal 不合法")
        return 2
    password = os.environ.get(args.password_env, "")
    if not password:
        print(f"[SKIP] 环境不具备：环境变量 {args.password_env} 为空")
        return 2

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("[SKIP] 环境不具备：未安装 playwright")
        return 2

    with sync_playwright() as playwright:
        browser = _launch(playwright)
        if browser is None or not callable(
                getattr(browser, "new_page", None)):
            print("[SKIP] 环境不具备：Edge / Chromium 都起不来")
            return 2
        try:
            try:
                page = browser.new_page(
                    viewport={"width": 1440, "height": 900})
                page.goto(base, wait_until="domcontentloaded",
                          timeout=LOGIN_TIMEOUT)
                page.wait_for_selector(
                    "#os-secret", state="visible", timeout=LOGIN_TIMEOUT)
                tab = page.locator("#os-login-tab-login")
                tab_count = locator_count_or_none(tab.count())
                if tab_count is None:
                    print("[SKIP] 环境不具备：登录页形状不合格")
                    return 2
                if tab_count and tab.first.get_attribute(
                        "aria-selected") != "true":
                    tab.first.click()
                    page.wait_for_selector(
                        "#os-secret", state="visible", timeout=10_000)
                page.fill("#os-principal", principal)
                page.fill("#os-secret", password)
                page.locator('button[type="submit"]').first.click()
                page.wait_for_selector(
                    ".os-app", state="visible", timeout=LOGIN_TIMEOUT)
                page.wait_for_selector(
                    NAV_SELECTOR, state="visible", timeout=LOGIN_TIMEOUT)
                page.wait_for_timeout(400)
            except Exception as exc:  # noqa: BLE001 - neutral, no echo
                print(f"[SKIP] 环境不具备：实例未就绪（{type(exc).__name__}）")
                return 2

            missing: list[str] = []
            blank: list[str] = []
            for label in PAGES:
                try:
                    item = page.locator(NAV_SELECTOR).filter(
                        has_text=label)
                    count = locator_count_or_none(item.count())
                    if count is None:
                        blank.append(label)
                        continue
                    if count == 0:
                        missing.append(label)
                        continue
                    item.first.click()
                    page.wait_for_timeout(250)
                    app_count = locator_count_or_none(
                        page.locator(".os-app").count())
                    if not app_count:
                        blank.append(label)
                except Exception:  # noqa: BLE001 - page failed, neutral
                    blank.append(label)
            if missing or blank:
                if missing:
                    print(f"[FAIL] 缺页：{'、'.join(missing)}")
                if blank:
                    print(f"[FAIL] 点击后白屏：{'、'.join(blank)}")
                return 1
            print(f"[PASS] 六个页面均可进入：{'、'.join(PAGES)}")
            return 0
        finally:
            try:
                browser.close()
            except Exception:  # noqa: BLE001 - close never masks verdict
                pass


if __name__ == "__main__":
    raise SystemExit(main())
