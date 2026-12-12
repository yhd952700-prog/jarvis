#!/usr/bin/env python3
"""安装器 Authenticode 签名 + 校验（release 流水线签名步骤，E10）。

单一入口，供 ``packaging/build_release.py --sign-installer`` 与 CI 调用：

    python packaging/installer_signing.py sign <未签名 exe> [签名后 exe]
    python packaging/installer_signing.py verify <已签名 exe>

失败即停语义：证书/私钥缺失、osslsigncode 缺失、签名失败、验签不通过，
一律以非零退出码结束并说明原因；绝不降级成「未签名继续」、绝不自动
apt 安装工具（流水线不静默改系统；工具由 toolchain.py 钉版、构建机预装）。

证书替换口（真签接入时只改环境变量，不改代码）：
  * ``JARVIS_SIGN_CERT``  签名证书 PEM 路径（默认自签证书，见下）
  * ``JARVIS_SIGN_KEY``   私钥 PEM 路径（只引用路径：不复制、不打印、不外发）
  * ``JARVIS_SIGN_TSA``   时间戳服务 URL（默认 DigiCert TSA；置空 = 不打时间戳，
                          仅供无外网的 CI/离线验证，正式发布必须带时间戳）

默认自签证书位于仓库之外的 ``~/workspace/recovery/signing-selfsigned/``
（CN=LIUHAO GLOBAL）。自签证书无公共信任锚：裸 ``osslsigncode verify``
会报 self-signed，属预期；校验一律带 ``-CAfile <证书>``，必须得到
``Signature verification: ok`` 才算通过。换真签（公共 CA）后同一校验
命令不变，信任锚自动变为公共链 + 本地 CAfile 双重核对。

与 ``installer/sign-setup.sh`` 的关系：该脚本是封版手工入口（可自动
apt 装工具）；本模块是流水线入口（失败即停、不改系统）。两者共用同一
组环境变量与同一验签口径，改口径时两处同步。
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple

#: 默认自签证书目录（仓库之外；私钥 mode 600，只引用路径）。
DEFAULT_SIGN_DIR = Path.home() / "workspace" / "recovery" / "signing-selfsigned"
DEFAULT_CERT_NAME = "LIUHAO-GLOBAL-CodeSigning.cer"
DEFAULT_KEY_NAME = "LIUHAO-GLOBAL-CodeSigning.key"
DEFAULT_TSA = "http://timestamp.digicert.com"

VERIFY_OK = "Signature verification: ok"

Runner = Callable[..., "subprocess.CompletedProcess[str]"]


class SigningError(Exception):
    """签名/校验失败（流水线必须停，不许降级继续）。"""


def cert_path(env: Optional[Dict[str, str]] = None) -> Path:
    env = os.environ if env is None else env
    raw = env.get("JARVIS_SIGN_CERT", "").strip()
    return Path(raw).expanduser() if raw else DEFAULT_SIGN_DIR / DEFAULT_CERT_NAME


def key_path(env: Optional[Dict[str, str]] = None) -> Path:
    env = os.environ if env is None else env
    raw = env.get("JARVIS_SIGN_KEY", "").strip()
    return Path(raw).expanduser() if raw else DEFAULT_SIGN_DIR / DEFAULT_KEY_NAME


def tsa_url(env: Optional[Dict[str, str]] = None) -> str:
    """TSA URL；环境变量未设用默认，显式置空表示不打时间戳。"""
    env = os.environ if env is None else env
    if "JARVIS_SIGN_TSA" not in env:
        return DEFAULT_TSA
    return env["JARVIS_SIGN_TSA"].strip()


def _require_file(path: Path, what: str) -> None:
    if not path.is_file():
        raise SigningError(
            f"{what}不存在：{path}（无签即停：拒绝产出未签名安装器冒充已签名；"
            "真签接入时用 JARVIS_SIGN_CERT / JARVIS_SIGN_KEY 指向新证书）"
        )


def _require_tool(name: str) -> str:
    found = shutil.which(name)
    if not found:
        raise SigningError(
            f"{name} 未安装（流水线不自动 apt 改系统；按 packaging/toolchain.py "
            f"钉版预装后重试：apt-get install -y {name}）"
        )
    return found


def _run(cmd: List[str], runner: Optional[Runner] = None) -> Tuple[int, str]:
    run = runner or subprocess.run
    proc = run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    output = (proc.stdout or "") + (proc.stderr or "")
    return proc.returncode, output


def verify_installer(
    exe: Path,
    *,
    cert: Optional[Path] = None,
    env: Optional[Dict[str, str]] = None,
    runner: Optional[Runner] = None,
) -> str:
    """验签：``osslsigncode verify -CAfile <证书>`` 必须报 ok，否则抛 SigningError。

    返回验签输出全文（供流水线日志/证据归档）。无签名、签名损坏、证书
    不匹配都走这里失败——「签坏即停」与「无签即停」同一道门。
    """
    exe = Path(exe)
    _require_file(exe, "待验签安装器")
    cert_file = Path(cert) if cert else cert_path(env)
    _require_file(cert_file, "签名证书")
    tool = _require_tool("osslsigncode")
    code, output = _run([tool, "verify", "-CAfile", str(cert_file), "-in", str(exe)], runner)
    if code != 0 or VERIFY_OK not in output:
        raise SigningError(
            f"验签失败（签坏/无签即停）：{exe}（osslsigncode exit {code}）\n{output.strip()}"
        )
    return output


def sign_installer(
    exe: Path,
    out: Optional[Path] = None,
    *,
    cert: Optional[Path] = None,
    key: Optional[Path] = None,
    env: Optional[Dict[str, str]] = None,
    runner: Optional[Runner] = None,
) -> Dict[str, str]:
    """签名 + 立即验签。任一步失败抛 SigningError，且不留下半成品签名文件。

    默认输出 ``<名>-signed.exe``（不覆盖未签名原件，与 sign-setup.sh 同口径）。
    返回记录 dict（路径/证书/TSA/验签结论），供 probe-manifest 与日志使用；
    不含任何私钥内容。
    """
    exe = Path(exe)
    _require_file(exe, "待签名安装器")
    cert_file = Path(cert) if cert else cert_path(env)
    key_file = Path(key) if key else key_path(env)
    _require_file(cert_file, "签名证书")
    _require_file(key_file, "签名私钥")
    tool = _require_tool("osslsigncode")
    tsa = tsa_url(env)
    out_path = Path(out) if out else exe.with_name(exe.stem + "-signed" + exe.suffix)
    if out_path.resolve() == exe.resolve():
        raise SigningError("签名输出不能覆盖未签名原件（保留签名前 exe 供可重现比对）")

    cmd = [tool, "sign", "-certs", str(cert_file), "-key", str(key_file),
           "-h", "sha256"]
    if tsa:
        cmd += ["-t", tsa]
    cmd += ["-in", str(exe), "-out", str(out_path)]
    code, output = _run(cmd, runner)
    if code != 0 or not out_path.is_file():
        out_path.unlink(missing_ok=True)
        raise SigningError(
            f"签名失败（失败即停）：{exe} -> {out_path}（osslsigncode exit {code}）\n"
            f"{output.strip()}"
        )
    try:
        verify_output = verify_installer(out_path, cert=cert_file, env=env, runner=runner)
    except SigningError:
        # 签完验不过的产物绝不留在流水线里冒充已签名。
        out_path.unlink(missing_ok=True)
        raise
    return {
        "input": str(exe),
        "output": str(out_path),
        "cert": str(cert_file),
        "tsa": tsa or "(none)",
        "verify": VERIFY_OK,
        "verify_output": verify_output.strip(),
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(
        prog="python packaging/installer_signing.py",
        description="安装器 Authenticode 签名 + 校验（失败即停；证书经 JARVIS_SIGN_CERT/JARVIS_SIGN_KEY 注入）",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    p_sign = sub.add_parser("sign", help="签名并立即验签（默认输出 <名>-signed.exe）")
    p_sign.add_argument("exe")
    p_sign.add_argument("out", nargs="?", default=None)
    p_verify = sub.add_parser("verify", help="只验签（无签/签坏即非零退出）")
    p_verify.add_argument("exe")
    args = parser.parse_args(argv)
    try:
        if args.command == "sign":
            record = sign_installer(
                Path(args.exe), Path(args.out) if args.out else None
            )
            print(f"签名完成并验签通过：{record['output']}")
            print(f"  证书 {record['cert']}  TSA {record['tsa']}")
            print(record["verify_output"])
        else:
            output = verify_installer(Path(args.exe))
            print(output.strip())
            print(f"验签通过：{args.exe}")
    except SigningError as exc:
        print(f"[失败] {exc}", file=sys.stderr, flush=True)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
