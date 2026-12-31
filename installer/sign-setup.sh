#!/usr/bin/env bash
# 用 LIUHAO GLOBAL 自签名证书给 Windows exe 签名并打时间戳。
#
# 用法：installer/sign-setup.sh <未签名 exe> [签名后 exe]
#   未给第二个参数时，输出为 <名>-signed.exe（不覆盖原文件）。
#   封版流程：makensis 产出 Setup.exe 后调本脚本签名，再用 -CAfile 验签。
#
# 证书默认 ~/workspace/recovery/signing-selfsigned/，可用环境变量覆盖：
#   JARVIS_SIGN_CERT / JARVIS_SIGN_KEY（真签接入只换这两个变量）
# 私钥只用于本次签名：脚本不复制、不打印、不外发私钥；签完不留私钥副本。
# osslsigncode 若缺失则尝试 apt 安装——apt 安装不随主机重启保留，
# 封版打包时需重装（见 V1-PACKAGING-INSTALL-SPEED-NOTES.md）。
# 流水线口径（E10）：JARVIS_SIGN_NO_INSTALL=1 时缺工具直接失败即停，
# 不 apt 改系统（与 packaging/installer_signing.py 同口径）。
# 时间戳：http://timestamp.digicert.com（DigiCert TSA），可用
# JARVIS_SIGN_TSA 覆盖；置空 = 不打时间戳（仅离线验证，正式发布须带）。
# 自签名证书无公共信任锚：裸 verify 会报 self-signed，属预期；
# 本脚本用 -CAfile 验签，必须为 ok 才算成功。
set -euo pipefail

CERT="${JARVIS_SIGN_CERT:-$HOME/workspace/recovery/signing-selfsigned/LIUHAO-GLOBAL-CodeSigning.cer}"
KEY="${JARVIS_SIGN_KEY:-$HOME/workspace/recovery/signing-selfsigned/LIUHAO-GLOBAL-CodeSigning.key}"
TSA="${JARVIS_SIGN_TSA-http://timestamp.digicert.com}"

if [ "$#" -lt 1 ] || [ "$#" -gt 2 ]; then
  echo "用法：$0 <未签名 exe> [签名后 exe]" >&2
  exit 2
fi
IN="$1"
if [ "$#" -eq 2 ]; then OUT="$2"; else OUT="${IN%.exe}-signed.exe"; fi
[ -f "$IN" ] || { echo "找不到输入文件：$IN" >&2; exit 1; }
[ -f "$CERT" ] || { echo "找不到证书：$CERT" >&2; exit 1; }
[ -f "$KEY" ] || { echo "找不到私钥：$KEY" >&2; exit 1; }

if ! command -v osslsigncode >/dev/null 2>&1; then
  if [ "${JARVIS_SIGN_NO_INSTALL:-}" = "1" ]; then
    echo "osslsigncode 未安装且 JARVIS_SIGN_NO_INSTALL=1：失败即停，不 apt 改系统" >&2
    exit 1
  fi
  echo "osslsigncode 未安装，尝试 apt 安装…（apt 安装不随主机重启保留，封版打包时需重装）"
  apt-get update -qq && apt-get install -y -qq osslsigncode
fi
command -v osslsigncode >/dev/null 2>&1 || { echo "osslsigncode 仍不可用，请手动安装后重试" >&2; exit 1; }
command -v openssl >/dev/null 2>&1 || { echo "openssl 不可用" >&2; exit 1; }

echo "证书：$CERT"
openssl x509 -in "$CERT" -noout -subject -dates -fingerprint -sha256
echo "签名：$IN -> $OUT"
if [ -n "$TSA" ]; then
  osslsigncode sign -certs "$CERT" -key "$KEY" -h sha256 -t "$TSA" -in "$IN" -out "$OUT"
else
  echo "JARVIS_SIGN_TSA 为空：不打时间戳（仅离线验证）"
  osslsigncode sign -certs "$CERT" -key "$KEY" -h sha256 -in "$IN" -out "$OUT"
fi

echo "验签（-CAfile）："
VERIFY_OUT="$(osslsigncode verify -CAfile "$CERT" -in "$OUT" 2>&1)"
echo "$VERIFY_OUT"
echo "$VERIFY_OUT" | grep -q "Signature verification: ok" || {
  echo "验签失败：未得到 Signature verification: ok" >&2
  exit 1
}
echo "签名完成并验签通过：$OUT"
