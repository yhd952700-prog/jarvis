#!/usr/bin/env python
"""下载钉版 agent-desktop 官方归档到构建暂存并按清单 sha256 校验。

真相源是同目录 ``agent-desktop-manifest.json``（版本/归档名/sha256
钉版）：下载后哈希不符即拒绝暂存，绝不把未校验二进制留给打包。
暂存目录 ``packaging/agent-desktop-runtime/`` 不入库（.gitignore）；
stage_payload.copy_agent_desktop 从这里或
``JARVIS_AGENT_DESKTOP_ARCHIVE`` 取归档再校验一次（归档+exe 双哈希）。
上游 exe 未做 Authenticode 签名，来源证明靠 GitHub build
attestation（``gh attestation verify``）+ 钉版 sha256，见清单。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANIFEST = HERE / "agent-desktop-manifest.json"
STAGING_DIR = HERE / "agent-desktop-runtime"


def fetch(platform_key: str = "windows_amd64",
          staging_dir: Path = STAGING_DIR,
          manifest_path: Path = MANIFEST) -> Path:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    archive = manifest["archives"][platform_key]
    url = manifest["source"] + archive["file"]
    staging_dir.mkdir(parents=True, exist_ok=True)
    target = staging_dir / archive["file"]
    print(f"下载 {url}")
    with urllib.request.urlopen(url, timeout=300) as response:  # noqa: S310
        data = response.read()
    digest = hashlib.sha256(data).hexdigest()
    if digest != archive["sha256"]:
        raise SystemExit(
            f"agent-desktop 归档 sha256 不符：实得 {digest}，"
            f"清单钉版 {archive['sha256']}，拒绝暂存。")
    target.write_bytes(data)
    print(f"已暂存 {target}（sha256 校验通过）")
    return target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--platform", default="windows_amd64",
                        choices=["windows_amd64"])
    args = parser.parse_args(argv)
    fetch(args.platform)
    return 0


if __name__ == "__main__":
    sys.exit(main())
