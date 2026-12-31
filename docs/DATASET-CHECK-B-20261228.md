# DATASET-CHECK-B 20261228

范围：datasets 残留新形状（20261227 首批已判定面未重做）；
探针只临时目录先实证全中。判定仍归唯一权威
`src/common/data_value.py`，影子字形委托 org 权威、拆分
secret 委托 grant 权威、Windows 茎委托 path 权威，不另立副本。
24 家嘲讽常开到变态真狠，本批还账点：secret 换个分隔符
就进训练文本、标签换个拼写就是第二个类。

真缺陷与修复：
1. secret/拆分 secret（`s.k-`/`ghp/.`）与 PUA/bidi/零宽/
   行首组合标记照进 input/context/output/label 训练文本。
   现拒绝；café/中文/emoji ZWJ 保留。
2. quality 巨 int 崩 OverflowError、evil float 子类钩子回吐、
   -0.0 非规范。现 exact 数字先判定后转换、-0.0 归一。
3. created_at 远未来/远古/basic/week/填充/全角数字照收。
   现只认规范 ISO，1970..今+7 天 skew。
4. label 填充/全角/大小写影子拆成两个类，命名空间/ADS/
   编码/Windows 标签照骑；id 花括号/urn/无连字符/填充
   第二拼写照收。现 label 折叠成一个类（空读 None，
   空文本读 None），第二拼写拒绝；大写规范 UUID 仍规范化。
5. evil str/list 子类钩子崩判定回吐；篡改表 evil key
   `__str__` 崩 all_samples。现 exact 类型，表 key 重判定
   为规范 UUID、垃圾 key 行丢弃。

验证：守卫 `tests/test_dataset_check_b_20261228.py` 先红 6
后绿 6；窄回归 dataset b/首批/data-check/phase4 29 passed
+ score 两批 9 passed（`--noconftest` 高载标注，终态以
CI 为准）；ruff F,E9 净；tests 零删除。
残留：存量坏行读面跳过不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。部署注意：secret/
影子文本、命名空间标签、非规范 id/时间今后拒绝，存量
此类行读面跳过。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真训练管线。
