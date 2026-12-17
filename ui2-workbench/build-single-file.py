#!/usr/bin/env python3
"""Build the self-contained single-file workbench HTML.

index.html references adapter.js and rig/rig-engine.js as separate files
(correct when served by the backend under /ui2/). The file handed to
Hughes is opened standalone, where those siblings do not exist and the
page fails to boot. This script inlines both scripts and strips the
PWA manifest/icon/service-worker references (absolute /ui2/ paths that
only exist when served), producing one file that opens anywhere.
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def inline(html: str, src: str, path: Path) -> str:
    tag = f'<script src="{src}"></script>'
    if tag not in html:
        raise SystemExit(f"missing script tag for {src}")
    code = path.read_text(encoding="utf-8")
    if "</script>" in code:
        raise SystemExit(f"{path} contains </script>, cannot inline safely")
    return html.replace(tag, f"<script>\n{code}\n</script>", 1)


def build() -> str:
    html = (HERE / "index.html").read_text(encoding="utf-8")
    html = inline(html, "adapter.js", HERE / "adapter.js")
    html = inline(html, "rig/rig-engine.js", HERE / "rig" / "rig-engine.js")
    # PWA bits only exist when served under /ui2/; standalone they 404.
    html = re.sub(r'<link rel="manifest"[^>]*>', "", html)
    html = re.sub(r'<link rel="apple-touch-icon"[^>]*>', "", html)
    html = re.sub(
        r'<script>if\("serviceWorker" in navigator\)\{.*?\}</script>',
        "",
        html,
        flags=re.S,
    )
    leftovers = re.findall(r'<script src="[^"]+"></script>', html)
    if leftovers:
        raise SystemExit(f"external scripts remain: {leftovers}")
    return html


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "single-file.html"
    out.write_text(build(), encoding="utf-8")
    print(f"wrote {out} ({out.stat().st_size} bytes)")
