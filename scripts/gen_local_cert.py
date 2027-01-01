#!/usr/bin/env python
"""生成本地 HTTPS 自签证书（自用版手机/PWA 访问用）。

为什么需要
----------
PWA 可安装性要求「安全上下文」——即 HTTPS 或 localhost。局域网内用手机访问
桌面的 HTTP 地址不是安全上下文，浏览器不会弹「添加到主屏幕」。所以在网关
之上套一层本地 TLS 反向代理（``scripts/ops/https_proxy.py``，由
``start-jarvis.bat --https`` 拉起）。

本脚本生成一张自签证书，SAN 包含：
- ``localhost`` / ``127.0.0.1`` / ``::1``
- 本机所有非回环 IPv4 地址（局域网 IP，手机通过它访问）
- 本机 Tailscale 虚拟 IP（100.64/10，7-2 远程访问用；未装 Tailscale
  或未登录时这一项为空，不影响局域网 SAN——出门想用 PWA 安装时，
  请在装好 Tailscale 之后重新生成一次证书）

证书写到 ``deploy/cloud/certs/jarvis-local.pem`` + ``.key``（启动器默认找这里）。

自用限制（如实标注）
---------------------
- 自签证书，手机首次访问会有「不受信任」警告，需在手机上**信任该证书**后
  PWA 安装提示才会出现。
- 仅限局域网自用，不要暴露到公网；公网请用正经 CA 签发的证书（不在本脚本范围）。
- 私钥文件权限仅本机可读（类 Unix 下 0o600；Windows 下由 NTFS ACL 决定）。
"""
from __future__ import annotations

import argparse
import ipaddress
import os
import shutil
import socket
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import List, Optional

REPO_ROOT = Path(__file__).resolve().parent.parent
import sys as _sys

if str(REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(REPO_ROOT))
DEFAULT_CERT_DIR = REPO_ROOT / "deploy" / "cloud" / "certs"
DEFAULT_CERT = DEFAULT_CERT_DIR / "jarvis-local.pem"
DEFAULT_KEY = DEFAULT_CERT_DIR / "jarvis-local.key"


def lan_ipv4_addresses() -> List[str]:
    """返回本机所有非回环 IPv4 地址（去重，跳过 link-local）。"""
    addrs: List[str] = []
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            try:
                ip_obj = ipaddress.IPv4Address(ip)
            except ValueError:
                continue
            if ip_obj.is_loopback or ip_obj.is_link_local:
                continue
            from src.common.signing_value import judged_san

            if judged_san(ip) is None:
                continue  # 公网地址不进本地证书 SAN
            if ip not in addrs:
                addrs.append(ip)
    except OSError:
        pass
    # 兜底：用 UDP connect 探测默认出口 IP（不真发包）。
    if not addrs:
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            from src.common.signing_value import judged_san

            if ip and judged_san(ip) is not None and ip not in addrs:
                addrs.append(ip)
        except OSError:
            pass
    return addrs


def tailscale_ipv4_addresses() -> List[str]:
    """本机 Tailscale 虚拟 IPv4 地址（只读 ``tailscale ip``）。

    有界捕获/判定归 remote_value 唯一权威；未安装、未登录、超时
    一律空列表，不影响局域网 SAN。
    """
    exe = shutil.which("tailscale")
    if not exe:
        return []
    from src.common.remote_value import tailscale_cli_addresses

    # Cert generation is not a status probe: allow the full
    # clamped budget so a loaded machine's slow CLI start does
    # not read as "no Tailscale address" (ci40266).
    return tailscale_cli_addresses(exe, timeout=30.0)


