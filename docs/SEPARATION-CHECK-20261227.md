# SEPARATION-CHECK 20261227

程序/数据分离残留核查。判定唯一权威仍 `src/common/audit_value.py`
separation facts/verdict + TS 核心 `sidecar/src/separation-audit.ts`；
适配层 `src/upgrade/separation.py` 只抽事实。

真缺陷（探针临时目录实证，守卫先红 4 后绿 5）：
1. verdict 编造：ok=True+code=same、layout=invalid+outside、
   portable+outside、separated+portable_protected、state code=same
   照过。现 code/ok/layout 与 TS 核心逐项一致才收，data 不收
   inside_protected，state/backup 只收 outside/inside_protected/
   inside_unprotected；expected_names 精确有界规范子序列。
2. facts 矛盾：present=False+within/protected=True、eq=True+
   within=False、互含+eq=False、within=False+protected=True 照过。
   现矛盾事实拒绝。
3. protected patterns 无界：10 万 list/generator 全扫；绝对/
   `..` 逃逸/secret 形照收。现精确容器上限 1000、相对 glob、
   重复折叠。
4. evil Path 子类 __str__ 钩子崩审计；Windows 别名段
   （ADS 冒号/CON/尾点）照作第二拼写。现精确 Path、别名段委托
   path 权威拒绝。

验证：守卫 5 passed；窄回归 audit-b/e+dual-engine-separation+本批
19 passed（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净；
tests 零删除。存量坏行不回写不删。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机。
