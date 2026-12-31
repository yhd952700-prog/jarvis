# 双引擎第三批核销：backend-five4 收敛 / Node 24.24 本机验证 / plugins 真 space_id / Windows 暂存登记

日期：2026-12-19。分支 `dual-engine/third-20261219`，基线 integration `2101c211`。
口径：唯一权威、不双写、不双入；five4/five5 独有未入项归后端五批线合并，本线只核销登记、不抢合并。
未动固定名/staging/releases/latest，未正式发布，无 enterprise/ee，无 E2B。

## 1. backend-five4 收敛核销（不双入）

实盘（git 对象级对比，非报告转述）：

| 面 | integration 2101c211 | backend-five4/merge 08433574 | backend-five4/sidecar-converge a22f2509 |
|---|---|---|---|
| 顶层 `sidecar/` 文件 | 34 | 31 | 31 |
| `src/computer/sidecar/`（旧第二套） | 0 | 0 | 0 |
| `sidecar_client.py` | 0 | 0 | 0 |
| `src/dual_engine/` 文件 | 8 | 8 | 8 |
| dual-engine supervisor | 1（`src/dual_engine/supervisor.py`，623 行） | 1（同路径，563 行） | 1（同路径，563 行） |
| TS 判定/服务模块（sidecar/src 非测试 .ts） | 23 | 22 | 22 |
| IPC 方法（protocol.ts） | 7 | 9 | 9 |

- `a22f2509` 是 `08433574` 的祖先（converge 已并入 five4 merge）；两者均非 integration 祖先，integration 亦非其祖先，共同 merge-base `2c04cd67`。five4 独有提交 10 个（含 4 个 dual-engine 分片合并提交 821c367f/1ff54859/556d13ac/ba6ba202 的 merge 记录——那些分片本体已在 integration 侧以收敛形态入账，合并时勿重复引入）。
- 结论：**两线收敛的是同一件事且都只剩一套**——单顶层 `sidecar/`、单 supervisor、单签名 loopback IPC、旧 `src/computer/sidecar/` 与 `sidecar_client.py` 两边均已删。integration 侧为先入者（2101c211），five4 收敛提交 `de18350f`（契约测试）+ `a22f2509` 不得再整入，否则双入；其语义增量按下表逐项登记，由后端五批线在合并时语义吸收。

### five4 独有未入项逐项登记（归后端五批线，本线不抢不双入）

1. **broker/vault（`2c75c060`）**：broker 唯一 LocalEnvironment 面 + vault secret_provider 接线（`src/ai/host_command/*`、`src/computer/terminal/vault_provider.py`、`src/gateway/vault.py` 等 23 文件）。integration 无 `vault_provider.py`。归五批线合并。
2. **computer unify（`ea92ed26`）**：fake/windows/browser 后端统一、退役 lcore demo 链（70 文件，含 `src/computer/backends/{fake,windows,browser}.py`）。integration 无 `src/computer/backends/`。归五批线合并。
3. **sidecar 收敛语义差（`a22f2509` 对 integration）**：IPC 方法集不同——five4 有 `approval.validate`/`computer.lease`/`system.idle_sweep`/`system.lease_pure`，integration 有 `approval.face`/`computer.lifecycle`（含独有 `computer-lifecycle.ts`、`screen-lease.ts`、`approval/approval-dispatch.ts`、`converged-engine.test.ts`、`sidecar/.nvmrc`）；five4 独有 `approval/dispatch.ts`、`approval/approval.test.ts`。合并时须语义对齐方法集（lease/idle 纯 op 与 lifecycle 面），**不得两套方法集并存**。归五批线合并裁定。
4. five4 与 integration 全树 diff 177 文件，其中前端 ui2 等差异与双引擎无关，不在本核销面。

## 2. Node 钉版 24.24 本机升级验证

