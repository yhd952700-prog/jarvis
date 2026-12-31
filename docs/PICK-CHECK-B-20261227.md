# PICK-CHECK-B 20261227

挑选残留面续批 b。pick 首批、candidate 首批/c 已判定面未重做；
探针只临时目录先实证。判定仍归 `src/common/candidate_value.py`
唯一权威，选型判定仍 TS 核心。

## 真缺陷与修复

1. 同 id 首行未定价挡后面已定价行：池读未定价、跳过最便宜
   判定。现已定价行原位替换未定价行，首个已定价行胜。
2. 静态目录 `list()` 无界物化：篡改无界可迭代挂死/OOM 后读
   假空。现有界扫描（MAX_SCAN），裸串/dict 形状读无行。
3. `path_or_none` 真 `pathlib.Path`（PosixPath/WindowsPath）被
   exact-Path 检查拒绝。现认真实 Path 类型，子类钩子不跑。
4. 双引擎适配 evil Mapping `get()` 钩子可伪造 ok/result、
   `exc.message` 属性钩子崩带 secret、evil outcome 钩子。
   现 exact dict、异常文案只认 exact 有界文本、secret 形
   refusal 文案读中性、reason 只认词形。
5. 外部默认比全部候选便宜时节省为负但 note 空。现如实说明
   选中模型比默认贵。
6. 设置写手写 mkstemp/replace 未走 atomic_write 唯一权威
   （权限被重置、缺目录 fsync）。现走 `atomic_write_json`，
   错误仍中性不回吐路径，symlink 目标整体替换不跟随。

## 验证

守卫 `tests/test_pick_check_b_20261227.py` 先红 6 后绿 6；
窄回归守卫+pick 首批+candidate 三批+dual model-pick
32 passed（`--noconftest` 高载标注，终态以 CI 为准；
v10 autopick 套 9 红为稀疏树缺 `error_types` 既有环境）；
ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真 provider/账号。
