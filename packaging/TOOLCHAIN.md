# 打包工具链钉死表（Phase 3 repro 线）

单一真源是 `packaging/toolchain.py`（`TOOLCHAIN` / `PINNED`）；本文档是同一份
钉死表的人读版。改版本必须改 `toolchain.py` + 重跑可重现验证，本文档只同步
文字，不许只改文档。

## 钉死版本（2026-12-08 本机实测通过）

| 工具 | 要求 | 获取方式 | 自检 | 备注 |
|---|---|---|---|---|
| Python（构建解释器） | `>=3.12,<3.13`（patch 实测 3.12.3，zlib 1.3） | 仓库 `.python-version`（3.12）；构建解释器用 venv-v6 或 `uv sync --frozen` 新建的 venv | `sys.version_info` | stage_payload 复制构建机 CPython 作离线运行时，解释器 minor 一变包就变 |
| uv | `==0.13.13` | Linux：`curl -LsSf https://astral.sh/uv/install.sh \| sh`（`~/.local/bin/uv`）；Windows：官方安装器或 `pip install uv==0.13.13` | `uv --version` | `uv.lock` 由 uv 解；`requirements.txt` 由 `uv pip compile --universal --extra google --constraint requirements.txt --constraint packaging/google-extra-constraints.txt pyproject.toml` 生成（google extra 正式纳入发行锁、版本与 uv.lock 对齐），194 个 `==` 钉死 |
| makensis（NSIS） | `==3.09`（Debian 包实测 `3.09-4ubuntu1`） | `sudo apt-get install -y nsis` | `makensis -VERSION` → `v3.09-4` | **apt 装，主机重启即丢**；Debian 修订后缀不卡，只卡上游版本 |
| osslsigncode | `==2.8`（Debian 包实测 `2.8-2`，OpenSSL 3.0.13） | `sudo apt-get install -y osslsigncode` | `osslsigncode --version` | **apt 装，主机重启即丢**；签名依赖外网 TSA，签名后 exe 不可字节重现 |
| openssl | `==3.0.13` | 系统包 `openssl` | `openssl version` | `sign-setup.sh` 用它验证书；osslsigncode 链接同一版本 |
| git | `>=2.40`（实测 2.43.0） | 系统包 git | `git --version` | 一键构建用它核干净树 + 取 HEAD 提交时间作默认 `released_at` |
| node | `==24.24.0`（双引擎随包运行时钉版） | Node.js 官方安装包 / nvm（`.nvmrc` 已钉） | `node --version` | 满足 Rakazo `^24.24`；与 `packaging/dual-engine-manifest.json`、`sidecar/package.json` engines、`.nvmrc`、`sidecar/.nvmrc` 同一钉版面。本机系统 Node 实测 v24.22.1、钉版 24.24.0 已另行实装于开发机 tools 目录供测试真跑，差距登记于 manifest `node.local_gap`；payload 构建以 official_sha256 哈希门校验暂存 node.exe 为官方本体 |
| npm | `==10.9.4`（仅 `-BuildFrontendFromSource` 时） | 随 node 安装 | `npm --version` | 10.9.4 为随 Node 24.22.1 实测值；钉版 24.24.0 随附 npm 实测 11.21.3，前端构建钉值更新须经构建验证后另行 |
| PowerShell | 5.1 或 7（Windows-only） | Windows 自带 / https://aka.ms/powershell | `$PSVersionTable.PSVersion` | `build_windows_installer.ps1` / `sign_installer.ps1` 的宿主 |
| Inno Setup（ISCC） | `==6`（Windows-only） | https://jrsoftware.org/isdl.php | `build_windows_installer.ps1` 按 ProgramFiles 路径探测 | 缺失时明确退出码 2、不伪造 exe |

明确不用的工具：Info-ZIP `zip`（链内不调用；ZIP 唯一写入方是 Python
`zipfile`）、`7z`（不调用）、Windows SDK `signtool`（Windows 签名用
PowerShell `Set-AuthenticodeSignature`，Linux 交叉签名用 osslsigncode）。

