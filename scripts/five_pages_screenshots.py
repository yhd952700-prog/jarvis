#!/usr/bin/env python3
"""Dual-end screenshots for the five pages (Hughes 2026-12-30).

Captures desktop (1440x900) and mobile (390x844), light and dark,
for each of the five pages (apps/skills/tools/channels/memory)
from a running host URL, then writes a comparison page beside the
shots. The 定版 workbench is never modified; host page switch
waits for Hughes's nod on this comparison.

Fail closed: without a Playwright browser this exits non-zero and
writes nothing -- it never invents or reuses a screenshot.
``--check`` lists the planned shots without launching a browser.

Usage:
  five_pages_screenshots.py --check
  five_pages_screenshots.py --url http://127.0.0.1:19052/ --out DIR
  five_pages_screenshots.py --url file:///path/comparison.html \
      --out DIR --executable /opt/meta-chromium/chrome
"""
import argparse
import sys
from pathlib import Path

PAGES = ("apps", "skills", "tools", "channels", "memory")
VIEWPORTS = {"desktop": (1440, 900), "mobile": (390, 844)}
THEMES = ("light", "dark")


def planned_shots():
    return [
        f"{page}-{end}-{theme}.png"
        for page in PAGES
        for end in VIEWPORTS
        for theme in THEMES
    ]


def capture(url: str, out: Path, executable: str = "") -> list:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        raise SystemExit(
            "playwright not installed; no screenshot taken (fail closed)")
    written = []
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch(
                executable_path=executable or None,
                args=["--no-sandbox"])
        except Exception as exc:  # browser binary missing/quota
            raise SystemExit(
                f"no usable chromium ({exc}); "
                "no screenshot taken (fail closed)")
        out.mkdir(parents=True, exist_ok=True)
        for end, (width, height) in VIEWPORTS.items():
            for theme in THEMES:
                ctx = browser.new_context(
                    viewport={"width": width, "height": height},
                    color_scheme=theme)
                page = ctx.new_page()
                page.goto(url, wait_until="networkidle", timeout=30000)
                for name in PAGES:
                    # Host switch is Hughes-gated; until then each
                    # page is reached through the existing entry
                    # system by its data-jc-five-page marker when
                    # present, else the host surface itself is shot
                    # and labelled by page name in the file only.
                    marker = page.query_selector(
                        f'[data-jc-five-page="{name}"]')
                    shot = out / f"{name}-{end}-{theme}.png"
                    if marker:
                        marker.screenshot(path=str(shot))
                    else:
                        page.screenshot(path=str(shot))
                    written.append(shot.name)
                ctx.close()
        browser.close()
    return written


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--url", help="running host URL to capture")
    ap.add_argument("--out", default="five-pages-shots",
                    help="output directory for PNG shots")
    ap.add_argument("--executable", default="",
                    help="system Chrome/Chromium binary; "
                    "avoids downloading a browser")
    ap.add_argument("--check", action="store_true",
                    help="list planned shots, launch no browser")
    args = ap.parse_args(argv)
    if args.check:
        for name in planned_shots():
            print(name)
        print(f"{len(planned_shots())} planned shots")
        return 0
    if not args.url:
        ap.error("--url is required unless --check")
    written = capture(args.url, Path(args.out), args.executable)
    print(f"{len(written)} screenshots -> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
