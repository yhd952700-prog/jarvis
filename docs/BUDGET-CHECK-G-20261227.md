# 预算核查续批 g 2026-12-27

范围：预算残留 exact/secret/无界形状，判定仍归
唯一权威 `src/common/budget_value.py`。已查安全未
重做：首批 policy/放行、a 身份/容量、b context、
c economy、d judgement 适配、e 表文件/快照、
f 并发/满额/总览/回滚、TS 判定核心。

## 核查结论（真缺陷，探针实证）

- evil str 子类 strip/lower/split 钩子造 period、
  task/agent id 与展示文本（secret 形文本照骑行）；
  secret 形 id/text/seq 标签照进存量视图；巨型文本
  整段 split 扫描。
- 存量放行行 extra_cost=10**400 时 float() 裸崩
  OverflowError；evil int/float 子类比较/is_integer
  钩子造快照/存量计数越过封顶；evil float 造金额、
  inf/nan 照收为钱；垃圾 maximum 崩 count/text 判定。
- _fact 对任意 int()/float() 可转对象跑钩子造事实，
  巨型数字串照进判定。
- evil dict get/evil eq 造 decoded nan 与 accepted
  verdict；budget verdict 浅拷贝，嵌套篡改骑回。
- 存量放行行无界物化后才进 IPC 判定（20 万行
  2.8 秒）；篡改 verdict 的放行/限额/总和数值
  不对账照收（extra_cost=1e308 可绕封顶）。

## 修复

budget_value 全面 exact 类型（str/int/float/list/
dict，Decimal/Fraction exact 且有界保留旧契约）；
id/text/reason/seq 拒 secret 形与 Cc/Cf/Cs/Zl/Zp、
长度先判；计数/金额/上限参数 exact 有界、金额
有限；放行行巨 int 先钳后转；decoded/verdict
exact，verdict 有界 plain 快照（深/节点/secret
拒绝）；存量放行行封顶 MAX_RELEASE_ROWS 后判定、
verdict 总和钳 policy 封顶；release/limit/cost/
warn verdict 数值与封顶对账，垃圾 fail-closed。

## 验证

守卫先红 6 后绿 6；窄回归 budget 首批+a/b/c/d/
e/f/g 58 passed（--noconftest 高载标注，终态以
CI 为准）；ruff F,E9 净。

存量坏行只清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删）。未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真模型结算。
