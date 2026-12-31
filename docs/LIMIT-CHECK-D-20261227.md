# LIMIT-CHECK-D 2026-12-27

限额残留影子/隐形形状。判定仍归唯一权威
`src/common/limit_value.py`，身份委托
`usage_value.usage_label_or_none`，拆分 secret/unsafe
委托 `audit_value`，不另立副本。

## 真缺陷与修复
1. 全角/NBSP rate key 是第二桶（拼写绕限额），同形/
   填充/纯标点/通配/拆分 secret key 照收，evil str
   子类 strip 伪造 key。现规范一身份，上述拒绝；
   café、`/api/v1`、`user:alice:api` 保留。
2. 全角 quota owner 第二身份，保留拼写
   （`__unassigned__`/`role:`）/拆分 secret 照作 owner。
   现规范一身份，上述拒绝。
3. 分隔拆分 secret/隐形填充照进 allocation purpose，
   evil str 钩子伪造。现 exact str + NFKC/Zs 规范，
   unsafe/拆分 secret/纯标点读空。

## 验证
守卫 `tests/test_limit_check_d_20261227.py` 先红 4 后绿
4 passed；窄回归 limit 各批+ratelimit+resource+quota+
jwt-rate 抽临时目录 89 passed / 8 红为稀疏环境缺
tenacity 等模块（`--noconftest` 高载标注，终态以 CI
为准）；ruff F,E9 净；premerge 脚本不在稀疏树未跑如实；
tests 零删除。

存量坏行读面拒绝不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮）。部署注意：全角 key/owner 今后规范化
为一身份，同形/填充/纯标点/保留/拆分 secret 拒绝。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机。
