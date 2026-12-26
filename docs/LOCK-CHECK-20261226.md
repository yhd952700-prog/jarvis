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
