# LICENSE-CHECK-B 2026-12-27

许可核查续批 b（本地 integration，未推公开仓/tags）。范围：许可门
残留判定面——`scripts/verify_oss_licenses.py`、
`scripts/license_inventory.py`、`scripts/scancode_gate.py`；首批
登记（24 项 UNREGISTERED）、supply/sbom 已判定面不重做。判定唯一
权威新增 `src/common/license_value.py`，严格 JSON 委托
`atomic_value`、落盘委托 `atomic_write`。

## 真缺陷与修复（探针只临时目录先实证）

1. **子串族冒充**：`Summit`/`Proprietary Permit` 含 `mit` 子串读
   MIT 族且与登记 MIT 兼容；`MIT AND BSL` 读 plain MIT。现 token
   边界判定、AND 取最严族，`lic_compatible` 要求实际每个 AND 族
   都被登记覆盖（OR 分支逐支匹配）。
2. **空 payload 假 GREEN**：`--dist-path` 空目录枚举 0 个分发仍
   GREEN；`*.egg-info` 分发不可见。现严格模式空集判红，egg-info
   （文件与目录 PKG-INFO）同枚举，重复分发名判红，元数据/许可证
   文本有界读，受限族标记先于 MIT 判定不被双许可文本遮盖。
3. **重复登记遮盖**：登记册同名重复后者胜，缺 acknowledged 的
   AGPL 条目被后一条带 acknowledged 的同名条目遮盖；acknowledged
   容器崩。现 `judged_registry` exact 形状、归一同名重复拒绝、
   垃圾中性判红零回吐。
4. **清单假登记**：登记条目无 license 仍 `registered=True` 且
   `unregistered=[]`；SBOM 重复组件后者胜、容器名 secret repr 与
   `None` 版本骑行；提交清单 license 篡改不核。现 registered 须
   有真许可证，SBOM exact 判定重复拒绝，清单与登记册许可证/
   registered/unregistered/count 全对账，生成走 atomic_write。
   真实登记 caldav 跨段双登记（components 段 GPL-OR-Apache
   review、non_python 段 Apache low）此前后段覆盖前段——现
   components 段为 pip 清单权威不被覆盖，同段重复仍拒绝。
5. **ScanCode 假干净**：空 `files[]` 读干净、
   `license_expressions` 裸串逐字拆使 `agpl-3.0` 放行、非 dict
   条目/垃圾 type 静默跳过、allowlist `license: "g"` 单字子串
   豁免 AGPL、BSL/FSL/Commons Clause/source available/
   Elastic License 2.0 读 ok。现空/垃圾报告 GateError，裸串是
   一个表达式，豁免 license 须真 BLOCK 标记，高风险标记补齐，
   报告/豁免严格 JSON 有界读，save-report 走 atomic_write。

## 验证

守卫 `tests/test_license_check_b_guard.py` 先红 5 后绿 5。窄回归
守卫+首批+scancode+e21 inventory 27 passed / 1 红为稀疏树缺
`.github/workflows/scancode.yml` 既有环境（文件在 HEAD、sparse
checkout 未含）；oss/notice 守卫 14 passed；
`license_inventory.py --check` 一致（277 锁定 + 8 native + 372
移植 + 356 dual-engine + 24 frontend + 2 dev-gate + 1 trimmed，
未登记 0）；`verify_oss_licenses.py --env` GREEN。ruff F,E9 净。
`--noconftest` 高载标注，终态以 CI 为准。

## 如实未验

CI 终态、全量 conftest、常驻旧树、Windows 真机 payload、真
ScanCode 二进制全仓扫描、真账号。存量坏行不回写不删（Hughes
已批删，须备份+清单+CI 绿轮，本线未删数据）。
