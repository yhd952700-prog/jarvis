# WINDOW-CHECK-B 20261227 窗口残留面核查

范围：滑动窗口 verdict 回填 + 假观察器窗口/元素形状；
适配信封（window-check）、window_icon/stop_log verdict
（desktop-check-b）、契约读面（action-check）已判定面未重做，
探针只临时目录先实证全中。判定扩唯一权威
`src/common/window_value.py`，TS 核不动。

## 真缺陷与修复

1. **篡改 verdict 照窗口化**：`continue` 对 size=0/字符串
   size/映射输入照过（下游崩或按 dict 键窗口化），篡改
   plan 丢 complete_only、额外 secret 键骑行。现 verdict
   与 staged facts 精确对账，垃圾中性 TypeError。
2. evil int 子类 `__lt__` 钩子崩且 secret 外抛。现 exact
   类型判定，子类读 other 被 TS 门拒绝，钩子不跑。
3. **容器标题 secret 骑行、假值串假前台**：coerce 先
   `str()`/`bool()`/`int()` 预转换，容器 title repr（含
   secret）进窗口标题、`foreground="false"` 读真前台、
   bounds 裸串 "1234" 拆成假坐标、容器 handle 崩。现原始
   判定值进契约读面，文本/bounds exact 形状，垃圾读空/无。
4. 元素 visible="false" 读可见、class_name 容器 secret、
   control_id 容器崩。现同判定。
5. 观察器集合垃圾：windows/elements 裸串拆字崩、容器
   foreground_handle 崩、`elements_supported="false"` 读
   支持、容器 reason secret 骑行、summary secret 键与假
   window_count 骑行。现 exact 集合/句柄/旗标判定，summary
   secret 键丢、计数按事实覆写。

## 验证

守卫 `tests/test_window_check_b_20261227.py` 先红 6 后绿
6 passed；窄回归守卫+window-check+desktop-check-b+双引擎
windowing+等价+observation **145 passed / 1 skipped / 1 红**
为 venv 缺 sacrebleu 既有环境（stash 对照同红，
`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
