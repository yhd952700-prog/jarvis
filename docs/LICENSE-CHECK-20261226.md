# LICENSE-CHECK 2026-12-26

许可核查（本地 integration，未推公开仓）。

## 核查范围
- 根 `LICENSE`（专有软件声明，与 pyproject `license = { text = "Proprietary" }` 一致）+ `NOTICE.md`
- `scripts/license_inventory.py --check`：276 锁定依赖 + 8 native + 358 移植模块 + 342 dual-engine + 24 frontend + 2 dev-gate + 1 trimmed，与 SBOM 组件集一致
- `scripts/verify_oss_licenses.py`：分发集登记与许可一致（GREEN）
- 五家/移植许可文件在位：rakazo Apache-2.0、paperclip MIT、hermes MIT、openclaw MIT、openmausbot Apache-2.0（enterprise/ 未入仓，git ls-files 无 openmausbot enterprise 路径）；activepieces 分段许可（ee/ 目录专有、其余 MIT，仓内无 ee 内容）；living3d MIT 双入口
- SBOM 许可分布：MIT 691 / Apache-2.0 50 / 其余宽松零星 / LGPL-2.1-only 1（已有 SOURCE-OFFER）；264 个 PyPI 组件 SBOM 无 licenses 字段，许可证权威是 LICENSE-INVENTORY（登记口径，非缺陷）
- 登记册高风险面：AGPL/SSPL/BSL/Elastic 仅出现在 restricted 名单与排除/不装说明中，无在用高风险许可

## 真缺陷与修复
发行锁内 24 项许可证未登记（`UNREGISTERED` / risk unknown）：`networkx` + 23 个
tree-sitter 语言包，均为 graphifyy 传递依赖、随发行锁打包（graphifyy 登记
明示 25 个 tree-sitter 语言包不可拆、2026-12-22 纳入发行锁），此前只有
tree-sitter / -javascript / -typescript 三项登记。

2026-12-26 实测钉版 PyPI 元数据：networkx 3.7 = BSD-3-Clause
（License-Expression）；tree-sitter-elixir 0.3.5 license 字段 Apache-2.0
（classifier 标 MIT，两者皆宽松，按 license 字段登记并注明）；其余 22 项
license 字段 MIT。24 项全部登记进 `oss-registry.yaml`（category code-graph、
used no、risk low），`license_inventory.py` 再生清单：未登记 24 → 0。
守卫 `tests/test_license_check_guard.py` 钉住未登记为零与 24 项实测许可，
先红 2 failed 后绿。

## 如实未验
- 24 项许可取自 PyPI 发布元数据，未下载 wheel 逐一核 dist-info/licenses 全文
- 前端 npm 包许可逐项全文（frontend 24 组件登记口径已由 inventory --check 对齐）
- 公开仓快照许可面（ci-watch 同步轮核对）；CI 终态；常驻旧树未含本批
- graphifyy 本身登记在 oss-registry 的 non_python_components 段（历史位置，inventory 两段都读）；本批 24 项 Python 包登记在 components 段，未动 graphifyy 位置
