# REDTEAM-CHECK 20261228（Hughes 批核查天花板首批）

红队扮演攻击者打机密外发面：敏感任务必须留本机、永不改走云端
（`src/ai/sensitive_routing.py`），判定唯一权威
`src/common/router_value.py` sensitivity_mark/from_mapping。

## 打穿的洞（探针只临时目录先实证）
1. 深埋：标记嵌套 >4/6 层读不敏感（深度上限 fail-open）。
2. 填充截断：>256 键 / >64 列表项后声明被截断读不敏感。
3. 词表缺口：highly/strictly_confidential、internal、do_not_share、
   non_public、proprietary、trade_secret、phi、biometric、
   legal_privileged 读不敏感。
4. set 容器标记、非 metadata 键任意嵌套声明读不敏感。

## 修复
迭代有界扫描（4096 节点预算），无深度/首 N 截断；预算耗尽未证
不敏感即留本机（fail-closed）；循环只访一次；dict 子类 unbound
读取不跑 evil 钩子；词表补齐；set/frozenset 与任意嵌套下钻。
public/low 仍不敏感。

## 24 家对账 / 旧数据投毒 / 前科复打（如实）
词表级对账（各家分类词 highly confidential/internal/proprietary
等），未逐家源码审计；深埋/填充/巨型旧形状即投毒样本；
sensitivity-b/router-e/routing-b/sensitive-routing 前科回归同跑。

## 验证
守卫 tests/test_redteam_check_20261228.py 先红 4 后绿 4；
窄回归 32 passed（--noconftest 高载标注，终态以 CI 为准）；
ruff F,E9 净；tests 零删除。存量坏行不回写不删。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真模型。
