# LOCK-CHECK 2026-12-26 锁文件核查

基线 integration `bf2df0c9c`。范围：git 跟踪的锁文件共 5 份
（`uv.lock` + 4 份 `package-lock.json`），可解析、与同目录 manifest
的 name/version/dependencies/devDependencies/workspaces 一致、registry
条目带 version+integrity；外部注册表只登记不探活。

## 结果

- `uv.lock`：476 包无重名，根包 `jarvis-ai-os 2.0.2` editable 与
  pyproject 一致，根依赖名集合与 pyproject dependencies 全等，全部
  optional-dependencies extras 均在锁内，registry 包全有 sdist/wheels。
- `frontend/package-lock.json`（380 条目）、
  `sdk/javascript/jarvis-sdk/package-lock.json`（421 条目）、
  `src/integrations/activepieces/runtime/package-lock.json`（2 条目）：
  lockfileVersion 3，name/version 与 package.json 一致，根依赖同步，
  registry 条目 integrity 全齐。
- 真缺陷 1，已修：`src/integrations/openclaw/ts_runtime/package-lock.json`
  漂移——package.json 已加 `vendor/openclaw/ai` workspace 与
  devDependencies `vitest 5.0.5` / `ws 8.23.0`，锁仍是旧三 workspace、
  无 devDependencies，`npm ci` 在本机 npm 10.9.4 上直接
  `Cannot read properties of null (reading 'edgesOut')`。用 npm 11.21.3
  `npm install --package-lock-only --ignore-scripts` 重生（72 条目，
  四 workspace + devDependencies 齐全），package.json 未动。
  SBOM-ts-runtime 早已登记 vitest/ws，license_inventory --check rc0。
- 分类非缺陷（无锁面）：sidecar 零第三方依赖不需锁；go-engine 与
  Go SDK 零 require 不需 go.sum；eap click-through 的
  package-lock.json 由其自身 .gitignore 忽略；Rust SDK 为库，
  Cargo.lock 被根 .gitignore 的 `*.lock` 通配忽略（`!uv.lock` 例外
  只保 uv 锁），符合库不提交锁的惯例。

## 守卫

`tests/test_lock_check_20261226.py` 先红 1（ts_runtime devDependencies
漂移）后绿：全部跟踪锁可解析且与 manifest 同步、uv.lock 根包与
pyproject 对齐、无锁面确为零依赖。`--noconftest` 主机高载如实标注，
终态以 CI 为准。

如实未验：外部注册表存活、npm ci 全量安装、CI 终态、全量 conftest。

## 续批 b：锁机制残留形状（2026-12-26）
判定归新唯一权威 `src/common/lock_value.py`（敏感键剥离委托 memory_value）。
1. InstanceLock name/subdir 路径穿越（`../../evil` 逃 run 目录）、容器 name repr 成文件名、容器 root 崩。现单段/相对子目录/根判定 ValueError。
2. publish 敏感键/NaN/容器 pid 照写 holder JSON；read_holder 非 dict 原样出、describe 容器 repr/换行伪造。现清洗+严格 JSON、非 dict 读 {}、描述判定。
3. is_pid_alive bool/float 强转、巨 pid OverflowError 崩。现只认有界整数/数字串，垃圾 None。
4. 桌面 acquire 容器 task/actor str() repr 落盘。现单行判定拒绝。
5. DistributedLock 裸串 node_addrs 逐字拆、NaN/负/bool 超时、容器 key/backend/directory 崩。现构造判定、垃圾 key/超时 fail-closed 回 False。
6. exclusive_file_lock NaN/inf/字符串超时（inf 挂死）；idle _parse_timeout("inf") OverflowError 崩。现判定拒绝/回落。
守卫 tests/test_lock_check_b_20261226.py 先红 6 后绿 6（--noconftest 高载，CI 终态为准）；atomic+instance 回归 5 passed，idle 子集 4 passed（2 error 稀疏树缺 sidecar 既有）；desktop s3_4 5 红同为稀疏树缺 sidecar。
