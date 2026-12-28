# TRIAL-CHECK-B 2026-12-28（试用核查续批）

范围：试跑区残留新形状；trial 首批（2026-12-26）、probation
a/b/c/e 已判定面未重做。判定仍归唯一权威
`src/common/trial_value.py`（secret/枚举折叠/时间戳委托
probation_value、身份委托 principal、approval id 委托
approval_value），不另立副本。24 家嘲讽按 Hughes 令常开到
变态真狠，本批还账点：影子 pending 重复申请、篡改成本骑行、
输出 secret 入报告、影子用量读零花费。

## 真缺陷与修复（探针只临时目录、假 secret 先实证全中）

1. **影子状态读 none/failed**：全角 `ｐｅｎｄｉｎｇ`/`Ｐｒｏｍｏｔｅｄ`
   存量行读 none，可再次 request 重复提交审批覆盖 approval_id；
   影子 completed 读 failed。现枚举影子折叠判定（probation
   权威），影子身份 bot/run 折叠为同一身份，none 态残留
   approval_id 丢弃。
2. **报告额外字段/成本/路径/时间戳骑行**：未知字段（secret、
   10 万 blob）原样读回并在保存时回写，篡改
   estimated_cost（负成本/负 unknown/垃圾 complete）、run_dir、
   负/远未来时间戳照骑。现白名单判定字段落盘与读面，花费按
   判定用量重算（budget 权威），run_dir 只认寻址路径，时间戳
   委托 probation 判定、finished 早于 started 丢弃。
3. **输出/错误/例程/模型 secret 原样**：exact/split/影子拼写
   secret 与 bidi 进 report.json，执行器异常 secret 入报告与
   日志。现 secret 文本读 `[redacted]`、敏感键丢弃、bidi 清洗，
   secret 例程拒绝、secret 模型丢弃；deep 嵌套/giant-int 输出
   有界判定不再崩保存；evil dict/str 子类钩子不跑（exact 类型）。
4. **影子用量读零花费**：全角 tokens 键被忽略读 complete 零
   花费，影子标签三份，by_label 20 万全扫描。现影子已知键
   折叠为规范字段，冲突/垃圾已知字段读 incomplete，标签折叠
   去重首写胜，扫描封顶 10000 收集 50。
5. **Windows 目录键碰撞**：`CON`/`con.txt`/尾点/`...`/300 字
   原样作目录名，`Bot1`/`bot1` 在大小写不敏感文件系统共用
   同一试跑目录互相覆盖报告。现 plain 小写安全键不变，其余
   带哈希后缀封顶；run_id 影子折叠，边缘标点/ADS/保留字拒绝。
6. **报告读面与锁错位**：report.json 符号链接读目录外文件，
   重复键后写胜把 failed 改 completed，NaN 照骑，无界读；
   填充 bot 拼写锁落到 stray 目录绕并发守卫。现只认普通文件
   有界严格 JSON（重复键/NaN/Infinity 读缺失），request/decide
   先判定 bot/run 再寻址加锁；垃圾 root 拒绝。

## 验证

守卫 `tests/test_trial_check_b_20261228.py` 先红 6 后绿 6；
窄回归 trial 首批+b+probation_trial 23 passed、probation-e+
dual gate 11 passed（`--noconftest` 高载标注、临时
AUDIT_DB_PATH，终态以 CI 为准）；ruff F,E9 净；premerge
脚本不在稀疏树未跑如实；tests 零删除。

## 残留与部署注意

存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。部署注意：大写/保留字/尾点 bot
目录今后带哈希后缀（旧目录读缺失不删），影子状态/身份今后
折叠命中，secret 输出/错误今后 `[redacted]`，冲突/垃圾用量
今后 incomplete，符号链接/重复键/NaN 报告今后读缺失。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真账号/真模型试跑。
