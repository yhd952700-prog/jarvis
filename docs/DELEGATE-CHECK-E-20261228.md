# DELEGATE-CHECK-E 20261228 委托核查续批 e

范围：委托残留边缘/编码/垃圾前缀/拆分 secret/篡改形状。
delegate 首批/b/c/d 已判定面不重做，探针只临时目录先实证
全中。判定仍归唯一权威 `src/common/delegate_value.py`
（身份形状委托 principal 权威、拆分 secret 委托 discovery
权威、影子 secret 键委托 payload/session 权威，不另立副本）。
24 家嘲讽按 Hughes 令常开到变态真狠，本批还账点：边缘拼写
子绕环判定、垃圾前缀藏链、拆分 secret 照骑目标。

## 真缺陷与修复

1. **边缘/编码第二身份绕环**：`.alice`/`(alice)`/`../alice`/
   `a//b`/`&#97;lice`/`%61lice`/`alice:ads.txt`/`conin$`/`CON`/
   `(null)`/`alice,` 照作 parent/child/space/action/capability，
   `.alice` 子与链中 `alice` 读两人绕环判定。现身份形状+边缘+
   Windows 别名委托 principal/path 权威拒绝，拆分 secret 形
   身份拒绝；alice/café/llama3:8b/jarvis.memory.search/`*` 保留。
   登记面 register/finish/list/attribution/run_with_chain 全改
   消费同一判定（此前直用 chain judged_id）。
2. **垃圾前缀藏链/能力**：10000 条垃圾在前吃光扫描帽，链中
   真 child 藏没（环判定漏）、能力名单读空。现扫描封顶
   100000、收集判定项至上限（链 1000/能力 1000）。
3. **拆分 secret 照骑文本**：`s,k-…` 照进标题/目标/错误
   （exact secret 早已拒绝）。现委托 discovery 拆分 secret
   权威整段读空。
4. **影子 secret params 键**：`api,key`/`pass,word`/
   `authorization`/`t,o,k,e,n` 照骑执行载荷。现委托
   payload/session 影子 secret 键权威丢弃，typed 数值/bool
   事实保留。
5. **登记表篡改**：篡改 `_max_depth=999`/`_recent_cap=1e9`
   照用，篡改记录 goal secret/status 垃圾照回吐，垃圾容器
   `_active="garbage"` 崩查询。现深度/容量每次重判定封顶，
   读面字段重判定，垃圾容器 fail-closed 读空/拒绝登记。

## 验证

守卫 `tests/test_delegate_check_e_20261228.py` 先红 6 后绿
**6 passed**；窄回归 delegate 五批+双引擎登记+ai-layer
delegation **42 passed / 1 failed**（`--noconftest` 高载标注，
终态以 CI 为准；1 红为 hardening router endpoint 基线，
与本批文件无关；审计库须设临时 AUDIT_DB_PATH）；ruff F,E9
净；premerge 脚本不在稀疏树未跑如实；tests 零删除。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）。部署注意：边缘/编码/设备/别名委派
身份今后拒绝，影子 secret params 键丢弃。如实未验：CI
终态、全量 conftest、常驻旧树、Windows 真机、真账号派活。