def generate_certificate(cert_path: Path, key_path: Path,
                         extra_sans: Optional[List[str]] = None,
                         days: int = 3650) -> dict:
    """生成 RSA-2048 自签证书并写盘。返回写入的路径与 SAN 列表。"""
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import NameOID

    from src.common.atomic_write import atomic_write_bytes
    from src.common.signing_value import (
        judged_cert_days,
        judged_extra_sans,
        same_resolved_path,
    )

    judged_days = judged_cert_days(days)
    if judged_days is None:
        raise ValueError("证书有效期必须是 1..3650 天的整数")
    days = judged_days
    extra = judged_extra_sans(extra_sans)
    if extra is None:
        raise ValueError(
            "额外 SAN 只认本机/局域网名字或私有地址"
            "（不接受通配符与公网名字/IP）")
    cert_path = Path(cert_path)
    key_path = Path(key_path)
    if same_resolved_path(cert_path, key_path):
        raise ValueError("证书与私钥不能写到同一个文件")
    if cert_path.is_symlink() or key_path.is_symlink():
        raise ValueError("证书/私钥路径是符号链接，拒绝跟随覆写目标")

    sans = ["localhost", "127.0.0.1", "::1"]
    sans.extend(lan_ipv4_addresses())
    # 7-2：Tailscale 虚拟 IP 也进 SAN，手机在外面走 https 才能认这张证书；
    # 探测不到时这一项为空，局域网 SAN 不受影响。
    for ip in tailscale_ipv4_addresses():
        if ip not in sans:
            sans.append(ip)
    for name in extra:
        if name not in sans:
            sans.append(name)

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    subject = issuer = x509.Name([
        x509.NameAttribute(NameOID.COMMON_NAME, "Jarvis Local Self-Signed"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Jarvis AI OS (self-use)"),
    ])
    now = datetime.now(timezone.utc)
    san_list = []
    for name in sans:
        try:
            ipaddress.ip_address(name)
            san_list.append(x509.IPAddress(ipaddress.ip_address(name)))
        except ValueError:
            san_list.append(x509.DNSName(name))

    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(days=1))
        .not_valid_after(now + timedelta(days=days))
        .add_extension(x509.SubjectAlternativeName(san_list), critical=False)
        .add_extension(
            x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True, content_commitment=False,
                key_encipherment=True, data_encipherment=False,
                key_agreement=False, key_cert_sign=False, crl_sign=False,
                encipher_only=False, decipher_only=False),
            critical=True)
        .add_extension(
            x509.ExtendedKeyUsage([x509.OID_SERVER_AUTH]), critical=False)
        .add_extension(
            x509.SubjectKeyIdentifier.from_public_key(key.public_key()),
            critical=False)
        .sign(key, hashes.SHA256())
    )

    cert_path.parent.mkdir(parents=True, exist_ok=True)
    key_path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write_bytes(
        cert_path, cert.public_bytes(serialization.Encoding.PEM))
    # 私钥：原子落盘（不跟随链接）+ 类 Unix 收紧权限。
    atomic_write_bytes(
        key_path,
        key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.TraditionalOpenSSL,
            encryption_algorithm=serialization.NoEncryption(),
        ),
    )
    try:
        os.chmod(key_path, 0o600)
    except OSError:
        pass  # Windows 上 chmod 语义有限，忽略。

    return {"cert": str(cert_path), "key": str(key_path), "sans": sans}


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="生成本地 HTTPS 自签证书（自用/PWA）")
    parser.add_argument("--cert", default=str(DEFAULT_CERT), help="证书输出路径")
    parser.add_argument("--key", default=str(DEFAULT_KEY), help="私钥输出路径")
    parser.add_argument("--san", action="append", default=[],
                        help="额外 SAN（可多次），如 --san myhost.local")
    parser.add_argument("--days", type=int, default=3650, help="有效期天数（默认 3650 ≈ 10 年）")
    args = parser.parse_args(argv)

    try:
        result = generate_certificate(
            Path(args.cert), Path(args.key), args.san, args.days)
    except ValueError as exc:
        print(f"失败：{exc}")
        return 2
    print("=" * 62)
    print("本地 HTTPS 自签证书已生成")
    print("=" * 62)
    print(f"  证书: {result['cert']}")
    print(f"  私钥: {result['key']}")
    print(f"  SAN : {', '.join(result['sans'])}")
    print()
    print("下一步：")
    print("  1) 双击 start-jarvis.bat --https  （或 .venv  python scripts/start_jarvis.py --https）")
    print("  2) 手机浏览器打开 https://<局域网IP>:8443/")
    print("  3) 首次会提示「不受信任」— 点高级/继续访问；")
    print("     iOS: 设置 → 通用 → 关于本机 → 证书信任设置 → 启用该证书；")
    print("     Android: 下载 .pem 后在 设置 → 安全 → 加密与凭据 → 安装证书；")
    print("  4) 信任后刷新页面，浏览器会提示「添加到主屏幕」。")
    print()
    print("限制：自签证书仅供局域网自用，勿暴露公网。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
