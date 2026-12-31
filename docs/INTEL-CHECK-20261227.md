# INTEL-CHECK 20261227

情报残留面核查：GitHub/OSV 客户端形状、http 基类开关、
ScanBudget verdict 回填。store/licenses/proposals（store-check）、
market-intel feed（feed-check）已判定面未重做，探针只临时目录
先实证全中。判定唯一权威 `src/common/intel_value.py`，
严格 JSON 委托 atomic_value，TS 预算核心不动。

## 真缺陷与修复

1. **假值串联网**：`allow_network="false"`/`1` 真值建真客户端。
   现只有真 True 联网；transport/budget/timeout 形状判定。
2. **token 送任意主机**：base_url 任意地址/凭据 URL、容器 token
   照收。现 GitHub 只认 https://api.github.com、OSV 只认
   https://api.osv.dev，无凭据，token exact 有界。
3. **仓库解析任意主机/穿越**：evil.example/github.com/a/b 照解析、
   `../..` 照收、容器崩且回吐。现 exact 主机/owner/name 判定，
   垃圾中性 ValueError 零回吐；get_* owner/name 与文件路径
   （`../../etc/passwd`）判定，LICENSE 链接只认 https，
   内容封顶。
4. **OSV 包名重复键翻转**：package.json 重复 name 后者胜换包、
   十万字名照收。现严格 JSON 重复键拒绝、清单/包名有界判定
   （@scope/name 合法保留），version 容器读无。
5. **公告容器 secret 骑行**：容器 id/aliases/summary/affected
   repr（含 secret）进记录、十万字摘要。现 id/别名/摘要/
   影响区间/severity 全判定封顶，垃圾读 unknown/空。
6. **查询垃圾照发/无界**：容器 package 照发、vulns 无界。
   现 package/version 判定后才发，vulns 封顶 1000。
7. **预算 verdict 回填未判定**：篡改 verdict 改 max_repos+999、
   `value="false"` 照回。现 verdict exact 形状+staged facts
   对账（reserve/consume/as_dict），垃圾中性拒绝零写入。

## 验证

守卫先红 6 后绿 **6 passed**（tests/test_intel_check_guard.py）；
窄回归守卫+osv+flow+changes+scheduling+dual budget
**36 passed**（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；premerge 见 journal。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）。如实未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真 GitHub/OSV 账号网络。
