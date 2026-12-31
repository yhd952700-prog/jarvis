# LGPL 材料目录（lxml wheel 内置 libiconv）

本目录是发行材料源正典：仓内位于 `packaging/lgpl-sources/`，构建时
复制到 `dist/release-gate/lgpl-sources/` 并随发布交付物归档。
`MANIFEST.json` 为机器清单（逐份 SHA-256/字节数/组件/版本/许可证/
上游来源/与发行二进制关系），构建门禁
（`release-lock/release-gate/lgpl_materials.py`，由 `sbom_audit.py
--check` 与 `verify_package_compliance.py` 共用）逐份校验本目录与
清单一致，缺项即中止出包。`SOURCE-OFFER.txt` 与随包
`licenses/LGPL-SOURCE-OFFER.txt` 同字节。

## 为什么需要这套材料

随包 `lxml-6.1.3-cp312-cp312-win_amd64.whl`
（SHA-256 `3e9a00d1…a855c`，与 `uv.lock` 锁定值一致）把 GNU
libiconv 以静态库 `iconv_a.lib` 链入
`etree.cp312-win_amd64.pyd`：wheel 内零个 DLL，导入表无 iconv，
接收方无法靠替换 DLL 换掉 libiconv。实际资产是
libxml2-win-binaries release `2026.05.17` 的
`iconv-1.17.1.win64.zip`——即 1.17.1 资产（GNU libiconv 1.17，
winlibs 源码树 `880a1fa8` + `libiconv.patch`）。依据：wheel 随包
头文件与该 release 四个 win64 资产头文件逐字节一致、sdist
`pyproject.toml` windows 环境钉版（iconv 1.17.1 / libxml2 2.11.9 /
libxslt 1.1.45 / zlib 1.3.2 / `STATIC_DEPS=true`）、构建时点
（2026-09-02）最新 release 只能是 2026.05.17。维护者邮件中
「libiconv 1.19」说法对应 2026-10 的新树，与实物冲突，不采。

同一 pyd 内静态链入的 native 组件：lxml 6.1.3（BSD-3-Clause）、
libiconv 1.17.1 资产（LGPL-2.1，唯一 LGPL 组件）、
libxml2 2.11.9（MIT，winlibs 安全补丁版）、libxslt 1.1.45（MIT）、
libexslt 0.8.25（MIT）、zlib 1.3.2（Zlib license）。

## 材料清单

见 `MANIFEST.json`。要点：

- `lxml-6.1.3.tar.gz`：使用库的作品源码（BSD-3-Clause），
  LGPL-2.1 §6 重新链接材料。
- `libiconv-winlibs-880a1fa8.tar.gz`：与二进制对应的 libiconv
  完整源码树（winlibs 移植，基于 GNU 1.17）。
- `libxml2-win-binaries-2026.05.17.tar.gz`：`build.ps1` +
  `libiconv.patch`（补丁仅改 MSVC 工程文件，不改源码）。
- `libiconv-1.17.tar.gz` + `.sig` + `gnu-keyring.gpg`：GNU 上游
  原包、分离签名与公钥环，溯源/对照基线；**不是** 1.17.1 资产的
  完整对应源码，不得单独标为对应源码。签名签署者 Bruno Haible，
  指纹 `9001 B85A F9E1 B83D F1BD A942 F5BE 8B26 7C6A 406D`，
  2022-05-15 签署（密钥 2025-02-10 过期，签时有效），已实测
  Good signature，门禁在本机有 gpg 时现场复验。
- `LGPL-2.1.txt`：LGPL-2.1 全文，与随包 `licenses/LGPL-2.1.txt`
  同字节；与 GNU 1.17 包内 `COPYING.LIB` 差异仅 FSF 地址行与
  签名示例行。
- 四个 win64 资产 zip：实际链入的静态库本体，重新链接对照/回退。

## 重新链接

步骤见 `SOURCE-OFFER.txt`（VS2022 + MSVC 14.44 x64、CPython 3.12
x64；winlibs 树 + 补丁重建 `iconv_a.lib`；`STATIC_DEPS=true`
重建 lxml 6.1.3 的 `etree.cp312-win_amd64.pyd`；替换后启动 +
XML/XSLT/编码转换自检）。接收方有权修改 libiconv 并重新链接，
为调试此类修改而反向工程不受本产品条款限制。

## 证据检查位（fail-closed）

以下两项证据齐全前，门禁保持失败并报明缺项；不得手工标记通过：

1. `evidence/cp312-build-provenance.json`：6.1.3 cp312 那次 CI 的
   原始构建记录。必需字段：`wheel_filename`、`wheel_sha256`
   （须与 uv.lock 锁定值一致）、`workflow_run_url`、
   `asset_release`（须为 `2026.05.17`）、`retrieved_at`。
2. `evidence/relink-rehearsal.json`：在 Windows 构建机实际走通
   「改 libiconv → 重建 → 替换 → Jarvis 启动 + XML/XSLT 自检」的
   演练记录。必需字段：`performed_at`、`machine`、`toolchain`、
   `steps_log_sha256`、`result`（须为 `pass`）、`self_check`。

## 口径与限制

本目录与门禁是工程合规材料，不是法律意见；LGPL-2.1 §6 履行方式
的最终认定需专业法律复核。材料补齐且证据齐全前，不宣称 LGPL
合规通过、不批准发布。
