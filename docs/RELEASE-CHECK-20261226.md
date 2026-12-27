# 发布核查（release-check 20261226）

范围：发布记录面（`src/upgrade/release_record.py` + CLI `release-record`
读 RECORD.json），upgrade/download/manifest 核查未覆盖的残留面。
探针先实证后修。

## 真缺陷（已修）
1. 验收 12 项/八件套值 `"false"`/1 经 `bool()` 假过——发布门可被
   字符串假值绕过。现只有真 `True` 算过，非 dict 清单全不过。
2. `baseline_trusted: "false"` 经 `bool()` 读成可信基线。现只有
   真 `True`，直构与 CLI 两路同判定。
3. 文本字段容器经 CLI `str()` repr 骑行成非空（`dependencies: ["x"]`
   过空字段门）；直构 None/容器 `.strip()` 崩 AttributeError。现容器/
   数字读空由核心按空字段拒绝，不崩不骑行。
4. changes 裸串逐字计数、空白/容器条目照计数（直构路）。现须非空白
   字符串列表，坏形状显性拒绝。
5. commit/sha256 容器原样进 IPC；tag 容器 `str()` 比对。现文本判定
   后进核心，tag 非字符串即不一致。

## 唯一权威
新 `src/common/release_value.py`，通用判定委托 `upgrade_value`
（judged_flag/judged_required_text），不另立副本。commit/sha256/
验收计数判定仍归双引擎 TS 核心，本模块只保证 typed-fact 不造假。

## 验证
守卫 `tests/test_release_check_guards.py` 先红 4 后绿 5
（`--noconftest` 高载标注，终态以 CI 为准）；dual release record +
upgrade CLI release 相关回归绿；ruff F,E9 净。

## 如实未验
CI 终态、全量 conftest、常驻旧树、Windows 真机正式包/Release
（Hughes 批准门，未动）。