- 下载官方 `node-v24.24.0-linux-x64.tar.xz`（31M）到 `~/workspace/tools-node-24.24/`（不入仓、不替换系统 node；系统仍 v24.22.1）。
- 官方 `SHASUMS256.txt` 核验：`e18f625c59096773a08eabc889e41a9b44a265478ca3ad36441b66f8216dde17`，`sha256sum -c` OK。
- 解压注意：首次 `tar -xJf` 因 ownership 报错截断 `bin/node`（56M，segfault）；`tar --no-same-owner` 重抽后 122M，`node --version` = `v24.24.0`。目录共 235M。
- 用钉版 Node 跑 sidecar 全套：`node --test` 6 个测试文件 **67/67 pass**。
- supervisor 真起进程：PATH 前置钉版 Node，`pytest --noconftest tests/test_dual_engine_sidecar.py tests/test_dual_engine_space_final.py tests/test_dual_engine_gate.py` **110 passed**（fwire venv，稀疏树）。
- 差距关闭：本机已可实测钉版 24.24.0（满足 Rakazo ^24.24 / sidecar engines `>=24.24.0 <25`）；系统默认 node 未动，开发机差距登记以「钉版已备于 tools-node-24.24、非系统默认」为准。

## 3. plugins 真 space_id（本批实施）

现状实查：`src/computer/sandbox_policy.py` 对无 space_id 的 plugins/sandbox 调用方伪造 `LOCAL_VALIDATION_SPACE="sandbox-local"` 标签；`src/plugins/sandbox/backends/{manager,docker_backend}.py` 的 `execute()` 根本不带 space_id。五批 Space 负测面（`737cf9f6`）只动 host_command/terminal 面，未触 plugins/sandbox——无重叠，本线只做 plugins 面。

实施（唯一权威不双写）：
- 删除 `LOCAL_VALIDATION_SPACE` 伪造标签；adapter 五入口（validate/plan_mounts/sanitize_env/split_bind_spec/blocked_bind_reason）`space_id` 必填，形状判定只调 `src.dual_engine.computer.require_space_id`（单一权威），缺失/空白/非字符串 fail-closed `SandboxPolicyError("missing_space_id")`，不发送到 TS 核。
- `SandboxBackendManager.execute(space_id=...)` 与 `DockerBackend.execute(space_id=...)` 透传真 space_id；缺失即 REJECTED（policy_reason=missing_space_id），任何后端不执行。真 space_id 不是绕过：危险 bind 仍 `bind_blocked`。
- 附带修复：`DockerBackend` 缺 `cleanup_all` 抽象实现致不可实例化、manager 静默无 docker 后端——补齐（只删 `jarvis_sandbox_*` 自有容器）。
- 既有调用方测试同步传真 space_id（lease_sandbox/security/sandbox_backends/assurance/monty）。
- 负测：`tests/test_dual_engine_plugins_space.py` 12 项（adapter 五入口 × 缺失/空白/非字符串、manager/docker 缺失 REJECTED、真 space 仍校验、伪造标签不存在）全过。
- 登记未做：非 docker 后端（gvisor/monty/restricted/subprocess）直调 `backend.execute` 不经 manager 时无 space 校验——既存面，归后续 Space 阶段统一收口，本批不扩面双改。

## 4. Windows 包暂存钉版 Node 方案与五批 B 核销登记（不双做）

- 已由后端五批 B（`backend-five5/node-bundle-20261219` `266756a1`）实施，**本线不重复实施**：官方 Node 24.24.0 win-x64 SHA256 登记（node.exe `48d18928…fcb38e`）、manifest `official_sha256` fail-closed 校验、supervisor `node_resolution` 单面（explicit>bundled>system，捆绑恰钉版否则拒启不回落）、stage_payload 对 node.exe 官方哈希校验、总 SBOM union。integration 2101c211 尚无 `node_resolution`（实查 False），manifest 已钉 24.24.0 且登记暂存来源（`JARVIS_NODE_RUNTIME_DIR`/`packaging/node-runtime/` 官方 win-x64 目录不入库、CI setup-node 钉版暂存）与 `formal_package_built=false`。
- 本线增量仅 §2 的 linux-x64 本机实测（同版同官方源），供五批 B 合并后 Windows 真包构建时对照；Windows 真包构建与暂存执行归五批线/打包线，须在 Windows/CI 上以钉版 node.exe 哈希校验后出包，本机不假称已构建。
