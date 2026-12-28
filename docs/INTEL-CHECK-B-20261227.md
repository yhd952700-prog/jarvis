# INTEL-CHECK-B 20261227

情报残留面续批：changes/capabilities/scheduling 三适配 verdict
回填 + intel_value exact 形状。首批 client/budget、report-check-d
intel 报表、store/licenses/proposals 已判定面未重做，探针只
临时目录先实证全中。判定扩唯一权威 `src/common/intel_value.py`，
TS 核心仍是判定权威。

## 真缺陷与修复

1. **假变更记录**：`changed="false"`/`first_capture="false"` 真值
   照记变更、容器版本/reason repr（含 secret）落记录。现 exact
   形状+staged current 对账，垃圾中性 RuntimeError 零回吐。
2. **能力行容器骑行**：容器 row_id repr、file_paths 裸串逐字拆、
   state 垃圾。现 exact 行判定（状态四态、路径 exact list 封顶）。
3. **相关行下标 -1 回绕**选错行、999 裸崩。现下标 exact 界内唯一。
4. **缺口记录假相关/换仓**：`relevant="false"` 真值、repo_url
   换 evil 仓、容器 capability/note、裸串路径、条数与行数不对账。
   现 exact 形状+repo/assessed_at/条数对账。
5. **排程 verdict 照信**：days=99999 排到 2299 年、字符串崩、
   job_key 容器/traversal、**allow="false" 真值开联网**、报告
   filename `../../evil.md` 穿越、now/scheduler action 垃圾
   静默走时钟、raise verdict 垃圾崩/回吐。现全判定 fail-closed，
   filename 只认 osi-weekly-*.md 基名，allow 只认真 bool。
6. tracked 容器 repo_url str() 骑行扫描、next_job_id 垃圾照回、
   _value_fact 巨 int str()、probed 文本无界。现 exact 判定封顶。
7. intel_value exact_text 放行代理字符/DEL/bidi，https_url 放行
   密码/fragment secret。现全拒。能力地图 evil 路径/无界读判定。

## 验证

守卫先红 4 后绿 **4 passed**（tests/test_intel_check_b_guard.py）；
窄回归守卫+首批+changes+scheduling+gap+osv+flow **42 passed**，
dual capability/weekly+licenses+store **31 passed**
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）。如实未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真 GitHub/OSV 网络。