## 自检

```sh
python packaging/toolchain.py                  # 本机 Linux 链
python packaging/toolchain.py --frontend-from-source  # 另检 node/npm
python packaging/toolchain.py --platform windows      # Windows 链
python packaging/toolchain.py --json
```

入口脚本开头即自检，不满足显性失败：`stage_payload.py`（Windows 全量链）、
`make_release.py`（只核解释器）、`build_release.py`（Linux 全量链）、
`build_windows_installer.ps1` 步骤 0.1（Windows 全量链）。

## 一键命令

```sh
# Linux 交叉验证入口：干净克隆 → 升级包 + NSIS 安装器（签名前）→ 产物清单
python packaging/build_release.py --verify-repro
# 产物：dist/repro/manifest.json、dist/repro/repro-report.json
# 默认 released_at = HEAD 提交时间；--released-at / SOURCE_DATE_EPOCH 可覆盖
```

Windows 真安装器仍用：

```powershell
powershell -ExecutionPolicy Bypass -File packaging\build_windows_installer.ps1
```

## makensis 临时文件规则（0.8.0 六连败教训）

makensis 用 `tmpfile()` 在 `/tmp` 中转数据，**TMPDIR 不被认**；`/tmp` 是
512M tmpfs，载荷超过余量即 SIGBUS；配额满时 `/home` 上的 O_TMPFILE mmap
扩展也会失败。编大安装器前必须：① 清磁盘配额（删已关闭段的 qc-tmp 等）；
② temp 改走纯 tmpfs（`unshare -rm` 内 bind 有余量目录到 `/tmp`）。
`build_release.py` 编前核 `/tmp` 余量：fixture 超过余量一半即显性失败。
实测：950M 载荷 zlib 编约 60 分钟，LZMA solid 超 20 分钟撞主机重启；
顶层中文文件名触发 Debian makensis 段错误（包内改 ASCII 名）。

## 可重现验证（本机实测，见 NOTES）

- 升级包：`--released-at` 钉死 5 处时间源（包内 marker、外层清单
  `generated_at`、console 签章 `built_at`、`console-build.json` built_at、
  `dev-path-report` 生成时间）+ ZIP 条目时间 `FIXED_ZIP_TIME`（1980-01-01）；
  同树两次构建 zip 字节一致。
- NSIS 安装器：Debian makensis 的 PE 时间戳是 stub 链接时间（固定值
  2024-04-11），不随构建时间变；源文件 mtime 会写进安装器数据块，故
  fixture 的 mtime 钉到 1980-01-01；两次编译 exe 字节一致。
- 已声明的差异：osslsigncode 签名时间（外网 TSA 写进 PE），验证以签名前
  exe 为准；Windows 路的 `stage_payload` 仍把 `built_at` 写当前时间
  （未接 `--released-at`，见残留项）。

## 残留项

- Windows 路可重现：`stage_payload.py` / `build_windows_installer.ps1`
  未接 `--released-at`（`console-build.json` 与 `console-contract.json`
  的 built_at 仍为当前时间）；要打通须给 stage_payload 加 `--released-at`
  并透传到 `write_canonical_dist_metadata` / `build_stamp`（本线已留
  `built_at` 参数），另加 Windows 构建机实测。
- `docs/compliance/sbom-cyclonedx.json` 现由 `scripts/generate_sbom.py`
  用 cyclonedx-bom 从 `requirements.txt` 真生成（E26；194 组件，与锁定
  依赖逐项一致，`--check` 可复现校验），Linux 探测仍原样入树该生成物；
  真包的 SBOM 须由 Windows 路按 payload 实装现算（CI windows-repro
  job 只做生成 + 校验复现，不做真机打包）。
- 探测树声明（THIRD-PARTY-NOTICES.txt）由构建 venv 的 dist-info 现算，
  非 Windows payload 实装；真包的声明须由 Windows 路按 payload 实装现算。
